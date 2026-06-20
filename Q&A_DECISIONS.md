# Backend Architecture Decisions - Q&A

## 1. Authentication & Token Generation

### Your Question:
> "Register generates a unique token for person registering. Why generate token on login if I'm missing something?"

### Answer: Both are Correct!

Here's the complete flow:

```
┌─────────────────────────────────────────────────────────────┐
│                    AUTHENTICATION FLOW                      │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  REGISTRATION:                                              │
│  ┌────────────────────────────────────────────────┐        │
│  │ 1. User submits: username, email, password     │        │
│  │ 2. System validates & creates user in DB       │        │
│  │ 3. Generate JWT token (immediate login) ✅     │        │
│  │ 4. Return: token + user data                   │        │
│  │ 5. Frontend stores token in localStorage       │        │
│  │ 6. User is logged in immediately               │        │
│  └────────────────────────────────────────────────┘        │
│                                                             │
│  LOGIN:                                                     │
│  ┌────────────────────────────────────────────────┐        │
│  │ 1. User submits: email, password               │        │
│  │ 2. System validates credentials                │        │
│  │ 3. Generate NEW JWT token ✅                   │        │
│  │ 4. Return: new token + user data               │        │
│  │ 5. Frontend replaces old token with new one    │        │
│  │ 6. Session continues with fresh expiration     │        │
│  └────────────────────────────────────────────────┘        │
│                                                             │
│  WHY BOTH?                                                  │
│  ✅ Register: Immediate login after signup                 │
│  ✅ Login: Fresh token with new expiration time            │
│  ✅ Security: Tokens have fixed lifetime (e.g., 24h)       │
│  ✅ Sessions: Multiple logins = multiple tokens            │
│  ✅ Logout: Old token becomes invalid (not used)           │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

### Code Implementation:

```python
# REGISTER - Generate token immediately
@router.post("/register", response_model=Token)
def register(user: UserCreate, db: Session = Depends(get_db)):
    # Create user
    new_user = UserService.create_user(db, user)
    
    # Generate JWT token immediately
    token = create_access_token(data={"sub": new_user.id})
    
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": new_user
    }

# LOGIN - Generate new token
@router.post("/login", response_model=Token)
def login(credentials: UserLogin, db: Session = Depends(get_db)):
    # Authenticate user
    user = UserService.authenticate_user(db, credentials.email, credentials.password)
    
    # Generate NEW JWT token
    token = create_access_token(data={"sub": user.id})
    
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": user
    }
```

### Token Validation on Each Request:

```python
def get_current_user(
    db: Session = Depends(get_db), 
    authorization: Optional[str] = Header(None)
):
    """
    Verify token and get user on every request
    """
    # Extract token from "Bearer <token>"
    token = extract_token(authorization)
    
    # Decode and validate token
    payload = decode_token(token)  # Returns None if invalid/expired
    
    # Get user from database
    user = UserService.get_user_by_id(db, payload.get("sub"))
    
    return user
```

---

## 2. Primary Key Strategy for Users

### Your Question:
> "Should I give id which is right now some integer or there should be proper primary key?"

### Answer: Integer ID is Correct ✅

#### Option Comparison:

| Aspect | Integer ID | UUID | Combined |
|--------|-----------|------|----------|
| **Performance** | ⚡ Fastest | Slower | Good |
| **Storage** | 4 bytes | 16 bytes | 20 bytes |
| **Predictability** | Sequential (1,2,3...) | Random (non-sequential) | Secure |
| **Security Risk** | Can guess IDs | Can't guess | Both benefits |
| **Index Speed** | O(log n) | O(log n) | Both good |
| **Readability** | /users/1 | /users/550e8400... | Secure + Fast |

### Recommendation: **Combined Approach** ✅ BEST

```python
class User(Base):
    __tablename__ = "user"
    
    # Internal use - PRIMARY KEY
    id = Column(Integer, primary_key=True, index=True)
    
    # Public API use - NON-SEQUENTIAL
    user_uuid = Column(String(36), unique=True, index=True)
    
    username = Column(String(255), unique=True, index=True)
    email = Column(String(255), unique=True, index=True)
    # ... other fields
