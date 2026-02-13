from typing import Optional
from datetime import datetime, timedelta
from authlib.integrations.httpx_client import AsyncOAuth2Client
from authlib.jose import jwt
from authlib.jose.errors import JoseError
import httpx
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.redis_client import redis_client
from app.models.database import User, Tenant
from app.schemas.schemas import UserInfo


class IdentityService:
    """Handles OIDC integration and identity resolution"""
    
    def __init__(self):
        self.issuer = settings.OIDC_ISSUER
        self.client_id = settings.OIDC_CLIENT_ID
        self.client_secret = settings.OIDC_CLIENT_SECRET
        self.redirect_uri = settings.OIDC_REDIRECT_URI
        self._discovery_cache: Optional[dict] = None
    
    async def get_discovery_document(self) -> dict:
        """Fetch OIDC discovery document (cached)"""
        if self._discovery_cache:
            return self._discovery_cache
        
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.issuer}/.well-known/openid-configuration"
            )
            response.raise_for_status()
            self._discovery_cache = response.json()
            return self._discovery_cache
    
    async def get_authorization_url(self) -> tuple[str, str]:
        """
        Generate OIDC authorization URL
        
        Returns:
            (authorization_url, state)
        """
        discovery = await self.get_discovery_document()
        
        client = AsyncOAuth2Client(
            client_id=self.client_id,
            client_secret=self.client_secret,
            redirect_uri=self.redirect_uri
        )
        
        authorization_url, state = client.create_authorization_url(
            discovery['authorization_endpoint'],
            scope=settings.OIDC_SCOPE
        )
        
        return authorization_url, state
    
    async def exchange_code_for_token(self, code: str) -> dict:
        """
        Exchange authorization code for access token
        
        Args:
            code: Authorization code from OIDC callback
            
        Returns:
            Token response with access_token, id_token
        """
        discovery = await self.get_discovery_document()
        
        client = AsyncOAuth2Client(
            client_id=self.client_id,
            client_secret=self.client_secret,
            redirect_uri=self.redirect_uri
        )
        
        token = await client.fetch_token(
            discovery['token_endpoint'],
            grant_type='authorization_code',
            code=code
        )
        
        return token
    
    async def validate_token(self, access_token: str) -> Optional[dict]:
        """
        Validate access token and extract claims
        
        Args:
            access_token: JWT access token
            
        Returns:
            Token claims or None if invalid
        """
        try:
            discovery = await self.get_discovery_document()
            
            # Fetch JWKS for signature verification
            async with httpx.AsyncClient() as client:
                jwks_response = await client.get(discovery['jwks_uri'])
                jwks = jwks_response.json()
            
            # Decode and validate token
            claims = jwt.decode(
                access_token,
                jwks,
                claims_options={
                    'iss': {'essential': True, 'value': self.issuer},
                    'aud': {'essential': True, 'value': self.client_id}
                }
            )
            
            return claims
        except JoseError:
            return None
    
    async def get_user_info(self, access_token: str) -> Optional[UserInfo]:
        """
        Fetch user info from OIDC provider
        
        Args:
            access_token: Valid access token
            
        Returns:
            UserInfo object or None
        """
        discovery = await self.get_discovery_document()
        
        async with httpx.AsyncClient() as client:
            response = await client.get(
                discovery['userinfo_endpoint'],
                headers={'Authorization': f'Bearer {access_token}'}
            )
            
            if response.status_code != 200:
                return None
            
            user_data = response.json()
            
            return UserInfo(
                sub=user_data.get('sub'),
                email=user_data.get('email'),
                name=user_data.get('name'),
                role=user_data.get('role'),
                department=user_data.get('department'),
                tenant_id=user_data.get('tenant_id')
            )
    
    async def resolve_or_create_user(
        self, 
        db: Session, 
        user_info: UserInfo
    ) -> User:
        """
        Resolve user from database or create if not exists
        
        Args:
            db: Database session
            user_info: User info from OIDC
            
        Returns:
            User object
        """
        # Check if user exists
        user = db.query(User).filter(
            User.idp_user_id == user_info.sub
        ).first()
        
        if user:
            # Update user attributes from IdP
            user.email = user_info.email
            user.name = user_info.name
            user.role = user_info.role
            user.department = user_info.department
            user.last_synced_at = datetime.utcnow()
            db.commit()
            db.refresh(user)
            return user
        
        # Get or create tenant
        tenant = db.query(Tenant).filter(
            Tenant.id == user_info.tenant_id
        ).first()
        
        if not tenant:
            raise ValueError(f"Tenant {user_info.tenant_id} not found")
        
        # Create new user
        new_user = User(
            tenant_id=tenant.id,
            idp_user_id=user_info.sub,
            email=user_info.email,
            name=user_info.name,
            role=user_info.role,
            department=user_info.department,
            is_active=True,
            last_synced_at=datetime.utcnow()
        )
        
        db.add(new_user)
        db.commit()
        db.refresh(new_user)
        
        return new_user
    
    async def check_user_active_status(
        self, 
        db: Session, 
        user_id: str
    ) -> bool:
        """
        Check if user is active (with Redis caching)
        
        Args:
            db: Database session
            user_id: User UUID
            
        Returns:
            True if active, False otherwise
        """
        # Check Redis cache first
        cached_status = await redis_client.get_user_active_status(user_id)
        if cached_status is not None:
            return cached_status
        
        # Fetch from database
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            return False
        
        # Cache the result
        await redis_client.set_user_active_status(
            str(user.id), 
            user.is_active
        )
        
        return user.is_active
    
    async def revoke_user_access(self, db: Session, user_id: str):
        """
        Immediately revoke all active sessions for a user
        
        Args:
            db: Database session
            user_id: User UUID
        """
        from app.services.session import session_service
        
        # Mark user as inactive
        user = db.query(User).filter(User.id == user_id).first()
        if user:
            user.is_active = False
            db.commit()
        
        # Invalidate Redis cache
        await redis_client.set_user_active_status(user_id, False)
        
        # Terminate all active sessions
        await session_service.terminate_user_sessions(
            db, 
            user_id, 
            reason="user_deactivated"
        )


# Global identity service instance
identity_service = IdentityService()