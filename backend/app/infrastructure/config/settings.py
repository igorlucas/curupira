from functools import lru_cache

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configurações centralizadas da aplicação carregadas via ambiente."""

    app_name: str = "curupira-api"
    app_env: str = "development"
    database_url: str = "postgresql+psycopg://curupira:curupira@localhost:5432/curupira"
    cors_origins: str = "http://localhost:5173,http://localhost:3000"
    jwt_secret_key: str = "change-me-in-production-dev-only"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60
    bootstrap_admin_email: str | None = None
    bootstrap_admin_password: str | None = None
    bootstrap_admin_name: str = "Administrador Curupira"

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @model_validator(mode="after")
    def validate_jwt_secret(self) -> "Settings":
        """Impede inicialização fora de dev/test com chave JWT padrão ou curta."""
        if self.app_env not in {"development", "test"}:
            blocked_defaults = {
                "change-me-in-production-dev-only",
                "dev-only-secret-key-with-at-least-32-chars",
            }
            if self.jwt_secret_key in blocked_defaults or len(self.jwt_secret_key) < 32:
                raise ValueError(
                    "JWT_SECRET_KEY forte (>= 32 caracteres) é obrigatória fora de development."
                )
        return self

    @property
    def cors_origins_list(self) -> list[str]:
        """Converte lista de origens CORS separadas por vírgula."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    llm_api_key: str | None = None
    llm_api_url: str = "https://api.openai.com/v1/chat/completions"
    llm_model: str = "gpt-4o-mini"
    llm_timeout_seconds: float = 10.0


@lru_cache
def get_settings() -> Settings:
    """Fornece instância cacheada das configurações."""
    return Settings()
