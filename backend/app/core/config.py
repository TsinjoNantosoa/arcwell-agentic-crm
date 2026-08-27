from functools import lru_cache

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "Arcwell Agentic CRM"
    app_env: str = "development"
    app_debug: bool = False
    api_prefix: str = "/api/v1"
    database_url: str = "postgresql+asyncpg://arcwell:arcwell@localhost:5432/arcwell"
    redis_url: str = "redis://localhost:6379/0"
    qdrant_url: str = "http://localhost:6333"
    qdrant_timeout_seconds: float = Field(default=30.0, ge=1.0, le=120.0)
    vector_store_provider: str = "database"
    embedding_provider: str = "mock"
    jwt_secret_key: str = "development-only-change-me-32-characters"
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = 15
    refresh_token_days: int = 14
    cors_origins: str = "http://localhost:5173"
    trusted_hosts: str = "localhost,127.0.0.1,testserver"
    ai_provider: str = "mock"
    openai_api_key: str | None = None
    openai_model: str = "gpt-5-mini"
    openai_embedding_model: str = "text-embedding-3-small"
    openai_input_cost_per_million: float = 0.25
    openai_output_cost_per_million: float = 2.0
    openai_embedding_cost_per_million: float = 0.02
    crm_provider: str = "local"
    telephony_provider: str = "mock"
    email_provider: str = "mock"
    transcription_provider: str = "mock"
    suitecrm_base_url: str | None = None
    suitecrm_client_id: str | None = None
    suitecrm_client_secret: str | None = None
    suitecrm_timeout_seconds: float = 10.0
    sendgrid_api_key: str | None = None
    sendgrid_from_email: str | None = None
    plivo_auth_id: str | None = None
    plivo_auth_token: str | None = None
    twilio_account_sid: str | None = None
    twilio_auth_token: str | None = None
    provider_timeout_seconds: float = 15.0
    telephony_allowed_recording_hosts: str = "api.twilio.com,recordings.twilio.com,media.plivo.com"
    max_automation_attempts: int = Field(default=4, ge=1, le=10)
    webhook_secret: str = "demo-webhook-secret"
    document_storage_path: str = "storage/documents"
    max_upload_bytes: int = Field(default=10 * 1024 * 1024, ge=1024)
    rate_limit_enabled: bool = True

    @property
    def cors_origin_list(self) -> list[str]:
        return [value.strip() for value in self.cors_origins.split(",") if value.strip()]

    @property
    def trusted_host_list(self) -> list[str]:
        return [value.strip() for value in self.trusted_hosts.split(",") if value.strip()]

    @property
    def telephony_recording_host_list(self) -> list[str]:
        return [value.strip().lower() for value in self.telephony_allowed_recording_hosts.split(",") if value.strip()]

    @model_validator(mode="after")
    def validate_providers(self) -> "Settings":
        if self.ai_provider == "openai" and not self.openai_api_key:
            raise ValueError("OPENAI_API_KEY is required when AI_PROVIDER=openai")
        if self.embedding_provider == "openai" and not self.openai_api_key:
            raise ValueError("OPENAI_API_KEY is required when EMBEDDING_PROVIDER=openai")
        if self.crm_provider == "suitecrm" and not all((self.suitecrm_base_url, self.suitecrm_client_id, self.suitecrm_client_secret)):
            raise ValueError("SuiteCRM URL and OAuth client credentials are required when CRM_PROVIDER=suitecrm")
        if self.email_provider == "sendgrid" and not all((self.sendgrid_api_key, self.sendgrid_from_email)):
            raise ValueError("SendGrid credentials are required when EMAIL_PROVIDER=sendgrid")
        if self.app_env == "production" and "development-only" in self.jwt_secret_key:
            raise ValueError("JWT_SECRET_KEY must be replaced in production")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
