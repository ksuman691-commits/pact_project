from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from app.core.database import get_db
from app.models.models import User, Pact, Verification, PactStatus
from app.schemas.schemas import VerificationCreate, VerificationResponse, VerificationAnswer
from app.services.user_service import VerificationService
from app.api.auth import get_current_user

router = APIRouter(prefix="/api/verifications", tags=["Verification"])


@router.post("/{pact_id}", response_model=VerificationResponse)
def create_verification(
    pact_id: int,
    verification: VerificationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Create a verification for a pact."""
    pact = db.query(Pact).filter(Pact.id == pact_id).first()
    if not pact:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Pact not found"
        )
    
    if pact.status != PactStatus.COMPLETED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Pact must be completed before verification"
        )
    
    # Build answers dictionary
    answers = {}
    for answer in verification.answers:
        answers[f"q{answer.question[-1]}"] = answer.answer
        answers[f"q{answer.question[-1]}_reason"] = answer.reason
    
    # Create verification
    verification_record = VerificationService.create_verification(
        db, pact_id, current_user.id, answers
    )
    
    # Check if all approvers have verified
    total_verifications = len(pact.verifications)
    if total_verifications >= pact.required_approvers:
        # Calculate final approval percentage
        approval_percentage = VerificationService.get_pact_approval_percentage(db, pact_id)
        if approval_percentage >= 75:  # 75% approval threshold
            pact.status = PactStatus.COMPLETED
            db.commit()
    
    return verification_record


@router.get("/{pact_id}", response_model=List[VerificationResponse])
def get_pact_verifications(
    pact_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get all verifications for a pact."""
    pact = db.query(Pact).filter(Pact.id == pact_id).first()
    if not pact:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Pact not found"
        )
    
    verifications = db.query(Verification).filter(
        Verification.pact_id == pact_id
    ).all()
    
    return verifications


@router.get("/{pact_id}/stats")
def get_verification_stats(
    pact_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get verification statistics for a pact."""
    pact = db.query(Pact).filter(Pact.id == pact_id).first()
    if not pact:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Pact not found"
        )
    
    verifications = db.query(Verification).filter(
        Verification.pact_id == pact_id
    ).all()
    
    total = len(verifications)
    if total == 0:
        return {
            "total_verifications": 0,
            "approval_percentage": 0,
            "average_confidence": 0
        }
    
    approved = sum(1 for v in verifications if v.q1_answer == "yes" and v.q2_answer == "authentic")
    average_confidence = sum(v.confidence_score for v in verifications) / total
    
    return {
        "total_verifications": total,
        "approved": approved,
        "approval_percentage": (approved / total) * 100,
        "average_confidence": average_confidence
    }
