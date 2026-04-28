import secrets
from datetime import datetime, timedelta
from typing import Optional


class AuthService:
    
    DEFAULT_USERNAME = "admin"
    DEFAULT_PASSWORD = "123456"
    
    tokens = {}
    
    @classmethod
    def authenticate(cls, username: str, password: str) -> Optional[str]:
        if username == cls.DEFAULT_USERNAME and password == cls.DEFAULT_PASSWORD:
            # Generate a simple token
            token = secrets.token_urlsafe(32)
            # Store token with timestamp
            cls.tokens[token] = {
                "username": username,
                "created_at": datetime.now(),
                "expires_at": datetime.now() + timedelta(minutes=60)
            }
            return token
        return None
    
    @classmethod
    def verify_token(cls, token: str) -> Optional[str]:
        if token not in cls.tokens:
            return None
        
        token_data = cls.tokens[token]
        if datetime.now() > token_data["expires_at"]:
            del cls.tokens[token]
            return None
        
        return token_data["username"]
    
    @classmethod
    def logout(cls, token: str) -> bool:
        if token in cls.tokens:
            del cls.tokens[token]
            return True
        return False