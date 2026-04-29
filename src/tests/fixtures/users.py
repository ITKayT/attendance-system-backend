"""
Fake user data fixtures for unit testing
Provides various user scenarios and factory functions for test data generation
"""

from datetime import datetime, timedelta
from typing import Generator
import pytest


# ============================================================================
# Raw Test Data - User Dictionaries
# ============================================================================

class UserTestData:
    """Collection of raw test user data"""
    
    # Standard user data
    VALID_USER = {
        "id": 1,
        "username": "john_doe",
        "email": "john@example.com",
        "full_name": "John Doe",
        "password_hash": "$2b$12$abcdefghijklmnopqrstuvwxyz",
        "is_active": True,
        "is_admin": False,
        "role": "employee",
        "department": "Engineering",
        "phone": "+84912345678",
        "avatar_url": "https://example.com/avatars/john_doe.jpg",
        "created_at": datetime.utcnow() - timedelta(days=30),
        "updated_at": datetime.utcnow(),
    }
    
    # Admin user
    ADMIN_USER = {
        "id": 2,
        "username": "admin_user",
        "email": "admin@example.com",
        "full_name": "Admin User",
        "password_hash": "$2b$12$abcdefghijklmnopqrstuvwxyz",
        "is_active": True,
        "is_admin": True,
        "role": "admin",
        "department": "Management",
        "phone": "+84923456789",
        "avatar_url": "https://example.com/avatars/admin_user.jpg",
        "created_at": datetime.utcnow() - timedelta(days=90),
        "updated_at": datetime.utcnow(),
    }
    
    # Manager user
    MANAGER_USER = {
        "id": 3,
        "username": "jane_smith",
        "email": "jane.smith@example.com",
        "full_name": "Jane Smith",
        "password_hash": "$2b$12$abcdefghijklmnopqrstuvwxyz",
        "is_active": True,
        "is_admin": False,
        "role": "manager",
        "department": "Engineering",
        "phone": "+84934567890",
        "avatar_url": "https://example.com/avatars/jane_smith.jpg",
        "created_at": datetime.utcnow() - timedelta(days=60),
        "updated_at": datetime.utcnow(),
    }
    
    # Inactive user
    INACTIVE_USER = {
        "id": 4,
        "username": "inactive_user",
        "email": "inactive@example.com",
        "full_name": "Inactive User",
        "password_hash": "$2b$12$abcdefghijklmnopqrstuvwxyz",
        "is_active": False,
        "is_admin": False,
        "role": "employee",
        "department": "Sales",
        "phone": "+84945678901",
        "avatar_url": None,
        "created_at": datetime.utcnow() - timedelta(days=100),
        "updated_at": datetime.utcnow() - timedelta(days=50),
    }
    
    # Guest user (minimal data)
    GUEST_USER = {
        "id": 5,
        "username": "guest_user",
        "email": "guest@example.com",
        "full_name": "Guest User",
        "password_hash": "$2b$12$abcdefghijklmnopqrstuvwxyz",
        "is_active": True,
        "is_admin": False,
        "role": "guest",
        "department": None,
        "phone": None,
        "avatar_url": None,
        "created_at": datetime.utcnow() - timedelta(days=1),
        "updated_at": datetime.utcnow(),
    }


# ============================================================================
# User Creation/Update Request Data
# ============================================================================

