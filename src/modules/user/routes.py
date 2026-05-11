"""User API routes"""
from typing import Optional
from fastapi import APIRouter, Depends, status, Query
from sqlalchemy.orm import Session

from modules.user.services import UserService
from modules.user.dependencies import get_user_service
from modules.user.schemas import (
    UserCreate, UserUpdate, UserResponse, UserListResponse,
    UserChangePassword, UserDetailResponse
)
from shared.responses.success import success_response
from shared.responses.error import error_response
from shared.database.session import get_db_session


router = APIRouter(prefix="/api/v1/users", tags=["users"])


@router.post(
    "/",
    status_code=status.HTTP_201_CREATED,
    response_model=UserResponse,
    summary="Create a new user",
    responses={
        400: {"description": "Email or username already exists"},
    }
)
async def create_user(
    user_create: UserCreate,
    service: UserService = Depends(get_user_service)
):
    """Create a new user account"""
    user = service.create_user(user_create)
    return user


@router.get(
    "/",
    response_model=dict,
    summary="List all users",
    responses={
        200: {"description": "List of users with pagination"}
    }
)
async def list_users(
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    is_active: Optional[bool] = Query(None),
    service: UserService = Depends(get_user_service)
):
    """Get paginated list of users"""
    users, total = service.get_all_users(skip=skip, limit=limit, is_active=is_active)
    return success_response(
        data={
            "users": [UserListResponse.from_orm(u) for u in users],
            "total": total,
            "skip": skip,
            "limit": limit
        },
        message="Users retrieved successfully"
    )


@router.get(
    "/{user_id}",
    response_model=UserDetailResponse,
    summary="Get user by ID",
    responses={
        404: {"description": "User not found"}
    }
)
async def get_user(
    user_id: int,
    service: UserService = Depends(get_user_service)
):
    """Get detailed information about a specific user"""
    user = service.get_user_by_id(user_id)
    return user


@router.put(
    "/{user_id}",
    response_model=UserResponse,
    summary="Update user information",
    responses={
        404: {"description": "User not found"}
    }
)
async def update_user(
    user_id: int,
    user_update: UserUpdate,
    service: UserService = Depends(get_user_service)
):
    """Update user information"""
    user = service.update_user(user_id, user_update)
    return user


@router.post(
    "/{user_id}/change-password",
    response_model=dict,
    summary="Change user password",
    responses={
        401: {"description": "Invalid old password"},
        404: {"description": "User not found"}
    }
)
async def change_password(
    user_id: int,
    password_data: UserChangePassword,
    service: UserService = Depends(get_user_service)
):
    """Change user password"""
    service.change_password(
        user_id,
        password_data.old_password,
        password_data.new_password
    )
    return success_response(message="Password changed successfully")


@router.post(
    "/{user_id}/deactivate",
    response_model=dict,
    summary="Deactivate user account",
    responses={
        404: {"description": "User not found"}
    }
)
async def deactivate_user(
    user_id: int,
    service: UserService = Depends(get_user_service)
):
    """Deactivate user account"""
    service.deactivate_user(user_id)
    return success_response(message="User deactivated successfully")


@router.post(
    "/{user_id}/activate",
    response_model=dict,
    summary="Activate user account",
    responses={
        404: {"description": "User not found"}
    }
)
async def activate_user(
    user_id: int,
    service: UserService = Depends(get_user_service)
):
    """Activate user account"""
    service.activate_user(user_id)
    return success_response(message="User activated successfully")


@router.delete(
    "/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete user account",
    responses={
        404: {"description": "User not found"}
    }
)
async def delete_user(
    user_id: int,
    service: UserService = Depends(get_user_service)
):
    """Delete user account"""
    service.delete_user(user_id)


@router.get(
    "/search/query",
    response_model=dict,
    summary="Search users",
)
async def search_users(
    q: str = Query(..., min_length=1),
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    service: UserService = Depends(get_user_service)
):
    """Search users by email, username, or full name"""
    users = service.search_users(q, skip=skip, limit=limit)
    return success_response(
        data=[UserListResponse.from_orm(u) for u in users],
        message="Search completed successfully"
    )