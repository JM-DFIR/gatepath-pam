from typing import Optional, Dict, Any
from app.core.config import settings


class VaultClient:
    """Mock Vault client for development"""
    
    def __init__(self):
        self._credentials = {}
    
    def is_authenticated(self) -> bool:
        return True
    
    def store_credential(self, path: str, credential_data: Dict[str, Any]) -> bool:
        self._credentials[path] = credential_data
        return True
    
    def get_credential(self, path: str) -> Optional[Dict[str, Any]]:
        if path not in self._credentials:
            return {'username': 'admin', 'password': 'password'}
        return self._credentials.get(path)
    
    def delete_credential(self, path: str) -> bool:
        if path in self._credentials:
            del self._credentials[path]
        return True
    
    def rotate_credential(self, path: str, new_credential_data: Dict[str, Any]) -> bool:
        return self.store_credential(path, new_credential_data)
    
    def list_credentials(self, prefix: str = "") -> list[str]:
        return [k for k in self._credentials.keys() if k.startswith(prefix)]


vault_client = VaultClient()
