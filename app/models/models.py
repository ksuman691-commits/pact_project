from sqlalchemy import Column, Integer, String, Float, DateTime, Boolean, ForeignKey, Text, Enum, Table, JSON, UniqueConstraint
from sqlalchemy.orm import relationship
from datetime import datetime
import enum
from app.core.database import Base
import uuid


# Association table for many-to-many relationship between User and Circle
circle_members = Table(
    'circle_members',
    Base.metadata,
    Column('user_id', Integer, ForeignKey('user.id'), primary_key=True),
    Column('circle_id', Integer, ForeignKey('circle.id'), primary_key=True),
)


class User(Base):
    __tablename__ = "user"
    
    id = Column(Integer, primary_key=True, index=True)
    user_uuid = Column(String(36), unique=True, index=True, default=lambda: str(uuid.uuid4()))  # For public API
    username = Column(String(255), unique=True, index=True)
    email = Column(String(255), unique=True, index=True)
    hashed_password = Column(String(255))
    full_name = Column(String(255))
    avatar_url = Column(String(255), nullable=True)
    bio = Column(Text, nullable=True)
    reputation_score = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    is_active = Column(Boolean, default=True)
    
    # Relationships
    pacts = relationship("Pact", back_populates="creator", foreign_keys="Pact.creator_id")
    circles = relationship("Circle", secondary=circle_members, back_populates="members")
    verifications = relationship("Verification", back_populates="verifier")
    wallet = relationship("Wallet", back_populates="user", uselist=False)
    pact_participants = relationship("PactParticipant", back_populates="user")
    join_requests = relationship("PactJoinRequest", back_populates="user")
    circle_join_requests = relationship("CircleJoinRequest", back_populates="user")


class Circle(Base):
    __tablename__ = "circle"
    
    id = Column(Integer, primary_key=True, index=True)
    circle_uuid = Column(String(36), unique=True, index=True, default=lambda: str(uuid.uuid4()))  # For public API
    name = Column(String(255), index=True)
    description = Column(Text, nullable=True)
    owner_id = Column(Integer, ForeignKey("user.id"))
    is_public = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    members = relationship("User", secondary=circle_members, back_populates="circles")
    pacts = relationship("Pact", back_populates="circle")
    join_requests = relationship("CircleJoinRequest", back_populates="circle", cascade="all, delete-orphan")


class PactStatus(str, enum.Enum):
    PENDING = "pending"
    ACTIVE = "active"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class VerificationType(str, enum.Enum):
    MANUAL = "manual"
    VIDEO = "video"
    IMAGE = "image"
    DOCUMENT = "document"
    GPS = "gps"


class Pact(Base):
    __tablename__ = "pact"
    
    id = Column(Integer, primary_key=True, index=True)
    pact_uuid = Column(String(36), unique=True, index=True, default=lambda: str(uuid.uuid4()))  # For public API
    creator_id = Column(Integer, ForeignKey("user.id"))
    circle_id = Column(Integer, ForeignKey("circle.id"))
    title = Column(String(255), index=True)
    description = Column(Text)
    stake_amount = Column(Float, default=0.0)
    deadline = Column(DateTime)
    status = Column(Enum(PactStatus), default=PactStatus.PENDING)
    verification_type = Column(Enum(VerificationType), default=VerificationType.MANUAL)
    proof_url = Column(String(255), nullable=True)
    required_approvers = Column(Integer, default=4)
    
    # NEW FIELDS FOR PUBLIC/PRIVATE PACTS
    is_public = Column(Boolean, default=False)  # True = public, False = private (circle only)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    creator = relationship("User", back_populates="pacts", foreign_keys=[creator_id])
    circle = relationship("Circle", back_populates="pacts")
    verifications = relationship("Verification", back_populates="pact", cascade="all, delete-orphan")
    shorts = relationship("Short", back_populates="pact", cascade="all, delete-orphan")
    participants = relationship("PactParticipant", back_populates="pact", cascade="all, delete-orphan")
    join_requests = relationship("PactJoinRequest", back_populates="pact", cascade="all, delete-orphan")


class VerificationQuestion(str, enum.Enum):
    COMPLETION = "1_completion"
    AUTHENTICITY = "2_authenticity"
    RULE_ADHERENCE = "3_rule_adherence"
    REPUTATION_CONFIDENCE = "4_reputation_confidence"


class ParticipantRole(str, enum.Enum):
    CREATOR = "creator"
    PARTICIPANT = "participant"
    VERIFIER = "verifier"


class ParticipantStatus(str, enum.Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    WITHDRAWN = "withdrawn"


class PactParticipant(Base):
    """
    Tracks user participation in pacts with their role and status.
    Links: user_id, pact_id, circle_id
    """
    __tablename__ = "pact_participant"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("user.id"), index=True)
    pact_id = Column(Integer, ForeignKey("pact.id"), index=True)
    circle_id = Column(Integer, ForeignKey("circle.id"), index=True)
    role = Column(Enum(ParticipantRole), default=ParticipantRole.PARTICIPANT)
    status = Column(Enum(ParticipantStatus), default=ParticipantStatus.APPROVED)
    joined_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Constraint: Each user can participate only once per pact
    __table_args__ = (UniqueConstraint('user_id', 'pact_id', name='uq_user_pact'),)
    
    # Relationships
    user = relationship("User", back_populates="pact_participants")
    pact = relationship("Pact", back_populates="participants")
    circle = relationship("Circle")


