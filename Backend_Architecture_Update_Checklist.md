# Backend Architecture Update - Complete Implementation Checklist

## 📋 Overview

This document contains all the guidance and code for your backend updates addressing:
1. ✅ Authentication & Tokens (Register + Login)
2. ✅ Unique ID Strategy (Integer + UUID)
3. ✅ Pact Participant Tracking (user_id, pact_id, circle_id)
4. ✅ Public/Private Pacts (is_public field)
5. ✅ Join Request Workflow (Pending → Approve/Reject)

---

## 📁 Files Provided

### Documentation Files (Read These First):
| File | Purpose |
|------|---------|
| `UPDATED_BACKEND_LOGIC.md` | Complete logic breakdown with diagrams |
| `Q&A_DECISIONS.md` | Detailed Q&A on all your questions |
| `IMPLEMENTATION_GUIDE.md` | Step-by-step implementation guide |
| `Backend_Architecture_Update_Checklist.md` | This file |

### Code Files (Replace/Create These):

#### 1. Models Layer
| File | Action | Details |
|------|--------|---------|
| `app/models/models_updated.py` | **Replace** `models.py` | Added: UUID fields, PactParticipant, PactJoinRequest |

#### 2. Schemas Layer
| File | Action | Details |
|------|--------|---------|
| `app/schemas/schemas_updated.py` | **Merge/Replace** `schemas.py` | Added: Join request schemas, Participant schemas |

#### 3. API Endpoints Layer
| File | Action | Details |
|------|--------|---------|
| `app/api/auth_updated.py` | **Replace** `auth.py` | Token on register + login, better error handling |
| `app/api/pact_join_requests.py` | **Create New** | All join request endpoints |

#### 4. Services Layer (Optional)
| File | Action | Details |
|------|--------|---------|
| `app/services/pact_join_request_service.py` | **Create New** | Helper service for join request logic |

---

## 🚀 Step-by-Step Implementation

### Phase 1: Setup & Backup (5 minutes)

```bash
# 1. Backup current database
cp your_database.db your_database.db.backup

# 2. Backup current code
git add .
git commit -m "Backup before backend updates"

# 3. Create new branch (optional)
git checkout -b feature/public-pacts-and-joins
```

### Phase 2: Code Updates (15 minutes)

#### Step 1: Update Models
```bash
# Option A: Full replacement (recommended)
cp app/models/models_updated.py app/models/models.py

# Option B: Manual merge (if you have custom changes)
# - Add user_uuid field to User
# - Add circle_uuid field to Circle  
# - Add pact_uuid and is_public to Pact
# - Add all new enums (ParticipantRole, ParticipantStatus, etc.)
# - Add PactParticipant model
# - Add PactJoinRequest model
```

#### Step 2: Update Schemas
```bash
# Option A: Full replacement
cp app/schemas/schemas_updated.py app/schemas/schemas.py

# Option B: Manual merge
# - Add UUID fields to responses
# - Add PactParticipantBase, PactParticipantResponse
# - Add PactJoinRequestCreate, PactJoinRequestResponse
# - Add ApproveJoinRequestRequest, RejectJoinRequestRequest
```

#### Step 3: Update Auth Endpoints
```bash
# Full replacement recommended (cleaner code)
cp app/api/auth_updated.py app/api/auth.py
```

#### Step 4: Create Join Request Endpoints
```bash
# Create new file
cp app/api/pact_join_requests.py <your_project>/app/api/pact_join_requests.py

# Update main.py to include router:
# In app/main.py:
from app.api import pact_join_requests
app.include_router(pact_join_requests.router)
```

#### Step 5: Update Existing Pact Endpoints
```bash
# In app/api/pacts.py - Update create_pact():
# Add: is_public=pact.is_public to Pact model creation
# Add: Create creator as PactParticipant with role=CREATOR
#
# In app/api/pacts.py - Update list_pacts():
# Add: Visibility filtering for private pacts
# Add: is_public query parameter support
```

### Phase 3: Database Migration (10 minutes)

