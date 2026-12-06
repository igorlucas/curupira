from functools import lru_cache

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

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origins_list(self) -> list[str]:
        """Converte lista de origens CORS separadas por vírgula."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    """Fornece instância cacheada das configurações."""
    return Settings()
