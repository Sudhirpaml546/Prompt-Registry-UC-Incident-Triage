"""Build data/golden_set.jsonl from data/golden_mine.jsonl (comment lines starting with // are dropped)."""
from pathlib import Path

data = Path(__file__).resolve().parent / "data"
lines = [l for l in (data / "golden_mine.jsonl").read_text(encoding="utf-8").splitlines()
         if l.strip() and not l.startswith("//")]
(data / "golden_set.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")
print(f"golden_set.jsonl: {len(lines)} cases")
