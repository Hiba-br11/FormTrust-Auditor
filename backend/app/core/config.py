from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "FormTrust Auditor"
    env: str = "dev"
    log_level: str = "INFO"

    secret_key: str = "change-me-in-env"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    pii_hash_salt: str = "change-me-too"

    database_url: str = "postgresql+psycopg://formtrust:formtrust@localhost:5432/formtrust"

    admin_email: str = "admin@formtrust.local"
    admin_password: str = "admin123"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")


settings = Settings()
