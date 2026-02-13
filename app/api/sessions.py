from fastapi import APIRouter, Depends, HTTPException, status, Request
from fastapi.responses import HTMLResponse, Response
from sqlalchemy.orm import Session as DBSession
from typing import List
from uuid import UUID
from datetime import datetime
import httpx
import base64

from app.core.database import get_db
from app.core.redis_client import redis_client
from app.models.database import Session as SessionModel, System as SystemModel
from app.schemas.schemas import SessionResponse, SessionTerminate, UserResponse
from app.api.auth import get_current_user_dependency
from app.services.session import session_service

router = APIRouter()


@router.get("/", response_model=List[SessionResponse])
async def list_sessions(
    current_user: UserResponse = Depends(get_current_user_dependency),
    db: DBSession = Depends(get_db),
    active_only: bool = True
):
    """List sessions for current user"""
    sessions = await session_service.get_user_sessions(
        db=db,
        user_id=current_user.id,
        active_only=active_only
    )
    
    return [
        SessionResponse(
            id=session.id,
            session_token=session.session_token,
            proxy_url=session.proxy_url,
            started_at=session.started_at,
            expires_at=session.expires_at,
            time_remaining=max(0, int((session.expires_at - datetime.utcnow()).total_seconds())),
            system_name=session.meta_data.get('system_name', 'Unknown')
        )
        for session in sessions
        if not session.terminated_at  # Extra safety check
    ]


@router.get("/{session_id}", response_model=SessionResponse)
async def get_session(
    session_id: UUID,
    current_user: UserResponse = Depends(get_current_user_dependency),
    db: DBSession = Depends(get_db)
):
    """Get specific session details"""
    session = db.query(SessionModel).filter(
        SessionModel.id == session_id,
        SessionModel.user_id == current_user.id
    ).first()
    
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session not found"
        )
    
    time_remaining = 0
    if not session.terminated_at:
        time_remaining = int((session.expires_at - datetime.utcnow()).total_seconds())
    
    return SessionResponse(
        id=session.id,
        session_token=session.session_token,
        proxy_url=session.proxy_url,
        started_at=session.started_at,
        expires_at=session.expires_at,
        time_remaining=max(0, time_remaining),
        system_name=session.meta_data.get('system_name', 'Unknown')
    )


@router.delete("/{session_id}")
async def terminate_session(
    session_id: UUID,
    termination: SessionTerminate,
    current_user: UserResponse = Depends(get_current_user_dependency),
    db: DBSession = Depends(get_db)
):
    """Terminate an active session"""
    # Verify session belongs to user
    session = db.query(SessionModel).filter(
        SessionModel.id == session_id,
        SessionModel.user_id == current_user.id
    ).first()
    
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session not found"
        )
    
    success = await session_service.terminate_session(
        db=db,
        session_id=session_id,
        reason=termination.reason
    )
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Session already terminated"
        )
    
    return {"message": "Session terminated successfully"}


@router.get("/proxy/{session_token}", response_class=HTMLResponse)
async def proxy_session(
    session_token: str,
    request: Request,
    db: DBSession = Depends(get_db)
):
    """
    Session proxy endpoint
    
    Phase 1: HTTPS proxy with credential injection
    
    This endpoint:
    1. Validates session token
    2. Retrieves credentials from Redis
    3. Makes authenticated request to target system
    4. Returns proxied response
    
    CRITICAL: Credentials NEVER touch the user's browser!
    """
    # Validate session
    session = await session_service.get_active_session(db, session_token)
    
    if not session:
        return HTMLResponse(
            content="<h1>Session Invalid or Expired</h1><p>Please request new access.</p>",
            status_code=403
        )
    
    # Get system details
    system = db.query(SystemModel).filter(
        SystemModel.id == session.system_id
    ).first()
    
    if not system:
        return HTMLResponse(
            content="<h1>System Not Found</h1>",
            status_code=404
        )
    
    # Get credentials from Redis
    credentials = await redis_client.get(f"session_creds:{session_token}")
    
    if not credentials:
        return HTMLResponse(
            content="<h1>Credentials Unavailable</h1><p>Session may have expired.</p>",
            status_code=500
        )
    
    # Build target URL
    target_url = system.connection_config.get('url')
    
    if not target_url:
        return HTMLResponse(
            content="<h1>System Configuration Error</h1>",
            status_code=500
        )
    
    # Proxy request with injected credentials
    try:
        async with httpx.AsyncClient() as client:
            # Inject credentials (method depends on system type)
            headers = {}
            
            if 'username' in credentials and 'password' in credentials:
                # Basic auth
                auth_str = f"{credentials['username']}:{credentials['password']}"
                auth_bytes = auth_str.encode('utf-8')
                auth_b64 = base64.b64encode(auth_bytes).decode('utf-8')
                headers['Authorization'] = f'Basic {auth_b64}'
            
            elif 'bearer_token' in credentials:
                # Bearer token
                headers['Authorization'] = f"Bearer {credentials['bearer_token']}"
            
            # Make proxied request
            response = await client.get(
                target_url,
                headers=headers,
                follow_redirects=True,
                timeout=30.0
            )
            
            return HTMLResponse(
                content=response.text,
                status_code=response.status_code
            )
            
    except httpx.TimeoutException:
        return HTMLResponse(
            content="<h1>Request Timeout</h1><p>Target system took too long to respond.</p>",
            status_code=504
        )
    except Exception as e:
        return HTMLResponse(
            content=f"<h1>Proxy Error</h1><p>Unable to connect to target system.</p>",
            status_code=500
        )