from fastapi import APIRouter, Depends, HTTPException, status, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session
from jose import jwt
from datetime import datetime, timedelta
import httpx
import secrets

from app.core.database import get_db
from app.core.config import settings
from app.models.database import User, Tenant

router = APIRouter()

# Helper: Create internal session token
def create_session_token(user_id: str, tenant_id: str, role: str) -> str:
    """Create internal JWT session token"""
    expire = datetime.utcnow() + timedelta(hours=8)
    payload = {
        'sub': user_id,
        'tenant_id': tenant_id,
        'role': role,
        'exp': expire
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm='HS256')


@router.get("/login")
async def initiate_oidc_login():
    """
    Step 1: Redirect user to OIDC provider for authentication
    Uses the PUBLIC issuer URL because the User's Browser must reach it.
    """
    state = secrets.token_urlsafe(32)
    
    # ✅ FIX: Use OIDC_ISSUER_PUBLIC (Browser -> Keycloak)
    auth_url = (
        f"{settings.OIDC_ISSUER_PUBLIC}/protocol/openid-connect/auth?"
        f"client_id={settings.OIDC_CLIENT_ID}&"
        f"redirect_uri={settings.OIDC_REDIRECT_URI}&"
        f"response_type=code&"
        f"scope={settings.OIDC_SCOPE}&"
        f"state={state}"
    )
    
    return RedirectResponse(url=auth_url)


@router.get("/callback")
async def oidc_callback(code: str, state: str = None, db: Session = Depends(get_db)):
    """
    Step 2: Handle OIDC callback - exchange code for tokens
    Uses the INTERNAL issuer URL because the Python Backend must reach it.
    """
    
    try:
        # ✅ FIX: Use OIDC_ISSUER_INTERNAL (Docker Backend -> Docker Keycloak)
        token_endpoint = f"{settings.OIDC_ISSUER_INTERNAL}/protocol/openid-connect/token"
        
        async with httpx.AsyncClient(verify=False) as client:
            token_response = await client.post(
                token_endpoint,
                data={
                    'grant_type': 'authorization_code',
                    'code': code,
                    'redirect_uri': settings.OIDC_REDIRECT_URI,
                    'client_id': settings.OIDC_CLIENT_ID,
                    'client_secret': settings.OIDC_CLIENT_SECRET
                },
                headers={'Content-Type': 'application/x-www-form-urlencoded'}
            )
            
            if token_response.status_code != 200:
                print(f"Token exchange failed: {token_response.text}")
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail=f"Token exchange failed: {token_response.text}"
                )
            
            tokens = token_response.json()
            id_token = tokens.get('id_token')
            
            if not id_token:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="No ID token received"
                )
        
        # Decode ID token (skip signature verification for dev/mock)
        user_info = jwt.get_unverified_claims(id_token)
        
        email = user_info.get('email')
        name = user_info.get('name', email.split('@')[0])
        idp_user_id = user_info.get('sub')
        
        if not email:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="No email in ID token"
            )
        
        # Find existing user or auto-provision
        user = db.query(User).filter(User.email == email).first()
        
        if not user:
            # Auto-provision user
            tenant = db.query(Tenant).first()
            
            if not tenant:
                # Fallback: Create default tenant if missing
                print("⚠️ No tenant found. Creating default tenant.")
                import uuid
                tenant = Tenant(
                    id=uuid.UUID('00000000-0000-0000-0000-000000000001'),
                    name='PropertyPro Realty',
                    is_active=True
                )
                db.add(tenant)
                db.commit()
            
            user = User(
                tenant_id=tenant.id,
                email=email,
                name=name,
                idp_user_id=idp_user_id,
                role='user',
                department='General',
                is_active=True
            )
            db.add(user)
            db.commit()
            db.refresh(user)
            print(f"✅ Auto-provisioned user: {email}")
        
        # Verify user is active
        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="User account is inactive"
            )
        
        # Create internal session token
        session_token = create_session_token(
            str(user.id),
            str(user.tenant_id),
            user.role
        )
        
        # Redirect to frontend with token
        return RedirectResponse(
            url=f"http://localhost:3000/auth/success?token={session_token}",
            status_code=302
        )
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"Callback error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Authentication failed: {str(e)}"
        )

@router.get("/me")
async def get_current_user(request: Request, db: Session = Depends(get_db)):
    """Get current authenticated user from session token"""
    
    auth_header = request.headers.get('Authorization')
    
    if not auth_header or not auth_header.startswith('Bearer '):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated"
        )
    
    token = auth_header.split(' ')[1]
    
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=['HS256'])
        user_id = payload.get('sub')
        
        user = db.query(User).filter(User.id == user_id).first()
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        return {
            "id": str(user.id),
            "email": user.email,
            "name": user.name,
            "role": user.role,
            "department": user.department
        }
        
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token expired"
        )
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token"
        )