"""Claude through the official Anthropic SDK: on Amazon Bedrock (Mantle client) or on
Microsoft Foundry (Azure).

- Structured outputs (`output_config.format` with a JSON schema) guarantee the reply is
  valid JSON in the expected shape, so there is no fragile "find the braces" parsing.
- Effort (`output_config.effort`) controls how hard the model thinks; default "medium".
  Claude Opus 5.5 always uses adaptive thinking and rejects `temperature`, so neither is set.
- Refusals: Bedrock and Foundry have no server-side fallback, so the SDK's client-side
  BetaRefusalFallbackMiddleware retries a declined request on a fallback model. Contract
  review rarely triggers this, but it is cheap insurance. Set the *_FALLBACK_MODEL_ID
  setting to an empty string to turn it off.
"""

import json
import logging

import anthropic

from ..config import Settings
from .base import LLMError

log = logging.getLogger(__name__)


class ClaudeProvider:
    def __init__(self, client, model: str, *, effort: str, max_tokens: int, platform: str):
        self._client = client
        self.model = model
        self.effort = effort
        self.max_tokens = max_tokens
        self.name = f"{platform}:{model} (effort {effort})"

    def complete_json(self, system: str, user: str, *, schema: dict, task: str) -> dict:
        try:
            response = self._client.beta.messages.create(
                model=self.model,
                max_tokens=self.max_tokens,
                system=system,
                messages=[{"role": "user", "content": user}],
                output_config={"effort": self.effort, "format": {"type": "json_schema", "schema": schema}},
            )
        except anthropic.AuthenticationError as exc:
            raise LLMError(f"Authentication failed for {self.model}: check your credentials. ({exc})") from exc
        except anthropic.PermissionDeniedError as exc:
            raise LLMError(f"Access denied to {self.model}: is model access enabled for this account? ({exc})") from exc
        except anthropic.NotFoundError as exc:
            raise LLMError(f"Model '{self.model}' not found in this region or resource. ({exc})") from exc
        except anthropic.RateLimitError as exc:
            raise LLMError(f"Rate limited by the model provider after retries ({task}).") from exc
        except anthropic.APIStatusError as exc:
            raise LLMError(f"Model provider error {exc.status_code} during {task}: {exc.message}") from exc
        except anthropic.APIConnectionError as exc:
            raise LLMError(f"Could not reach the model provider during {task}: {exc}") from exc

        if response.stop_reason == "refusal":
            details = getattr(response, "stop_details", None)
            category = getattr(details, "category", None) if details else None
            raise LLMError(f"The model declined the request during {task} (category: {category}).")
        if response.stop_reason == "max_tokens":
            raise LLMError(f"The model reply was cut off at max_tokens during {task}.")

        text = next((block.text for block in response.content if block.type == "text"), None)
        if text is None:
            raise LLMError(f"The model returned no text during {task}.")
        try:
            return json.loads(text)
        except json.JSONDecodeError as exc:
            raise LLMError(f"The model reply was not valid JSON during {task}: {exc}") from exc


def _middleware(fallback_model: str) -> list:
    if not fallback_model:
        return []
    return [anthropic.BetaRefusalFallbackMiddleware([{"model": fallback_model}])]


def build_bedrock(settings: Settings) -> ClaudeProvider:
    """Credentials come from the standard AWS chain (env vars, ~/.aws, SSO). Nothing secret in this repo."""
    client = anthropic.AnthropicBedrockMantle(
        aws_region=settings.aws_region,
        max_retries=3,
        middleware=_middleware(settings.bedrock_fallback_model_id),
    )
    return ClaudeProvider(
        client,
        settings.bedrock_model_id,
        effort=settings.llm_effort,
        max_tokens=settings.llm_max_tokens,
        platform="bedrock",
    )


def build_foundry(settings: Settings) -> ClaudeProvider:
    if not settings.foundry_resource or not settings.foundry_api_key:
        raise LLMError("LLM_PROVIDER=foundry needs FOUNDRY_RESOURCE and FOUNDRY_API_KEY.")
    client = anthropic.AnthropicFoundry(
        api_key=settings.foundry_api_key,
        resource=settings.foundry_resource,
        max_retries=3,
        middleware=_middleware(settings.foundry_fallback_model_id),
    )
    return ClaudeProvider(
        client,
        settings.foundry_model_id,
        effort=settings.llm_effort,
        max_tokens=settings.llm_max_tokens,
        platform="foundry",
    )
