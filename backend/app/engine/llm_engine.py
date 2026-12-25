"""The AI engine: two small LLM steps per clause (ADR-02).

1. Extract: the model quotes the clause verbatim from a few candidate passages.
2. Classify: the model compares that quote with the playbook positions.
Scoring is not done here; it is deterministic code (ADR-04).
"""

from pydantic import ValidationError

from ..llm import CLASSIFICATION_SCHEMA, EXTRACTION_SCHEMA, LLMError, LLMProvider
from ..parsing import Chunk
from ..playbook import PlaybookClause
from ..prompts import Prompt, load_prompt
from .types import ClassificationOutput, ExtractionOutput, ReviewEngine


class LLMExtractor:
    def __init__(self, provider: LLMProvider, prompt: Prompt):
        self.provider = provider
        self.prompt = prompt

    def extract(self, clause: PlaybookClause, candidates: list[Chunk]) -> ExtractionOutput:
        excerpts = "\n\n".join(f"[Page {c.page_no}]\n{c.text}" for c in candidates)
        system, user = self.prompt.render(
            clause_name=clause.name, definition=clause.definition.strip(), excerpts=excerpts
        )
        data = self.provider.complete_json(system, user, schema=EXTRACTION_SCHEMA, task=f"extract:{clause.code}")
        try:
            return ExtractionOutput.model_validate(data)
        except ValidationError as exc:
            raise LLMError(f"Extraction reply for {clause.code} did not match the schema: {exc}") from exc


class LLMClassifier:
    def __init__(self, provider: LLMProvider, prompt: Prompt):
        self.provider = provider
        self.prompt = prompt

    def classify(self, clause: PlaybookClause, source_text: str, page_no: int) -> ClassificationOutput:
        system, user = self.prompt.render(
            clause_name=clause.name,
            preferred=clause.preferred.strip(),
            fallback=clause.fallback.strip(),
            red_flag=clause.red_flag.strip(),
            page_no=page_no,
            source_text=source_text,
        )
        data = self.provider.complete_json(
            system, user, schema=CLASSIFICATION_SCHEMA, task=f"classify:{clause.code}"
        )
        try:
            return ClassificationOutput.model_validate(data)
        except ValidationError as exc:
            raise LLMError(f"Classification reply for {clause.code} did not match the schema: {exc}") from exc


def llm_engine(provider: LLMProvider, prompts_dir) -> ReviewEngine:
    extract_prompt = load_prompt(prompts_dir, "extract")
    classify_prompt = load_prompt(prompts_dir, "classify")
    return ReviewEngine(
        name="llm",
        model_version=provider.name,
        prompt_versions=[extract_prompt.version, classify_prompt.version],
        extractor=LLMExtractor(provider, extract_prompt),
        classifier=LLMClassifier(provider, classify_prompt),
    )
