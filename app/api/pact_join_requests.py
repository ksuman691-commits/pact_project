"""
Pact Join Request API Endpoints
Handles public/private pact join request workflows
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from datetime import datetime
from typing import List

from app.core.database import get_db
from app.models.models import (
    Pact, PactJoinRequest, PactParticipant, User, Circle,
    PactJoinRequestStatus, ParticipantRole, ParticipantStatus
)
from app.schemas.schemas import (
    PactJoinRequestCreate, PactJoinRequestResponse, PactJoinRequestDetailResponse,
    ApproveJoinRequestRequest, RejectJoinRequestRequest
)
from app.api.auth import get_current_user

router = APIRouter(prefix="/api/pacts", tags=["Pact Join Requests"])


@router.post("/{pact_id}/join-request", response_model=PactJoinRequestResponse)
def send_join_request(
    pact_id: int,
    request_data: PactJoinRequestCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Send a join request for a pact.
    Works for both public and private pacts.
    Pact creator must approve.
    """
    
    # Verify pact exists
    pact = db.query(Pact).filter(Pact.id == pact_id).first()
    if not pact:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Pact not found"
        )
    
    # Check if user is already a participant
    existing_participant = db.query(PactParticipant).filter(
        PactParticipant.pact_id == pact_id,
        PactParticipant.user_id == current_user.id
    ).first()
    
    if existing_participant and existing_participant.status == ParticipantStatus.APPROVED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You are already a participant in this pact"
        )
    
    # Check if join request already exists
    existing_request = db.query(PactJoinRequest).filter(
        PactJoinRequest.pact_id == pact_id,
        PactJoinRequest.user_id == current_user.id,
        PactJoinRequest.status == PactJoinRequestStatus.PENDING
    ).first()
    
    if existing_request:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You already have a pending request for this pact"
        )
    
    # For private pacts, check if user is circle member
    if not pact.is_public:
        circle = db.query(Circle).filter(Circle.id == pact.circle_id).first()
        is_member = db.query(Circle).filter(
            Circle.id == pact.circle_id,
            Circle.members.any(User.id == current_user.id)
        ).first()
        
        if not is_member:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="This is a private pact. Only circle members can join."
            )
    
    # Create join request
    join_request = PactJoinRequest(
        pact_id=pact_id,
        user_id=current_user.id,
        request_message=request_data.request_message,
        status=PactJoinRequestStatus.PENDING
    )
    
    db.add(join_request)
    db.commit()
    db.refresh(join_request)
    
    return join_request


@router.get("/{pact_id}/join-requests", response_model=List[PactJoinRequestDetailResponse])
def list_join_requests(
    pact_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get all join requests for a pact.
    Only pact creator can view.
    """
    
    # Verify pact exists and user is creator
    pact = db.query(Pact).filter(Pact.id == pact_id).first()
    if not pact:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Pact not found"
        )
    
    if pact.creator_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only pact creator can view join requests"
        )
    
    # Get all join requests for this pact
    requests = db.query(PactJoinRequest).filter(
        PactJoinRequest.pact_id == pact_id
    ).order_by(PactJoinRequest.requested_at.desc()).all()
    
    return requests


@router.get("/user/{user_id}/join-requests", response_model=List[PactJoinRequestDetailResponse])
def list_user_join_requests(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get all join requests for a user.
    User can only see their own requests.
    """
    
    # Only users can see their own requests
    if user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only view your own join requests"
        )
    
    requests = db.query(PactJoinRequest).filter(
        PactJoinRequest.user_id == user_id
    ).order_by(PactJoinRequest.requested_at.desc()).all()
    
    return requests


