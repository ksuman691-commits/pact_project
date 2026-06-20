from pydantic import BaseModel, field_validator
from datetime import datetime
from typing import Optional, List
import re


# User Schemas
class UserBase(BaseModel):
    username: str
    email: str
    full_name: str
    
    @field_validator('email')
    @classmethod
    def validate_email(cls, v):
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if not re.match(pattern, v):
            raise ValueError('Invalid email format')
        return v


class UserCreate(UserBase):
    password: str


class UserLogin(BaseModel):
    email: str
    password: str


class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    bio: Optional[str] = None
    avatar_url: Optional[str] = None


class UserResponse(UserBase):
    id: int
    user_uuid: str
    reputation_score: float
    created_at: datetime
    is_active: bool
    
    class Config:
        from_attributes = True


class UserProfileResponse(UserResponse):
    bio: Optional[str]
    avatar_url: Optional[str]
    
    class Config:
        from_attributes = True


# Token Schemas
class Token(BaseModel):
    access_token: str
    token_type: str
    user: UserResponse


class TokenPayload(BaseModel):
    sub: int
    exp: datetime


# Circle Schemas
class CircleBase(BaseModel):
    name: str
    description: Optional[str] = None
    is_public: bool = False


class CircleCreate(CircleBase):
    pass


class CircleUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    is_public: Optional[bool] = None


class CircleResponse(CircleBase):
    id: int
    circle_uuid: str
    owner_id: int
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class CircleDetailResponse(CircleResponse):
    members: List[UserResponse]


# Pact Schemas
class PactBase(BaseModel):
    title: str
    description: str
    circle_id: int
    stake_amount: Optional[float] = 0.0
    deadline: datetime
    verification_type: Optional[str] = "manual"
    required_approvers: Optional[int] = 4
    is_public: Optional[bool] = False  # NEW: Public/Private pact


class PactCreate(PactBase):
    pass


class PactUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    deadline: Optional[datetime] = None
    is_public: Optional[bool] = None
    stake_amount: Optional[float] = None


class PactResponse(PactBase):
    id: int
    pact_uuid: str
    creator_id: int
    status: str
    proof_url: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class PactDetailResponse(PactResponse):
    creator: UserResponse
    participants_count: Optional[int] = 0
    join_requests_count: Optional[int] = 0


# NEW: Pact Participant Schemas
class PactParticipantBase(BaseModel):
    user_id: int
    role: str = "participant"  # creator, participant, verifier
    status: str = "approved"   # pending, approved, rejected


class PactParticipantResponse(PactParticipantBase):
    id: int
    pact_id: int
    circle_id: int
    joined_at: datetime
    updated_at: datetime
    user: Optional[UserResponse] = None
    
    class Config:
        from_attributes = True


# NEW: Pact Join Request Schemas
class PactJoinRequestCreate(BaseModel):
    request_message: Optional[str] = None


class PactJoinRequestResponse(BaseModel):
    id: int
    request_uuid: str
    pact_id: int
    user_id: int
    status: str  # pending, approved, rejected
    request_message: Optional[str]
    requested_at: datetime
    responded_at: Optional[datetime] = None
    response_message: Optional[str] = None
    
    class Config:
        from_attributes = True


class PactJoinRequestDetailResponse(PactJoinRequestResponse):
    user: Optional[UserResponse] = None
    pact: Optional[PactResponse] = None


class CircleJoinRequestCreate(BaseModel):
    request_message: Optional[str] = None


class CircleJoinRequestResponse(BaseModel):
    id: int
    request_uuid: str
    circle_id: int
    user_id: int
    status: str
    request_message: Optional[str]
    requested_at: datetime
    responded_at: Optional[datetime] = None
    response_message: Optional[str] = None

    class Config:
        from_attributes = True


class CircleJoinRequestDetailResponse(CircleJoinRequestResponse):
    user: Optional[UserResponse] = None
    circle: Optional[CircleResponse] = None


class ApproveJoinRequestRequest(BaseModel):
    response_message: Optional[str] = None


class RejectJoinRequestRequest(BaseModel):
    response_message: Optional[str] = None


# Verification Schemas
class VerificationAnswer(str):
    """Placeholder for backward compatibility with verification.py imports"""
    pass


class VerificationCreate(BaseModel):
    q1_answer: str
    q2_answer: str
    q3_answer: str
    q4_answer: str
    q1_reason: Optional[str] = None
    q2_reason: Optional[str] = None
    q3_reason: Optional[str] = None
    q4_reason: Optional[str] = None
    answers: Optional[List] = None  # For backward compatibility


class VerificationResponse(VerificationCreate):
    id: int
    pact_id: int
    verifier_id: int
    confidence_score: float
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class VerificationStatsResponse(BaseModel):
    total_verifications: int
    approved_count: int
    rejected_count: int
    average_confidence: float


# Wallet Schemas
class WalletResponse(BaseModel):
    id: int
    user_id: int
    balance: float
    escrow_locked: float
    rewards_earned: float
    total_transactions: int
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class DepositRequest(BaseModel):
    amount: float


class WithdrawRequest(BaseModel):
    amount: float


class TransactionResponse(BaseModel):
    id: int
    wallet_id: int
    amount: float
    transaction_type: str
    pact_id: Optional[int] = None
    description: str
    reference_id: Optional[str] = None
    created_at: datetime
    
    class Config:
        from_attributes = True


# Shorts Schemas
class ShortResponse(BaseModel):
    id: int
    pact_id: int
    video_url: str
    view_count: int
    support_count: int
    challenge_count: int
    confidence_score: float
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class ShortDetailResponse(ShortResponse):
    pact: Optional['PactResponse'] = None
    reactions: Optional[List] = None


class ShortReactionCreate(BaseModel):
    reaction_type: str  # support, challenge, neutral


class ShortReactionResponse(BaseModel):
    id: int
    short_id: int
    user_id: int
    reaction_type: str
    created_at: datetime
    
    class Config:
        from_attributes = True


class ShortReactionRequest(BaseModel):
    reaction_type: str  # support, challenge, view
