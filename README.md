# CirclePact Backend API

A production-ready Python FastAPI backend for CirclePact - a social execution network where people create real-world commitments inside trusted circles and stake reputation on completing them.

## Features

- **User Authentication** - JWT-based authentication with secure password hashing
- **Pacts** - Create structured commitments with deadlines and verification methods
- **Circles** - Form trusted groups for accountability
- **4-Point Verification System** - Verify pact completion with structured questions:
  - Completion (Was outcome clearly completed?)
  - Authenticity (Was proof authentic and believable?)
  - Rule Adherence (Was pact completed per original rules?)
  - Reputation Confidence (Would you stake your own reputation?)
- **Wallet & Escrow** - Manage funds and stakes safely
- **Shorts Feed** - Vertical scroll feed for live outcome entertainment
- **Reputation System** - Build credibility through verified execution
- **Payment Integration** - Razorpay integration for transactions

## Project Structure

```
app/
├── api/              # API endpoints
│   ├── auth.py      # Authentication endpoints
│   ├── circles.py   # Circle management
│   ├── pacts.py     # Pact CRUD operations
│   ├── verification.py  # 4-point verification
│   ├── wallet.py    # Wallet & transactions
│   └── shorts.py    # Shorts feed
├── models/          # SQLAlchemy database models
├── schemas/         # Pydantic request/response schemas
├── services/        # Business logic services
├── core/
│   ├── config.py    # Configuration management
│   ├── database.py  # Database connection
│   └── security.py  # JWT & password utilities
└── main.py         # FastAPI application
```

## Installation

### Prerequisites
- Python 3.10+
- PostgreSQL 13+
- pip/virtualenv

### Setup

1. **Clone and navigate to project:**
```bash
cd pact-project
```

2. **Create virtual environment:**
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. **Install dependencies:**
```bash
pip install -r requirements.txt
```

4. **Configure environment:**
```bash
cp .env.example .env
```

Edit `.env` with your configuration (database URL, JWT secret, Razorpay keys, etc.)

5. **Run database migrations (when setup):**
```bash
alembic upgrade head
```

6. **Start the server:**
```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

## API Documentation

Once running, visit:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

## Core API Endpoints

### Authentication
- `POST /api/auth/register` - Register new user
- `POST /api/auth/login` - Login and get JWT token
- `GET /api/auth/me` - Get current user profile

### Circles
- `POST /api/circles` - Create circle
- `GET /api/circles` - List circles
- `GET /api/circles/{circle_id}` - Get circle details
- `POST /api/circles/{circle_id}/join` - Join circle
- `POST /api/circles/{circle_id}/leave` - Leave circle

### Pacts
- `POST /api/pacts` - Create pact
- `GET /api/pacts` - List pacts
- `GET /api/pacts/{pact_id}` - Get pact details
- `PUT /api/pacts/{pact_id}` - Update pact
- `POST /api/pacts/{pact_id}/upload-proof` - Upload proof

### Verification (4-Point Test)
- `POST /api/verifications/{pact_id}` - Submit verification
- `GET /api/verifications/{pact_id}` - Get verifications
- `GET /api/verifications/{pact_id}/stats` - Get verification stats

### Wallet
- `GET /api/wallet` - Get wallet balance
- `POST /api/wallet/deposit` - Deposit funds
- `POST /api/wallet/withdraw` - Withdraw funds
- `GET /api/wallet/transactions` - Get transaction history

### Shorts Feed
- `GET /api/shorts/feed` - Get shorts feed (paginated)
- `POST /api/shorts/{short_id}/react` - React to short (support/challenge)
- `POST /api/shorts/{short_id}/view` - Record view
- `GET /api/shorts/{short_id}` - Get short details

## Database Models

### User
- Basic authentication and profile
- Reputation scoring
- Circle memberships
- Pact creation history

### Pact
- Title, description, stake amount
- Deadline and status tracking
- Verification type and required approvers
- Proof URL for submitted evidence

### Circle
- Group management with owner
- Public/private settings
- Member list
- Associated pacts

### Verification
- 4-question response tracking
- Confidence scoring
- Verifier reputation tracking

### Wallet
- Balance tracking
- Escrow management for staked pacts
- Transaction history
- Rewards earned

### Short
- Pact-linked video content
- View and reaction counts
- Confidence score (support % vs challenge %)
- Reactions feed

## Key Features Explained

### 4-Point Verification System
Each verifier must answer:
1. **Completion** (40% weight) - Was outcome achieved?
2. **Authenticity** (30% weight) - Is proof genuine?
3. **Rule Adherence** (20% weight) - Were rules followed?
4. **Reputation Confidence** (10% weight) - Would you stake reputation?

Confidence scores are calculated and required negative votes include explanations.

### Shorts Feed
- Live outcome entertainment with vertical scrolling
- Real-time confidence scoring
- Community reactions (support/challenge votes)
- Trending based on engagement and confidence

### Wallet & Escrow
- Safe fund management for pact stakes
- Automatic escrow locking when pact created
- Reward distribution on verified completion
- Penalty system for failed pacts

## Testing

Run tests:
```bash
pytest tests/
```

## Docker

Build image:
```bash
docker build -t circlepact-api .
```

Run container:
```bash
docker run -p 8000:8000 --env-file .env circlepact-api
```

## Deployment

Recommended production stack:
- **Server**: AWS EC2 / DigitalOcean
- **Database**: AWS RDS PostgreSQL
- **Storage**: AWS S3 (proof files)
- **Cache**: Redis
- **Queue**: Celery (for background tasks)
- **Monitoring**: DataDog / Sentry

## Security Considerations

- JWT tokens expire after configured duration
- Passwords hashed with bcrypt
- CORS restricted in production
- SQL injection prevention via SQLAlchemy ORM
- Input validation with Pydantic
- Rate limiting (to be implemented)
- API key authentication (to be implemented)

## Performance Optimization

- Database connection pooling configured
- Indexes on frequently queried fields
- Redis caching layer available
- Celery for async tasks
- Pagination on list endpoints

## Future Enhancements

- [ ] Payment gateway full integration
- [ ] AI-powered proof verification
- [ ] Advanced reputation algorithms
- [ ] Mobile app support
- [ ] WebSocket for real-time updates
- [ ] Advanced analytics dashboard
- [ ] Email notifications
- [ ] SMS reminders
- [ ] Leaderboards
- [ ] Public prediction markets

## Contributing

1. Create feature branch
2. Make changes
3. Write tests
4. Submit pull request

## License

MIT

## Support

For issues and questions, contact the development team.
