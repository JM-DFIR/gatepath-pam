from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel, EmailStr
from typing import List, Optional
from datetime import datetime

# --- Core Imports ---
from app.core.database import get_db
from app.models.database import User, Tenant, AccessRequest, System
from app.api.auth import get_current_user

router = APIRouter()

# --- 1. SCHEMAS ---

class AdminRequestView(BaseModel):
    request_id: str
    user_email: str
    user_department: Optional[str] = "N/A"
    system_name: str
    status: str
    risk_score: float
    justification: str
    requested_at: datetime
    duration_minutes: int
    expires_at: datetime

class Decision(BaseModel):
    action: str  # Must be "approve" or "deny"

class CreateUserRequest(BaseModel):
    email: EmailStr
    name: str
    role: str
    department: str

class UserResponse(BaseModel):
    id: str
    email: str
    name: str
    role: str
    department: Optional[str] = None
    is_active: bool
    
    class Config:
        from_attributes = True

# --- 2. ENDPOINTS: GOVERNANCE DASHBOARD ---

@router.get("/requests/pending", response_model=List[AdminRequestView])
def view_pending_requests(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    View all requests waiting for approval, sorted by Risk Score (Highest First).
    """
    # Fetch pending requests using the correct 'decision' field
    pending_reqs = db.query(AccessRequest).filter(
        AccessRequest.decision == "pending"
    ).order_by(
        AccessRequest.risk_score.desc(),  # Show Riskiest First
        AccessRequest.created_at.asc()
    ).all()

    results = []
    for req in pending_reqs:
        # Resolve User and System
        user = db.query(User).filter(User.id == req.user_id).first()
        system = db.query(System).filter(System.id == req.system_id).first()
        
        # Calculate duration
        duration = 60
        if req.meta_data and "duration_minutes" in req.meta_data:
            duration = req.meta_data["duration_minutes"]

        results.append(AdminRequestView(
            request_id=str(req.id),
            user_email=user.email if user else "Unknown User",
            user_department=user.department or "N/A", # Critical context for Admin
            system_name=system.name if system else "Unknown System",
            status=req.decision,
            risk_score=float(req.risk_score or 0),
            justification=req.justification,
            requested_at=req.created_at,
            duration_minutes=duration,
            expires_at=req.created_at  # Placeholder
        ))
    
    return results

@router.put("/requests/{request_id}/decide")
def decide_request(
    request_id: str,
    decision: Decision,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    Approve or Deny a pending request.
    """
    req = db.query(AccessRequest).filter(AccessRequest.id == request_id).first()
    if not req:
        raise HTTPException(404, detail="Request not found")

    if decision.action == "approve":
        req.decision = "approved"
        req.decided_at = datetime.utcnow()
        req.decided_by_id = current_user.get("id") if isinstance(current_user, dict) else getattr(current_user, "id", None)
    elif decision.action == "deny":
        req.decision = "denied"
        req.decided_at = datetime.utcnow()
        req.decided_by_id = current_user.get("id") if isinstance(current_user, dict) else getattr(current_user, "id", None)
    else:
        raise HTTPException(400, detail="Action must be 'approve' or 'deny'")

    db.commit()
    return {"status": "success", "new_state": req.decision}

# --- 3. ENDPOINTS: USER MANAGEMENT ---

@router.post("/users", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def create_user(
    request: CreateUserRequest, 
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    # Check existence
    if db.query(User).filter(User.email == request.email).first():
        raise HTTPException(status_code=400, detail=f"User {request.email} already exists")
    
    # Get Tenant
    tenant = db.query(Tenant).first()
    if not tenant:
        raise HTTPException(status_code=500, detail="System configuration error: No tenant found")
    
    # Create
    new_user = User(
        tenant_id=tenant.id,
        email=request.email,
        name=request.name,
        role=request.role,
        department=request.department,
        idp_user_id=request.email.split('@')[0],
        is_active=True
    )
    
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user

@router.get("/users", response_model=List[UserResponse])
def list_users(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    return db.query(User).all()

@router.delete("/users/{user_id}")
def deactivate_user(
    user_id: str, 
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    user.is_active = False
    db.commit()
    return {"message": f"User {user.email} deactivated"}