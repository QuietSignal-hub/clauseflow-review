"""Provider-agnostic LLM interface.

The review engine only ever calls `complete_json`: one system prompt, one user prompt, and
a JSON schema the reply must follow. Claude on Bedrock or Foundry, Azure OpenAI, or a fake
for tests: switching is configuration (LLM_PROVIDER), not a rewrite.
"""

from typing import Protocol


class LLMError(RuntimeError):
    pass


class LLMProvider(Protocol):
    name: str
    """Recorded on every review as model_version, so results stay explainable."""

    def complete_json(self, system: str, user: str, *, schema: dict, task: str) -> dict:
        """Return the model's reply as a dict that matches `schema`.

        `task` (for example "extract:C1") is used for logging and by the fake provider.
        """
        ...


# Structured-output schemas. Every property is required and no extra properties are allowed,
# which is what schema-constrained decoding (Claude structured outputs, Azure OpenAI strict mode)
# expects.
EXTRACTION_SCHEMA = {
    "type": "object",
    "properties": {
        "found": {"type": "boolean"},
        "source_text": {"type": "string"},
        "confidence": {"type": "number"},
    },
    "required": ["found", "source_text", "confidence"],
    "additionalProperties": False,
}

CLASSIFICATION_SCHEMA = {
    "type": "object",
    "properties": {
        "deviation_level": {"type": "string", "enum": ["D0", "D1", "D2", "D3"]},
        "rationale": {"type": "string"},
        "negotiation_point": {"type": "string"},
    },
    "required": ["deviation_level", "rationale", "negotiation_point"],
    "additionalProperties": False,
}
