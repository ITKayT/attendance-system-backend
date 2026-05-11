"""User service with business logic"""
from typing import Optional, Tuple
from passlib.context import CryptContext
from sqlalchemy.orm import Session

from modules.user.models import User, UserRole
from modules.user.repositories import UserRepository
from modules.user.schemas import UserCreate, UserUpdate
from shared.exceptions.business_errors import BusinessError
from shared.exceptions.auth_errors import AuthInvalidCredentials


# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


class UserService:
    """Service for user business logic"""
    
    def __init__(self, repository: UserRepository):
        self.repository = repository
    
    @staticmethod
    def hash_password(password: str) -> str:
        """Hash password using bcrypt"""
        return pwd_context.hash(password)
    
    @staticmethod
    def verify_password(plain_password: str, hashed_password: str) -> bool:
        """Verify password against hash"""
        return pwd_context.verify(plain_password, hashed_password)
    
    def create_user(self, user_create: UserCreate) -> User:
        """Create a new user"""
        # Check if email already exists
        if self.repository.check_email_exists(user_create.email):
            raise BusinessError(
                message=f"Email {user_create.email} already registered",
                error_code="USER_EMAIL_ALREADY_EXISTS"
            )
        
        # Check if username already exists
        if self.repository.check_username_exists(user_create.username):
            raise BusinessError(
                message=f"Username {user_create.username} already taken",
                error_code="USER_USERNAME_ALREADY_EXISTS"
            )
        
        # Hash password and create user
        hashed_password = self.hash_password(user_create.password)
        user = User(
            email=user_create.email,
            username=user_create.username,
            full_name=user_create.full_name,
            phone_number=user_create.phone_number,
            hashed_password=hashed_password,
            role=UserRole.USER
        )
        
        return self.repository.create(user)
    
    def get_user_by_id(self, user_id: int) -> User:
        """Get user by ID"""
        user = self.repository.get_by_id(user_id)
        if not user:
            raise BusinessError(
                message=f"User with ID {user_id} not found",
                error_code="USER_NOT_FOUND",
                status_code=404
            )
        return user
    
    def get_user_by_email(self, email: str) -> User:
        """Get user by email"""
        user = self.repository.get_by_email(email)
        if not user:
            raise BusinessError(
                message=f"User with email {email} not found",
                error_code="USER_NOT_FOUND",
                status_code=404
            )
        return user
    
    def get_user_by_username(self, username: str) -> User:
        """Get user by username"""
        user = self.repository.get_by_username(username)
        if not user:
            raise BusinessError(
                message=f"User with username {username} not found",
                error_code="USER_NOT_FOUND",
                status_code=404
            )
        return user
    
    def authenticate_user(self, email: str, password: str) -> User:
        """Authenticate user with email and password"""
        user = self.repository.get_by_email(email)
        
        if not user or not self.verify_password(password, user.hashed_password):
            raise AuthInvalidCredentials()
        
        if not user.is_active:
            raise BusinessError(
                message="User account is disabled",
                error_code="USER_INACTIVE",
                status_code=403
            )
        
        # Update last login
        self.repository.update_last_login(user)
        
        return user
    
    def update_user(self, user_id: int, user_update: UserUpdate) -> User:
        """Update user information"""
        user = self.get_user_by_id(user_id)
        
        # Prepare update data
        update_data = user_update.dict(exclude_unset=True)
        
        # Remove None values
        update_data = {k: v for k, v in update_data.items() if v is not None}
        
        return self.repository.update(user, update_data)
    
    def change_password(self, user_id: int, old_password: str, new_password: str) -> User:
        """Change user password"""
        user = self.get_user_by_id(user_id)
        
        # Verify old password
        if not self.verify_password(old_password, user.hashed_password):
            raise AuthInvalidCredentials()
        
        # Hash new password
        hashed_password = self.hash_password(new_password)
        
        return self.repository.update_password(user, hashed_password)
    
    def deactivate_user(self, user_id: int) -> User:
        """Deactivate user account"""
        user = self.get_user_by_id(user_id)
        return self.repository.deactivate(user)
    
    def activate_user(self, user_id: int) -> User:
        """Activate user account"""
        user = self.get_user_by_id(user_id)
        return self.repository.activate(user)
    
    def delete_user(self, user_id: int) -> None:
        """Delete user account"""
        user = self.get_user_by_id(user_id)
        self.repository.delete(user)
    
    def get_all_users(self, skip: int = 0, limit: int = 10, is_active: Optional[bool] = None) -> Tuple[list, int]:
        """Get all users with pagination"""
        users = self.repository.get_all(skip=skip, limit=limit, is_active=is_active)
        total = self.repository.get_count(is_active=is_active)
        return users, total
    
    def get_users_by_role(self, role: UserRole, skip: int = 0, limit: int = 10) -> list:
        """Get users by role"""
        return self.repository.get_by_role(role, skip=skip, limit=limit)
    
    def search_users(self, search_term: str, skip: int = 0, limit: int = 10) -> list:
        """Search users"""
        return self.repository.search(search_term, skip=skip, limit=limit)
    
    def assign_role(self, user_id: int, role: UserRole) -> User:
        """Assign role to user"""
        user = self.get_user_by_id(user_id)
        return self.repository.update(user, {"role": role})