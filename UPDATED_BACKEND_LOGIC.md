# Updated Backend Logic - Comprehensive Guide

## 1. Authentication & Tokens

### Current Issue vs Best Practice

**What you asked:**
- Generate token during register
- Why generate token during login?

**Answer:** Both are correct! Here's why:

```
Register Flow:
  User submits credentials → System creates user → Generate JWT token → Return token (user stays logged in)

Login Flow:
  User submits credentials → Verify credentials → Generate NEW JWT token → Return token
```

**Why generate both?**
- Register: Immediate login experience after signup
- Login: Each login session gets a fresh token with new expiration time
- Allows token refresh without re-entering credentials

---

### Primary Key Strategy (Recommended)

**Option 1: Use Integer ID** ✅ Current Approach
```python
User.id = Column(Integer, primary_key=True, index=True)  # 1, 2, 3...
```
- **Pros**: Simple, fast, lightweight
- **Cons**: Sequential, predictable
- **Best for**: Internal database reference

**Option 2: Add UUID as Secondary Key** ✅ RECOMMENDED
```python
User.id = Column(Integer, primary_key=True, index=True)  # For DB
User.uuid = Column(String(36), unique=True, index=True)  # For API/public use
```
- **Pros**: Non-sequential, unpredictable, secure
- **Cons**: Slightly more storage
- **Best for**: External API, public facing IDs

**Option 3: Use UUID as Primary Key** ❌ Not Recommended for your use case
- Slower queries, larger storage
- Less ideal for relationships

### Recommendation:
**Use Integer ID + UUID combination:**
```python
class User(Base):
    id = Column(Integer, primary_key=True)  # Private, for joins
    user_uuid = Column(String(36), unique=True, index=True)  # Public API use
    username = Column(String(255), unique=True)
    email = Column(String(255), unique=True)
    # ... rest of fields
```

---

## 2. Unique ID Generation Strategy

### For Circles, Pacts, Users

| Entity | Current | Recommended | Why |
|--------|---------|-------------|-----|
| **User** | Auto-increment Integer | Integer ID + UUID | Security + Simplicity |
| **Circle** | Auto-increment Integer | Integer ID + UUID | Consistency |
| **Pact** | Auto-increment Integer | Integer ID + UUID | Consistency |

### Best Practices:

1. **Integer IDs**: For database relationships (faster)
   ```python
   id = Column(Integer, primary_key=True, autoincrement=True)
   ```

2. **UUIDs**: For public API/external facing
   ```python
   import uuid
   
   public_id = Column(String(36), unique=True, default=lambda: str(uuid.uuid4()), index=True)
   ```

3. **Never expose raw sequential IDs in API responses** if you care about security
   - Use public_id/uuid in API instead

---

## 3. Pact User Participation Model

### New Table: `PactParticipant`

When a user joins a pact, they should be linked via:

```python
class PactParticipant(Base):
    __tablename__ = "pact_participant"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("user.id"))
    pact_id = Column(Integer, ForeignKey("pact.id"))
    circle_id = Column(Integer, ForeignKey("circle.id"))  # Circle context
    role = Column(Enum(ParticipantRole))  # "verifier", "participant", "creator"
    status = Column(Enum(ParticipantStatus))  # "pending", "approved", "rejected"
    joined_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    user = relationship("User")
    pact = relationship("Pact")
    circle = relationship("Circle")
```

---

## 4. Public/Private Pacts with Join Requests

### Updated Pact Model

```python
class Pact(Base):
    __tablename__ = "pact"
    
    id = Column(Integer, primary_key=True, index=True)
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
    
    # NEW FIELDS
    is_public = Column(Boolean, default=False)  # True = public, False = private (circle only)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    creator = relationship("User", back_populates="pacts", foreign_keys=[creator_id])
    circle = relationship("Circle", back_populates="pacts")
    participants = relationship("PactParticipant", back_populates="pact", cascade="all, delete-orphan")
    join_requests = relationship("PactJoinRequest", back_populates="pact", cascade="all, delete-orphan")
```

---

## 5. Join Request Flow & Logic

### New Table: `PactJoinRequest`

```python
class PactJoinRequestStatus(str, enum.Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class PactJoinRequest(Base):
    __tablename__ = "pact_join_request"
    
    id = Column(Integer, primary_key=True, index=True)
    pact_id = Column(Integer, ForeignKey("pact.id"))
    user_id = Column(Integer, ForeignKey("user.id"))
    status = Column(Enum(PactJoinRequestStatus), default=PactJoinRequestStatus.PENDING)
    request_message = Column(Text, nullable=True)
    requested_at = Column(DateTime, default=datetime.utcnow)
    responded_at = Column(DateTime, nullable=True)
    
    # Relationships
    pact = relationship("Pact", back_populates="join_requests")
    user = relationship("User")
```

### Join Flow Logic

```
PRIVATE PACT:
├── User is circle member
│   ├── Can see pact
│   ├── Send join request
│   └── Owner approves → User becomes participant
└── User is NOT circle member
    └── Cannot see pact

PUBLIC PACT:
├── Any logged-in user
│   ├── Can see pact info
│   ├── Send join request
│   └── Owner approves → User becomes participant
└── Anonymous user
    └── Can see pact info (read-only)
```

---

## 6. New/Updated API Endpoints

### Authentication Endpoints

```
POST   /api/auth/register          → Create user + return JWT token
POST   /api/auth/login             → Authenticate + return JWT token
GET    /api/auth/me                → Get current user profile
```

### Pact Endpoints (Updated)

