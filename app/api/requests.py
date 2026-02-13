from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel
from datetime import datetime, timedelta
import uuid
from typing import List, Any, Optional
import logging

# --- Project Core Imports ---
from app.core.database import get_db
from app.models.database import AccessRequest, System, User
from app.api.auth import get_current_user

logger = logging.getLogger(__name__)
router = APIRouter()

# --- 1. SCHEMAS ---

class AccessRequestCreate(BaseModel):
    system_name: str
    justification: str
    duration_minutes: int

class AccessRequestResponse(BaseModel):
    id: str
    system_name: str
    status: str
    risk_score: float
    justification: str
    requested_at: datetime
    expires_at: datetime
    
    class Config:
        from_attributes = True

class ConnectResponse(BaseModel):
    credential_type: str
    username: str
    password: str
    valid_until: datetime

# --- 2. HELPER LOGIC ---

def calculate_risk_score(user: User, system: System, duration: int) -> int:
    """
    Calculates a risk score (0-100) based on context.
    """
    score = 0
    
    # 1. Sensitivity Context
    if system.sensitivity_level == 'critical': score += 50
    elif system.sensitivity_level == 'high': score += 30
    elif system.sensitivity_level == 'medium': score += 10
    
    # 2. Time Context (Risk increases outside 06:00 - 20:00 UTC)
    current_hour = datetime.utcnow().hour
    if current_hour < 6 or current_hour > 20:
        score += 20
        
    # 3. Department/Role Context (The "Sales vs Finance" Rule)
    # If system has restricted departments and user is not in them -> Maximum Risk
    if system.allowed_departments and len(system.allowed_departments) > 0:
        # Normalize to avoid case issues
        allowed_depts = [d.lower() for d in system.allowed_departments]
        user_dept = (user.department or "").lower()
        
        if user_dept not in allowed_depts:
            score += 100 # Immediate Block logic
            
    # 4. Duration Context
    if duration > 240: # > 4 hours
        score += 10
        
    return min(score, 100)

# --- 3. ENDPOINTS ---

@router.post("/", response_model=AccessRequestResponse, status_code=status.HTTP_201_CREATED)
def create_access_request(
    request_data: AccessRequestCreate,
    db: Session = Depends(get_db),
    current_user: Any = Depends(get_current_user)
):
    try:
        # A. Identity Extraction
        requester_id = getattr(current_user, "id", None) or current_user.get("id")
        if not requester_id:
            raise HTTPException(401, detail="User identity unresolved.")

        # B. User Check
        user = db.query(User).filter(User.id == str(requester_id)).first()
        if not user:
             raise HTTPException(409, detail="User record missing. Please re-login.")

        # C. Resource Validation
        system = db.query(System).filter(System.name == request_data.system_name).first()
        if not system:
            raise HTTPException(404, detail="System not found.")

        # D. Security Policy
        if request_data.duration_minutes > 480:
            raise HTTPException(400, detail="Duration exceeds 8-hour limit.")

        # E. THE RISK ENGINE
        risk_score = calculate_risk_score(user, system, request_data.duration_minutes)
        
        # F. Automated Decision Matrix
        decision_val = "pending"
        
        if risk_score >= 80:
            decision_val = "denied" # Auto-Deny for high risk / role mismatch
        elif risk_score <= 30:
            decision_val = "approved" # Auto-Approve for low risk
        else:
            decision_val = "pending" # Human Review for the middle ground

        # G. Persistence
        meta_info = {
            "duration_minutes": request_data.duration_minutes,
            "requested_expiry": (datetime.utcnow() + timedelta(minutes=request_data.duration_minutes)).isoformat()
        }

        new_request = AccessRequest(
            id=str(uuid.uuid4()),
            tenant_id=str(system.tenant_id),
            user_id=str(user.id), 
            system_id=str(system.id),
            decision=decision_val,
            risk_score=risk_score,  # Saving the score
            justification=request_data.justification,
            created_at=datetime.utcnow(),
            meta_data=meta_info
        )

        db.add(new_request)
        db.commit()
        db.refresh(new_request)

        return AccessRequestResponse(
            id=str(new_request.id),
            system_name=system.name,
            status=new_request.decision,
            risk_score=new_request.risk_score,
            justification=new_request.justification,
            requested_at=new_request.created_at,
            expires_at=new_request.created_at + timedelta(minutes=request_data.duration_minutes)
        )

    except HTTPException as he:
        raise he
    except Exception as e:
        db.rollback()
        logger.error(f"CRITICAL FAILURE: {str(e)}") 
        raise HTTPException(status_code=500, detail=f"System Error: {str(e)}")

@router.get("/", response_model=List[AccessRequestResponse])
def list_access_requests(
    db: Session = Depends(get_db),
    current_user: Any = Depends(get_current_user)
):
    requester_id = getattr(current_user, "id", None) or current_user.get("id")
    
    requests = db.query(AccessRequest).filter(
        AccessRequest.user_id == str(requester_id)
    ).order_by(AccessRequest.created_at.desc()).all()

    response_list = []
    for req in requests:
        system = db.query(System).filter(System.id == req.system_id).first()
        duration = req.meta_data.get("duration_minutes", 60) if req.meta_data else 60
            
        response_list.append(AccessRequestResponse(
            id=str(req.id),
            system_name=system.name if system else "Unknown",
            status=req.decision,
            risk_score=req.risk_score or 0.0,
            justification=req.justification,
            requested_at=req.created_at,
            expires_at=req.created_at + timedelta(minutes=duration)
        ))
        
    return response_list

@router.get("/{request_id}/connect", response_model=ConnectResponse)
def connect_to_system(
    request_id: str,
    db: Session = Depends(get_db),
    current_user: Any = Depends(get_current_user)
):
    """
    Secure Credential Delivery. Only works if Approved and Owner matches.
    """
    requester_id = getattr(current_user, "id", None) or current_user.get("id")
    
    req = db.query(AccessRequest).filter(AccessRequest.id == request_id).first()
    if not req:
        raise HTTPException(404, detail="Request not found.")
        
    # Security Checks
    if str(req.user_id) != str(requester_id):
        raise HTTPException(403, detail="Unauthorized access to this request.")
        
    if req.decision != "approved":
        raise HTTPException(400, detail="Request is not approved.")
        
    # In a real system, we would check if expired here too
    
    # Retrieve System for credentials (Simulated Vault Fetch)
    system = db.query(System).filter(System.id == req.system_id).first()
    
    # Mock Vault Response
    return ConnectResponse(
        credential_type="database_static",
        username="admin_temp_01",
        password=f"Sec!{uuid.uuid4().hex[:8]}", # Generates a random pass visually
        valid_until=datetime.utcnow() + timedelta(minutes=15)
    )