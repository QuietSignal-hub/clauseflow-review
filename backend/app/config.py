"""Application settings, read from environment variables or a `.env` file in the repo root.

Every setting has a safe local default, so `uvicorn app.main:app --app-dir backend`
works out of the box: SQLite, local file storage, demo sign-in, rules-baseline engine.
"""

from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[2]
APP_VERSION = "1.0.0"

CONTRACT_TYPES = ["MSA", "Supply Agreement", "SOW", "NDA", "Amendment", "Other"]
CATEGORIES = ["Direct materials", "Indirect materials", "Services", "Logistics", "IT & software", "Other"]

LLMProviderName = Literal["baseline", "fake", "bedrock", "foundry", "azure_openai"]
Effort = Literal["low", "medium", "high", "xhigh", "max"]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=REPO_ROOT / ".env", extra="ignore")

    app_env: Literal["dev", "prod", "test"] = "dev"

    # --- Database ---------------------------------------------------------
    database_url: str = f"sqlite:///{(REPO_ROOT / 'data' / 'clauseflow.db').as_posix()}"
    auto_migrate: bool = True  # run `alembic upgrade head` on startup

    # --- File storage -----------------------------------------------------
    storage_backend: Literal["local", "azure_blob"] = "local"
    local_storage_dir: Path = REPO_ROOT / "data" / "uploads"
    azure_storage_account_url: str = ""
    azure_storage_container: str = "contracts"

    # --- Review engine / LLM ----------------------------------------------
    # baseline = rules engine, no AI (default: free, offline, also the evaluation baseline)
    llm_provider: LLMProviderName = "baseline"
    llm_effort: Effort = "medium"
    llm_max_tokens: int = 16000
    llm_cache_enabled: bool = True

    aws_region: str = "us-east-1"
    bedrock_model_id: str = "anthropic.claude-opus-5-5"
    bedrock_fallback_model_id: str = "anthropic.claude-opus-4-8"  # empty = no refusal fallback

    foundry_resource: str = ""
    foundry_api_key: str = ""
    foundry_model_id: str = "claude-opus-5-5"
    foundry_fallback_model_id: str = "claude-opus-4-8"

    azure_openai_endpoint: str = ""
    azure_openai_api_key: str = ""
    azure_openai_deployment: str = ""
    azure_openai_api_version: str = "2024-10-21"

    # Optional OCR for scanned PDFs (Azure AI Document Intelligence)
    azure_docintel_endpoint: str = ""
    azure_docintel_key: str = ""

    fake_responses_path: Path = REPO_ROOT / "samples" / "fake_responses.json"

    # --- Sign-in ----------------------------------------------------------
    auth_mode: Literal["demo", "entra"] = "demo"
    entra_tenant_id: str = ""
    entra_api_client_id: str = ""
    entra_spa_client_id: str = ""
    entra_api_scope: str = ""

    # --- Web --------------------------------------------------------------
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    frontend_dist: Path = REPO_ROOT / "frontend" / "dist"

    # --- Business rules ---------------------------------------------------
    playbook_path: Path = REPO_ROOT / "playbook" / "playbook_v1.yaml"
    prompts_dir: Path = REPO_ROOT / "prompts"
    max_upload_mb: int = 20  # FR-01
    max_pages: int = 50  # FR-01
    review_workers: int = 4  # clauses reviewed in parallel
    low_confidence_threshold: float = 0.6  # FR-13

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def ocr_enabled(self) -> bool:
        return bool(self.azure_docintel_endpoint and self.azure_docintel_key)

    @property
    def engine_label(self) -> str:
        return {
            "baseline": "Rules baseline (no AI)",
            "fake": "Fake provider (tests)",
            "bedrock": f"Claude on Amazon Bedrock ({self.bedrock_model_id})",
            "foundry": f"Claude on Microsoft Foundry ({self.foundry_model_id})",
            "azure_openai": f"Azure OpenAI ({self.azure_openai_deployment or 'deployment not set'})",
        }[self.llm_provider]
