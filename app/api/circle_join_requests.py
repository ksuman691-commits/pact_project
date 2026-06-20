"""
Circle Join Request API Endpoints
Handles public/private circle join request workflows
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from datetime import datetime
from typing import List

from app.core.database import get_db
from app.models.models import (
    Circle, CircleJoinRequest, User,
    CircleJoinRequestStatus
)
from app.schemas.schemas import (
    CircleJoinRequestCreate, CircleJoinRequestResponse,
    CircleJoinRequestDetailResponse, ApproveJoinRequestRequest,
    RejectJoinRequestRequest, UserResponse
)
from app.api.auth import get_current_user

router = APIRouter(prefix="/api/circles", tags=["Circle Join Requests"])


@router.post("/{circle_id}/join-request", response_model=CircleJoinRequestResponse)
def send_join_request(
    circle_id: int,
    request_data: CircleJoinRequestCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Send a join request for a private circle.
    Public circles should be joined via /api/circles/{circle_id}/join.
    """
    circle = db.query(Circle).filter(Circle.id == circle_id).first()
    if not circle:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Circle not found"
        )

    if circle.is_public:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This circle is public. Use the join endpoint instead."
        )

    if current_user in circle.members:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You are already a member of this circle"
        )

    existing_request = db.query(CircleJoinRequest).filter(
        CircleJoinRequest.circle_id == circle_id,
        CircleJoinRequest.user_id == current_user.id,
        CircleJoinRequest.status == CircleJoinRequestStatus.PENDING
    ).first()

    if existing_request:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You already have a pending request for this circle"
        )

    join_request = CircleJoinRequest(
        circle_id=circle_id,
        user_id=current_user.id,
        request_message=request_data.request_message,
        status=CircleJoinRequestStatus.PENDING
    )

    db.add(join_request)
    db.commit()
    db.refresh(join_request)

    return join_request


@router.get("/{circle_id}/join-requests", response_model=List[CircleJoinRequestDetailResponse])
def list_join_requests(
    circle_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get pending join requests for a circle.
    Only the circle owner can view them.
    """
    circle = db.query(Circle).filter(Circle.id == circle_id).first()
    if not circle:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Circle not found"
        )

    if circle.owner_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only circle creator can view join requests"
        )

    requests = db.query(CircleJoinRequest).filter(
        CircleJoinRequest.circle_id == circle_id
    ).order_by(CircleJoinRequest.requested_at.desc()).all()

    return requests


@router.get("/user/{user_id}/circle-join-requests", response_model=List[CircleJoinRequestDetailResponse])
def list_user_join_requests(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get all join requests for the current user.
    """
    if user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only view your own join requests"
        )

    requests = db.query(CircleJoinRequest).filter(
        CircleJoinRequest.user_id == user_id
    ).order_by(CircleJoinRequest.requested_at.desc()).all()

    return requests


@router.post("/{circle_id}/join-requests/{request_id}/approve", response_model=CircleJoinRequestResponse)
def approve_join_request(
    circle_id: int,
    request_id: int,
    approval_data: ApproveJoinRequestRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Approve a circle join request.
    Only the circle creator can approve.
    """
    circle = db.query(Circle).filter(Circle.id == circle_id).first()
    if not circle:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Circle not found"
        )

    if circle.owner_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only circle creator can approve requests"
        )

    join_request = db.query(CircleJoinRequest).filter(
        CircleJoinRequest.id == request_id,
        CircleJoinRequest.circle_id == circle_id
    ).first()

    if not join_request:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Join request not found"
        )

    if join_request.status != CircleJoinRequestStatus.PENDING:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Request is already {join_request.status}"
        )

    join_request.status = CircleJoinRequestStatus.APPROVED
    join_request.responded_at = datetime.utcnow()
    join_request.response_message = approval_data.response_message

    requester = db.query(User).filter(User.id == join_request.user_id).first()
    if requester and requester not in circle.members:
        circle.members.append(requester)

    db.commit()
    db.refresh(join_request)

    return join_request


@router.post("/{circle_id}/join-requests/{request_id}/reject", response_model=CircleJoinRequestResponse)
def reject_join_request(
    circle_id: int,
    request_id: int,
    rejection_data: RejectJoinRequestRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Reject a circle join request.
    Only the circle creator can reject.
    """
    circle = db.query(Circle).filter(Circle.id == circle_id).first()
    if not circle:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Circle not found"
        )

    if circle.owner_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only circle creator can reject requests"
        )

    join_request = db.query(CircleJoinRequest).filter(
        CircleJoinRequest.id == request_id,
        CircleJoinRequest.circle_id == circle_id
    ).first()

    if not join_request:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Join request not found"
        )

    if join_request.status != CircleJoinRequestStatus.PENDING:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Request is already {join_request.status}"
        )

    join_request.status = CircleJoinRequestStatus.REJECTED
    join_request.responded_at = datetime.utcnow()
    join_request.response_message = rejection_data.response_message

    db.commit()
    db.refresh(join_request)

    return join_request


@router.post("/{circle_id}/join-requests/{request_id}/withdraw", response_model=CircleJoinRequestResponse)
def withdraw_join_request(
    circle_id: int,
    request_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Withdraw a join request by the requesting user.
    """
    join_request = db.query(CircleJoinRequest).filter(
        CircleJoinRequest.id == request_id,
        CircleJoinRequest.circle_id == circle_id
    ).first()

    if not join_request:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Join request not found"
        )

    if join_request.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only withdraw your own requests"
        )

    if join_request.status != CircleJoinRequestStatus.PENDING:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot withdraw a {join_request.status} request"
        )

    join_request.status = CircleJoinRequestStatus.WITHDRAWN
    join_request.responded_at = datetime.utcnow()

    db.commit()
    db.refresh(join_request)

    return join_request


@router.get("/{circle_id}/members", response_model=List[UserResponse])
def list_circle_members(
    circle_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    List members of a circle.
    """
    circle = db.query(Circle).filter(Circle.id == circle_id).first()
    if not circle:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Circle not found"
        )

    return circle.members
