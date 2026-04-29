"""
Pytest configuration and shared fixtures for all tests
"""

# Import all fixtures from the fixtures modules
from tests.fixtures.users import (
    valid_user,
    admin_user,
    manager_user,
    inactive_user,
    guest_user,
    multiple_users,
    user_registration_data,
    user_update_data,
    invalid_registration_data,
    weak_password_data,
    login_credentials,
    invalid_login_credentials,
    user_factory,
    reset_user_factory,
    five_test_users,
    users_with_roles,
    users_by_department,
)

__all__ = [
    "valid_user",
    "admin_user",
    "manager_user",
    "inactive_user",
    "guest_user",
    "multiple_users",
    "user_registration_data",
    "user_update_data",
    "invalid_registration_data",
    "weak_password_data",
    "login_credentials",
    "invalid_login_credentials",
    "user_factory",
    "reset_user_factory",
    "five_test_users",
    "users_with_roles",
    "users_by_department",
]
