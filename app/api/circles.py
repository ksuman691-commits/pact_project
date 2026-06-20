from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload
from typing import List
from app.core.database import get_db
from app.models.models import User, Circle, circle_members
from app.schemas.schemas import CircleCreate, CircleResponse, CircleDetailResponse, UserResponse
from app.api.auth import get_current_user

router = APIRouter(prefix="/api/circles", tags=["Circles"])


@router.post("", response_model=CircleResponse)
def create_circle(
    circle: CircleCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Create a new circle."""
    new_circle = Circle(
        name=circle.name,
        description=circle.description,
        owner_id=current_user.id,
        is_public=circle.is_public
    )
    new_circle.members.append(current_user)
    db.add(new_circle)
    db.commit()
    db.refresh(new_circle)
    return new_circle


@router.get("", response_model=List[CircleDetailResponse])
def list_circles(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """List all circles."""
    circles = db.query(Circle).options(joinedload(Circle.members)).all()
    return circles


@router.get("/{circle_id}", response_model=CircleDetailResponse)
def get_circle(
    circle_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get circle details."""
    circle = db.query(Circle).filter(Circle.id == circle_id).first()
    if not circle:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Circle not found"
        )
    return circle


@router.post("/{circle_id}/join")
def join_circle(
    circle_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Join a circle."""
    circle = db.query(Circle).filter(Circle.id == circle_id).first()
    if not circle:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Circle not found"
        )

    if not circle.is_public:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This circle is private. Send a join request instead."
        )
    
    if current_user not in circle.members:
        circle.members.append(current_user)
        db.commit()
    
    return {"message": "Successfully joined circle"}


@router.post("/{circle_id}/leave")
def leave_circle(
    circle_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Leave a circle."""
    circle = db.query(Circle).filter(Circle.id == circle_id).first()
    if not circle:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Circle not found"
        )
    
    if current_user in circle.members:
        circle.members.remove(current_user)
        db.commit()
    
    return {"message": "Successfully left circle"}
