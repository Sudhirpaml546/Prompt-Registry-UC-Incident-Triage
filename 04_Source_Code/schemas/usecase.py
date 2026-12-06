"""Unified Communications (UC) incident-triage schemas, one input/output pair per prompt.

Workflow:  p1_extractor -> p2_classifier -> p3_validator -> p4_reporter
Business rules that live in code (custom validators) are marked  RULE:  so they can be cited in the report.
"""
import re
from enum import Enum
from typing import Literal

from pydantic import Field, model_validator

from .base import StrictModel

TICKET_ID = r"^UC-\d{6}$"
TENANT_REF = r"^TNT-\d{4}$"
TIMESTAMP = r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}Z$"
ERROR_CODE = r"^[A-Z0-9][A-Z0-9_.-]{1,19}$"
INTERNAL_IDS = ("noc_voice", "collab_apps", "device_support", "carrier_ops", "carrier_ops_oncall",
                "service_desk", "account_mgmt", "duty_manager", "vendor_tac")


# ----------------------------------------------------------------------------- enums
class Service(str, Enum):
    VOICE = "voice_calling"
    MEETINGS = "meetings"
    MESSAGING = "messaging"
    CONTACT_CENTER = "contact_center"
    DEVICES = "devices"
    SIP_TRUNK = "sip_trunk"


class Scope(str, Enum):
    SINGLE_USER = "single_user"
    GROUP = "group"
    SITE = "site"
    TENANT_WIDE = "tenant_wide"
    UNKNOWN = "unknown"


class LossType(str, Enum):
    TOTAL_LOSS = "total_loss"
    DEGRADED = "degraded"
    INTERMITTENT = "intermittent"
    NOT_APPLICABLE = "not_applicable"
    UNKNOWN = "unknown"


class Category(str, Enum):
    CALL_QUALITY = "call_quality"
    CALL_SETUP = "call_setup_failure"
    REGISTRATION = "registration_auth"
    MEETING_AV = "meeting_av"
    DEVICE_HW = "device_hardware"
    TRUNK_OUTAGE = "trunk_outage"
    CONFIG_CHANGE = "config_change"
    LICENSING = "licensing_billing"
    HOW_TO = "how_to"
    OUT_OF_SCOPE = "out_of_scope"


class Severity(str, Enum):
    P1 = "P1"
    P2 = "P2"
    P3 = "P3"
    P4 = "P4"


class Team(str, Enum):
    NOC_VOICE = "noc_voice"
    COLLAB_APPS = "collab_apps"
    DEVICE_SUPPORT = "device_support"
    CARRIER_OPS = "carrier_ops"
    SERVICE_DESK = "service_desk"
    ACCOUNT_MGMT = "account_mgmt"


class EscalationTeam(str, Enum):
    DUTY_MANAGER = "duty_manager"
    CARRIER_ONCALL = "carrier_ops_oncall"


class Rule(str, Enum):
    R1 = "R1_P1_MISSING_ESCALATION"
    R2 = "R2_EMERGENCY_NOT_P1"
    R3 = "R3_ROUTING_MISMATCH"
    R4 = "R4_TIER_UPLIFT_MISSED"
    R5 = "R5_SEVERITY_BELOW_POLICY"
    R6 = "R6_SEVERITY_ABOVE_POLICY"
    R7 = "R7_ESCALATION_ON_NON_P1"


Tier = Literal["standard", "premium", "critical_infra"]

# routing table of the triage SOP (category -> owning team)
ROUTING = {
    Category.CALL_QUALITY: Team.NOC_VOICE, Category.CALL_SETUP: Team.NOC_VOICE,
    Category.REGISTRATION: Team.COLLAB_APPS, Category.MEETING_AV: Team.COLLAB_APPS,
    Category.DEVICE_HW: Team.DEVICE_SUPPORT, Category.TRUNK_OUTAGE: Team.CARRIER_OPS,
    Category.CONFIG_CHANGE: Team.SERVICE_DESK, Category.LICENSING: Team.ACCOUNT_MGMT,
    Category.HOW_TO: Team.SERVICE_DESK, Category.OUT_OF_SCOPE: Team.SERVICE_DESK,
}
# categories that are never urgent
P4_CATEGORIES = {Category.CONFIG_CHANGE, Category.LICENSING, Category.HOW_TO, Category.OUT_OF_SCOPE}
# customer-update cadence per severity, in minutes
UPDATE_CADENCE = {Severity.P1: 30, Severity.P2: 120, Severity.P3: 480, Severity.P4: 1440}


# ----------------------------------------------------------------------------- p1: extractor
class ExtractorInput(StrictModel):
    ticket_id: str = Field(pattern=TICKET_ID)
    channel: Literal["email", "portal", "chat", "phone_note"]
    text: str = Field(min_length=1, max_length=8000)


class Impact(StrictModel):  # nested model
    scope: Scope
    users_affected: int | None = Field(default=None, ge=1, le=100000)
    sites_affected: int | None = Field(default=None, ge=1, le=500)
    loss_type: LossType


