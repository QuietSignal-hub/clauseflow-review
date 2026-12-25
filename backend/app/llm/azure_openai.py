"""Azure OpenAI chat completions over REST, with strict JSON-schema output.

Plain httpx keeps dependencies small. The deployment name is whatever you named the model
deployment in the Azure portal.
"""

import json
import time

import httpx

from ..config import Settings
from .base import LLMError

RETRY_STATUS = {408, 429, 500, 502, 503, 504}


class AzureOpenAIProvider:
    def __init__(self, endpoint: str, api_key: str, deployment: str, api_version: str):
        if not (endpoint and api_key and deployment):
            raise LLMError(
                "LLM_PROVIDER=azure_openai needs AZURE_OPENAI_ENDPOINT, AZURE_OPENAI_API_KEY and AZURE_OPENAI_DEPLOYMENT."
            )
        self.url = f"{endpoint.rstrip('/')}/openai/deployments/{deployment}/chat/completions?api-version={api_version}"
        self.headers = {"api-key": api_key}
        self.name = f"azure_openai:{deployment}"

    def complete_json(self, system: str, user: str, *, schema: dict, task: str) -> dict:
        body = {
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "response_format": {
                "type": "json_schema",
                "json_schema": {"name": task.split(":")[0] or "result", "schema": schema, "strict": True},
            },
        }
        response = None
        for attempt in range(4):
            try:
                response = httpx.post(self.url, headers=self.headers, json=body, timeout=120)
            except httpx.HTTPError as exc:
                if attempt == 3:
                    raise LLMError(f"Could not reach Azure OpenAI during {task}: {exc}") from exc
            else:
                if response.status_code not in RETRY_STATUS:
                    break
            time.sleep(min(2**attempt, 10))
        if response is None or response.status_code >= 400:
            detail = response.text[:300] if response is not None else "no response"
            raise LLMError(f"Azure OpenAI error during {task}: {detail}")

        choice = response.json()["choices"][0]
        if choice.get("finish_reason") == "content_filter":
            raise LLMError(f"Azure content filter blocked the reply during {task}.")
        try:
            return json.loads(choice["message"]["content"])
        except (json.JSONDecodeError, TypeError) as exc:
            raise LLMError(f"Azure OpenAI reply was not valid JSON during {task}: {exc}") from exc


def build_azure_openai(settings: Settings) -> AzureOpenAIProvider:
    return AzureOpenAIProvider(
        settings.azure_openai_endpoint,
        settings.azure_openai_api_key,
        settings.azure_openai_deployment,
        settings.azure_openai_api_version,
    )