```

### Why Combined?

```
DATABASE QUERIES (Fast):
  SELECT * FROM users WHERE id = 1;  -- Uses integer, very fast

PUBLIC API (Secure):
  GET /api/users/550e8400-e29b-41d4... -- Uses UUID, can't guess
  
NEVER expose integer IDs publicly:
  ❌ GET /api/pacts/1          -- Bad, sequential
  ✅ GET /api/pacts/abc123def  -- Good, non-sequential

INTERNAL USAGE (Relationships):
  Pact.creator_id = 1  -- Integer reference, faster
  NOT:
  Pact.creator_uuid = "550e8..." -- String comparisons slower
```

### Implementation Example:

```python
# Database Model
class User(Base):
    id = Column(Integer, primary_key=True)              # Internal
    user_uuid = Column(String(36), unique=True)         # Public
    username = Column(String(255), unique=True)
    email = Column(String(255), unique=True)

class Pact(Base):
    id = Column(Integer, primary_key=True)              # Internal
    pact_uuid = Column(String(36), unique=True)         # Public
    creator_id = Column(Integer, ForeignKey("user.id")) # Uses integer FK
    circle_id = Column(Integer, ForeignKey("circle.id"))

# API Schema
class UserResponse(BaseModel):
    id: int                    # For internal use only
    user_uuid: str            # For API responses
    username: str
    email: str

# API Endpoint
@router.get("/users/{user_uuid}", response_model=UserResponse)
def get_user(user_uuid: str, db: Session = Depends(get_db)):
    # Query by UUID
    user = db.query(User).filter(User.user_uuid == user_uuid).first()
    return user

# Frontend Usage
const response = await api.get(`/api/users/${userUuid}`);
// Example: /api/users/550e8400-e29b-41d4-a716-446655440000
```

---

## 3. Unique ID Generation Strategy

### Your Question:
> "Best way of generating unique IDs for circles, pacts, users?"

### Comparison of Methods:

| Method | UUID v4 | Nanoid | Slug | Integer |
|--------|---------|--------|------|---------|
| **Generation** | `uuid.uuid4()` | `nanoid()` | Readable | Auto-increment |
| **Length** | 36 chars | 21 chars | Variable | 1-10 chars |
| **Uniqueness** | ✅ Guaranteed | ✅ Probabilistic | ❌ Depends on logic | ✅ DB enforced |
| **Predictability** | ❌ Random | ❌ Random | Varies | ✅ Sequential |
| **Performance** | Good | Excellent | Good | Excellent |
| **URL Friendly** | No (hyphens) | Yes | Yes | Yes |
| **Security** | ✅ High | ✅ High | Low | ❌ Low |
| **Use Case** | Best general | High-volume APIs | Public slugs | Internal only |

### Recommendation: **UUID v4** ✅ BEST FOR YOUR USE CASE

```python
import uuid
from datetime import datetime

class User(Base):
    __tablename__ = "user"
    id = Column(Integer, primary_key=True)
    user_uuid = Column(String(36), unique=True, index=True, default=lambda: str(uuid.uuid4()))
    username = Column(String(255), unique=True)

class Circle(Base):
    __tablename__ = "circle"
    id = Column(Integer, primary_key=True)
    circle_uuid = Column(String(36), unique=True, index=True, default=lambda: str(uuid.uuid4()))
    name = Column(String(255))

class Pact(Base):
    __tablename__ = "pact"
    id = Column(Integer, primary_key=True)
    pact_uuid = Column(String(36), unique=True, index=True, default=lambda: str(uuid.uuid4()))
    title = Column(String(255))
