from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "LLM Evaluation API"
    debug: bool = False
    database_url: str = "postgresql+psycopg2://postgres:postgres@db:5432/llm_eval"
    api_key: str = "dev-api-key"
    openai_api_key: str = ""
    anthropic_api_key: str = ""
    mock_mode: bool = True
    cors_origins: str = "http://localhost:5173,http://localhost:3000"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


settings = Settings()
