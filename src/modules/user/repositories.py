"""User repository for database operations"""
from typing import Optional, List
from sqlalchemy.orm import Session
from sqlalchemy import and_

from modules.user.models import User, UserRole
from shared.exceptions.business_errors import BusinessError


class UserRepository:
    """Repository for user database operations"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def create(self, user: User) -> User:
        """Create a new user"""
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user
    
    def get_by_id(self, user_id: int) -> Optional[User]:
        """Get user by ID"""
        return self.db.query(User).filter(User.id == user_id).first()
    
    def get_by_email(self, email: str) -> Optional[User]:
        """Get user by email"""
        return self.db.query(User).filter(User.email == email).first()
    
    def get_by_username(self, username: str) -> Optional[User]:
        """Get user by username"""
        return self.db.query(User).filter(User.username == username).first()
    
    def get_all(self, skip: int = 0, limit: int = 10, is_active: Optional[bool] = None) -> List[User]:
        """Get all users with pagination and optional filtering"""
        query = self.db.query(User)
        
        if is_active is not None:
            query = query.filter(User.is_active == is_active)
        
        return query.offset(skip).limit(limit).all()
    
    def get_count(self, is_active: Optional[bool] = None) -> int:
        """Get total count of users"""
        query = self.db.query(User)
        
        if is_active is not None:
            query = query.filter(User.is_active == is_active)
        
        return query.count()
    
    def update(self, user: User, update_data: dict) -> User:
        """Update user information"""
        for field, value in update_data.items():
            if value is not None:
                setattr(user, field, value)
        
        self.db.commit()
        self.db.refresh(user)
        return user
    
    def update_password(self, user: User, hashed_password: str) -> User:
        """Update user password"""
        user.hashed_password = hashed_password
        self.db.commit()
        self.db.refresh(user)
        return user
    
    def update_last_login(self, user: User) -> User:
        """Update user last login timestamp"""
        from datetime import datetime
        user.last_login = datetime.utcnow()
        self.db.commit()
        self.db.refresh(user)
        return user
    
    def deactivate(self, user: User) -> User:
        """Deactivate user"""
        user.is_active = False
        self.db.commit()
        self.db.refresh(user)
        return user
    
    def activate(self, user: User) -> User:
        """Activate user"""
        user.is_active = True
        self.db.commit()
        self.db.refresh(user)
        return user
    
    def delete(self, user: User) -> None:
        """Delete user"""
        self.db.delete(user)
        self.db.commit()
    
    def check_email_exists(self, email: str, exclude_user_id: Optional[int] = None) -> bool:
        """Check if email already exists"""
        query = self.db.query(User).filter(User.email == email)
        
        if exclude_user_id:
            query = query.filter(User.id != exclude_user_id)
        
        return query.first() is not None
    
    def check_username_exists(self, username: str, exclude_user_id: Optional[int] = None) -> bool:
        """Check if username already exists"""
        query = self.db.query(User).filter(User.username == username)
        
        if exclude_user_id:
            query = query.filter(User.id != exclude_user_id)
        
        return query.first() is not None
    
    def get_by_role(self, role: UserRole, skip: int = 0, limit: int = 10) -> List[User]:
        """Get users by role"""
        return self.db.query(User).filter(
            User.role == role
        ).offset(skip).limit(limit).all()
    
    def search(self, search_term: str, skip: int = 0, limit: int = 10) -> List[User]:
        """Search users by email, username, or full_name"""
        return self.db.query(User).filter(
            (User.email.ilike(f"%{search_term}%")) |
            (User.username.ilike(f"%{search_term}%")) |
            (User.full_name.ilike(f"%{search_term}%"))
        ).offset(skip).limit(limit).all()