class PactJoinRequestStatus(str, enum.Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    WITHDRAWN = "withdrawn"


class PactJoinRequest(Base):
    """
    Tracks join requests for pacts.
    Users must request to join both public and private pacts.
    Pact creator must approve requests.
    """
    __tablename__ = "pact_join_request"
    
    id = Column(Integer, primary_key=True, index=True)
    request_uuid = Column(String(36), unique=True, index=True, default=lambda: str(uuid.uuid4()))
    pact_id = Column(Integer, ForeignKey("pact.id"), index=True)
    user_id = Column(Integer, ForeignKey("user.id"), index=True)
    status = Column(Enum(PactJoinRequestStatus), default=PactJoinRequestStatus.PENDING)
    request_message = Column(Text, nullable=True)
    requested_at = Column(DateTime, default=datetime.utcnow)
    responded_at = Column(DateTime, nullable=True)
    response_message = Column(Text, nullable=True)
    
    # Constraint: Each user can only have one pending request per pact
    __table_args__ = (UniqueConstraint('user_id', 'pact_id', name='uq_user_pact_request'),)
    
    # Relationships
    pact = relationship("Pact", back_populates="join_requests")
    user = relationship("User", back_populates="join_requests")


class CircleJoinRequestStatus(str, enum.Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    WITHDRAWN = "withdrawn"


class CircleJoinRequest(Base):
    """
    Tracks join requests for private circles.
    Circle creator must approve requests.
    """
    __tablename__ = "circle_join_request"
    
    id = Column(Integer, primary_key=True, index=True)
    request_uuid = Column(String(36), unique=True, index=True, default=lambda: str(uuid.uuid4()))
    circle_id = Column(Integer, ForeignKey("circle.id"), index=True)
    user_id = Column(Integer, ForeignKey("user.id"), index=True)
    status = Column(Enum(CircleJoinRequestStatus), default=CircleJoinRequestStatus.PENDING)
    request_message = Column(Text, nullable=True)
    requested_at = Column(DateTime, default=datetime.utcnow)
    responded_at = Column(DateTime, nullable=True)
    response_message = Column(Text, nullable=True)
    
    # Constraint: Each user can only have one pending request per circle
    __table_args__ = (UniqueConstraint('user_id', 'circle_id', name='uq_user_circle_request'),)
    
    # Relationships
    circle = relationship("Circle", back_populates="join_requests")
    user = relationship("User", back_populates="circle_join_requests")


class VerificationAnswer(str, enum.Enum):
    # For Q1: Completion
    YES = "yes"
    NO = "no"
    UNCLEAR = "unclear"
    
    # For Q2: Authenticity
    AUTHENTIC = "authentic"
    SUSPICIOUS = "suspicious"
    FAKE = "fake"
    
    # For Q3: Rule Adherence
    FULLY_FOLLOWED = "fully_followed"
    PARTIALLY_FOLLOWED = "partially_followed"
    VIOLATED = "violated"
    
    # For Q4: Reputation Confidence
    YES_CONFIDENT = "yes_confident"
    UNSURE = "unsure"
    NO_CONFIDENT = "no_confident"


class Verification(Base):
    __tablename__ = "verification"
    
    id = Column(Integer, primary_key=True, index=True)
    pact_id = Column(Integer, ForeignKey("pact.id"))
    verifier_id = Column(Integer, ForeignKey("user.id"))
    q1_answer = Column(String(50))  # Completion
    q2_answer = Column(String(50))  # Authenticity
    q3_answer = Column(String(50))  # Rule Adherence
    q4_answer = Column(String(50))  # Reputation Confidence
    q1_reason = Column(Text, nullable=True)
    q2_reason = Column(Text, nullable=True)
    q3_reason = Column(Text, nullable=True)
    q4_reason = Column(Text, nullable=True)
    confidence_score = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    pact = relationship("Pact", back_populates="verifications")
    verifier = relationship("User", back_populates="verifications")


class Wallet(Base):
    __tablename__ = "wallet"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("user.id"), unique=True)
    balance = Column(Float, default=0.0)
    escrow_locked = Column(Float, default=0.0)
    rewards_earned = Column(Float, default=0.0)
    total_transactions = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    user = relationship("User", back_populates="wallet")
    transactions = relationship("Transaction", back_populates="wallet")


class TransactionType(str, enum.Enum):
    DEPOSIT = "deposit"
    WITHDRAWAL = "withdrawal"
    STAKE = "stake"
    REWARD = "reward"
    PENALTY = "penalty"
    REFUND = "refund"


class Transaction(Base):
    __tablename__ = "transaction"
    
    id = Column(Integer, primary_key=True, index=True)
    wallet_id = Column(Integer, ForeignKey("wallet.id"))
    amount = Column(Float)
    transaction_type = Column(Enum(TransactionType))
    pact_id = Column(Integer, ForeignKey("pact.id"), nullable=True)
    description = Column(String(255))
    reference_id = Column(String(255), nullable=True)  # Razorpay transaction ID
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    wallet = relationship("Wallet", back_populates="transactions")


class Short(Base):
    __tablename__ = "short"
    
    id = Column(Integer, primary_key=True, index=True)
    pact_id = Column(Integer, ForeignKey("pact.id"))
    video_url = Column(String(255))
    view_count = Column(Integer, default=0)
    support_count = Column(Integer, default=0)
    challenge_count = Column(Integer, default=0)
    confidence_score = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    pact = relationship("Pact", back_populates="shorts")
    reactions = relationship("ShortReaction", back_populates="short", cascade="all, delete-orphan")


class ReactionType(str, enum.Enum):
    SUPPORT = "support"
    CHALLENGE = "challenge"
    NEUTRAL = "neutral"


class ShortReaction(Base):
    __tablename__ = "short_reaction"
    
    id = Column(Integer, primary_key=True, index=True)
    short_id = Column(Integer, ForeignKey("short.id"))
    user_id = Column(Integer, ForeignKey("user.id"))
    reaction_type = Column(Enum(ReactionType), default=ReactionType.NEUTRAL)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    short = relationship("Short", back_populates="reactions")
