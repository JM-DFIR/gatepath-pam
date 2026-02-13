from typing import Optional
from datetime import datetime, timedelta
from sqlalchemy.orm import Session as DBSession
from uuid import UUID
import secrets

from app.core.config import settings
from app.core.redis_client import redis_client
from app.core.vault_client import vault_client
from app.models.database import Session, AccessRequest, User, System
from app.services.audit import audit_service


class SessionService:
    """Manages session lifecycle and proxying"""
    
    async def create_session(
        self,
        db: DBSession,
        request: AccessRequest,
        user: User,
        system: System
    ) -> Session:
        """
        Create a new access session
        
        Args:
            db: Database session
            request: Approved access request
            user: User object
            system: Target system
            
        Returns:
            Created Session object
        """
        # Generate unique session token
        session_token = secrets.token_urlsafe(32)
        
        # Calculate expiration
        expires_at = datetime.utcnow() + timedelta(
            seconds=settings.SESSION_MAX_DURATION
        )
        
        # Acquire concurrency lock
        lock_key = f"session_create:{user.id}:{system.id}"
        if not await redis_client.acquire_lock(lock_key, timeout=5):
            raise Exception("Failed to acquire session creation lock")
        
        try:
            # Check for existing active session
            existing = db.query(Session).filter(
                Session.user_id == user.id,
                Session.system_id == system.id,
                Session.terminated_at.is_(None)
            ).first()
            
            if existing:
                raise Exception(
                    f"Active session already exists: {existing.id}"
                )
            
            # Create session record
            session = Session(
                tenant_id=user.tenant_id,
                request_id=request.id,
                user_id=user.id,
                system_id=system.id,
                session_token=session_token,
                started_at=datetime.utcnow(),
                expires_at=expires_at,
                meta_data={
                    'system_name': system.name,
                    'system_type': system.system_type,
                    'user_email': user.email
                }
            )
            
            db.add(session)
            db.commit()
            db.refresh(session)
            
            # Store session in Redis for fast lookup
            await redis_client.set_session(
                session_token,
                {
                    'session_id': str(session.id),
                    'user_id': str(user.id),
                    'system_id': str(system.id),
                    'tenant_id': str(user.tenant_id),
                    'expires_at': expires_at.isoformat()
                }
            )
            
            # Retrieve credentials from Vault
            credentials = vault_client.get_credential(
                system.vault_credential_path
            )
            
            if not credentials:
                # Rollback session creation
                db.delete(session)
                db.commit()
                raise Exception("Failed to retrieve system credentials")
            
            # Log credential access
            await audit_service.log_credential_access(
                db=db,
                tenant_id=user.tenant_id,
                user_id=user.id,
                system_id=system.id,
                session_id=session.id,
                action='retrieved'
            )
            
            # Generate proxy URL based on system type
            session.proxy_url = await self._generate_proxy_url(
                session, system, credentials
            )
            
            db.commit()
            db.refresh(session)
            
            # Log session start
            await audit_service.log_session_started(
                db=db,
                tenant_id=user.tenant_id,
                user_id=user.id,
                system_id=system.id,
                session_id=session.id,
                request_id=request.id,
                expires_at=expires_at
            )
            
            return session
            
        finally:
            await redis_client.release_lock(lock_key)
    
    async def _generate_proxy_url(
        self,
        session: Session,
        system: System,
        credentials: dict
    ) -> str:
        """
        Generate session-specific proxy URL
        
        For Phase 1 (HTTPS): Returns reverse proxy URL with injected auth
        """
        if system.system_type == 'web':
            # Store credentials in Redis with session token
            await redis_client.set(
                f"session_creds:{session.session_token}",
                credentials,
                ttl=settings.SESSION_MAX_DURATION
            )
            
            # Return proxy URL that will inject credentials
            return f"/proxy/{session.session_token}"
        
        # Future: SSH, RDP, etc.
        return f"/session/{session.id}"
    
    async def get_active_session(
        self,
        db: DBSession,
        session_token: str
    ) -> Optional[Session]:
        """
        Get active session by token (with validation)
        
        Args:
            db: Database session
            session_token: Session token
            
        Returns:
            Session object if valid and active, None otherwise
        """
        # Check Redis first (fast path)
        redis_session = await redis_client.get_session(session_token)
        if not redis_session:
            return None
        
        # Validate session still active in DB
        session = db.query(Session).filter(
            Session.session_token == session_token,
            Session.terminated_at.is_(None)
        ).first()
        
        if not session:
            # Clean up Redis
            await redis_client.delete_session(session_token)
            return None
        
        # Check expiration
        if session.expires_at <= datetime.utcnow():
            await self.terminate_session(
                db, 
                session.id, 
                reason="expired"
            )
            return None
        
        # Validate user still active
        from app.services.identity import identity_service
        user_active = await identity_service.check_user_active_status(
            db, 
            str(session.user_id)
        )
        
        if not user_active:
            await self.terminate_session(
                db, 
                session.id, 
                reason="user_deactivated"
            )
            return None
        
        return session
    
    async def terminate_session(
        self,
        db: DBSession,
        session_id: UUID,
        reason: str = "user_requested"
    ) -> bool:
        """
        Terminate an active session
        
        Args:
            db: Database session
            session_id: Session UUID
            reason: Termination reason
            
        Returns:
            True if terminated, False if not found
        """
        session = db.query(Session).filter(
            Session.id == session_id
        ).first()
        
        if not session or session.terminated_at:
            return False
        
        # Calculate duration
        duration = (datetime.utcnow() - session.started_at).total_seconds()
        
        # Update session record
        session.terminated_at = datetime.utcnow()
        session.termination_reason = reason
        db.commit()
        
        # Remove from Redis
        await redis_client.delete_session(session.session_token)
        await redis_client.delete(f"session_creds:{session.session_token}")
        
        # Log termination
        await audit_service.log_session_terminated(
            db=db,
            tenant_id=session.tenant_id,
            user_id=session.user_id,
            system_id=session.system_id,
            session_id=session.id,
            reason=reason,
            duration_seconds=int(duration)
        )
        
        return True
    
    async def terminate_user_sessions(
        self,
        db: DBSession,
        user_id: str,
        reason: str = "admin_revoked"
    ):
        """
        Terminate all active sessions for a user
        
        Args:
            db: Database session
            user_id: User UUID
            reason: Termination reason
        """
        active_sessions = db.query(Session).filter(
            Session.user_id == user_id,
            Session.terminated_at.is_(None)
        ).all()
        
        for session in active_sessions:
            await self.terminate_session(db, session.id, reason)
    
    async def get_user_sessions(
        self,
        db: DBSession,
        user_id: UUID,
        active_only: bool = True
    ) -> list[Session]:
        """Get all sessions for a user"""
        query = db.query(Session).filter(Session.user_id == user_id)
        
        if active_only:
            query = query.filter(Session.terminated_at.is_(None))
        
        return query.order_by(Session.started_at.desc()).all()
    
    async def extend_session(
        self,
        db: DBSession,
        session_id: UUID,
        additional_seconds: int
    ) -> bool:
        """
        Extend session duration (requires re-authorization)
        
        NOTE: In production, this should require a new access request
        """
        session = db.query(Session).filter(
            Session.id == session_id
        ).first()
        
        if not session or session.terminated_at:
            return False
        
        # Maximum extension check
        max_duration = settings.SESSION_MAX_DURATION * 2
        current_duration = (datetime.utcnow() - session.started_at).total_seconds()
        
        if current_duration + additional_seconds > max_duration:
            return False
        
        session.expires_at = session.expires_at + timedelta(
            seconds=additional_seconds
        )
        db.commit()
        
        return True


# Global session service instance
session_service = SessionService()