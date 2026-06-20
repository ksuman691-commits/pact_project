from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # Database
    database_url: str = "sqlite:///./circlepact.db"
    
    # JWT
    secret_key: str = "your-secret-key-change-this-in-production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    
    # Server
    debug: bool = True
    app_name: str = "CirclePact API"
    app_version: str = "1.0.0"
    
    # Payment Gateway
    razorpay_key_id: str = "test_key_id"
    razorpay_key_secret: str = "test_key_secret"
    
    # Email
    smtp_server: str = "smtp.gmail.com"
    smtp_port: int = 587
    smtp_user: str = "test@example.com"
    smtp_password: str = "test_password"
    
    # Redis
    redis_url: str = "redis://localhost:6379/0"
    
    # AWS
    aws_access_key_id: Optional[str] = None
    aws_secret_access_key: Optional[str] = None
    aws_s3_bucket: Optional[str] = None
    aws_region: str = "us-east-1"
    
    class Config:
        env_file = ".env"
        case_sensitive = False


settings = Settings()
