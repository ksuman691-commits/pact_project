"""
Authentication API Endpoints
Handles user registration, login, and profile management
"""

from fastapi import APIRouter, Depends, HTTPException, status, Header
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import decode_token, create_access_token
from app.schemas.schemas import UserCreate, UserLogin, Token, UserResponse
from app.services.user_service import UserService
from typing import Optional

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


def get_current_user(
    db: Session = Depends(get_db), 
    authorization: Optional[str] = Header(None)
):
    """
    Get current user from JWT token in Authorization header.
    Header format: Authorization: Bearer <token>
    """
    if not authorization:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authorization header missing"
        )
    
    # Extract token from "Bearer <token>"
    try:
        scheme, token = authorization.split()
        if scheme.lower() != "bearer":
            raise ValueError("Invalid authentication scheme")
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authorization header format. Expected: Bearer <token>"
        )
    
    # Decode token
    payload = decode_token(token)
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token"
        )
    
    # Get user from database
    user_id: int = payload.get("sub")
    user = UserService.get_user_by_id(db, user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found"
        )
    
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account is inactive"
        )
    
    return user


@router.post("/register", response_model=Token)
def register(user: UserCreate, db: Session = Depends(get_db)):
    """
    Register a new user.
    Returns JWT token for immediate authentication.
    
    Request body:
    {
        "username": "john_doe",
        "email": "john@example.com",
        "full_name": "John Doe",
        "password": "secure_password"
    }
    
    Response:
    {
        "access_token": "eyJhbGciOiJIUzI1NiIs...",
        "token_type": "bearer",
        "user": {
            "id": 1,
            "user_uuid": "550e8400-e29b-41d4-a716-446655440000",
            "username": "john_doe",
            "email": "john@example.com",
            "full_name": "John Doe",
            "reputation_score": 0.0,
            "created_at": "2026-05-25T10:30:00",
            "is_active": true
        }
    }
    """
    
    # Check if email already exists
    existing_user = UserService.get_user_by_email(db, user.email)
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    
    # Check if username already exists
    existing_username = UserService.get_user_by_username(db, user.username)
    if existing_username:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already taken"
        )
    
    # Create new user
    new_user = UserService.create_user(
        db,
        username=user.username,
        email=user.email,
        full_name=user.full_name,
        password=user.password
    )
    
    # Generate JWT token for immediate login
    access_token = create_access_token(data={"sub": new_user.id})
    
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": new_user
    }


@router.post("/login", response_model=Token)
def login(credentials: UserLogin, db: Session = Depends(get_db)):
    """
    Login with email and password.
    Returns JWT token for authentication.
    
    Request body:
    {
        "email": "john@example.com",
        "password": "secure_password"
    }
    
    Response:
    {
        "access_token": "eyJhbGciOiJIUzI1NiIs...",
        "token_type": "bearer",
        "user": {
            "id": 1,
            "user_uuid": "550e8400-e29b-41d4-a716-446655440000",
            "username": "john_doe",
            "email": "john@example.com",
            "full_name": "John Doe",
            "reputation_score": 0.0,
            "created_at": "2026-05-25T10:30:00",
            "is_active": true
        }
    }
    """
    
    # Authenticate user
    user = UserService.authenticate_user(db, credentials.email, credentials.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )
    
    # Check if account is active
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account is inactive"
        )
    
    # Generate JWT token
    access_token = create_access_token(data={"sub": user.id})
    
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": user
    }


@router.get("/me", response_model=UserResponse)
def get_current_user_profile(current_user = Depends(get_current_user)):
    """
    Get current authenticated user profile.
    Requires: Authorization Bearer token
    
    Response:
    {
        "id": 1,
        "user_uuid": "550e8400-e29b-41d4-a716-446655440000",
        "username": "john_doe",
        "email": "john@example.com",
        "full_name": "John Doe",
        "reputation_score": 0.0,
        "created_at": "2026-05-25T10:30:00",
        "is_active": true
    }
    """
    return current_user


@router.get("/verify", status_code=status.HTTP_200_OK)
def verify_token(current_user = Depends(get_current_user)):
    """
    Verify if token is valid.
    Returns user info if valid.
    """
    return {
        "valid": True,
        "user": current_user
    }


@router.post("/logout", status_code=status.HTTP_200_OK)
def logout(current_user = Depends(get_current_user)):
    """
    Logout endpoint (for frontend reference).
    Frontend should delete the token from localStorage.
    Backend doesn't maintain sessions - stateless JWT authentication.
    """
    return {
        "message": "Logged out successfully. Please delete the token from client.",
        "instruction": "Remove access_token from localStorage"
    }