```
POST   /api/pacts                           → Create pact (public/private)
GET    /api/pacts                           → List pacts (with filters)
GET    /api/pacts/{pact_id}                 → Get pact details
PUT    /api/pacts/{pact_id}                 → Update pact
DELETE /api/pacts/{pact_id}                 → Delete pact (creator only)

GET    /api/pacts/search?query=&is_public=true  → Search public pacts
```

### Pact Join Request Endpoints (NEW)

```
POST   /api/pacts/{pact_id}/join-request
       └─ Request body: { "request_message": "I want to join..." }
       └─ Returns: { "request_id": 1, "status": "pending" }

GET    /api/pacts/{pact_id}/join-requests
       └─ Gets all join requests for pact (creator only)
       └─ Returns: [{ "request_id", "user_id", "status", "requested_at" }]

GET    /api/users/{user_id}/join-requests
       └─ Gets all user's pending join requests

POST   /api/pacts/{pact_id}/join-requests/{request_id}/approve
       └─ Approve join request (creator only)
       └─ Creates PactParticipant record

POST   /api/pacts/{pact_id}/join-requests/{request_id}/reject
       └─ Reject join request (creator only)

GET    /api/pacts/{pact_id}/participants
       └─ List all approved participants of pact
```

### Circle Endpoints (Existing)

```
POST   /api/circles                 → Create circle
GET    /api/circles                 → List circles
GET    /api/circles/{circle_id}     → Get circle details
PUT    /api/circles/{circle_id}     → Update circle
DELETE /api/circles/{circle_id}     → Delete circle
POST   /api/circles/{circle_id}/join        → Join circle
POST   /api/circles/{circle_id}/leave       → Leave circle
```

---

## 7. Database Schema Summary

### New Models to Create:
1. `PactParticipant` - Links users to pacts with role/status
2. `PactJoinRequest` - Tracks join requests awaiting approval

### Models to Update:
1. `Pact` - Add `is_public` field
2. `User` - Add `user_uuid` field (optional but recommended)
3. `Circle` - Add `circle_uuid` field (optional)

### Relationships Summary:
```
User ──┬─→ Pact (creator)
       ├─→ Circle (member)
       └─→ PactParticipant (participant)

Circle ──┬─→ User (member)
         └─→ Pact (contains)

Pact ──┬─→ Circle (belongs to)
       ├─→ User (creator)
       ├─→ PactParticipant (participants)
       └─→ PactJoinRequest (requests)
```

---

## 8. JWT Token Implementation

### Register Endpoint (Updated)
```python
@router.post("/register", response_model=Token)
def register(user: UserCreate, db: Session = Depends(get_db)):
    """Register a new user and return JWT token"""
    
    # Check if user exists
    existing = UserService.get_user_by_email(db, user.email)
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    # Create user
    new_user = UserService.create_user(db, user)
    
    # Generate JWT token
    token = create_access_token(new_user.id)
    
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": new_user
    }
```

### Login Endpoint (Current - Keep as is)
```python
@router.post("/login", response_model=Token)
def login(credentials: UserLogin, db: Session = Depends(get_db)):
    """Login user and return JWT token"""
    
    user = UserService.authenticate_user(db, credentials.email, credentials.password)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    # Generate JWT token
    token = create_access_token(user.id)
    
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": user
    }
```

---

## 9. Sample Request/Response Flows

### Create Public Pact
```json
POST /api/pacts
{
  "title": "Learn TypeScript",
  "description": "Complete 30 days TypeScript challenge",
  "circle_id": 1,
  "stake_amount": 5000,
  "deadline": "2026-06-24",
  "is_public": true,  // NEW
  "verification_type": "document"
}

Response 201:
{
  "id": 1,
  "title": "Learn TypeScript",
  "is_public": true,
  "creator_id": 5,
  "circle_id": 1,
  "status": "pending"
}
```

### Send Join Request
```json
POST /api/pacts/1/join-request
{
  "request_message": "I'm committed to learning TypeScript!"
}

Response 201:
{
  "request_id": 1,
  "pact_id": 1,
  "user_id": 10,
  "status": "pending",
  "requested_at": "2026-05-25T10:30:00"
}
```

### Approve Join Request
```json
POST /api/pacts/1/join-requests/1/approve
{}

Response 200:
{
  "message": "Request approved",
  "participant": {
    "user_id": 10,
    "pact_id": 1,
    "circle_id": 1,
    "role": "participant",
    "status": "approved"
  }
}
```

### List Pact Participants
```json
GET /api/pacts/1/participants

Response 200:
{
  "participants": [
    {
      "user_id": 5,
      "user": { "id": 5, "username": "john", "full_name": "John Doe" },
      "role": "creator",
      "status": "approved"
    },
    {
      "user_id": 10,
      "user": { "id": 10, "username": "jane", "full_name": "Jane Smith" },
      "role": "participant",
      "status": "approved"
    }
  ]
}
```

---

## Summary of Changes Required

### Database Layer:
- [ ] Add `is_public` field to Pact model
- [ ] Add `user_uuid` field to User model (optional)
- [ ] Create `PactParticipant` model
- [ ] Create `PactJoinRequest` model

### API Layer:
- [ ] Update register endpoint to return token
- [ ] Create pact join request endpoints
- [ ] Update pact creation to support `is_public`
- [ ] Add pact visibility filters
- [ ] Create pact participant listing

### Service Layer:
- [ ] PactJoinRequestService (create, approve, reject, get)
- [ ] PactParticipantService (add, remove, list)
- [ ] Update pact visibility logic

### Validation:
- [ ] Only public pacts visible to non-members
- [ ] Private pacts only visible to circle members
- [ ] Join requests require owner approval
- [ ] Prevent duplicate join requests
