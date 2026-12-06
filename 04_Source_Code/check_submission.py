"""Pre-submission checklist. It checks structure and counts, not the quality of your content."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from eval.evaluate import check_golden, load_golden   # noqa: E402
from eval.compare import load_summaries               # noqa: E402
from registry import PromptRegistry                   # noqa: E402
from token_count import count_all, get_counter        # noqa: E402
from eval.clients import load_config                  # noqa: E402

PII = {"email address": r"[\w.+-]+@[\w-]+\.[\w.]+", "long digit run": r"(?<![\w.])\d{10,16}(?![\w.])",
       "PAN-like id": r"\b[A-Z]{5}\d{4}[A-Z]\b", "Aadhaar-like id": r"\b\d{4}\s\d{4}\s\d{4}\b"}


def main():
    results = []

    def check(name, passed, detail=""):
        results.append(passed)
        print(f"[{'PASS' if passed else 'TODO'}] {name}" + (f" — {detail}" if detail else ""))

    cfg = load_config(str(ROOT / "models" / "config.yaml"))
    reg = PromptRegistry(ROOT / "registry" / "prompts")
    real = [i for i in reg.ids() if not reg.get(i).entry.demo]
    check("≥4 of your own prompts", len(real) >= 4, f"{len(real)} ready")
    print("       task types:", ", ".join(reg.get(i).entry.task_type for i in real) or "none",
          "(check each prompt has a distinct role)")
    check("a prompt with ≥2 versions", any(len(reg.versions(i)) >= 2 for i in real))

    counter, label, exact = get_counter(cfg["tokenizer"])
    rows = [r for r in count_all(reg, counter) if not r["demo"]]
    latest = [r for r in rows if r["latest"]]
    check("real tokenizer used", exact, label)
    check("every prompt version ≥500 tokens", bool(rows) and all(r["tokens"] >= 500 for r in rows))
    check("total ≥4,000 tokens", sum(r["tokens"] for r in latest) >= 4000, str(sum(r["tokens"] for r in latest)))
    check("little repeated text", bool(rows) and all(r["repeated_line_share"] < 0.1 for r in rows))

    golden = load_golden()
    mine = [c for c in golden if c["prompt_id"] in real]
    check("≥20 golden cases", len(mine) >= 20, f"{len(mine)}")
    edge = sum(bool(c.get("edge_type")) for c in mine)
    check("≥4 edge/adversarial cases", edge >= 4, f"{edge}")
    check("every prompt has golden cases", bool(real) and all(any(c["prompt_id"] == i for c in mine) for i in real))
    check("provenance recorded on every case",
          bool(mine) and all(c.get("source") and c.get("checked_by") for c in mine))
    try:
        for i in real:
            for v in reg.versions(i):
                check_golden(reg, i, v, [c for c in mine if c["prompt_id"] == i])
        check("golden inputs and outputs match schemas", bool(real))
    except SystemExit as exc:
        check("golden inputs and outputs match schemas", False, str(exc)[:400])

    runs = [s for s in load_summaries(include_demo=True) if not s["demo"] and not s["endpoint_errors"]
            and s["run"].get("limit") is None]
    families = {s["family"] for s in runs}
    check("full runs for qwen, deepseek and gpt-oss", {"qwen", "deepseek", "gpt-oss"} <= families,
          ", ".join(sorted(families)) or "none")
    current = {(i, v): reg.get(i, v).file_sha256 for i in real for v in reg.versions(i)}
    stale = [f"{s['model']} {s['prompt_id']}@{s['version']}" for s in runs
             if current.get((s["prompt_id"], s["version"])) != s["run"]["prompt_sha256"]]
    check("results match current prompt files", bool(runs) and not stale, ", ".join(stale[:5]))

    for rel in ("data/DATA_STATEMENT.md", "AI_USE_DECLARATION.md"):
        text = (ROOT / rel).read_text(encoding="utf-8")
        check(f"{rel} completed", "TODO" not in text)
    check("report.pdf present", (ROOT / "report.pdf").exists())

    hits = []
    files = [ROOT / "data" / "golden_set.jsonl", *(ROOT / "registry" / "prompts").glob("*.yaml")]
    for f in files:
        text = re.sub(r"(?m)^owner:.*$", "", f.read_text(encoding="utf-8"))
        hits += [f"{f.name}: {k}" for k, p in PII.items() if re.search(p, text)]
    check("no obvious PII patterns (still review by hand)", not hits, "; ".join(hits[:6]))
    print(f"\n{sum(results)}/{len(results)} checks pass")
    return 0 if all(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