@router.post("/{pact_id}/join-requests/{request_id}/approve", response_model=PactJoinRequestResponse)
def approve_join_request(
    pact_id: int,
    request_id: int,
    approval_data: ApproveJoinRequestRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Approve a join request.
    Only pact creator can approve.
    Creates a PactParticipant record.
    """
    
    # Verify pact exists and user is creator
    pact = db.query(Pact).filter(Pact.id == pact_id).first()
    if not pact:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Pact not found"
        )
    
    if pact.creator_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only pact creator can approve requests"
        )
    
    # Get join request
    join_request = db.query(PactJoinRequest).filter(
        PactJoinRequest.id == request_id,
        PactJoinRequest.pact_id == pact_id
    ).first()
    
    if not join_request:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Join request not found"
        )
    
    if join_request.status != PactJoinRequestStatus.PENDING:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Request is already {join_request.status}"
        )
    
    # Update join request
    join_request.status = PactJoinRequestStatus.APPROVED
    join_request.responded_at = datetime.utcnow()
    join_request.response_message = approval_data.response_message
    
    # Create pact participant
    participant = PactParticipant(
        user_id=join_request.user_id,
        pact_id=pact_id,
        circle_id=pact.circle_id,
        role=ParticipantRole.PARTICIPANT,
        status=ParticipantStatus.APPROVED
    )
    
    db.add(participant)
    db.commit()
    db.refresh(join_request)
    
    return join_request


@router.post("/{pact_id}/join-requests/{request_id}/reject", response_model=PactJoinRequestResponse)
def reject_join_request(
    pact_id: int,
    request_id: int,
    rejection_data: RejectJoinRequestRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Reject a join request.
    Only pact creator can reject.
    """
    
    # Verify pact exists and user is creator
    pact = db.query(Pact).filter(Pact.id == pact_id).first()
    if not pact:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Pact not found"
        )
    
    if pact.creator_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only pact creator can reject requests"
        )
    
    # Get join request
    join_request = db.query(PactJoinRequest).filter(
        PactJoinRequest.id == request_id,
        PactJoinRequest.pact_id == pact_id
    ).first()
    
    if not join_request:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Join request not found"
        )
    
    if join_request.status != PactJoinRequestStatus.PENDING:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Request is already {join_request.status}"
        )
    
    # Update join request
    join_request.status = PactJoinRequestStatus.REJECTED
    join_request.responded_at = datetime.utcnow()
    join_request.response_message = rejection_data.response_message
    
    db.commit()
    db.refresh(join_request)
    
    return join_request


@router.post("/{pact_id}/join-requests/{request_id}/withdraw", response_model=PactJoinRequestResponse)
def withdraw_join_request(
    pact_id: int,
    request_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Withdraw a join request (by the requesting user).
    Only the user who made the request can withdraw.
    """
    
    # Get join request
    join_request = db.query(PactJoinRequest).filter(
        PactJoinRequest.id == request_id,
        PactJoinRequest.pact_id == pact_id
    ).first()
    
    if not join_request:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Join request not found"
        )
    
    # Only the user who made the request can withdraw
    if join_request.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only withdraw your own requests"
        )
    
    if join_request.status != PactJoinRequestStatus.PENDING:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot withdraw a {join_request.status} request"
        )
    
    # Update join request
    join_request.status = PactJoinRequestStatus.WITHDRAWN
    join_request.responded_at = datetime.utcnow()
    
    db.commit()
    db.refresh(join_request)
    
    return join_request


@router.get("/{pact_id}/participants", response_model=List[dict])
def list_pact_participants(
    pact_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get all approved participants of a pact.
    Public pacts: Anyone can see participants.
    Private pacts: Only circle members can see.
    """
    
    # Verify pact exists
    pact = db.query(Pact).filter(Pact.id == pact_id).first()
    if not pact:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Pact not found"
        )
    
    # For private pacts, check circle membership
    if not pact.is_public:
        is_member = db.query(Circle).filter(
            Circle.id == pact.circle_id,
            Circle.members.any(User.id == current_user.id)
        ).first()
        
        if not is_member and pact.creator_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You don't have access to view participants of this pact"
            )
    
    # Get all approved participants
    participants = db.query(PactParticipant).filter(
        PactParticipant.pact_id == pact_id,
        PactParticipant.status == ParticipantStatus.APPROVED
    ).all()
    
    result = []
    for participant in participants:
        user = db.query(User).filter(User.id == participant.user_id).first()
        result.append({
            "participant_id": participant.id,
            "user_id": user.id,
            "user_uuid": user.user_uuid,
            "username": user.username,
            "full_name": user.full_name,
            "role": participant.role,
            "joined_at": participant.joined_at
        })
    
    return result


@router.delete("/{pact_id}/leave", status_code=status.HTTP_204_NO_CONTENT)
def leave_pact(
    pact_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    User leaves a pact.
    Cannot be pact creator.
    """
    
    # Verify pact exists
    pact = db.query(Pact).filter(Pact.id == pact_id).first()
    if not pact:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Pact not found"
        )
    
    # Check if user is creator
    if pact.creator_id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Pact creator cannot leave the pact. Delete it instead."
        )
    
    # Find participant record
    participant = db.query(PactParticipant).filter(
        PactParticipant.pact_id == pact_id,
        PactParticipant.user_id == current_user.id
    ).first()
    
    if not participant:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="You are not a participant in this pact"
        )
    
    # Delete participant record
    db.delete(participant)
    db.commit()
    
    return {"message": "Successfully left the pact"}
