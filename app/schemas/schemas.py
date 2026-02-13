from pydantic import BaseModel, EmailStr, Field, field_validator
from typing import Optional, Dict, Any
from datetime import datetime
from uuid import UUID


# ============= User Schemas =============

class UserBase(BaseModel):
    email: EmailStr
    name: Optional[str] = None
    role: Optional[str] = None
    department: Optional[str] = None


class UserCreate(UserBase):
    idp_user_id: str
    tenant_id: UUID


class UserResponse(UserBase):
    id: UUID
    tenant_id: UUID
    idp_user_id: str
    is_active: bool
    created_at: datetime
    
    class Config:
        from_attributes = True


# ============= System Schemas =============

class SystemBase(BaseModel):
    name: str
    system_type: str  # web, ssh, rdp, database
    sensitivity_level: str  # low, medium, high, critical
    connection_config: Dict[str, Any]
    owner_email: Optional[EmailStr] = None


class SystemCreate(SystemBase):
    tenant_id: UUID
    vault_credential_path: str


class SystemResponse(SystemBase):
    id: UUID
    tenant_id: UUID
    vault_credential_path: str
    is_active: bool
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class SystemVisibility(BaseModel):
    """What users see in the system catalog"""
    id: UUID
    name: str
    system_type: str
    sensitivity_level: str
    description: Optional[str] = None
    requires_justification: bool = True
    
    class Config:
        from_attributes = True


# ============= Access Request Schemas =============

class AccessRequestCreate(BaseModel):
    system_id: UUID
    justification: str = Field(..., min_length=10, max_length=500)
    
    @field_validator('justification')
    @classmethod
    def validate_justification(cls, v: str) -> str:
        """Prevent low-quality justifications"""
        low_quality_patterns = ['work', 'test', 'urgent', 'needed', 'asap']
        v_lower = v.lower().strip()
        
        if v_lower in low_quality_patterns:
            raise ValueError(
                "Justification too generic. Please provide specific reason."
            )
        
        return v


class AccessRequestResponse(BaseModel):
    id: UUID
    user_id: UUID
    system_id: UUID
    justification: str
    decision: Optional[str] = None
    risk_score: Optional[float] = None
    created_at: datetime
    decided_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True


# ============= Session Schemas =============

class SessionCreate(BaseModel):
    request_id: UUID
    expires_at: datetime
    meta_data: Optional[Dict[str, Any]] = None


class SessionResponse(BaseModel):
    id: UUID
    session_token: str
    proxy_url: Optional[str] = None
    started_at: datetime
    expires_at: datetime
    time_remaining: int  # seconds
    system_name: str
    
    class Config:
        from_attributes = True


class SessionTerminate(BaseModel):
    reason: str = "user_requested"


# ============= Policy Schemas =============

class PolicyRule(BaseModel):
    """Individual policy rule"""
    name: str
    condition: Dict[str, Any]  # JSON condition
    action: str  # approve, deny, escalate
    priority: int = 0


class PolicyCreate(BaseModel):
    name: str
    rules: list[PolicyRule]


class PolicyResponse(BaseModel):
    id: UUID
    tenant_id: UUID
    name: str
    version: int
    rules: list[PolicyRule]
    is_active: bool
    created_at: datetime
    
    class Config:
        from_attributes = True


# ============= Audit Schemas =============

class AuditEventCreate(BaseModel):
    event_type: str
    user_id: Optional[UUID] = None
    system_id: Optional[UUID] = None
    session_id: Optional[UUID] = None
    request_id: Optional[UUID] = None
    meta_data: Optional[Dict[str, Any]] = None


class AuditEventResponse(BaseModel):
    id: UUID
    tenant_id: UUID
    event_type: str
    user_id: Optional[UUID] = None
    system_id: Optional[UUID] = None
    session_id: Optional[UUID] = None
    created_at: datetime
    meta_data: Optional[Dict[str, Any]] = None
    
    class Config:
        from_attributes = True


# ============= Authentication Schemas =============

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int


class UserInfo(BaseModel):
    """User info from OIDC token"""
    sub: str
    email: EmailStr
    name: Optional[str] = None
    role: Optional[str] = None
    department: Optional[str] = None
    tenant_id: str