```bash
# 1. Generate migration
alembic revision --autogenerate -m "Add pact visibility and join requests"

# 2. Review generated migration file
cat alembic/versions/<latest_migration>.py

# 3. Run migration
alembic upgrade head

# 4. Verify tables
# Check your database for:
# - New columns: pact.is_public, user.user_uuid, circle.circle_uuid
# - New tables: pact_participant, pact_join_request
```

### Phase 4: Update Frontend (10 minutes)

```bash
# In src/services/api.ts - Add/Update:

// For pact creation - add is_public
pactService.create: (data: any) => api.post('/api/pacts', {
  ...data,
  is_public: data.is_public || false
})

// Add join request endpoints
pactService.sendJoinRequest = (pactId: number, message?: string) =>
  api.post(`/api/pacts/${pactId}/join-request`, ...)

pactService.getJoinRequests = (pactId: number) =>
  api.get(`/api/pacts/${pactId}/join-requests`)

pactService.approveJoinRequest = (pactId: number, requestId: number) =>
  api.post(`/api/pacts/${pactId}/join-requests/${requestId}/approve`, ...)

pactService.rejectJoinRequest = (pactId: number, requestId: number) =>
  api.post(`/api/pacts/${pactId}/join-requests/${requestId}/reject`, ...)
```

### Phase 5: Testing (15 minutes)

```bash
# 1. Start backend
cd pact-project-backend
python -m uvicorn app.main:app --reload

# 2. Test endpoints
# Use provided test commands in IMPLEMENTATION_GUIDE.md

# 3. Check documentation
# Visit: http://localhost:8000/docs

# 4. Test public/private visibility
# Create private pact - test non-member can't see
# Create public pact - test anyone can see

# 5. Test join request workflow
# Send request → Check status pending
# Approve request → Check participant created
# Check participant tracking (user_id, pact_id, circle_id)
```

---

## ✅ Verification Checklist

### Models ✓
- [ ] User model has user_uuid field
- [ ] Circle model has circle_uuid field
- [ ] Pact model has pact_uuid field
- [ ] Pact model has is_public field
- [ ] PactParticipant model exists (user_id, pact_id, circle_id)
- [ ] PactJoinRequest model exists
- [ ] All new enums defined (ParticipantRole, ParticipantStatus, PactJoinRequestStatus)

### Schemas ✓
- [ ] UserResponse includes user_uuid
- [ ] CircleResponse includes circle_uuid
- [ ] PactResponse includes pact_uuid and is_public
- [ ] PactParticipantResponse defined
- [ ] PactJoinRequestResponse defined
- [ ] ApproveJoinRequestRequest defined
- [ ] RejectJoinRequestRequest defined

### API Endpoints ✓
- [ ] POST /api/auth/register - Returns token
- [ ] POST /api/auth/login - Returns token
- [ ] GET /api/auth/me - Returns user
- [ ] POST /api/pacts - Supports is_public
- [ ] GET /api/pacts - Filters by visibility
- [ ] POST /api/pacts/{pact_id}/join-request - Create request
- [ ] GET /api/pacts/{pact_id}/join-requests - List requests (creator only)
- [ ] POST /api/pacts/{pact_id}/join-requests/{request_id}/approve - Approve
- [ ] POST /api/pacts/{pact_id}/join-requests/{request_id}/reject - Reject
- [ ] GET /api/pacts/{pact_id}/participants - List participants
- [ ] DELETE /api/pacts/{pact_id}/leave - User leaves pact

### Database ✓
- [ ] Migration created successfully
- [ ] New tables created (pact_participant, pact_join_request)
- [ ] New columns added (user_uuid, circle_uuid, pact_uuid, is_public)
- [ ] Unique constraints applied
- [ ] Foreign keys created

### Frontend Integration ✓
- [ ] API service updated with new endpoints
- [ ] Pact creation includes is_public option
- [ ] Join request UI components created
- [ ] Participant list UI implemented
- [ ] Visibility filter working

---

## 🔄 Migration Path (If Existing Data)

### For Existing Users/Circles/Pacts:

