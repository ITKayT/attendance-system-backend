"""Error response wrappers"""
from typing import Any, Optional, Dict
from datetime import datetime


def error_response(
    message: str,
    error_code: Optional[str] = None,
    status_code: int = 400,
    details: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Generate an error response
    
    Args:
        message: Error message
        error_code: Custom error code
        status_code: HTTP status code
        details: Additional error details
    
    Returns:
        Dictionary with error response structure
    """
    response = {
        "success": False,
        "message": message,
        "status_code": status_code,
        "timestamp": datetime.utcnow().isoformat(),
    }
    
    if error_code:
        response["error_code"] = error_code
    
    if details:
        response["details"] = details
    
    return response