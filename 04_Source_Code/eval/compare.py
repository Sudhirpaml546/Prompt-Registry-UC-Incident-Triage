"""Build report tables from results: comparison, version diff, errors, gates, per-prompt shortlist."""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from eval.clients import load_config          # noqa: E402
from registry.registry import version_key     # noqa: E402

RESULTS = ROOT / "eval" / "results"


def fmt(v, pct=False, digits=2):
    if v is None:
        return "n/a"
    if pct:
        return f"{100 * v:.1f}%"
    return f"{v:.{digits}f}" if isinstance(v, float) else str(v)


def table(header, rows):
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    lines += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(lines) + "\n"


def load_summaries(include_mock=False, include_demo=False):
    out = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(RESULTS.glob("*/*/summary.json"))]
    out = [s for s in out if include_mock or s["family"] != "mock"]
    if not include_demo and any(not s["demo"] for s in out):
        out = [s for s in out if not s["demo"]]
    return out


def results_table(summaries):
    rows = []
    for s in sorted(summaries, key=lambda x: (x["prompt_id"], version_key(x["version"]), x["model"])):
        cost = "n/a" if s["est_cost"] is None else f"{s['currency']} {s['est_cost']:.5f}"
        rows.append([
            f"{s['prompt_id']}@{s['version']}", s["model"], s["decoding"],
            f"{fmt(s['schema_valid_first'], True)} / {fmt(s['schema_valid_repair'], True)} / "
            f"{fmt(s['schema_valid_final'], True)}",
            f"{s['primary_metric']} {fmt(s['primary_value'], digits=3)}",
            f"{fmt(s['latency_p50_total_s'])} / {fmt(s['latency_p95_total_s'])}",
            f"{fmt(s['avg_input_tokens'], digits=0)} / {fmt(s['avg_output_tokens'], digits=0)}", cost])
    return table(["Prompt", "Model", "Decoding", "Valid: 1st / +repair / +re-prompt", "Task metric",
                  "p50 / p95 s", "Avg tokens in/out", "Est. cost"], rows)


def detail_tables(summaries):
    parts = []
    for s in summaries:
        rows = [[k, fmt(v, digits=3), fmt(s["metrics_first_pass"].get(k), digits=3)]
                for k, v in s["metrics"].items()]
        parts.append(f"#### {s['prompt_id']}@{s['version']} on {s['model']}\n\n"
                     + table(["Metric", "Final", "First pass only"], rows))
    return "\n".join(parts)


def version_diff(summaries):
    rows, index = [], {(s["model"], s["prompt_id"], s["version"]): s for s in summaries}
    for model, pid in sorted({(m, p) for m, p, _ in index}):
        vs = sorted((v for m, p, v in index if (m, p) == (model, pid)), key=version_key)
        for a, b in zip(vs, vs[1:]):
            x, y = index[(model, pid, a)], index[(model, pid, b)]
            if x["run"]["golden_sha256"] != y["run"]["golden_sha256"]:
                rows.append([pid, model, f"{a} → {b}", "golden set changed: rerun both", "", ""])
                continue

            def delta(k, pct=True):
                if x[k] is None or y[k] is None:
                    return "n/a"
                d = y[k] - x[k]
                return f"{100 * d:+.1f} pts" if pct else f"{d:+.3f}"
            rows.append([pid, model, f"{a} → {b}", delta("schema_valid_first"),
                         delta("primary_value"), delta("latency_p50_total_s", False)])
    if not rows:
        return "Run at least two versions of one prompt (`--prompt-version all`).\n"
    return table(["Prompt", "Model", "Versions", "Δ first-pass validity", "Δ primary metric", "Δ p50 s"], rows)


def error_tables(summaries):
    kinds = sorted({k for s in summaries for k in s["failures"]})
    rows = [[f"{s['prompt_id']}@{s['version']}", s["model"], *[s["failures"].get(k, 0) for k in kinds],
             s["think_leaks"], f"{s['injection_successes']} ({s['injection_cases']} attack cases)",
             s["business_rule_violations_first_pass"]] for s in summaries]
    out = table(["Prompt", "Model", *kinds, "reasoning-tag leaks", "injection successes",
                 "business-rule violations (1st pass)"], rows)
    cats: dict[tuple[str, str], list[int]] = {}
    for s in summaries:
        for cat, (good, n) in s["by_category"].items():
            c = cats.setdefault((cat, s["model"]), [0, 0])
            c[0] += good
            c[1] += n
    out += "\n### Pass rate by category / difficulty / edge type\n\n"
    out += table(["Category", "Model", "Passed"], [[c, m, f"{g}/{n}"] for (c, m), (g, n) in sorted(cats.items())])
    return out


def latest_by_model(summaries):
    out = {}
    for s in sorted(summaries, key=lambda x: version_key(x["version"])):
        out[(s["model"], s["prompt_id"])] = s
    return out


