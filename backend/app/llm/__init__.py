from ..config import Settings
from .base import CLASSIFICATION_SCHEMA, EXTRACTION_SCHEMA, LLMError, LLMProvider
from .fake import FakeProvider


def build_provider(settings: Settings) -> LLMProvider:
    """Create the provider named by LLM_PROVIDER (not used for the rules baseline)."""
    if settings.llm_provider == "bedrock":
        from .claude import build_bedrock

        return build_bedrock(settings)
    if settings.llm_provider == "foundry":
        from .claude import build_foundry

        return build_foundry(settings)
    if settings.llm_provider == "azure_openai":
        from .azure_openai import build_azure_openai

        return build_azure_openai(settings)
    if settings.llm_provider == "fake":
        return FakeProvider.from_file(settings.fake_responses_path)
    raise LLMError(f"LLM_PROVIDER '{settings.llm_provider}' does not use a model provider.")


__all__ = [
    "CLASSIFICATION_SCHEMA",
    "EXTRACTION_SCHEMA",
    "FakeProvider",
    "LLMError",
    "LLMProvider",
    "build_provider",
]
