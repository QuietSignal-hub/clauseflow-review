"""Provider adapters, tested with stubs: no network calls and no credentials needed."""

import json
from types import SimpleNamespace

import anthropic
import httpx
import pytest

from app.config import Settings
from app.llm import EXTRACTION_SCHEMA, LLMError, build_provider
from app.llm.azure_openai import AzureOpenAIProvider
from app.llm.claude import ClaudeProvider


class StubMessages:
    def __init__(self, response=None, error: Exception | None = None):
        self.response, self.error, self.kwargs = response, error, None

    def create(self, **kwargs):
        self.kwargs = kwargs
        if self.error:
            raise self.error
        return self.response


def claude_with(response=None, error=None) -> tuple[ClaudeProvider, StubMessages]:
    messages = StubMessages(response, error)
    client = SimpleNamespace(beta=SimpleNamespace(messages=messages))
    return ClaudeProvider(client, "anthropic.claude-opus-5-5", effort="medium", max_tokens=16000, platform="bedrock"), messages


def reply(text: str | None, stop_reason: str = "end_turn"):
    content = [SimpleNamespace(type="thinking", thinking="")]
    if text is not None:
        content.append(SimpleNamespace(type="text", text=text))
    return SimpleNamespace(content=content, stop_reason=stop_reason, stop_details=None)


def test_claude_request_uses_structured_output_and_effort():
    provider, messages = claude_with(reply(json.dumps({"found": False, "source_text": "", "confidence": 0})))
    result = provider.complete_json("system text", "user text", schema=EXTRACTION_SCHEMA, task="extract:C1")
    assert result == {"found": False, "source_text": "", "confidence": 0}
    sent = messages.kwargs
    assert sent["model"] == "anthropic.claude-opus-5-5"
    assert sent["system"] == "system text"
    assert sent["output_config"] == {"effort": "medium", "format": {"type": "json_schema", "schema": EXTRACTION_SCHEMA}}
    assert "temperature" not in sent  # rejected by current Claude models
    assert provider.name == "bedrock:anthropic.claude-opus-5-5 (effort medium)"


@pytest.mark.parametrize(
    "response,message",
    [
        (reply(None, "refusal"), "declined"),
        (reply("{}", "max_tokens"), "max_tokens"),
        (reply(None), "no text"),
        (reply("not json"), "not valid JSON"),
    ],
)
def test_claude_bad_replies_raise(response, message):
    provider, _ = claude_with(response)
    with pytest.raises(LLMError, match=message):
        provider.complete_json("s", "u", schema=EXTRACTION_SCHEMA, task="extract:C1")


def test_claude_rate_limit_is_reported():
    error = Exception.__new__(anthropic.RateLimitError)
    provider, _ = claude_with(error=error)
    with pytest.raises(LLMError, match="Rate limited"):
        provider.complete_json("s", "u", schema=EXTRACTION_SCHEMA, task="extract:C1")


def test_build_bedrock_provider_offline():
    settings = Settings(_env_file=None, llm_provider="bedrock", aws_region="us-east-1")
    provider = build_provider(settings)
    assert provider.name.startswith("bedrock:anthropic.claude-opus-5-5")


def test_foundry_requires_configuration():
    with pytest.raises(LLMError, match="FOUNDRY_RESOURCE"):
        build_provider(Settings(_env_file=None, llm_provider="foundry"))


def test_azure_openai_requires_configuration():
    with pytest.raises(LLMError, match="AZURE_OPENAI_ENDPOINT"):
        build_provider(Settings(_env_file=None, llm_provider="azure_openai"))


def azure() -> AzureOpenAIProvider:
    return AzureOpenAIProvider("https://example.openai.azure.com", "key", "gpt-review", "2024-10-21")


def test_azure_openai_parses_strict_json(monkeypatch):
    captured = {}

    def fake_post(url, headers, json, timeout):
        captured.update(url=url, body=json)
        content = '{"found": true, "source_text": "x", "confidence": 0.9}'
        return httpx.Response(200, json={"choices": [{"finish_reason": "stop", "message": {"content": content}}]})

    monkeypatch.setattr(httpx, "post", fake_post)
    result = azure().complete_json("s", "u", schema=EXTRACTION_SCHEMA, task="extract:C1")
    assert result["found"] is True
    assert "deployments/gpt-review/chat/completions" in captured["url"]
    assert captured["body"]["response_format"]["json_schema"]["strict"] is True


def test_azure_openai_content_filter(monkeypatch):
    monkeypatch.setattr(
        httpx, "post",
        lambda *a, **k: httpx.Response(200, json={"choices": [{"finish_reason": "content_filter", "message": {"content": None}}]}),
    )
    with pytest.raises(LLMError, match="content filter"):
        azure().complete_json("s", "u", schema=EXTRACTION_SCHEMA, task="extract:C1")


def test_azure_openai_client_error(monkeypatch):
    monkeypatch.setattr(httpx, "post", lambda *a, **k: httpx.Response(401, text="bad key"))
    with pytest.raises(LLMError, match="bad key"):
        azure().complete_json("s", "u", schema=EXTRACTION_SCHEMA, task="extract:C1")
