"""Success response wrappers"""
from typing import Any, Optional, Dict
from datetime import datetime


def success_response(
    data: Any = None,
    message: str = "Success",
    status_code: int = 200,
) -> Dict[str, Any]:
    """
    Generate a success response
    
    Args:
        data: Response data
        message: Success message
        status_code: HTTP status code
    
    Returns:
        Dictionary with success response structure
    """
    return {
        "success": True,
        "message": message,
        "data": data,
        "timestamp": datetime.utcnow().isoformat(),
        "status_code": status_code,
    }


def paginated_response(
    data: list,
    total: int,
    skip: int = 0,
    limit: int = 10,
    message: str = "Success",
) -> Dict[str, Any]:
    """
    Generate a paginated success response
    
    Args:
        data: List of items
        total: Total count
        skip: Offset
        limit: Limit
        message: Success message
    
    Returns:
        Dictionary with paginated response structure
    """
    return {
        "success": True,
        "message": message,
        "data": data,
        "pagination": {
            "total": total,
            "skip": skip,
            "limit": limit,
            "has_more": (skip + limit) < total,
        },
        "timestamp": datetime.utcnow().isoformat(),
    }