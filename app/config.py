"""
Configuration management for the Rantilini Portfolio Backend
Handles environment variables, security settings, and deployment configuration
"""

from pydantic_settings import BaseSettings
from pydantic import Field
from typing import List, Dict
import os
from pathlib import Path


class Settings(BaseSettings):
    """Application settings with environment variable support."""
    
    # Basic application settings
    debug: bool = Field(default=False, description="Enable debug mode")
    host: str = Field(default="0.0.0.0", description="Host to bind the server")
    port: int = Field(default=8080, description="Port to bind the server")
    
    # Security settings
    secret_key: str = Field(
        default="dev-secret-key-change-in-production",
        description="Secret key for JWT tokens and session management"
    )
    
    # NDA codes (stored as hashed values in production)
    nda_codes: Dict[str, str] = Field(
        default={
            "123456": "$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhM1/LeIgFrLJ2.R8SBo.S"  # bcrypt hash of "123456"
        },
        description="NDA codes with their bcrypt hashes"
    )
    
    # Database settings
    database_url: str = Field(
        default="sqlite:///./portfolio.db",
        description="Database connection URL"
    )
    
    # CORS and security
    cors_origins: List[str] = Field(
        default=["*"],
        description="Allowed CORS origins"
    )
    
    allowed_hosts: List[str] = Field(
        default=["*"],
        description="Allowed host headers"
    )
    
    # Rate limiting settings
    rate_limit_attempts: int = Field(default=5, description="Max NDA attempts per IP")
    rate_limit_window: int = Field(default=300, description="Rate limit window in seconds")
    rate_limit_lockout: int = Field(default=900, description="Lockout duration in seconds")
    
    # Performance settings
    cache_ttl: int = Field(default=300, description="Cache TTL in seconds")
    max_entries_per_request: int = Field(default=100, description="Max entries to return per request")
    
    # File paths
    static_dir: str = Field(default="static", description="Static files directory")
    media_dir: str = Field(default="media", description="Media files directory")
    data_dir: str = Field(default="data", description="Data files directory")
    
    # JWT settings
    jwt_algorithm: str = Field(default="HS256", description="JWT signing algorithm")
    jwt_expiration: int = Field(default=86400, description="JWT expiration time in seconds")
    
    # Logging
    log_level: str = Field(default="INFO", description="Logging level")
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False
        
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        
        # Ensure directories exist
        Path(self.static_dir).mkdir(exist_ok=True)
        Path(self.media_dir).mkdir(exist_ok=True)
        Path(self.data_dir).mkdir(exist_ok=True)
        
        # Override with Hugging Face Spaces environment if available
        if os.getenv("SPACE_ID"):
            self.host = "0.0.0.0"
            self.port = 7860  # Standard HF Spaces port
            self.debug = False
            
        # Load NDA codes from environment if provided
        if os.getenv("NDA_CODES"):
            import json
            try:
                self.nda_codes = json.loads(os.getenv("NDA_CODES"))
            except json.JSONDecodeError:
                pass  # Use default codes
    
    @property
    def is_production(self) -> bool:
        """Check if running in production environment."""
        return not self.debug and (
            os.getenv("SPACE_ID") is not None or 
            os.getenv("ENVIRONMENT") == "production"
        )
    
    @property
    def base_url(self) -> str:
        """Get the base URL for the application."""
        if os.getenv("SPACE_ID"):
            # Hugging Face Spaces URL
            space_id = os.getenv("SPACE_ID")
            return f"https://{space_id}.hf.space"
        elif self.is_production:
            return f"https://{self.host}"
        else:
            return f"http://{self.host}:{self.port}"


# Create global settings instance
settings = Settings()
