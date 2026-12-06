"""File-backed Prompt Registry: load / list / get / render."""
from __future__ import annotations

import copy
import datetime as dt
import hashlib
import importlib
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

import yaml
from jinja2 import Environment, StrictUndefined
from pydantic import BaseModel, ConfigDict, Field, field_validator

SEMVER = re.compile(r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$")


class RegistryError(Exception):
    pass


class VariantConfig(BaseModel):
    """Model-specific overrides. Unknown keys are rejected to catch typos."""
    model_config = ConfigDict(extra="forbid")
    temperature: float | None = Field(default=None, ge=0, le=2)
    max_tokens: int | None = Field(default=None, ge=16, le=32768)
    think: bool | str | None = None
    enable_thinking: bool | None = None
    reasoning_effort: Literal["low", "medium", "high"] | None = None
    response_format: Literal["json_schema", "json_object", "none"] | None = None
    strip_think_tags: bool | None = None
    system_suffix: str | None = None
    user_suffix: str | None = None
    extra_body: dict[str, Any] | None = None


class DefaultParams(BaseModel):
    model_config = ConfigDict(extra="forbid")
    temperature: float = Field(ge=0, le=2)
    max_tokens: int = Field(ge=16, le=32768)
    response_format: Literal["json_schema", "json_object", "none"] = "none"


class MetricSpec(BaseModel):
    """Which output fields are scored, and how. Dot paths reach nested fields."""
    model_config = ConfigDict(extra="forbid")
    class_fields: list[str] = []   # accuracy + macro-F1
    exact_fields: list[str] = []   # per-field exact match + F1 (extraction)
    set_fields: list[str] = []     # list fields compared as sets (e.g. violations)
    text_fields: list[str] = []    # ROUGE-L (generation)


class FewShot(BaseModel):
    model_config = ConfigDict(extra="forbid")
    input: dict[str, Any]
    output: dict[str, Any]


class PromptEntry(BaseModel):
    model_config = ConfigDict(extra="forbid", protected_namespaces=())
    id: str = Field(pattern=r"^[a-z][a-z0-9_]*$")
    version: str
    owner: str = Field(min_length=3)
    description: str = Field(min_length=10)
    task_type: Literal["extraction", "classification", "validation", "generation", "routing"]
    status: Literal["draft", "ready"] = "ready"
    demo: bool = False
    input_schema: str
    output_schema: str
    default_params: DefaultParams
    system: str
    instruction: str
    business_rules: str
    output_contract: str
    few_shots: list[FewShot] = []
    template: str
    model_variants: dict[str, VariantConfig] = {}
    metrics: MetricSpec
    changelog: list[str] = Field(min_length=1)
    created_at: dt.date

    @field_validator("changelog", mode="before")
    @classmethod
    def changelog_lines(cls, v: Any) -> Any:
        # YAML reads "- 1.1.0: text" as a mapping; accept that form too
        if isinstance(v, list):
            return [", ".join(f"{k}: {t}" for k, t in x.items()) if isinstance(x, dict) else x for x in v]
        return v

    @field_validator("version")
    @classmethod
    def semver(cls, v: str) -> str:
        if not SEMVER.match(v):
            raise ValueError(f"version '{v}' is not MAJOR.MINOR.PATCH")
        return v


def version_key(v: str) -> tuple[int, int, int]:
    return tuple(int(x) for x in v.split("."))  # type: ignore[return-value]


def load_schema(path: str) -> type[BaseModel]:
    module_name, _, class_name = path.rpartition(".")
    try:
        cls = getattr(importlib.import_module(module_name), class_name)
    except (ImportError, AttributeError, ValueError) as exc:
        raise RegistryError(f"cannot import schema '{path}': {exc}") from exc
    if not (isinstance(cls, type) and issubclass(cls, BaseModel)):
        raise RegistryError(f"'{path}' is not a Pydantic model")
    return cls


def _untrusted(value: Any, tag: str = "untrusted_input") -> str:
    """Delimit user-controlled text and neutralise attempts to close the delimiter."""
    text = str(value).replace(f"</{tag}", f"&lt;/{tag}").replace(f"<{tag}", f"&lt;{tag}")
    return f"<{tag}>\n{text}\n</{tag}>"


def _env() -> Environment:
    env = Environment(undefined=StrictUndefined, trim_blocks=True, lstrip_blocks=True,
                      keep_trailing_newline=False, autoescape=False)
    env.filters["untrusted"] = _untrusted
    env.filters["to_json"] = lambda v: json.dumps(v, ensure_ascii=False)
    return env


RESERVED = {"instruction", "business_rules", "output_contract", "few_shots", "output_json_schema"}


class _Blank(str):
    """Empty runtime value that also tolerates attribute access, for static rendering."""
    def __getattr__(self, name: str):
        if name.startswith("_"):
            raise AttributeError(name)
        return self


@dataclass
class ResolvedPrompt:
    entry: PromptEntry
    model: str | None
    params: dict[str, Any]
    input_model: type[BaseModel]
    output_model: type[BaseModel]
    file_sha256: str

    def _context(self, inputs: dict[str, Any]) -> dict[str, Any]:
        e = self.entry
        return {
            **inputs,
            "instruction": e.instruction.strip(),
            "business_rules": e.business_rules.strip(),
            "output_contract": e.output_contract.strip(),
            "few_shots": [fs.model_dump() for fs in e.few_shots],
            "output_json_schema": json.dumps(self.output_model.model_json_schema(), separators=(",", ":")),
        }

    def _messages(self, context: dict[str, Any]) -> list[dict[str, str]]:
        system = self.entry.system.strip()
        user = _env().from_string(self.entry.template).render(**context).strip()
        if self.params.get("system_suffix"):
            system += "\n" + self.params["system_suffix"]
        if self.params.get("user_suffix"):
            user += "\n" + self.params["user_suffix"]
        return [{"role": "system", "content": system}, {"role": "user", "content": user}]

    def render(self, inputs: dict[str, Any]) -> list[dict[str, str]]:
        """Validate inputs against the input schema, then build chat messages."""
        validated = self.input_model.model_validate(inputs)
        return self._messages(self._context(validated.model_dump(mode="json")))

    def render_static(self) -> list[dict[str, str]]:
        """Render with empty runtime variables (used for token counting)."""
        blank = {name: _Blank() for name in self.input_model.model_fields}
        return self._messages(self._context(blank))


class PromptRegistry:
    def __init__(self, root: str | Path = "registry/prompts", include_drafts: bool = False):
        self.root = Path(root)
        self._entries: dict[str, dict[str, tuple[PromptEntry, str]]] = {}
        self.skipped_drafts: list[str] = []
        for path in sorted(self.root.glob("*.yaml")):
            raw_bytes = path.read_bytes()
            raw = yaml.safe_load(raw_bytes)
            if raw.get("status") == "draft" and not include_drafts:
                self.skipped_drafts.append(path.name)
                continue
            try:
                entry = PromptEntry.model_validate(raw)
            except Exception as exc:
                raise RegistryError(f"{path.name}: {exc}") from exc
            versions = self._entries.setdefault(entry.id, {})
            if entry.version in versions:
                raise RegistryError(f"duplicate {entry.id}@{entry.version} ({path.name})")
            self._check_few_shots(entry, path.name)
            versions[entry.version] = (entry, hashlib.sha256(raw_bytes).hexdigest())

    @staticmethod
    def _check_few_shots(entry: PromptEntry, filename: str) -> None:
        in_model, out_model = load_schema(entry.input_schema), load_schema(entry.output_schema)
        clash = RESERVED & set(in_model.model_fields)
        if clash:
            raise RegistryError(f"{filename}: input fields use reserved template names {sorted(clash)}")
        for i, shot in enumerate(entry.few_shots, 1):
            try:
                in_model.model_validate(shot.input)
                out_model.model_validate(shot.output)
            except Exception as exc:
                raise RegistryError(f"{filename}: few-shot #{i} violates its schema: {exc}") from exc

    def ids(self) -> list[str]:
        return sorted(self._entries)

    def versions(self, prompt_id: str) -> list[str]:
        if prompt_id not in self._entries:
            raise RegistryError(f"unknown prompt '{prompt_id}'. Known: {self.ids()}")
        return sorted(self._entries[prompt_id], key=version_key)

    def list(self) -> list[dict[str, Any]]:
        return [
            {"id": i, "version": v, "task_type": self._entries[i][v][0].task_type,
             "owner": self._entries[i][v][0].owner, "demo": self._entries[i][v][0].demo}
            for i in self.ids() for v in self.versions(i)
        ]

    def get(self, prompt_id: str, version: str | None = None, model: str | None = None) -> ResolvedPrompt:
        available = self.versions(prompt_id)
        if version in (None, "latest"):
            version = available[-1]
        if version not in available:
            raise RegistryError(f"{prompt_id} has no version {version}. Available: {available}")
        entry, digest = self._entries[prompt_id][version]
        entry = copy.deepcopy(entry)
        params = entry.default_params.model_dump()
        if model and model in entry.model_variants:
            params.update(entry.model_variants[model].model_dump(exclude_none=True))
        return ResolvedPrompt(entry, model, params, load_schema(entry.input_schema),
                              load_schema(entry.output_schema), digest)

    def render(self, prompt_id: str, inputs: dict[str, Any], version: str | None = None,
               model: str | None = None) -> list[dict[str, str]]:
        return self.get(prompt_id, version, model).render(inputs)
