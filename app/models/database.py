from sqlalchemy import Column, String, Boolean, ForeignKey, DateTime, Integer, Text, DECIMAL
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship, declarative_base
from sqlalchemy.sql import func
import uuid

Base = declarative_base()

class Tenant(Base):
    __tablename__ = "tenants"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), nullable=False)
    idp_config = Column(JSONB, nullable=False, default={})
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime, nullable=False, default=func.now())
    updated_at = Column(DateTime, onupdate=func.now())

    # Relationships
    users = relationship("User", back_populates="tenant")
    systems = relationship("System", back_populates="tenant")
    policies = relationship("Policy", back_populates="tenant")


class User(Base):
    __tablename__ = "users"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False)
    idp_user_id = Column(String(255), unique=True, nullable=False)
    email = Column(String(255), nullable=False)
    name = Column(String(255))
    role = Column(String(100))
    department = Column(String(100)) # Crucial for Risk Engine
    password_hash = Column(String(255))
    is_active = Column(Boolean, nullable=False, default=True)
    last_synced_at = Column(DateTime)
    created_at = Column(DateTime, nullable=False, default=func.now())

    # Relationships
    tenant = relationship("Tenant", back_populates="users")
    access_requests = relationship("AccessRequest", foreign_keys="[AccessRequest.user_id]", back_populates="user")
    sessions = relationship("Session", back_populates="user")
    decided_requests = relationship("AccessRequest", foreign_keys="[AccessRequest.decided_by_id]")


class System(Base):
    __tablename__ = "systems"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False)
    name = Column(String(255), nullable=False)
    system_type = Column(String(50), nullable=False)  # database, web, ssh
    sensitivity_level = Column(String(20), nullable=False)  # critical, high, medium, low
    connection_config = Column(JSONB, nullable=False)
    vault_credential_path = Column(String(500), nullable=False)
    
    # ✅ NEW: Defines which departments can access this system (e.g. ["Finance", "IT"])
    # If null or empty, implies open access (or restricted by policy)
    allowed_departments = Column(JSONB, default=list) 

    owner_email = Column(String(255))
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime, nullable=False, default=func.now())
    updated_at = Column(DateTime, onupdate=func.now())

    # Relationships
    tenant = relationship("Tenant", back_populates="systems")
    access_requests = relationship("AccessRequest", back_populates="system")
    sessions = relationship("Session", back_populates="system")


class Policy(Base):
    __tablename__ = "policies"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False)
    name = Column(String(255), nullable=False)
    version = Column(Integer, nullable=False, default=1)
    rules = Column(JSONB, nullable=False)
    is_active = Column(Boolean, nullable=False, default=True)
    created_by_id = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    created_at = Column(DateTime, nullable=False, default=func.now())

    # Relationships
    tenant = relationship("Tenant", back_populates="policies")


class AccessRequest(Base):
    __tablename__ = "access_requests"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    decided_by_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    system_id = Column(UUID(as_uuid=True), ForeignKey("systems.id"), nullable=False)
    
    justification = Column(Text, nullable=False)
    decision = Column(String(20))  # pending, approved, denied, revoked
    decided_at = Column(DateTime)
    
    # ✅ Used by the Risk Engine
    risk_score = Column(DECIMAL(5, 2)) 
    
    policy_version = Column(Integer)
    meta_data = Column(JSONB)
    created_at = Column(DateTime, nullable=False, default=func.now())

    # Relationships
    system = relationship("System", back_populates="access_requests")
    user = relationship("User", foreign_keys=[user_id], back_populates="access_requests")
    sessions = relationship("Session", back_populates="request")


class Session(Base):
    __tablename__ = "sessions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False)
    request_id = Column(UUID(as_uuid=True), ForeignKey("access_requests.id"), nullable=False)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    system_id = Column(UUID(as_uuid=True), ForeignKey("systems.id"), nullable=False)
    
    session_token = Column(String(255), unique=True, nullable=False)
    proxy_url = Column(Text)
    started_at = Column(DateTime, nullable=False, default=func.now())
    expires_at = Column(DateTime, nullable=False)
    terminated_at = Column(DateTime)
    termination_reason = Column(String(100))
    meta_data = Column(JSONB)

    # Relationships
    user = relationship("User", back_populates="sessions")
    system = relationship("System", back_populates="sessions")
    request = relationship("AccessRequest", back_populates="sessions")


class AuditEvent(Base):
    __tablename__ = "audit_events"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False)
    event_type = Column(String(100), nullable=False)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    system_id = Column(UUID(as_uuid=True), ForeignKey("systems.id"))
    session_id = Column(UUID(as_uuid=True), ForeignKey("sessions.id"))
    request_id = Column(UUID(as_uuid=True), ForeignKey("access_requests.id"))
    meta_data = Column(JSONB)
    created_at = Column(DateTime, nullable=False, default=func.now())