```

### ID Generation Flow:

```
┌──────────────────────────────────────────────────┐
│         ID GENERATION STRATEGY                   │
├──────────────────────────────────────────────────┤
│                                                  │
│  INTERNAL (Database):                            │
│  ├─ User.id = 1 (auto-increment)                │
│  ├─ Circle.id = 1 (auto-increment)              │
│  ├─ Pact.id = 1 (auto-increment)                │
│  └─ Foreign Keys: creator_id, circle_id         │
│                                                  │
│  PUBLIC API (Frontend):                         │
│  ├─ user_uuid = 550e8400-e29b-41d4...          │
│  ├─ circle_uuid = a1b2c3d4-e5f6-7890...        │
│  ├─ pact_uuid = 12345678-9abc-def0...          │
│  └─ Always use UUID in API URLs                │
│                                                  │
│  NEVER expose sequential IDs:                    │
│  ❌ /api/pacts/1                                │
│  ✅ /api/pacts/pact_uuid_value                  │
│                                                  │
└──────────────────────────────────────────────────┘
```

---

## 4. Pact Participant Tracking

### Your Question:
> "When a user joining any pact, include user_id, pact_id and circle_id"

### Solution: `PactParticipant` Model

```python
class PactParticipant(Base):
    """
    Links user → pact with circle context
    Tracks: who joined, when, their role
    """
    __tablename__ = "pact_participant"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("user.id"), index=True)
    pact_id = Column(Integer, ForeignKey("pact.id"), index=True)
    circle_id = Column(Integer, ForeignKey("circle.id"), index=True)
    role = Column(Enum(ParticipantRole))  # creator, participant, verifier
    status = Column(Enum(ParticipantStatus))  # pending, approved, rejected
    joined_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Unique constraint: user can't join same pact twice
    __table_args__ = (UniqueConstraint('user_id', 'pact_id'),)
    
    # Relationships
    user = relationship("User")
    pact = relationship("Pact")
    circle = relationship("Circle")
```

### Join Flow:

```
┌────────────────────────────────────────────────────┐
│         USER JOINS PACT FLOW                       │
├────────────────────────────────────────────────────┤
│                                                    │
│  1. User sends join request                        │
│     └─ PactJoinRequest created (status=PENDING)   │
│                                                    │
│  2. Pact creator reviews                           │
│     └─ Approves/Rejects                            │
│                                                    │
│  3. IF APPROVED:                                   │
│     ├─ PactJoinRequest.status = APPROVED           │
│     └─ PactParticipant created                    │
│        ├─ user_id = joining_user_id              │
│        ├─ pact_id = target_pact_id               │
│        ├─ circle_id = pact.circle_id             │
│        ├─ role = "participant"                    │
│        └─ status = "approved"                     │
│                                                    │
│  4. User can now participate in pact              │
│     ├─ See verification requests                  │
│     ├─ Submit proof                               │
│     └─ Verify others' work                        │
│                                                    │
└────────────────────────────────────────────────────┘
```

### Database Queries:

```python
# Find all pacts a user joined
user_pacts = db.query(Pact).join(
    PactParticipant,
    PactParticipant.pact_id == Pact.id
).filter(
    PactParticipant.user_id == user_id
).all()

# Find all participants in a pact
participants = db.query(PactParticipant).filter(
    PactParticipant.pact_id == pact_id,
    PactParticipant.status == ParticipantStatus.APPROVED
).all()

