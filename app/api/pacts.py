from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import func
from typing import List
from pathlib import Path
from uuid import uuid4
import shutil
from app.core.database import get_db
from app.models.models import User, Pact, Verification, PactStatus, Wallet, PactJoinRequest
from app.schemas.schemas import PactCreate, PactResponse, PactDetailResponse, PactUpdate
from app.services.user_service import VerificationService
from app.api.auth import get_current_user

router = APIRouter(prefix="/api/pacts", tags=["Pacts"])


@router.post("", response_model=PactResponse)
def create_pact(
    pact: PactCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Create a new pact."""
    from app.models.models import Circle
    
    circle = db.query(Circle).filter(Circle.id == pact.circle_id).first()
    if not circle:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Circle not found"
        )

    if pact.stake_amount < 99:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Stake amount must be at least ₹99."
        )
    
    new_pact = Pact(
        creator_id=current_user.id,
        circle_id=pact.circle_id,
        title=pact.title,
        description=pact.description,
        stake_amount=pact.stake_amount,
        deadline=pact.deadline,
        verification_type=pact.verification_type,
        required_approvers=pact.required_approvers,
        status=PactStatus.ACTIVE
    )
    
    # Lock funds if stake amount > 0
    if pact.stake_amount > 0:
        wallet = db.query(Wallet).filter(Wallet.user_id == current_user.id).first()
        if not wallet or wallet.balance < pact.stake_amount:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Insufficient funds"
            )
    
    db.add(new_pact)
    db.commit()
    db.refresh(new_pact)
    return new_pact


@router.get("", response_model=List[PactResponse])
def list_pacts(
    circle_id: int = None,
    status_filter: str = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """List pacts with optional filters."""
    query = db.query(Pact)
    
    if circle_id:
        query = query.filter(Pact.circle_id == circle_id)
    
    if status_filter:
        query = query.filter(Pact.status == status_filter)
    
    pacts = query.all()
    return pacts


@router.get("/{pact_id}", response_model=PactDetailResponse)
def get_pact(
    pact_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get pact details."""
    pact = db.query(Pact).options(joinedload(Pact.creator)).filter(Pact.id == pact_id).first()
    if not pact:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Pact not found"
        )
    
    verifications_count = db.query(func.count(Verification.id)).filter(
        Verification.pact_id == pact_id
    ).scalar() or 0
    
    join_requests_count = db.query(func.count(PactJoinRequest.id)).filter(
        PactJoinRequest.pact_id == pact_id
    ).scalar() or 0
    
    approval_percentage = VerificationService.get_pact_approval_percentage(db, pact_id)
    
    return {
        **pact.__dict__,
        "creator": pact.creator,
        "participants_count": 0,
        "join_requests_count": join_requests_count,
        "verifications_count": verifications_count,
        "approval_percentage": approval_percentage,
    }


@router.put("/{pact_id}", response_model=PactResponse)
def update_pact(
    pact_id: int,
    pact_update: PactUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Update a pact."""
    pact = db.query(Pact).filter(Pact.id == pact_id).first()
    if not pact:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Pact not found"
        )
    
    if pact.creator_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to update this pact"
        )
    
    for field, value in pact_update.dict(exclude_unset=True).items():
        setattr(pact, field, value)
    
    db.commit()
    db.refresh(pact)
    return pact


@router.post("/{pact_id}/upload-proof")
def upload_proof(
    pact_id: int,
    proof_file: UploadFile | None = File(None),
    proof_url: str | None = Form(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Upload proof for a pact."""
    pact = db.query(Pact).filter(Pact.id == pact_id).first()
    if not pact:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Pact not found"
        )
    
    if pact.creator_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized"
        )

    if not proof_file and not proof_url:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please upload a proof file or provide a proof URL"
        )

    if proof_file:
        upload_dir = Path(__file__).resolve().parent.parent / 'uploads' / 'pact_proofs'
        upload_dir.mkdir(parents=True, exist_ok=True)
        file_name = f"{uuid4().hex}_{proof_file.filename}"
        file_path = upload_dir / file_name

        with file_path.open('wb') as buffer:
            shutil.copyfileobj(proof_file.file, buffer)

        proof_url = f"/uploads/pact_proofs/{file_name}"

    pact.proof_url = proof_url
    pact.status = PactStatus.COMPLETED
    db.commit()

    return {"message": "Proof uploaded successfully"}
