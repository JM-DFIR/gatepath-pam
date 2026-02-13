from pydantic_settings import BaseSettings
from typing import Optional, List


class Settings(BaseSettings):
    """Application configuration"""
    
    # Application
    APP_NAME: str = "Gatepath PASGP"
    ENVIRONMENT: str = "development"
    SECRET_KEY: str
    DEBUG: bool = False
    
    # Database
    DATABASE_URL: str
    DATABASE_POOL_SIZE: int = 20
    DATABASE_MAX_OVERFLOW: int = 40
    
    # Redis
    REDIS_URL: str
    REDIS_SESSION_TTL: int = 900
    REDIS_LOCK_TIMEOUT: int = 30
    
    # HashiCorp Vault
    VAULT_ADDR: str
    VAULT_TOKEN: Optional[str] = None
    VAULT_MOUNT_POINT: str = "gatepath"
    
    # --- OIDC Configuration (FIXED) ---
    # Internal: Used by Python Backend to talk to Keycloak (Docker-to-Docker)
    OIDC_ISSUER_INTERNAL: str 
    # Public: Used by Browser to talk to Keycloak (User-to-Host)
    OIDC_ISSUER_PUBLIC: str
    
    OIDC_CLIENT_ID: str
    OIDC_CLIENT_SECRET: str
    OIDC_REDIRECT_URI: str
    OIDC_SCOPE: str = "openid profile email"
    
    # Session Configuration
    SESSION_MAX_DURATION: int = 3600
    SESSION_WARNING_THRESHOLD: int = 300
    SESSION_CLEANUP_INTERVAL: int = 60
    
    # Policy Engine
    POLICY_EVALUATION_TIMEOUT: int = 50
    POLICY_CACHE_TTL: int = 300
    
    # Risk Scoring
    RISK_SCORE_AUTO_APPROVE_THRESHOLD: float = 30.0
    RISK_SCORE_AUTO_DENY_THRESHOLD: float = 80.0
    
    # Audit
    AUDIT_RETENTION_DAYS: int = 365
    AUDIT_EXPORT_ENABLED: bool = True
    
    # Security
    BCRYPT_ROUNDS: int = 12
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    
    # CORS
    CORS_ORIGINS: List[str] = ["http://localhost:3000", "http://localhost:8000"]
    
    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()