class UserRequestData:
    """User request/registration data for POST/PUT operations"""
    
    VALID_REGISTRATION = {
        "username": "new_user",
        "email": "newuser@example.com",
        "full_name": "New User",
        "password": "SecurePassword123!",
        "phone": "+84956789012",
    }
    
    VALID_UPDATE = {
        "full_name": "Updated Name",
        "phone": "+84956789012",
        "department": "HR",
    }
    
    INVALID_EMAIL = {
        "username": "invalid_email_user",
        "email": "invalid-email",
        "full_name": "Invalid Email User",
        "password": "SecurePassword123!",
    }
    
    WEAK_PASSWORD = {
        "username": "weak_password_user",
        "email": "weak@example.com",
        "full_name": "Weak Password User",
        "password": "123",  # Too weak
    }
    
    MISSING_REQUIRED_FIELDS = {
        "username": "incomplete_user",
        # Missing email, full_name, password
    }
    
    DUPLICATE_USERNAME = {
        "username": "john_doe",  # Already exists
        "email": "another@example.com",
        "full_name": "Another User",
        "password": "SecurePassword123!",
    }
    
    LOGIN_REQUEST = {
        "username": "john_doe",
        "password": "correctpassword",
    }
    
    INVALID_LOGIN = {
        "username": "nonexistent_user",
        "password": "wrongpassword",
    }


# ============================================================================
# User Response Data (for API responses)
# ============================================================================

class UserResponseData:
    """Expected user response data (no password hash)"""
    
    VALID_USER_RESPONSE = {
        "id": 1,
        "username": "john_doe",
        "email": "john@example.com",
        "full_name": "John Doe",
        "is_active": True,
        "is_admin": False,
        "role": "employee",
        "department": "Engineering",
        "phone": "+84912345678",
        "avatar_url": "https://example.com/avatars/john_doe.jpg",
    }
    
    ADMIN_USER_RESPONSE = {
        "id": 2,
        "username": "admin_user",
        "email": "admin@example.com",
        "full_name": "Admin User",
        "is_active": True,
        "is_admin": True,
        "role": "admin",
        "department": "Management",
        "phone": "+84923456789",
        "avatar_url": "https://example.com/avatars/admin_user.jpg",
    }


# ============================================================================
# Factory Functions - Generate Fake Users
# ============================================================================

class UserFactory:
    """Factory for generating fake user data"""
    
    _user_counter = 100
    
    @classmethod
    def create_raw_user(
        cls,
        username: str | None = None,
        email: str | None = None,
        full_name: str | None = None,
        is_active: bool = True,
        is_admin: bool = False,
        role: str = "employee",
        **kwargs
    ) -> dict:
        """
        Generate a fake user with customizable fields
        
        Args:
            username: Username (auto-generated if not provided)
            email: Email (auto-generated if not provided)
            full_name: Full name (auto-generated if not provided)
            is_active: Whether user is active
            is_admin: Whether user is admin
            role: User role
            **kwargs: Additional fields to override
            
        Returns:
            Dictionary with user data
        """
        cls._user_counter += 1
        counter = cls._user_counter
        
        user = {
            "id": counter,
            "username": username or f"user_{counter}",
            "email": email or f"user{counter}@example.com",
            "full_name": full_name or f"User {counter}",
            "password_hash": "$2b$12$abcdefghijklmnopqrstuvwxyz",
            "is_active": is_active,
            "is_admin": is_admin,
            "role": role,
            "department": kwargs.pop("department", "Engineering"),
            "phone": kwargs.pop("phone", f"+8495678901{counter % 10}"),
            "avatar_url": kwargs.pop("avatar_url", None),
            "created_at": datetime.utcnow() - timedelta(days=kwargs.pop("days_ago", 30)),
            "updated_at": datetime.utcnow(),
        }
        
        # Override with any additional kwargs
        user.update(kwargs)
        return user
    
    @classmethod
    def create_multiple_users(cls, count: int = 5, **kwargs) -> list[dict]:
        """
        Generate multiple fake users
        
        Args:
            count: Number of users to generate
            **kwargs: Common fields for all users
            
        Returns:
            List of user dictionaries
        """
        return [cls.create_raw_user(**kwargs) for _ in range(count)]
    
    @classmethod
    def create_admin_user(cls, **kwargs) -> dict:
        """Generate a fake admin user"""
        return cls.create_raw_user(is_admin=True, role="admin", **kwargs)
    
    @classmethod
    def create_manager_user(cls, **kwargs) -> dict:
        """Generate a fake manager user"""
        return cls.create_raw_user(role="manager", **kwargs)
    
    @classmethod
    def create_inactive_user(cls, **kwargs) -> dict:
        """Generate a fake inactive user"""
        return cls.create_raw_user(is_active=False, **kwargs)
    
    @classmethod
    def reset_counter(cls):
        """Reset the user counter for fresh test runs"""
        cls._user_counter = 100


