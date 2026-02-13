from typing import Optional, Dict, Any
from datetime import datetime
from sqlalchemy.orm import Session
from uuid import UUID

from app.models.database import AuditEvent


class AuditService:
    """Immutable audit logging service"""
    
    async def log_event(
        self,
        db: Session,
        event_type: str,
        tenant_id: UUID,
        user_id: Optional[UUID] = None,
        system_id: Optional[UUID] = None,
        session_id: Optional[UUID] = None,
        request_id: Optional[UUID] = None,
        meta_data: Optional[Dict[str, Any]] = None
    ) -> AuditEvent:
        """
        Create immutable audit event
        
        Args:
            db: Database session
            event_type: Type of event (e.g., 'request_created', 'session_started')
            tenant_id: Tenant UUID
            user_id: User UUID (optional)
            system_id: System UUID (optional)
            session_id: Session UUID (optional)
            request_id: Access request UUID (optional)
            meta_data: Additional context (optional)
            
        Returns:
            Created AuditEvent
        """
        event = AuditEvent(
            tenant_id=tenant_id,
            event_type=event_type,
            user_id=user_id,
            system_id=system_id,
            session_id=session_id,
            request_id=request_id,
            meta_data=meta_data or {}
        )
        
        db.add(event)
        db.commit()
        db.refresh(event)
        
        return event
    
    async def log_authentication(
        self,
        db: Session,
        tenant_id: UUID,
        user_id: UUID,
        success: bool,
        meta_data: Optional[Dict[str, Any]] = None
    ):
        """Log authentication attempt"""
        return await self.log_event(
            db=db,
            event_type='authentication_attempt',
            tenant_id=tenant_id,
            user_id=user_id,
            meta_data={
                'success': success,
                **(meta_data or {})
            }
        )
    
    async def log_request_created(
        self,
        db: Session,
        tenant_id: UUID,
        user_id: UUID,
        system_id: UUID,
        request_id: UUID,
        justification: str
    ):
        """Log access request creation"""
        return await self.log_event(
            db=db,
            event_type='request_created',
            tenant_id=tenant_id,
            user_id=user_id,
            system_id=system_id,
            request_id=request_id,
            meta_data={
                'justification': justification,
                'timestamp': datetime.utcnow().isoformat()
            }
        )
    
    async def log_request_decision(
        self,
        db: Session,
        tenant_id: UUID,
        user_id: UUID,
        system_id: UUID,
        request_id: UUID,
        decision: str,
        risk_score: float,
        decided_by_id: Optional[UUID] = None
    ):
        """Log access request decision"""
        return await self.log_event(
            db=db,
            event_type='request_decided',
            tenant_id=tenant_id,
            user_id=user_id,
            system_id=system_id,
            request_id=request_id,
            meta_data={
                'decision': decision,
                'risk_score': risk_score,
                'decided_by_id': str(decided_by_id) if decided_by_id else 'auto',
                'timestamp': datetime.utcnow().isoformat()
            }
        )
    
    async def log_session_started(
        self,
        db: Session,
        tenant_id: UUID,
        user_id: UUID,
        system_id: UUID,
        session_id: UUID,
        request_id: UUID,
        expires_at: datetime
    ):
        """Log session start"""
        return await self.log_event(
            db=db,
            event_type='session_started',
            tenant_id=tenant_id,
            user_id=user_id,
            system_id=system_id,
            session_id=session_id,
            request_id=request_id,
            meta_data={
                'expires_at': expires_at.isoformat(),
                'started_at': datetime.utcnow().isoformat()
            }
        )
    
    async def log_session_terminated(
        self,
        db: Session,
        tenant_id: UUID,
        user_id: UUID,
        system_id: UUID,
        session_id: UUID,
        reason: str,
        duration_seconds: int
    ):
        """Log session termination"""
        return await self.log_event(
            db=db,
            event_type='session_terminated',
            tenant_id=tenant_id,
            user_id=user_id,
            system_id=system_id,
            session_id=session_id,
            meta_data={
                'reason': reason,
                'duration_seconds': duration_seconds,
                'terminated_at': datetime.utcnow().isoformat()
            }
        )
    
    async def log_credential_access(
        self,
        db: Session,
        tenant_id: UUID,
        user_id: UUID,
        system_id: UUID,
        session_id: UUID,
        action: str  # 'retrieved', 'injected'
    ):
        """Log credential access (CRITICAL for compliance)"""
        return await self.log_event(
            db=db,
            event_type='credential_accessed',
            tenant_id=tenant_id,
            user_id=user_id,
            system_id=system_id,
            session_id=session_id,
            meta_data={
                'action': action,
                'timestamp': datetime.utcnow().isoformat()
            }
        )
    
    async def get_user_audit_trail(
        self,
        db: Session,
        tenant_id: UUID,
        user_id: UUID,
        limit: int = 100
    ) -> list[AuditEvent]:
        """Get audit trail for a specific user"""
        return db.query(AuditEvent).filter(
            AuditEvent.tenant_id == tenant_id,
            AuditEvent.user_id == user_id
        ).order_by(
            AuditEvent.created_at.desc()
        ).limit(limit).all()
    
    async def get_system_audit_trail(
        self,
        db: Session,
        tenant_id: UUID,
        system_id: UUID,
        limit: int = 100
    ) -> list[AuditEvent]:
        """Get audit trail for a specific system"""
        return db.query(AuditEvent).filter(
            AuditEvent.tenant_id == tenant_id,
            AuditEvent.system_id == system_id
        ).order_by(
            AuditEvent.created_at.desc()
        ).limit(limit).all()
    
    async def get_session_audit_trail(
        self,
        db: Session,
        tenant_id: UUID,
        session_id: UUID
    ) -> list[AuditEvent]:
        """Get complete audit trail for a session"""
        return db.query(AuditEvent).filter(
            AuditEvent.tenant_id == tenant_id,
            AuditEvent.session_id == session_id
        ).order_by(
            AuditEvent.created_at.asc()
        ).all()


# Global audit service instance
audit_service = AuditService()