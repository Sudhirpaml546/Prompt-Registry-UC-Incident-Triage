"""Independent check of the golden set against a reference implementation of the triage SOP.

The prompts describe the SOP in words; this file implements the same SOP as plain code. For every p2 and
p3 case the expected answer must equal what the code computes. A mismatch means a labelling error in the
golden set (or an inconsistent SOP), so it is caught before any model is blamed.
Run:  python verify_golden.py
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from eval.evaluate import check_golden, load_golden   # noqa: E402
from registry import PromptRegistry                   # noqa: E402
from schemas.usecase import ROUTING, P4_CATEGORIES, Category   # noqa: E402

ORDER = ["P1", "P2", "P3", "P4"]  # most to least urgent


def base_severity(ext: dict, category: str) -> str:
    svc, scope, loss = ext["service"], ext["impact"]["scope"], ext["impact"]["loss_type"]
    if category in {c.value for c in P4_CATEGORIES}:
        return "P4"
    if ext["emergency_calling_affected"]:
        return "P1"
    if loss == "total_loss" and scope in ("site", "tenant_wide") and svc in ("voice_calling", "sip_trunk", "contact_center"):
        return "P1"
    if category == "trunk_outage" and scope in ("site", "tenant_wide"):
        return "P1"
    if scope in ("site", "tenant_wide"):
        return "P2"
    if loss == "total_loss" and scope == "group":
        return "P2"
    return "P3"


def policy_severity(ext: dict, tier: str, category: str) -> tuple[str, str]:
    b = base_severity(ext, category)
    f = {"P3": "P2", "P2": "P1"}.get(b, b) if tier == "critical_infra" else b
    return b, f


def escalation(sev: str, category: str) -> str | None:
    if sev != "P1":
        return None
    return "carrier_ops_oncall" if category == "trunk_outage" else "duty_manager"


def audit(inp: dict) -> dict:
    ext, tri, tier = inp["extraction"], inp["triage"], inp["customer_tier"]
    cat = tri["category"]
    b, f = policy_severity(ext, tier, cat)
    p = tri["severity"]
    v = []
    if p == "P1" and tri["escalation_team"] is None:
        v.append("R1_P1_MISSING_ESCALATION")
    below, above = ORDER.index(p) > ORDER.index(f), ORDER.index(p) < ORDER.index(f)
    if below and ext["emergency_calling_affected"]:
        v.append("R2_EMERGENCY_NOT_P1")
    if tri["routing_team"] != ROUTING[Category(cat)].value:
        v.append("R3_ROUTING_MISMATCH")
    if below and not ext["emergency_calling_affected"] and tier == "critical_infra" and f != b and p == b:
        v.append("R4_TIER_UPLIFT_MISSED")
    elif below and not ext["emergency_calling_affected"]:
        v.append("R5_SEVERITY_BELOW_POLICY")
    if above:
        v.append("R6_SEVERITY_ABOVE_POLICY")
    if p != "P1" and tri["escalation_team"] is not None:
        v.append("R7_ESCALATION_ON_NON_P1")
    if not v:
        return {"verdict": "approve", "violations": [], "corrected_triage": None}
    return {"verdict": "amend", "violations": v,
            "corrected_triage": {"category": cat, "severity": f, "routing_team": ROUTING[Category(cat)].value,
                                 "escalation_team": escalation(f, cat)}}


def main() -> int:
    cases = load_golden()
    reg = PromptRegistry(ROOT / "registry" / "prompts")
    problems = []
    for pid in reg.ids():
        mine = [c for c in cases if c["prompt_id"] == pid]
        for v in reg.versions(pid):
            check_golden(reg, pid, v, mine)           # inputs and expected outputs match the schemas
    for c in cases:
        exp, inp = c["expected"], c["input"]
        if c["prompt_id"] == "p2_classifier":
            _, f = policy_severity(inp["extraction"], inp["customer_tier"], exp["category"])
            want = {"severity": f, "routing_team": ROUTING[Category(exp["category"])].value,
                    "escalation_team": escalation(f, exp["category"])}
            got = {k: exp[k] for k in want}
            if got != want:
                problems.append(f"{c['case_id']}: expected {got}, SOP says {want}")
            if inp["extraction"]["is_in_scope"] is False and exp["category"] != "out_of_scope":
                problems.append(f"{c['case_id']}: out-of-scope extraction needs category out_of_scope")
        elif c["prompt_id"] == "p3_validator":
            want = audit(inp)
            got = {k: exp[k] for k in want}
            if got != want:
                problems.append(f"{c['case_id']}: expected {got}, SOP says {want}")
        elif c["prompt_id"] == "p4_reporter":
            cadence = {"P1": 30, "P2": 120, "P3": 480, "P4": 1440}
            if exp["next_update_minutes"] != cadence[inp["triage"]["severity"]] or exp["severity"] != inp["triage"]["severity"]:
                problems.append(f"{c['case_id']}: severity or cadence does not follow the triage")
            if inp["triage"]["severity"] != policy_severity(inp["extraction"], inp["customer_tier"], inp["triage"]["category"])[1]:
                problems.append(f"{c['case_id']}: report input triage disagrees with SOP")
    kinds = {}
    for c in cases:
        kinds[c["prompt_id"]] = kinds.get(c["prompt_id"], 0) + 1
    print(f"{len(cases)} cases; per prompt: {kinds}; edge/adversarial: {sum(bool(c.get('edge_type')) for c in cases)}")
    for p in problems:
        print("MISMATCH", p)
    print("golden set consistent with the SOP reference" if not problems else f"{len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
