"""
Configuration settings for FinAgent
"""
import os
from typing import Optional
from pydantic import BaseSettings

class Settings(BaseSettings):
    """Application settings"""
    
    # API Configuration
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000
    DEBUG: bool = False
    
    # HyperCLOVA API
    CLOVA_STUDIO_API_KEY: Optional[str] = os.getenv("CLOVA_STUDIO_API_KEY")
    CLOVA_APIGW_KEY: Optional[str] = os.getenv("CLOVA_APIGW_KEY")
    CLOVA_REQUEST_ID: Optional[str] = os.getenv("CLOVA_REQUEST_ID")
    
    # Performance Settings
    CACHE_TTL_SECONDS: int = 60
    MAX_CONCURRENT_REQUESTS: int = 10
    REQUEST_TIMEOUT_SECONDS: int = 30
    
    # Stock Data Settings
    STOCK_DATA_CACHE_TTL: int = 120  # 2 minutes
    TECHNICAL_ANALYSIS_PERIOD: int = 50  # 50-day moving average
    
    # Monitoring
    ENABLE_METRICS: bool = True
    LOG_LEVEL: str = "INFO"
    
    class Config:
        env_file = ".env"
        case_sensitive = True

# Global settings instance
settings = Settings()