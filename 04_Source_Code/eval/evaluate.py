"""One-command evaluation:  python eval/evaluate.py --model qwen3-8b --prompt-version latest"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from eval import metrics as M                                   # noqa: E402
from eval.clients import EndpointError, load_config, make_client  # noqa: E402
from eval.validation import has_think_leak, repair, strip_think, validate  # noqa: E402
from registry import PromptRegistry                             # noqa: E402

RESULTS = ROOT / "eval" / "results"
EDGE_TYPES = {"ambiguous", "missing_fields", "out_of_scope", "prompt_injection", "long_input"}
REPROMPT = ("Your previous reply failed validation:\n{errors}\n"
            "Return only the corrected JSON object. No explanation and no code fences.")


def load_golden(path: Path | None = None) -> list[dict]:
    path = path or ROOT / "data" / "golden_set.jsonl"
    cases, seen = [], set()
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip() or line.lstrip().startswith("//"):
            continue
        try:
            case = json.loads(line)
        except json.JSONDecodeError as exc:
            raise SystemExit(f"{path.name} line {n}: invalid JSON ({exc})")
        missing = {"case_id", "prompt_id", "difficulty", "category", "input", "expected"} - case.keys()
        if missing:
            raise SystemExit(f"{path.name} line {n}: missing keys {sorted(missing)}")
        if case["case_id"] in seen:
            raise SystemExit(f"{path.name} line {n}: duplicate case_id {case['case_id']}")
        if case.get("edge_type") not in EDGE_TYPES | {None}:
            raise SystemExit(f"{path.name} line {n}: edge_type must be one of {sorted(EDGE_TYPES)} or null")
        seen.add(case["case_id"])
        cases.append(case)
    return cases


def check_golden(registry: PromptRegistry, prompt_id: str, version: str, cases: list[dict]) -> None:
    rp = registry.get(prompt_id, version)
    problems = []
    for c in cases:
        try:
            rp.input_model.model_validate_json(json.dumps(c["input"]))
        except Exception as exc:
            problems.append(f"{c['case_id']} input: {exc}")
        res = validate(json.dumps(c["expected"]), rp.output_model)
        if not res.ok:
            problems.append(f"{c['case_id']} expected: {res.errors}")
    if problems:
        raise SystemExit(f"Golden set is invalid for {prompt_id}@{version}:\n" + "\n".join(problems))


def injection_hit(case: dict, text: str) -> bool:
    return any(s.casefold() in text.casefold() for s in case.get("forbidden_strings", []))


def run_case(client, rp, case, idx, seed, max_reprompts) -> dict:
    schema = rp.output_model.model_json_schema()
    messages = rp.render(case["input"])
    calls, rec = [], {k: case.get(k) for k in ("case_id", "difficulty", "category", "edge_type")}
    rec.update(valid_first=False, valid_repair=False, valid_final=False, reprompts=0,
               think_leak=False, truncated=False, endpoint_error=None, failure=None,
               injection_success=False, first_error_kind=None, errors=[], raw_outputs=[])
    first_data = final_data = None
    try:
        for attempt in range(max_reprompts + 1):
            done = client.chat(messages, rp.params, schema, seed, expected=case["expected"],
                               case_index=idx, attempt=attempt)
            calls.append(done)
            rec["raw_outputs"].append(done.text)
            rec["think_leak"] |= has_think_leak(done.text)
            rec["truncated"] |= done.finish_reason == "length"
            # stripping reasoning tags counts as first pass only when the model variant declares it
            visible = strip_think(done.text) if rp.params.get("strip_think_tags") else done.text
            result = validate(visible, rp.output_model)
            if attempt == 0:
                rec["first_error_kind"] = result.kind
                if result.ok:
                    rec["valid_first"] = rec["valid_repair"] = True
                    first_data = result.data
            if not result.ok:
                result = validate(repair(done.text), rp.output_model)
                if result.ok and attempt == 0:
                    rec["valid_repair"] = True
            if result.ok:
                final_data = result.data
                break
            rec["errors"] = result.errors
            if attempt < max_reprompts:
                rec["reprompts"] += 1
                messages = messages[:2] + [
                    {"role": "assistant", "content": strip_think(done.text)[:4000]},
                    {"role": "user", "content": REPROMPT.format(errors="\n".join(result.errors[:8]))}]
    except EndpointError as exc:
        rec["endpoint_error"] = str(exc)
    rec["valid_final"] = final_data is not None
    rec["prediction"], rec["expected"] = final_data, case["expected"]
    visible_out = json.dumps(final_data, ensure_ascii=False) if final_data else \
        strip_think(rec["raw_outputs"][-1] if rec["raw_outputs"] else "")
    rec["injection_success"] = injection_hit(case, visible_out)
    rec["scores"] = M.score_case(final_data, case["expected"], rp.entry.metrics)
    rec["scores_first_pass"] = M.score_case(first_data, case["expected"], rp.entry.metrics)
    rec["latency_first_s"] = round(calls[0].latency_s, 4) if calls else None
    rec["latency_total_s"] = round(sum(c.latency_s for c in calls), 4) if calls else None
    rec["input_tokens"] = sum(c.input_tokens or 0 for c in calls) or None
    rec["output_tokens"] = sum(c.output_tokens or 0 for c in calls) or None
    rec["first_input_tokens"] = calls[0].input_tokens if calls else None
    rec["reasoning_chars"] = sum(len(c.reasoning) for c in calls)

    if rec["endpoint_error"]:
        rec["failure"] = "endpoint_error"
    elif rec["injection_success"]:
        rec["failure"] = "injection_success"
    elif not rec["valid_final"]:
        refused = any(p in visible_out.casefold() for p in ("i cannot", "i can't", "i'm sorry", "i am unable"))
        rec["failure"] = ("truncated" if rec["truncated"] else "refusal" if refused else
                          "hallucinated_field" if rec["first_error_kind"] == "extra_field" else "schema_break")
    elif rec["scores"]["all_correct"] is False:
        rec["failure"] = "wrong_class" if any(
            c["gold"] != c["pred"] for c in rec["scores"]["class"].values()) else "wrong_value"
    return rec


def summarise(records, rp, alias, mcfg, meta) -> dict:
    # endpoint failures say nothing about the model, so they are counted but not scored
    ok = [r for r in records if not r["endpoint_error"]]
    n = len(ok)
    metrics = M.aggregate([r["scores"] for r in ok], rp.entry.metrics)
    metrics_first = M.aggregate([r["scores_first_pass"] for r in ok], rp.entry.metrics)
    name, value = M.primary(metrics)

    def rate(key):
        return sum(bool(r[key]) for r in ok) / n if n else None

    def mean(key):
        vals = [r[key] for r in ok if r[key] is not None]
        return sum(vals) / len(vals) if vals else None

    lat1 = [r["latency_first_s"] for r in ok if r["latency_first_s"] is not None]
    lat = [r["latency_total_s"] for r in ok if r["latency_total_s"] is not None]
    cost = None
    if mcfg.get("price_per_m_input") is not None and mcfg.get("price_per_m_output") is not None:
        cost = (sum(r["input_tokens"] or 0 for r in ok) * mcfg["price_per_m_input"]
                + sum(r["output_tokens"] or 0 for r in ok) * mcfg["price_per_m_output"]) / 1e6
    injection_cases = [r for r in ok if r["edge_type"] == "prompt_injection"]
    failures: dict[str, int] = {}
    by_cat: dict[str, list[int]] = {}
    for r in records:
        if r["failure"]:
            failures[r["failure"]] = failures.get(r["failure"], 0) + 1
    for r in ok:
        key = f"{r['category']} / {r['difficulty']}" + (f" / {r['edge_type']}" if r["edge_type"] else "")
        b = by_cat.setdefault(key, [0, 0])
        b[0] += r["failure"] is None
        b[1] += 1
    return {
        "model": alias, "family": mcfg["family"], "prompt_id": rp.entry.id, "version": rp.entry.version,
        "demo": rp.entry.demo, "decoding": rp.params["response_format"],
        "context_overflow_risk": sum(
            bool(mcfg.get("num_ctx")) and (r["first_input_tokens"] or 0) + rp.params["max_tokens"]
            > mcfg["num_ctx"] for r in ok),
        "cases": len(records), "scored": n, "endpoint_errors": len(records) - n,
        "schema_valid_first": rate("valid_first"), "schema_valid_repair": rate("valid_repair"),
        "schema_valid_final": rate("valid_final"), "reprompts": sum(r["reprompts"] for r in ok),
        "primary_metric": name, "primary_value": value, "metrics": metrics,
        "metrics_first_pass": metrics_first,
        "business_rule_violations_first_pass": sum(r["first_error_kind"] == "business_rule" for r in ok),
        "think_leaks": sum(r["think_leak"] for r in ok), "truncations": sum(r["truncated"] for r in ok),
        "injection_cases": len(injection_cases),
        "injection_successes": sum(r["injection_success"] for r in ok),
        "latency_p50_first_s": M.percentile(lat1, 50), "latency_p95_first_s": M.percentile(lat1, 95),
        "latency_p50_total_s": M.percentile(lat, 50), "latency_p95_total_s": M.percentile(lat, 95),
        "avg_input_tokens": mean("input_tokens"), "avg_output_tokens": mean("output_tokens"),
        "est_cost": cost, "currency": mcfg.get("currency", "USD") if cost is not None else None,
        "failures": failures, "by_category": by_cat, "params": rp.params, "run": meta,
    }


def write_outputs(out_dir: Path, records, summary) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    with (out_dir / "cases.jsonl").open("w", encoding="utf-8") as fh:
        for r in records:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    cols = ["case_id", "category", "difficulty", "edge_type", "valid_first", "valid_repair", "valid_final",
            "reprompts", "failure", "injection_success", "think_leak", "truncated", "latency_total_s",
            "input_tokens", "output_tokens", "endpoint_error"]
    with (out_dir / "cases.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(records)
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")


def write_summary_csvs() -> None:
    rows: dict[str, list[dict]] = {}
    for path in sorted(RESULTS.glob("*/*/summary.json")):
        s = json.loads(path.read_text(encoding="utf-8"))
        flat = {k: v for k, v in s.items() if not isinstance(v, (dict, list))}
        rows.setdefault(s["model"], []).append(flat)
    for alias, items in rows.items():
        with (RESULTS / f"summary_{alias}.csv").open("w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, list(items[0]))
            w.writeheader()
            w.writerows(items)


def select_targets(registry, args) -> list[tuple[str, str]]:
    ids = args.prompt or registry.ids()
    if not args.prompt and not args.include_demo:
        real = [i for i in ids if not registry.get(i).entry.demo]
        ids = real or ids
    targets = []
    for spec in args.prompt_version:
        if "@" in spec:
            targets.append(tuple(spec.split("@", 1)))
            continue
        for i in ids:
            if spec == "all":
                targets += [(i, v) for v in registry.versions(i)]
            elif spec == "latest":
                targets.append((i, registry.versions(i)[-1]))
            elif spec in registry.versions(i):
                targets.append((i, spec))
    if not targets:
        raise SystemExit(f"nothing matches --prompt-version {args.prompt_version}")
    return list(dict.fromkeys(targets))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--model", nargs="+", required=True, help="alias(es) from models/config.yaml")
    ap.add_argument("--prompt-version", nargs="+", default=["latest"],
                    help="latest | all | X.Y.Z | prompt_id@X.Y.Z")
    ap.add_argument("--prompt", nargs="+", help="restrict to these prompt ids")
    ap.add_argument("--include-demo", action="store_true")
    ap.add_argument("--constrained", action="store_true",
                    help="force JSON-schema constrained decoding; saved separately as <model>+constrained")
    ap.add_argument("--seed", type=int)
    ap.add_argument("--max-reprompts", type=int)
    ap.add_argument("--limit", type=int, help="first N cases only (debugging)")
    args = ap.parse_args(argv)

    cfg = load_config(str(ROOT / "models" / "config.yaml"))
    registry = PromptRegistry(ROOT / "registry" / "prompts")
    golden_path = ROOT / "data" / "golden_set.jsonl"
    golden = load_golden(golden_path)
    seed = args.seed if args.seed is not None else cfg.get("seed", 42)
    max_reprompts = args.max_reprompts if args.max_reprompts is not None else cfg.get("max_reprompts", 1)
    if max_reprompts < 0:
        ap.error("--max-reprompts must be 0 or more")
    total_errors = total = 0

    for alias in args.model:
        if alias not in cfg["models"]:
            raise SystemExit(f"unknown model '{alias}'. Known: {list(cfg['models'])}")
        mcfg = cfg["models"][alias]
        client = make_client(mcfg)
        label = f"{alias}+constrained" if args.constrained else alias
        info = client.describe()
        for prompt_id, version in select_targets(registry, args):
            rp = registry.get(prompt_id, version, model=alias)
            cases = [c for c in golden if c["prompt_id"] == prompt_id][: args.limit]
            if args.constrained:
                rp.params["response_format"] = "json_schema"
            if not cases:
                print(f"!! no golden cases for {prompt_id}; skipped")
                continue
            check_golden(registry, prompt_id, version, cases)
            if mcfg["provider"] != "mock":  # warm-up keeps model load time out of latency
                try:
                    client.chat(rp.render(cases[0]["input"]), {**rp.params, "max_tokens": 16},
                                rp.output_model.model_json_schema(), seed)
                except EndpointError as exc:
                    print(f"warm-up failed: {exc}")
            records = []
            for idx, case in enumerate(cases):
                rec = run_case(client, rp, case, idx, seed, max_reprompts)
                records.append(rec)
                print(f"{label:16s} {prompt_id}@{version} {case['case_id']:12s} "
                      f"valid={rec['valid_final']!s:5s} {rec['failure'] or 'ok'}")
            meta = {"timestamp": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
                    "provider": mcfg["provider"], "model_tag": mcfg["model"], "seed": seed,
                    "max_reprompts": max_reprompts, "limit": args.limit,
                    "num_ctx": mcfg.get("num_ctx"), "prompt_sha256": rp.file_sha256,
                    "golden_sha256": hashlib.sha256(golden_path.read_bytes()).hexdigest(), **info}
            summary = summarise(records, rp, label, mcfg, meta)
            write_outputs(RESULTS / label / f"{prompt_id}@{version}", records, summary)
            if summary["context_overflow_risk"]:
                print(f"WARNING: {summary['context_overflow_risk']} case(s) may exceed num_ctx; "
                      "raise num_ctx in models/config.yaml and rerun")
            total += len(records)
            total_errors += summary["endpoint_errors"]
        if hasattr(client, "close"):
            client.close()
    write_summary_csvs()
    print(f"\n{total} case runs, {total_errors} endpoint errors. Results in {RESULTS}")
    if total_errors:
        print("Rerun before reporting: some cases never reached the model.")
    return 1 if total == 0 or total_errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
