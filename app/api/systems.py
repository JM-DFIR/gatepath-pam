from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List
import uuid # <--- IMPORT UUID

from app.core.database import get_db
from app.models.database import System
from app.api.auth import get_current_user

router = APIRouter()

# --- 1. SCHEMAS ---
class SystemBase(BaseModel):
    name: str
    system_type: str
    sensitivity_level: str
    is_active: bool = True

class SystemCreate(SystemBase):
    pass

class SystemOut(SystemBase):
    id: uuid.UUID  # <--- CHANGED FROM 'str' TO 'uuid.UUID' to match the Database

    class Config:
        from_attributes = True

# --- 2. ENDPOINTS ---

@router.get("/", response_model=List[SystemOut])
def list_systems(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """List all active systems."""
    systems = db.query(System).filter(System.is_active == True).all()
    return systems

@router.post("/", response_model=SystemOut, status_code=status.HTTP_201_CREATED)
def create_system(
    system_data: SystemCreate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Register a new protected system (Admin Only)."""
    existing = db.query(System).filter(System.name == system_data.name).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"System '{system_data.name}' already exists"
        )

    new_system = System(
        id=str(uuid.uuid4()),
        name=system_data.name,
        system_type=system_data.system_type,
        sensitivity_level=system_data.sensitivity_level,
        is_active=system_data.is_active,
    )

    db.add(new_system)
    db.commit()
    db.refresh(new_system)
    
    return new_system

@router.get("/{system_id}", response_model=SystemOut)
def get_system(
    system_id: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    system = db.query(System).filter(System.id == system_id).first()
    if not system:
        raise HTTPException(status_code=404, detail="System not found")
    return system

@router.delete("/{system_id}")
def delete_system(
    system_id: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    system = db.query(System).filter(System.id == system_id).first()
    if not system:
        raise HTTPException(status_code=404, detail="System not found")
    
    system.is_active = False
    db.commit()
    return {"message": "System deactivated"}