from typing import Optional, Dict, Any
from datetime import datetime, time
from sqlalchemy.orm import Session
from uuid import UUID

from app.core.config import settings
from app.models.database import Policy, User, System, AccessRequest
from app.services.audit import audit_service


class PolicyDecision:
    """Policy evaluation result"""
    def __init__(
        self, 
        decision: str,  # auto_approved, auto_denied, escalated
        risk_score: float,
        reason: str,
        policy_version: Optional[int] = None
    ):
        self.decision = decision
        self.risk_score = risk_score
        self.reason = reason
        self.policy_version = policy_version


class PolicyEngine:
    """Evaluates access requests against policies"""
    
    def __init__(self):
        self.auto_approve_threshold = settings.RISK_SCORE_AUTO_APPROVE_THRESHOLD
        self.auto_deny_threshold = settings.RISK_SCORE_AUTO_DENY_THRESHOLD
    
    async def evaluate_request(
        self,
        db: Session,
        user: User,
        system: System,
        justification: str,
        request_id: UUID
    ) -> PolicyDecision:
        """
        Evaluate access request against all policies
        
        Args:
            db: Database session
            user: Requesting user
            system: Target system
            justification: Access justification
            request_id: Access request ID
            
        Returns:
            PolicyDecision with auto decision or escalation
        """
        # Calculate risk score
        risk_score = await self._calculate_risk_score(
            db, user, system, justification
        )
        
        # Get active policies for tenant
        policies = db.query(Policy).filter(
            Policy.tenant_id == user.tenant_id,
            Policy.is_active == True
        ).all()
        
        # Evaluate each policy
        for policy in policies:
            evaluation = await self._evaluate_policy(
                policy, user, system, justification, risk_score
            )
            
            if evaluation:
                # Log policy decision
                await audit_service.log_event(
                    db=db,
                    event_type="policy_evaluated",
                    tenant_id=user.tenant_id,
                    user_id=user.id,
                    system_id=system.id,
                    request_id=request_id,
                    meta_data={
                        'policy_id': str(policy.id),
                        'policy_name': policy.name,
                        'decision': evaluation.decision,
                        'risk_score': risk_score,
                        'reason': evaluation.reason
                    }
                )
                
                return PolicyDecision(
                    decision=evaluation.decision,
                    risk_score=risk_score,
                    reason=evaluation.reason,
                    policy_version=policy.version
                )
        
        # No explicit policy matched - use risk-based decision
        return await self._risk_based_decision(risk_score, request_id)
    
    async def _evaluate_policy(
        self,
        policy: Policy,
        user: User,
        system: System,
        justification: str,
        risk_score: float
    ) -> Optional[PolicyDecision]:
        """
        Evaluate a single policy's rules
        
        Returns:
            PolicyDecision if policy matches, None otherwise
        """
        rules = policy.rules if isinstance(policy.rules, list) else policy.rules.get('rules', [])
        
        for rule_data in sorted(rules, key=lambda r: r.get('priority', 0), reverse=True):
            condition = rule_data.get('condition', {})
            
            if await self._evaluate_condition(condition, user, system, risk_score):
                return PolicyDecision(
                    decision=rule_data.get('action', 'escalated'),
                    risk_score=risk_score,
                    reason=rule_data.get('name', 'Policy matched'),
                    policy_version=policy.version
                )
        
        return None
    
    async def _evaluate_condition(
        self,
        condition: Dict[str, Any],
        user: User,
        system: System,
        risk_score: float
    ) -> bool:
        """
        Evaluate a condition against user/system context
        
        Condition format:
        {
            "role": ["admin", "engineer"],
            "system_sensitivity": ["high", "critical"],
            "time_window": {"start": "09:00", "end": "17:00"},
            "max_risk_score": 50.0
        }
        """
        # Role check
        if 'role' in condition:
            allowed_roles = condition['role']
            if user.role not in allowed_roles:
                return False
        
        # Department check
        if 'department' in condition:
            allowed_departments = condition['department']
            if user.department not in allowed_departments:
                return False
        
        # System sensitivity check
        if 'system_sensitivity' in condition:
            allowed_sensitivity = condition['system_sensitivity']
            if system.sensitivity_level not in allowed_sensitivity:
                return False
        
        # System type check
        if 'system_type' in condition:
            allowed_types = condition['system_type']
            if system.system_type not in allowed_types:
                return False
        
        # Time window check
        if 'time_window' in condition:
            current_time = datetime.utcnow().time()
            window = condition['time_window']
            
            start_time = time.fromisoformat(window['start'])
            end_time = time.fromisoformat(window['end'])
            
            if not (start_time <= current_time <= end_time):
                return False
        
        # Risk score threshold
        if 'max_risk_score' in condition:
            if risk_score > condition['max_risk_score']:
                return False
        
        return True
    
    async def _calculate_risk_score(
        self,
        db: Session,
        user: User,
        system: System,
        justification: str
    ) -> float:
        """
        Calculate contextual risk score (0-100)
        
        Factors:
        - System sensitivity
        - Time of access
        - User role vs system type
        - Access frequency
        - Justification quality
        """
        risk = 0.0
        
        # System sensitivity baseline
        sensitivity_scores = {
            'low': 10.0,
            'medium': 30.0,
            'high': 50.0,
            'critical': 70.0
        }
        risk += sensitivity_scores.get(system.sensitivity_level, 30.0)
        
        # Time-based risk (higher outside business hours)
        current_hour = datetime.utcnow().hour
        if current_hour < 6 or current_hour > 20:
            risk += 15.0
        
        # Role-system mismatch risk
        if system.sensitivity_level == 'critical' and user.role != 'admin':
            risk += 20.0
        
        # Access frequency (recent requests for same system)
        recent_count = db.query(AccessRequest).filter(
            AccessRequest.user_id == user.id,
            AccessRequest.system_id == system.id,
            AccessRequest.created_at >= datetime.utcnow().replace(hour=0, minute=0)
        ).count()
        
        if recent_count > 3:
            risk += 10.0 * (recent_count - 3)
        
        # Justification quality
        if len(justification) < 20:
            risk += 10.0
        
        # Cap at 100
        return min(risk, 100.0)
    
    async def _risk_based_decision(
        self,
        risk_score: float,
        request_id: UUID
    ) -> PolicyDecision:
        """
        Make decision based on risk score when no explicit policy matches
        """
        if risk_score <= self.auto_approve_threshold:
            return PolicyDecision(
                decision='auto_approved',
                risk_score=risk_score,
                reason='Low risk, auto-approved'
            )
        elif risk_score >= self.auto_deny_threshold:
            return PolicyDecision(
                decision='auto_denied',
                risk_score=risk_score,
                reason='High risk, auto-denied'
            )
        else:
            return PolicyDecision(
                decision='escalated',
                risk_score=risk_score,
                reason='Medium risk, requires review'
            )


# Global policy engine instance
policy_engine = PolicyEngine()