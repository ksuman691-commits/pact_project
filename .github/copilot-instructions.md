# CirclePact Backend API - Project Setup

CirclePact is a social execution network where people create real-world commitments inside trusted circles and stake reputation on completing them.

## Project Overview

**Type:** Python FastAPI Backend API  
**Database:** PostgreSQL  
**Authentication:** JWT  
**Payment Gateway:** Razorpay  
**Key Features:** Pacts, Circles, 4-Point Verification, Wallet/Escrow, Shorts Feed

## Setup Checklist

- [x] Project structure created
- [ ] Dependencies installed (requirements.txt)
- [ ] Database models implemented
- [ ] API endpoints configured
- [ ] Authentication system setup
- [ ] Testing suite prepared
- [ ] Docker configuration ready
- [ ] Documentation complete

## Running the Application

```bash
# Install dependencies
pip install -r requirements.txt

# Set environment variables
cp .env.example .env

# Run database migrations
alembic upgrade head

# Start the server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

## API Documentation

Once running, visit: `http://localhost:8000/docs`
