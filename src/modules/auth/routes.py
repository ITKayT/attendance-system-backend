from fastapi import APIRouter, Header
from typing import Optional

from .schemas import LoginRequest, LoginResponse
from .services import AuthService
from shared.exceptions import (
    AuthHeaderInvalidFormat,
    AuthHeaderMissing,
    AuthInvalidCredentials,
    AuthInvalidToken,
)

router = APIRouter(prefix="/auth", tags=["auth"])

@router.post("/login", response_model=LoginResponse)
async def login(credentials: LoginRequest) -> LoginResponse:
    token = AuthService.authenticate(credentials.username, credentials.password)
    
    if not token:
        raise AuthInvalidCredentials()
    
    return LoginResponse(
        success=True,
        message="Login successful",
        token=token
    )

@router.post("/logout")
async def logout(authorization: Optional[str] = Header(None)) -> dict:
    if not authorization:
        raise AuthHeaderMissing()
    
    try:
        token = authorization.split(" ")[1]
    except IndexError:
        raise AuthHeaderInvalidFormat()
    
    if AuthService.logout(token):
        return {"success": True, "message": "Logout successful"}
    
    raise AuthInvalidToken()


@router.get("/verify")
async def verify_token(authorization: Optional[str] = Header(None)) -> dict:
    if not authorization:
        raise AuthHeaderMissing()
    
    try:
        token = authorization.split(" ")[1]
    except IndexError:
        raise AuthHeaderInvalidFormat()
    
    username = AuthService.verify_token(token)
    if not username:
        raise AuthInvalidToken()
    
    return {"success": True, "username": username}