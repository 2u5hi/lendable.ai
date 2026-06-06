from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    aws_access_key_id: str
    aws_secret_access_key: str
    aws_region: str = "us-east-2"
    s3_bucket_name: str
    bedrock_model_id: str = "us.anthropic.claude-sonnet-4-6"
    api_key: str = "dev-key-change-me"
    ses_from_email: str = ""
    clerk_jwks_url: str = ""
    cors_origins: str = "http://localhost:5173"
    max_upload_mb: int = 20

    class Config:
        env_file = ".env"


settings = Settings()