```python
# Script to add UUIDs to existing records
from sqlalchemy import text
import uuid

# In your migration or startup script:
def populate_uuids(db_session):
    """Generate UUIDs for existing records"""
    
    # Users
    users = db_session.query(User).filter(User.user_uuid == None).all()
    for user in users:
        user.user_uuid = str(uuid.uuid4())
    
    # Circles
    circles = db_session.query(Circle).filter(Circle.circle_uuid == None).all()
    for circle in circles:
        circle.circle_uuid = str(uuid.uuid4())
    
    # Pacts
    pacts = db_session.query(Pact).filter(Pact.pact_uuid == None).all()
    for pact in pacts:
        pact.pact_uuid = str(uuid.uuid4())
        # Set default is_public to False (private)
        pact.is_public = False
    
    db_session.commit()
```

---

## 📊 API Changes Summary

### Backward Compatibility

| Endpoint | Change | Impact |
|----------|--------|--------|
| POST /api/auth/register | Now returns token | **Breaking** - clients must update |
| POST /api/auth/login | Token structure unchanged | ✅ Compatible |
| POST /api/pacts | New optional is_public param | ✅ Backward compatible (defaults to false) |
| GET /api/pacts | New filtering logic | ⚠️ May filter out private pacts - Update clients |

### Recommended Client Updates

```typescript
// OLD (broken after update)
async function register(userData) {
  const response = await api.post('/api/auth/register', userData);
  // response.user only - NO TOKEN
  return response;
}

// NEW (works with update)
async function register(userData) {
  const response = await api.post('/api/auth/register', userData);
  // response has: access_token, token_type, user
  localStorage.setItem('token', response.access_token);
  return response;
}
```

---

## 🔐 Security Checklist

- [ ] All endpoints check authorization (JWT token)
- [ ] Pact visibility enforced (private pacts hidden from non-members)
- [ ] Join request uniqueness enforced (user can't request twice)
- [ ] Only creator can approve/reject requests
- [ ] UUIDs used in public APIs (not sequential integer IDs)
- [ ] Rate limiting considered for join requests
- [ ] Input validation on request_message field
- [ ] SQL injection protection (using SQLAlchemy ORM)

---

## 🐛 Troubleshooting

### Issue: "Column 'user_uuid' not found"
**Solution**: Run migration → `alembic upgrade head`

### Issue: "PactParticipant import error"
**Solution**: Ensure models_updated.py is properly copied → Restart app

### Issue: "PactJoinRequest endpoint 404"
**Solution**: Verify pact_join_requests.py included in main.py → Check router include

### Issue: "Private pact still visible to non-members"
**Solution**: Check visibility filtering in GET /api/pacts → Ensure circle member query is correct

### Issue: "UUID not auto-generating"
**Solution**: Verify `default=lambda: str(uuid.uuid4())` in model definition

---

## 📞 Questions?

Refer to these documents for detailed explanations:
- **"Why tokens on both register & login?"** → `Q&A_DECISIONS.md` #1
- **"Integer or UUID primary key?"** → `Q&A_DECISIONS.md` #2
- **"How to generate unique IDs?"** → `Q&A_DECISIONS.md` #3
- **"Participant tracking structure?"** → `Q&A_DECISIONS.md` #4
- **"Public/private pact logic?"** → `Q&A_DECISIONS.md` #5

---

## 📚 Next Steps After Implementation

1. ✅ Implement all code changes
2. ✅ Run tests on all endpoints
3. ✅ Update frontend components for:
   - Public/Private toggle when creating pacts
   - Join request UI
   - Participant list display
   - Join request notifications
4. ✅ Update API documentation
5. ✅ Deploy to staging
6. ✅ Deploy to production

---

## 📈 Monitoring After Deployment

```
Monitor these metrics:
- Join request success rate
- Average approval time
- Private pact visibility errors
- UUID collision rate (should be 0)
- API endpoint response times
```

---

**Last Updated**: May 25, 2026
**Version**: 1.0
**Status**: Ready for Implementation
