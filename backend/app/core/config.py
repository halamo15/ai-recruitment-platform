from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "AI Recruitment Platform"
    evaluation_mode: str = "MOCK"  # MOCK | RAG
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    pass_threshold: int = 70
    max_file_size_mb: int = 10

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
