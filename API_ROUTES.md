# API Routers Configuration

This file demonstrates how the API routes are structured.

## Router Organization

Each module in `app/api/` handles a specific domain:

- **auth.py** - Authentication and user sessions
- **circles.py** - Circle/group management
- **pacts.py** - Pact creation and management
- **verification.py** - 4-point verification system
- **wallet.py** - Wallet and transaction handling
- **shorts.py** - Shorts feed and reactions

## Request/Response Flow

All endpoints follow this pattern:

1. Request arrives at endpoint
2. Current user is validated (via JWT token in Authorization header)
3. Request data is validated using Pydantic schemas
4. Business logic executed via service layer
5. Response returned with appropriate status code

## Authentication

Include JWT token in header:
```
Authorization: Bearer <your_token>
```

## Error Handling

Standard HTTP status codes:
- 200 OK - Successful
- 201 Created - Resource created
- 400 Bad Request - Invalid input
- 401 Unauthorized - Authentication failed
- 403 Forbidden - Access denied
- 404 Not Found - Resource not found
- 500 Server Error - Internal error
