"""Shared base class for every input and output schema."""
from pydantic import BaseModel, ConfigDict


class StrictModel(BaseModel):
    # extra="forbid" makes a hallucinated field a measurable validation failure
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