class ExtractorOutput(StrictModel):
    is_in_scope: bool
    service: Service | None = None
    impact: Impact
    emergency_calling_affected: bool
    error_codes: list[str] = Field(default_factory=list, max_length=5)
    symptoms: list[str] = Field(default_factory=list, max_length=5)
    tenant_ref: str | None = Field(default=None, pattern=TENANT_REF)
    started_at: str | None = Field(default=None, pattern=TIMESTAMP)
    is_ongoing: bool | None = None

    @model_validator(mode="after")
    def consistency(self):
        # RULE: a ticket outside the UC service catalogue carries no service or impact
        if not self.is_in_scope:
            if self.service is not None or self.emergency_calling_affected:
                raise ValueError("out-of-scope ticket must have service null and emergency_calling_affected false")
            if self.impact.scope != Scope.UNKNOWN or self.impact.loss_type != LossType.NOT_APPLICABLE:
                raise ValueError("out-of-scope ticket needs scope 'unknown' and loss_type 'not_applicable'")
        elif self.service is None:
            raise ValueError("in-scope ticket must name a service")
        # RULE: a single-user ticket cannot affect more than one user
        if self.impact.scope == Scope.SINGLE_USER and self.impact.users_affected not in (None, 1):
            raise ValueError("scope 'single_user' conflicts with users_affected > 1")
        # RULE: emergency calling only concerns call-carrying services
        if self.emergency_calling_affected and self.service not in (Service.VOICE, Service.SIP_TRUNK):
            raise ValueError("emergency_calling_affected needs service voice_calling or sip_trunk")
        for code in self.error_codes:
            if not re.match(ERROR_CODE, code):
                raise ValueError(f"error code '{code}' does not match {ERROR_CODE}")
        if len(set(self.error_codes)) != len(self.error_codes):
            raise ValueError("error_codes must be unique")
        for s in self.symptoms:
            if not 3 <= len(s) <= 120:
                raise ValueError("each symptom must be 3-120 characters")
        return self


# ----------------------------------------------------------------------------- p2: classifier
class ClassifierInput(StrictModel):
    ticket_id: str = Field(pattern=TICKET_ID)
    customer_tier: Tier
    extraction: ExtractorOutput


class CorrectedTriage(StrictModel):
    """The four routing-relevant fields. Shared by the classifier output and the validator's correction."""
    category: Category
    severity: Severity
    routing_team: Team
    escalation_team: EscalationTeam | None = None

    @model_validator(mode="after")
    def triage_rules(self):
        # RULE (SOP 4.1): every P1 must name an escalation team; no other severity may
        if self.severity == Severity.P1 and self.escalation_team is None:
            raise ValueError("P1 tickets must name an escalation_team")
        if self.severity != Severity.P1 and self.escalation_team is not None:
            raise ValueError("only P1 tickets may carry an escalation_team")
        # RULE (SOP 4.2): non-urgent categories are always P4
        if self.category in P4_CATEGORIES and self.severity != Severity.P4:
            raise ValueError(f"category '{self.category.value}' must be P4")
        # RULE (SOP 4.3): routing follows the category table
        if self.routing_team != ROUTING[self.category]:
            raise ValueError(f"category '{self.category.value}' routes to '{ROUTING[self.category].value}'")
        return self


class ClassifierOutput(CorrectedTriage):
    confidence: float = Field(ge=0.0, le=1.0)
    rationale: str = Field(min_length=20, max_length=400)


# ----------------------------------------------------------------------------- p3: validator
class TriageProposal(StrictModel):
    """A triage decision as submitted for audit. Deliberately has NO business-rule validators."""
    category: Category
    severity: Severity
    routing_team: Team
    escalation_team: EscalationTeam | None = None


class ValidatorInput(StrictModel):
    ticket_id: str = Field(pattern=TICKET_ID)
    customer_tier: Tier
    extraction: ExtractorOutput
    triage: TriageProposal


class ValidatorOutput(StrictModel):
    verdict: Literal["approve", "amend"]
    violations: list[Rule] = Field(default_factory=list, max_length=7)
    corrected_triage: CorrectedTriage | None = None
    notes: str = Field(min_length=10, max_length=300)

    @model_validator(mode="after")
    def verdict_matches_findings(self):
        # RULE: approve means no violations and no correction; amend needs both
        if self.verdict == "approve" and (self.violations or self.corrected_triage is not None):
            raise ValueError("verdict 'approve' cannot list violations or a corrected_triage")
        if self.verdict == "amend" and (not self.violations or self.corrected_triage is None):
            raise ValueError("verdict 'amend' needs at least one violation and a corrected_triage")
        if len(set(self.violations)) != len(self.violations):
            raise ValueError("violations must be unique")
        return self


# ----------------------------------------------------------------------------- p4: reporter
class ReporterInput(StrictModel):
    ticket_id: str = Field(pattern=TICKET_ID)
    customer_tier: Tier
    extraction: ExtractorOutput
    triage: CorrectedTriage


class ReporterOutput(StrictModel):
    severity: Severity
    subject: str = Field(min_length=10, max_length=100)
    customer_update: str = Field(min_length=60, max_length=800)
    next_update_minutes: int = Field(ge=15, le=1440)
    actions: list[str] = Field(min_length=1, max_length=4)
    internal_handover: str = Field(min_length=20, max_length=400)

    @model_validator(mode="after")
    def reporting_rules(self):
        # RULE (SOP 6.1): the next-update promise may not be slower than the severity cadence
        if self.next_update_minutes > UPDATE_CADENCE[self.severity]:
            raise ValueError(f"{self.severity.value} requires next_update_minutes <= {UPDATE_CADENCE[self.severity]}")
        # RULE (SOP 6.2): customer text never exposes internal team identifiers
        hit = re.search(r"\b(" + "|".join(INTERNAL_IDS) + r")\b", self.customer_update, re.I)
        if hit:
            raise ValueError(f"customer_update exposes internal identifier '{hit.group(1)}'")
        for a in self.actions:
            if not 10 <= len(a) <= 160:
                raise ValueError("each action must be 10-160 characters")
        return self
