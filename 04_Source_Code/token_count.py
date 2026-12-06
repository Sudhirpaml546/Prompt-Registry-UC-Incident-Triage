"""Count tokens per prompt (static content, runtime variables empty) with a target-model tokenizer."""
from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from eval.clients import load_config   # noqa: E402
from registry import PromptRegistry    # noqa: E402

MIN_PER_PROMPT, MIN_TOTAL = 500, 4000


def get_counter(name):
    try:
        from transformers import AutoTokenizer
        tok = AutoTokenizer.from_pretrained(name)
        return lambda t: len(tok.encode(t, add_special_tokens=False)), name, True
    except Exception as exc:
        print(f"Could not load tokenizer '{name}': {type(exc).__name__}: {str(exc)[:200]}")
        return lambda t: len(t) // 4, "APPROXIMATE chars/4 (not valid for submission)", False


def count_all(registry, counter):
    rows = []
    for pid in registry.ids():
        for v in registry.versions(pid):
            rp = registry.get(pid, v)
            total = sum(counter(m["content"]) for m in rp.render_static())
            context = rp._context({})
            schema = counter(context["output_json_schema"]) if "output_json_schema" in rp.entry.template else 0
            lines = [l.strip() for m in rp.render_static() for l in m["content"].splitlines()
                     if len(l.strip()) > 30]
            repeated = 1 - len(set(lines)) / len(lines) if lines else 0.0
            rows.append({"prompt_id": pid, "version": v, "tokens": total, "of_which_json_schema": schema,
                         "repeated_line_share": round(repeated, 3), "demo": rp.entry.demo,
                         "latest": v == registry.versions(pid)[-1]})
    return rows


def main(argv=None):
    cfg = load_config(str(ROOT / "models" / "config.yaml"))
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--tokenizer", default=cfg["tokenizer"])
    args = ap.parse_args(argv)
    counter, label, exact = get_counter(args.tokenizer)
    rows = count_all(PromptRegistry(ROOT / "registry" / "prompts"), counter)
    print(f"Tokenizer: {label}")
    for r in rows:
        note = " (demo, excluded)" if r["demo"] else \
               (f"  BELOW {MIN_PER_PROMPT}" if r["tokens"] < MIN_PER_PROMPT else "")
        print(f"  {r['prompt_id']}@{r['version']}: {r['tokens']} tokens "
              f"(schema JSON {r['of_which_json_schema']}){note}")
    # only the latest version of each prompt counts, so versions are not double counted
    total = sum(r["tokens"] for r in rows if r["latest"] and not r["demo"])
    print(f"Total across latest versions (demo excluded): {total} / {MIN_TOTAL}")
    out = ROOT / "eval" / "results"
    out.mkdir(parents=True, exist_ok=True)
    if rows:
        with (out / "token_counts.csv").open("w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, [*rows[0], "tokenizer"])
            w.writeheader()
            w.writerows({**r, "tokenizer": label} for r in rows)
    return 0 if exact else 2


if __name__ == "__main__":
    raise SystemExit(main())