# Get pact with circle context
participant = db.query(PactParticipant).filter(
    PactParticipant.user_id == user_id,
    PactParticipant.pact_id == pact_id
).first()
print(f"User {participant.user_id} joined circle {participant.circle_id}")
```

---

## 5. Public/Private Pacts with Join Requests

### Your Question:
> "Make pact public or private with approval workflow"

### Complete Flow:

```
┌──────────────────────────────────────────────────────────┐
│           PUBLIC vs PRIVATE PACTS                        │
├──────────────────────────────────────────────────────────┤
│                                                          │
│  PRIVATE PACT (is_public=false):                        │
│  ├─ Visibility: Only circle members + creator          │
│  ├─ Join: Circle members can request                   │
│  └─ Approval: Creator must approve                     │
│                                                          │
│  PUBLIC PACT (is_public=true):                          │
│  ├─ Visibility: Anyone can see                         │
│  ├─ Join: Anyone can request                          │
│  └─ Approval: Creator must approve                     │
│                                                          │
└──────────────────────────────────────────────────────────┘
```

### Database Schema:

```python
class Pact(Base):
    __tablename__ = "pact"
    
    id = Column(Integer, primary_key=True)
    pact_uuid = Column(String(36), unique=True, index=True)
    creator_id = Column(Integer, ForeignKey("user.id"))
    circle_id = Column(Integer, ForeignKey("circle.id"))
    
    title = Column(String(255))
    description = Column(Text)
    stake_amount = Column(Float, default=0.0)
    deadline = Column(DateTime)
    
    # NEW: Public/Private
    is_public = Column(Boolean, default=False)
    
    status = Column(Enum(PactStatus))
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    participants = relationship("PactParticipant", cascade="all, delete-orphan")
    join_requests = relationship("PactJoinRequest", cascade="all, delete-orphan")


class PactJoinRequest(Base):
    """
    Tracks join requests for both public and private pacts.
    Creator approves/rejects.
    """
    __tablename__ = "pact_join_request"
    
    id = Column(Integer, primary_key=True)
    request_uuid = Column(String(36), unique=True, index=True)
    pact_id = Column(Integer, ForeignKey("pact.id"))
    user_id = Column(Integer, ForeignKey("user.id"))
    status = Column(Enum(PactJoinRequestStatus))  # pending, approved, rejected
    request_message = Column(Text, nullable=True)
    requested_at = Column(DateTime, default=datetime.utcnow)
    responded_at = Column(DateTime, nullable=True)
    
    # Unique: user can't request twice for same pact
    __table_args__ = (UniqueConstraint('user_id', 'pact_id'),)
```

### Endpoints:

```
# Send join request (works for both public/private)
POST /api/pacts/{pact_id}/join-request
├─ Request body: { "request_message": "I want to join..." }
└─ Returns: { "request_id": 1, "status": "pending" }

# Get pending requests (creator only)
GET /api/pacts/{pact_id}/join-requests
└─ Returns: List of pending requests

# Approve request (creator only)
POST /api/pacts/{pact_id}/join-requests/{request_id}/approve
├─ Creates PactParticipant entry
└─ Returns: Updated request status

# Reject request (creator only)
POST /api/pacts/{pact_id}/join-requests/{request_id}/reject
└─ Returns: Updated request status

# Get pact participants
GET /api/pacts/{pact_id}/participants
├─ Public pacts: Anyone can see
└─ Private pacts: Circle members only
```

---

## Summary Table: Your Questions Answered

| Question | Answer | File |
|----------|--------|------|
| **Token on Register & Login?** | ✅ Both correct - Register for immediate login, Login for fresh token | `auth_updated.py` |
| **Integer or UUID?** | ✅ Use Integer (internal) + UUID (public API) | `models_updated.py` |
| **Best ID generation?** | ✅ UUID v4 for public APIs | `models_updated.py` |
| **Track user in pact?** | ✅ Use `PactParticipant` table with user_id, pact_id, circle_id | `models_updated.py` |
| **Public/Private pacts?** | ✅ Add `is_public` field + `PactJoinRequest` workflow | `pact_join_requests.py` |
| **Approval workflow?** | ✅ Request → Creator Review → Approve/Reject → Auto-participant create | `pact_join_requests.py` |

---

## Implementation Checklist

- [ ] Update models (add UUID fields, PactParticipant, PactJoinRequest)
- [ ] Update schemas (add new request/response models)
- [ ] Create migration (alembic)
- [ ] Add pact_join_requests.py endpoints
- [ ] Update auth.py (token on register + login)
- [ ] Update pacts.py (is_public support)
- [ ] Update frontend API service
- [ ] Test all endpoints
- [ ] Test public/private visibility
- [ ] Test join request workflow

