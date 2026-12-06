"""Task metrics. An output that never validated is scored as wrong, never skipped."""
from __future__ import annotations

import json
import re
import statistics
from collections import Counter
from typing import Any

INVALID = "__invalid__"


def get_path(obj: Any, path: str) -> Any:
    for part in path.split("."):
        if isinstance(obj, list):
            obj = [o.get(part) if isinstance(o, dict) else None for o in obj]
        elif isinstance(obj, dict):
            obj = obj.get(part)
        else:
            return None
    return obj


def _norm(v: Any) -> Any:
    if isinstance(v, str):
        return " ".join(v.split()).casefold()
    if isinstance(v, list):
        return [_norm(x) for x in v]
    if isinstance(v, dict):
        return {k: _norm(x) for k, x in v.items()}
    return v


def _empty(v: Any) -> bool:
    return v is None or v == "" or v == [] or v == {}


def f1(tp: int, fp: int, fn: int) -> float:
    if tp + fp + fn == 0:
        return 1.0
    return 2 * tp / (2 * tp + fp + fn)


def _as_set(v: Any) -> Counter:
    items = v if isinstance(v, list) else ([] if v is None else [v])
    return Counter(json.dumps(_norm(x), sort_keys=True) for x in items)


def rouge_l(pred: str, gold: str) -> float:
    p = re.findall(r"\w+", pred.casefold())
    g = re.findall(r"\w+", gold.casefold())
    if not p or not g:
        return float(p == g)
    row = [0] * (len(g) + 1)
    for tok in p:
        prev = 0
        for j, gtok in enumerate(g, 1):
            prev, row[j] = row[j], prev + 1 if tok == gtok else max(row[j], row[j - 1])
    lcs = row[-1]
    if lcs == 0:
        return 0.0
    precision, recall = lcs / len(p), lcs / len(g)
    return 2 * precision * recall / (precision + recall)


def score_case(pred: dict | None, gold: dict, spec) -> dict[str, Any]:
    """Per-case counts and correctness flags."""
    out: dict[str, Any] = {"class": {}, "exact": {}, "set": {}, "text": {}}
    for f in spec.class_fields:
        g = get_path(gold, f)
        p = INVALID if pred is None else get_path(pred, f)
        out["class"][f] = {"gold": json.dumps(g), "pred": json.dumps(p) if p != INVALID else INVALID}
    for f in spec.exact_fields:
        g = _norm(get_path(gold, f))
        p = _norm(get_path(pred, f)) if pred is not None else None
        correct = pred is not None and p == g
        out["exact"][f] = {
            "correct": correct,
            "tp": int(correct and not _empty(g)),
            "fp": int(not correct and not _empty(p)),
            "fn": int(not correct and (pred is None or not _empty(g))),
        }
    for f in spec.set_fields:
        g = _as_set(get_path(gold, f))
        p = _as_set(get_path(pred, f)) if pred is not None else Counter()
        tp = sum((g & p).values())
        out["set"][f] = {"correct": pred is not None and g == p, "tp": tp,
                         "fp": sum(p.values()) - tp,
                         "fn": sum(g.values()) - tp + int(pred is None and not g)}
    for f in spec.text_fields:
        g = get_path(gold, f)
        p = get_path(pred, f) if pred is not None else None
        out["text"][f] = 0.0 if pred is None else rouge_l(str(p or ""), str(g or ""))
    flags = ([c["gold"] == c["pred"] for c in out["class"].values()]
             + [c["correct"] for c in out["exact"].values()]
             + [c["correct"] for c in out["set"].values()])
    out["all_correct"] = (pred is not None and all(flags)) if flags else None
    return out


def macro_f1(pairs: list[tuple[str, str]]) -> float:
    labels = {g for g, _ in pairs} | {p for _, p in pairs if p != INVALID}
    scores = [f1(sum(g == l and p == l for g, p in pairs),
                 sum(g != l and p == l for g, p in pairs),
                 sum(g == l and p != l for g, p in pairs)) for l in labels]
    return statistics.fmean(scores) if scores else 0.0


def aggregate(scores: list[dict], spec) -> dict[str, float | None]:
    """Corpus-level metrics for one prompt version on one model."""
    res: dict[str, float | None] = {}
    if not scores:
        return res
    if spec.class_fields:
        acc, mf1 = [], []
        for f in spec.class_fields:
            pairs = [(s["class"][f]["gold"], s["class"][f]["pred"]) for s in scores]
            res[f"acc[{f}]"] = sum(g == p for g, p in pairs) / len(pairs)
            res[f"macro_f1[{f}]"] = macro_f1(pairs)
            acc.append(res[f"acc[{f}]"])
            mf1.append(res[f"macro_f1[{f}]"])
        res["accuracy"], res["macro_f1"] = statistics.fmean(acc), statistics.fmean(mf1)
    for kind, label in (("exact", "field_f1"), ("set", "set_f1")):
        fields = getattr(spec, f"{kind}_fields")
        if not fields:
            continue
        totals = Counter()
        for f in fields:
            res[f"em[{f}]"] = sum(s[kind][f]["correct"] for s in scores) / len(scores)
            for s in scores:
                totals.update({k: s[kind][f][k] for k in ("tp", "fp", "fn")})
        res[label] = f1(totals["tp"], totals["fp"], totals["fn"])
    if spec.text_fields:
        res["rouge_l"] = statistics.fmean(s["text"][f] for s in scores for f in spec.text_fields)
    exact = [s["all_correct"] for s in scores if s["all_correct"] is not None]
    if exact:
        res["exact_match"] = sum(exact) / len(exact)
    return res


PRIMARY_ORDER = ("macro_f1", "field_f1", "set_f1", "rouge_l")


def primary(metrics: dict) -> tuple[str | None, float | None]:
    for name in PRIMARY_ORDER:
        if metrics.get(name) is not None:
            return name, metrics[name]
    return None, None


def percentile(values: list[float], q: float) -> float | None:
    if not values:
        return None
    s = sorted(values)
    k = (len(s) - 1) * q / 100
    lo = int(k)
    hi = min(lo + 1, len(s) - 1)
    return s[lo] + (s[hi] - s[lo]) * (k - lo)
