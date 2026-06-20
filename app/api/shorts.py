from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import desc
from typing import List
from app.core.database import get_db
from app.models.models import User, Short, ShortReaction, Pact
from app.schemas.schemas import ShortResponse, ShortDetailResponse, ShortReactionCreate
from app.api.auth import get_current_user

router = APIRouter(prefix="/api/shorts", tags=["Shorts Feed"])


@router.get("/feed", response_model=List[ShortDetailResponse])
def get_shorts_feed(
    skip: int = 0,
    limit: int = 20,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get shorts feed with pagination."""
    shorts = db.query(Short).order_by(
        desc(Short.confidence_score),
        desc(Short.created_at)
    ).offset(skip).limit(limit).all()
    
    return shorts


@router.post("/{short_id}/react")
def react_to_short(
    short_id: int,
    reaction: ShortReactionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """React to a short (support/challenge)."""
    short = db.query(Short).filter(Short.id == short_id).first()
    if not short:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Short not found"
        )
    
    # Check if user already reacted
    existing_reaction = db.query(ShortReaction).filter(
        ShortReaction.short_id == short_id,
        ShortReaction.user_id == current_user.id
    ).first()
    
    if existing_reaction:
        existing_reaction.reaction_type = reaction.reaction_type
    else:
        new_reaction = ShortReaction(
            short_id=short_id,
            user_id=current_user.id,
            reaction_type=reaction.reaction_type
        )
        db.add(new_reaction)
    
    # Update short counters
    support_count = db.query(ShortReaction).filter(
        ShortReaction.short_id == short_id,
        ShortReaction.reaction_type == "support"
    ).count()
    
    challenge_count = db.query(ShortReaction).filter(
        ShortReaction.short_id == short_id,
        ShortReaction.reaction_type == "challenge"
    ).count()
    
    short.support_count = support_count
    short.challenge_count = challenge_count
    
    # Calculate confidence score
    total_reactions = support_count + challenge_count
    if total_reactions > 0:
        short.confidence_score = (support_count / total_reactions) * 100
    
    db.commit()
    
    return {
        "message": "Reaction recorded",
        "support_count": short.support_count,
        "challenge_count": short.challenge_count,
        "confidence_score": short.confidence_score
    }


@router.post("/{short_id}/view")
def record_view(
    short_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Record a view on a short."""
    short = db.query(Short).filter(Short.id == short_id).first()
    if not short:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Short not found"
        )
    
    short.view_count += 1
    db.commit()
    
    return {"view_count": short.view_count}


@router.get("/{short_id}", response_model=ShortDetailResponse)
def get_short(
    short_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get short details."""
    short = db.query(Short).filter(Short.id == short_id).first()
    if not short:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Short not found"
        )
    
    return short
