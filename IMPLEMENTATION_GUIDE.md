# Implementation Guide - Backend Updates

## Overview of Changes

This guide helps you implement the new backend features:
1. Public/Private Pacts
2. Join Request System
3. Participant Tracking
4. Improved Token Authentication
5. UUID-based IDs

---

## Step 1: Update Models

### Replace your `app/models/models.py` with the updated version

**File**: `app/models/models_updated.py`

Key additions:
- `user_uuid`, `circle_uuid`, `pact_uuid` fields
- `PactParticipant` model (new)
- `PactJoinRequest` model (new)
- Updated `Pact` model with `is_public` field
- New enums: `ParticipantRole`, `ParticipantStatus`, `PactJoinRequestStatus`

**Database Migration Command**:
```bash
# If using Alembic for migrations
alembic revision --autogenerate -m "Add public pacts and join requests"
alembic upgrade head

# Or if using FastAPI's startup event for auto-creation:
# Just restart your app - SQLAlchemy will create new tables
```

---

## Step 2: Update Schemas

### Replace your `app/schemas/schemas.py` with the updated version

**File**: `app/schemas/schemas_updated.py`

Key additions:
- `PactParticipantResponse`, `PactParticipantBase`
- `PactJoinRequestCreate`, `PactJoinRequestResponse`
- `ApproveJoinRequestRequest`, `RejectJoinRequestRequest`
- Updated `PactResponse` with `is_public` field
- Updated `UserResponse`, `CircleResponse` with UUID fields

---

## Step 3: Create Pact Join Request Service

**File**: `app/services/pact_join_request_service.py`

```python
from sqlalchemy.orm import Session
from app.models.models import (
    PactJoinRequest, PactParticipant, Pact, Circle, User,
    PactJoinRequestStatus, ParticipantStatus
)
from datetime import datetime


class PactJoinRequestService:
    
    @staticmethod
    def create_join_request(db: Session, pact_id: int, user_id: int, message: str = None):
        """Create a new join request"""
        request = PactJoinRequest(
            pact_id=pact_id,
            user_id=user_id,
            request_message=message,
            status=PactJoinRequestStatus.PENDING
        )
        db.add(request)
        db.commit()
        db.refresh(request)
        return request
    
    @staticmethod
    def approve_request(db: Session, request_id: int, pact_id: int):
        """Approve a join request and create participant"""
        request = db.query(PactJoinRequest).filter(
            PactJoinRequest.id == request_id
        ).first()
        
        if not request:
            return None
        
        # Get pact for circle_id
        pact = db.query(Pact).filter(Pact.id == pact_id).first()
        
        # Create participant
        participant = PactParticipant(
            user_id=request.user_id,
            pact_id=pact_id,
            circle_id=pact.circle_id,
            status=ParticipantStatus.APPROVED
        )
        
        request.status = PactJoinRequestStatus.APPROVED
        request.responded_at = datetime.utcnow()
        
        db.add(participant)
        db.commit()
        
        return request
    
    @staticmethod
    def reject_request(db: Session, request_id: int):
        """Reject a join request"""
        request = db.query(PactJoinRequest).filter(
            PactJoinRequest.id == request_id
        ).first()
        
        if not request:
            return None
        
        request.status = PactJoinRequestStatus.REJECTED
        request.responded_at = datetime.utcnow()
        db.commit()
        
        return request
    
    @staticmethod
    def get_pact_requests(db: Session, pact_id: int):
        """Get all requests for a pact"""
        return db.query(PactJoinRequest).filter(
            PactJoinRequest.pact_id == pact_id
        ).all()
    
    @staticmethod
    def get_user_requests(db: Session, user_id: int):
        """Get all requests from a user"""
        return db.query(PactJoinRequest).filter(
            PactJoinRequest.user_id == user_id
        ).all()
```

---

## Step 4: Add API Endpoint

### New File: `app/api/pact_join_requests.py`

Use the complete file provided: `app/api/pact_join_requests.py`

