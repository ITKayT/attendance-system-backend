"""Pydantic schemas for authentication"""
from pydantic import BaseModel


class LoginRequest(BaseModel):
    """Schema for login request"""
    username: str
    password: str


class LoginResponse(BaseModel):
    """Schema for login response"""
    success: bool
    message: str
    token: str | None = None


class TokenData(BaseModel):
    """Schema for token data"""
    username: str