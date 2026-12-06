"""Parse and validate model output. First pass, deterministic repair and re-prompt are kept apart."""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field

from pydantic import BaseModel, ValidationError


@dataclass
class Validation:
    data: dict | None = None
    errors: list[str] = field(default_factory=list)
    kind: str | None = None  # json_error | extra_field | business_rule | schema_error

    @property
    def ok(self) -> bool:
        return self.data is not None


def has_think_leak(text: str) -> bool:
    return bool(re.search(r"</?think>", text, re.I))


def strip_think(text: str) -> str:
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.S | re.I)
    if re.search(r"</think>", text, re.I):          # opening tag consumed by the chat template
        text = re.split(r"</think>", text, flags=re.I)[-1]
    text = re.sub(r"<think>.*", "", text, flags=re.S | re.I)  # unterminated reasoning
    return text.strip()


def _first_object(text: str) -> str | None:
    start = text.find("{")
    while start != -1:
        depth, in_str, escaped = 0, False, False
        for i in range(start, len(text)):
            c = text[i]
            if in_str:
                if escaped:
                    escaped = False
                elif c == "\\":
                    escaped = True
                elif c == '"':
                    in_str = False
            elif c == '"':
                in_str = True
            elif c == "{":
                depth += 1
            elif c == "}":
                depth -= 1
                if depth == 0:
                    return text[start:i + 1]
        start = text.find("{", start + 1)
    return None


def _drop_trailing_commas(text: str) -> str:
    # only touches commas outside string literals
    return re.sub(r'("(?:\\.|[^"\\])*")|,(\s*[}\]])',
                  lambda m: m.group(1) if m.group(1) else m.group(2), text)


def repair(text: str) -> str:
    text = strip_think(text)
    fence = re.search(r"```(?:json)?\s*(.*?)```", text, re.S | re.I)
    if fence:
        text = fence.group(1)
    return _drop_trailing_commas(_first_object(text) or text).strip()


def validate(text: str, model: type[BaseModel]) -> Validation:
    try:
        payload = json.loads(text.strip())
    except json.JSONDecodeError as exc:
        return Validation(errors=[f"invalid JSON: {exc}"], kind="json_error")
    try:
        # validate in JSON mode so enums and dates behave as they would on the wire
        obj = model.model_validate_json(json.dumps(payload))
    except ValidationError as exc:
        errs = exc.errors()
        types = {e["type"] for e in errs}
        kind = ("extra_field" if "extra_forbidden" in types
                else "business_rule" if "value_error" in types else "schema_error")
        msgs = [f"{'.'.join(map(str, e['loc'])) or '<root>'}: {e['msg']}" for e in errs]
        return Validation(errors=msgs, kind=kind)
    return Validation(data=obj.model_dump(mode="json"))