This includes all endpoints for:
- Sending join requests
- Listing join requests
- Approving requests
- Rejecting requests
- Leaving pacts
- Listing participants

---

## Step 5: Update Auth Endpoints

### Update `app/api/auth.py`

Use the updated version: `app/api/auth_updated.py`

Key changes:
- Register now returns JWT token
- Improved token extraction from Authorization header
- Better error messages
- Added token verification endpoint

---

## Step 6: Register New Routes in Main App

Update your `app/main.py`:

```python
from fastapi import FastAPI
from app.api import auth, circles, pacts, pact_join_requests, verification, wallet, shorts

app = FastAPI()

# Include all routers
app.include_router(auth.router)
app.include_router(circles.router)
app.include_router(pacts.router)
app.include_router(pact_join_requests.router)  # NEW
app.include_router(verification.router)
app.include_router(wallet.router)
app.include_router(shorts.router)
```

---

## Step 7: Update Existing Endpoints

### Update Pact Creation Endpoint

In `app/api/pacts.py`:

```python
@router.post("", response_model=PactResponse)
def create_pact(
    pact: PactCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Create a new pact - now supports public/private"""
    
    circle = db.query(Circle).filter(Circle.id == pact.circle_id).first()
    if not circle:
        raise HTTPException(status_code=404, detail="Circle not found")
    
    new_pact = Pact(
        creator_id=current_user.id,
        circle_id=pact.circle_id,
        title=pact.title,
        description=pact.description,
        stake_amount=pact.stake_amount,
        deadline=pact.deadline,
        verification_type=pact.verification_type,
        required_approvers=pact.required_approvers,
        is_public=pact.is_public,  # NEW
        status=PactStatus.ACTIVE
    )
    
    # Create creator as automatic participant
    creator_participant = PactParticipant(
        user_id=current_user.id,
        pact_id=new_pact.id,
        circle_id=pact.circle_id,
        role=ParticipantRole.CREATOR,
        status=ParticipantStatus.APPROVED
    )
    
    db.add(new_pact)
    db.add(creator_participant)
    db.commit()
    db.refresh(new_pact)
    
    return new_pact
```

### Update Pact List Endpoint

Add filtering for visibility:

```python
@router.get("", response_model=List[PactResponse])
def list_pacts(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    is_public: Optional[bool] = None
):
    """
    List pacts visible to current user.
    - Public pacts: visible to all
    - Private pacts: only visible to circle members and creator
    """
    
    query = db.query(Pact)
    
    # Filter by public/private
    if is_public is not None:
        query = query.filter(Pact.is_public == is_public)
    
    pacts = query.all()
    
    # Filter by visibility
    visible_pacts = []
    for pact in pacts:
        if pact.is_public:
            # Everyone can see public pacts
            visible_pacts.append(pact)
        else:
            # Private pacts: only circle members and creator
            is_member = db.query(Circle).filter(
                Circle.id == pact.circle_id,
                Circle.members.any(User.id == current_user.id)
            ).first()
            
            if is_member or pact.creator_id == current_user.id:
                visible_pacts.append(pact)
    
    return visible_pacts
```

---

## Step 8: Frontend Integration

### Update Frontend API Service

In `src/services/api.ts`:

```typescript
// Pact Services (Updated)
export const pactService = {
  create: (data: any) => api.post('/api/pacts', data),
  list: (params?: any) => api.get('/api/pacts', { params }),
  getById: (id: number) => api.get(`/api/pacts/${id}`),
  update: (id: number, data: any) => api.put(`/api/pacts/${id}`, data),
  uploadProof: (id: number, proofUrl: string) =>
    api.post(`/api/pacts/${id}/upload-proof`, {}, { params: { proof_url: proofUrl } }),
  
  // NEW: Join Request Endpoints
  sendJoinRequest: (pactId: number, message?: string) =>
    api.post(`/api/pacts/${pactId}/join-request`, { request_message: message }),
  
  getJoinRequests: (pactId: number) =>
    api.get(`/api/pacts/${pactId}/join-requests`),
  
  approveJoinRequest: (pactId: number, requestId: number, message?: string) =>
    api.post(`/api/pacts/${pactId}/join-requests/${requestId}/approve`, 
      { response_message: message }),
  
  rejectJoinRequest: (pactId: number, requestId: number, message?: string) =>
    api.post(`/api/pacts/${pactId}/join-requests/${requestId}/reject`, 
      { response_message: message }),
  
  getParticipants: (pactId: number) =>
    api.get(`/api/pacts/${pactId}/participants`),
  
  leavePact: (pactId: number) =>
    api.delete(`/api/pacts/${pactId}/leave`),
  
  getUserJoinRequests: (userId: number) =>
    api.get(`/api/users/${userId}/join-requests`),
};
```

