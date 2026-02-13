import redis.asyncio as redis
from typing import Optional, Any
import json
from app.core.config import settings


class RedisClient:
    """Redis client for session state and locks"""
    
    def __init__(self):
        self.client: Optional[redis.Redis] = None
    
    async def connect(self):
        """Initialize Redis connection"""
        self.client = await redis.from_url(
            settings.REDIS_URL,
            encoding="utf-8",
            decode_responses=True
        )
    
    async def disconnect(self):
        """Close Redis connection"""
        if self.client:
            await self.client.close()
    
    async def set(
        self, 
        key: str, 
        value: Any, 
        ttl: Optional[int] = None
    ) -> bool:
        """Set a key-value pair with optional TTL"""
        if isinstance(value, (dict, list)):
            value = json.dumps(value)
        
        if ttl:
            return await self.client.setex(key, ttl, value)
        return await self.client.set(key, value)
    
    async def get(self, key: str) -> Optional[str]:
        """Get value by key"""
        value = await self.client.get(key)
        if value:
            try:
                return json.loads(value)
            except (json.JSONDecodeError, TypeError):
                return value
        return None
    
    async def delete(self, key: str) -> bool:
        """Delete a key"""
        return await self.client.delete(key) > 0
    
    async def exists(self, key: str) -> bool:
        """Check if key exists"""
        return await self.client.exists(key) > 0
    
    async def acquire_lock(
        self, 
        lock_name: str, 
        timeout: int = None
    ) -> bool:
        """Acquire a distributed lock"""
        timeout = timeout or settings.REDIS_LOCK_TIMEOUT
        return await self.client.set(
            f"lock:{lock_name}", 
            "1", 
            nx=True, 
            ex=timeout
        )
    
    async def release_lock(self, lock_name: str) -> bool:
        """Release a distributed lock"""
        return await self.delete(f"lock:{lock_name}")
    
    async def get_session(self, session_token: str) -> Optional[dict]:
        """Get active session data"""
        return await self.get(f"session:{session_token}")
    
    async def set_session(
        self, 
        session_token: str, 
        session_data: dict
    ) -> bool:
        """Store session data with TTL"""
        return await self.set(
            f"session:{session_token}",
            session_data,
            ttl=settings.REDIS_SESSION_TTL
        )
    
    async def delete_session(self, session_token: str) -> bool:
        """Delete session data"""
        return await self.delete(f"session:{session_token}")
    
    async def set_user_active_status(
        self, 
        user_id: str, 
        is_active: bool
    ) -> bool:
        """Cache user active status"""
        return await self.set(
            f"user:active:{user_id}",
            "1" if is_active else "0",
            ttl=60  # 60 second cache
        )
    
    async def get_user_active_status(self, user_id: str) -> Optional[bool]:
        """Get cached user active status"""
        value = await self.get(f"user:active:{user_id}")
        if value is None:
            return None
        return value == "1"


# Global Redis client instance
redis_client = RedisClient()