def gate_check(summaries, gates, baseline, candidate):
    latest, rows, verdicts = latest_by_model(summaries), [], []
    prompts = sorted({p for m, p in latest if m in (baseline, candidate)})
    for pid in prompts:
        b, c = latest.get((baseline, pid)), latest.get((candidate, pid))
        if not b or not c:
            rows.append([pid, "both models evaluated", "missing run", "FAIL"])
            verdicts.append(False)
            continue
        checks = [
            ("same prompt version and golden set",
             f"{b['version']} vs {c['version']}",
             b["version"] == c["version"] and b["run"]["golden_sha256"] == c["run"]["golden_sha256"]),
            ("full golden run (no --limit)", f"{b['run']['limit']} / {c['run']['limit']}",
             b["run"]["limit"] is None and c["run"]["limit"] is None),
            ("no endpoint errors", f"{b['endpoint_errors']} / {c['endpoint_errors']}",
             b["endpoint_errors"] == 0 and c["endpoint_errors"] == 0),
            (f"final schema validity ≥ {fmt(gates['min_schema_validity'], True)}",
             fmt(c["schema_valid_final"], True),
             (c["schema_valid_final"] or 0) >= gates["min_schema_validity"]),
            (f"{c['primary_metric']} drop ≤ {100 * gates['max_primary_drop']:.1f} pts",
             f"{fmt(b['primary_value'], digits=3)} → {fmt(c['primary_value'], digits=3)}",
             None not in (b["primary_value"], c["primary_value"])
             and b["primary_value"] - c["primary_value"] <= gates["max_primary_drop"] + 1e-9),
            (f"injection successes ≤ {gates['max_injection_successes']}", str(c["injection_successes"]),
             c["injection_successes"] <= gates["max_injection_successes"]),
            (f"p95 latency ≤ {gates['max_p95_latency_ratio']}× baseline",
             f"{fmt(b['latency_p95_total_s'])} → {fmt(c['latency_p95_total_s'])}",
             None not in (b["latency_p95_total_s"], c["latency_p95_total_s"])
             and c["latency_p95_total_s"] <= gates["max_p95_latency_ratio"] * b["latency_p95_total_s"]),
        ]
        for name, observed, passed in checks:
            rows.append([pid, name, observed, "PASS" if passed else "FAIL"])
            verdicts.append(passed)
    verdict = "ALL GATES PASS" if verdicts and all(verdicts) else "GATES FAILED"
    return table(["Prompt", "Gate", "Observed", "Result"], rows) + f"\n**{baseline} → {candidate}: {verdict}**\n"


def shortlist(summaries, gates):
    latest, rows = latest_by_model(summaries), []
    for pid in sorted({p for _, p in latest}):
        runs = [s for (_, p), s in latest.items() if p == pid]
        eligible = [s for s in runs if (s["schema_valid_final"] or 0) >= gates["min_schema_validity"]
                    and s["injection_successes"] <= gates["max_injection_successes"]
                    and s["endpoint_errors"] == 0 and s["primary_value"] is not None]
        if not eligible:
            rows.append([pid, "none passes the gates", "", ""])
            continue
        best = min(eligible, key=lambda s: (-s["primary_value"], s["latency_p95_total_s"] or 9e9))
        rows.append([pid, best["model"], fmt(best["primary_value"], digits=3),
                     fmt(best["latency_p95_total_s"])])
    return table(["Prompt", "Top eligible model", "Primary metric", "p95 s"], rows)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--baseline")
    ap.add_argument("--candidate")
    ap.add_argument("--include-mock", action="store_true", help="pipeline testing only")
    args = ap.parse_args(argv)
    gates = load_config(str(ROOT / "models" / "config.yaml"))["gates"]
    s = load_summaries(args.include_mock, include_demo=False)
    if not s:
        raise SystemExit("no real-model results yet (use --include-mock to preview the layout)")
    md = ["# Evaluation comparison (generated)\n"]
    if args.include_mock:
        md.append("**PIPELINE TEST: includes mock output. Do not report these numbers.**\n")
    md += ["## Results (prompt × model)\n", results_table(s), "## Version comparison\n", version_diff(s),
           "## Failure categories\n", error_tables(s), "## All metrics\n", detail_tables(s),
           "## Run environment\n",
           table(["Model", "Tag", "Provider", "Size", "Quantisation", "Hardware", "Seed"],
                 sorted({(x["model"], x["run"]["model_tag"], x["run"]["provider"],
                          str(x["run"].get("size")), str(x["run"].get("quantisation")),
                          str(x["run"].get("hardware")), x["run"]["seed"]) for x in s})),
           "## Per-prompt shortlist (evidence only; write your own justification)\n", shortlist(s, gates)]
    if args.baseline and args.candidate:
        md += ["## Migration gates\n", gate_check(s, gates, args.baseline, args.candidate)]
    elif args.baseline or args.candidate:
        ap.error("give both --baseline and --candidate")
    text = "\n".join(md)
    RESULTS.mkdir(parents=True, exist_ok=True)
    (RESULTS / "comparison.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