---

## Step 9: Testing Endpoints

### Test Public Pact Creation

```bash
curl -X POST http://localhost:8000/api/pacts \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Learn TypeScript",
    "description": "30 days challenge",
    "circle_id": 1,
    "stake_amount": 5000,
    "deadline": "2026-06-24T00:00:00",
    "is_public": true,
    "verification_type": "document"
  }'
```

### Test Join Request

```bash
curl -X POST http://localhost:8000/api/pacts/1/join-request \
  -H "Authorization: Bearer USER_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "request_message": "I want to join this pact!"
  }'
```

### Test Approve Request

```bash
curl -X POST http://localhost:8000/api/pacts/1/join-requests/1/approve \
  -H "Authorization: Bearer CREATOR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "response_message": "Welcome aboard!"
  }'
```

---

## Step 10: Security Considerations

✅ **Implemented**:
- JWT token-based authentication
- Role-based access control (creator, participant, verifier)
- Visibility checks for private pacts
- Unique constraint on join requests (prevents duplicates)
- User can only see their own requests

⚠️ **Additional Security Measures**:

```python
# In your security module, add rate limiting for join requests
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)

@router.post("/{pact_id}/join-request")
@limiter.limit("5/minute")  # Max 5 requests per minute
def send_join_request(...):
    ...
```

---

## Summary of Files to Replace

| Original File | New File | Action |
|---|---|---|
| `app/models/models.py` | `app/models/models_updated.py` | Replace all content |
| `app/schemas/schemas.py` | `app/schemas/schemas_updated.py` | Replace/Merge |
| `app/api/auth.py` | `app/api/auth_updated.py` | Replace |
| N/A | `app/api/pact_join_requests.py` | Create new |
| N/A | `app/services/pact_join_request_service.py` | Create new (optional) |
| `app/api/pacts.py` | (updated endpoints) | Update specific endpoints |

---

## Database Migration Checklist

- [ ] Backup your current database
- [ ] Create Alembic migration: `alembic revision --autogenerate -m "Add pact public/private and joins"`
- [ ] Review migration file
- [ ] Run migration: `alembic upgrade head`
- [ ] Verify tables created: `PactParticipant`, `PactJoinRequest`
- [ ] Verify new columns: `Pact.is_public`, `User.user_uuid`, etc.

---

## API Documentation Update

Update your `/docs` endpoint by adding docstrings to new endpoints. FastAPI auto-generates Swagger documentation.

Visit: `http://localhost:8000/docs`

---

## Common Issues & Solutions

### Issue: "User not found" after token generation
**Solution**: Ensure `UserService.get_user_by_id()` is implemented correctly.

### Issue: Import errors for new models
**Solution**: Ensure all new enum classes are imported in endpoints.

### Issue: Join request not creating participant
**Solution**: Verify `PactParticipant` table exists and has correct foreign keys.

### Issue: Private pact visibility still showing to non-members
**Solution**: Check circle member query - ensure `Circle.members.any()` is used correctly.

---

## Next Steps

1. ✅ Update models
2. ✅ Update schemas
3. ✅ Add join request endpoints
4. ✅ Update auth endpoints
5. ✅ Update existing pact endpoints
6. ✅ Create database migrations
7. ✅ Run and test
8. ✅ Update frontend API service
9. ✅ Build join request UI components

