from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "postgresql+asyncpg://vcps:vcps@localhost:5432/vcps"
    secret_key: str = "changeme"
    debug: bool = True
    log_level: str = "INFO"
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    streamlit_port: int = 8501

    model_config = {"env_prefix": "", "env_file": ".env", "extra": "ignore"}


settings = Settings()