# ============================================================================
# Pytest Fixtures
# ============================================================================

@pytest.fixture
def valid_user():
    """Fixture: Valid user data"""
    return UserTestData.VALID_USER.copy()


@pytest.fixture
def admin_user():
    """Fixture: Admin user data"""
    return UserTestData.ADMIN_USER.copy()


@pytest.fixture
def manager_user():
    """Fixture: Manager user data"""
    return UserTestData.MANAGER_USER.copy()


@pytest.fixture
def inactive_user():
    """Fixture: Inactive user data"""
    return UserTestData.INACTIVE_USER.copy()


@pytest.fixture
def guest_user():
    """Fixture: Guest user data"""
    return UserTestData.GUEST_USER.copy()


@pytest.fixture
def multiple_users():
    """Fixture: Multiple different users"""
    return [
        UserTestData.VALID_USER.copy(),
        UserTestData.ADMIN_USER.copy(),
        UserTestData.MANAGER_USER.copy(),
    ]


@pytest.fixture
def user_registration_data():
    """Fixture: Valid user registration data"""
    return UserRequestData.VALID_REGISTRATION.copy()


@pytest.fixture
def user_update_data():
    """Fixture: Valid user update data"""
    return UserRequestData.VALID_UPDATE.copy()


@pytest.fixture
def invalid_registration_data():
    """Fixture: Invalid registration data (invalid email)"""
    return UserRequestData.INVALID_EMAIL.copy()


@pytest.fixture
def weak_password_data():
    """Fixture: Registration with weak password"""
    return UserRequestData.WEAK_PASSWORD.copy()


@pytest.fixture
def login_credentials():
    """Fixture: Valid login credentials"""
    return UserRequestData.LOGIN_REQUEST.copy()


@pytest.fixture
def invalid_login_credentials():
    """Fixture: Invalid login credentials"""
    return UserRequestData.INVALID_LOGIN.copy()


@pytest.fixture
def user_factory():
    """Fixture: User factory for generating custom fake users"""
    UserFactory.reset_counter()
    return UserFactory


@pytest.fixture(autouse=True)
def reset_user_factory():
    """Auto-use fixture: Reset factory counter before each test"""
    UserFactory.reset_counter()
    yield
    UserFactory.reset_counter()


# ============================================================================
# Batch Fixtures - Pre-generated Users
# ============================================================================

@pytest.fixture
def five_test_users(user_factory):
    """Fixture: 5 generated test users"""
    return user_factory.create_multiple_users(count=5)


@pytest.fixture
def users_with_roles(user_factory):
    """Fixture: Users with different roles"""
    return {
        "admin": user_factory.create_admin_user(full_name="Admin User"),
        "manager": user_factory.create_manager_user(full_name="Manager User"),
        "employee": user_factory.create_raw_user(role="employee", full_name="Employee User"),
        "guest": user_factory.create_raw_user(role="guest", full_name="Guest User"),
        "inactive": user_factory.create_inactive_user(full_name="Inactive User"),
    }


@pytest.fixture
def users_by_department(user_factory):
    """Fixture: Users organized by department"""
    return {
        "Engineering": [
            user_factory.create_raw_user(department="Engineering", full_name="Engineer 1"),
            user_factory.create_raw_user(department="Engineering", full_name="Engineer 2"),
        ],
        "Sales": [
            user_factory.create_raw_user(department="Sales", full_name="Sales 1"),
        ],
        "HR": [
            user_factory.create_raw_user(department="HR", full_name="HR Manager"),
        ],
    }
