# Pact Project — Backend Overview

A concise overview of the `pact-project-backend` service, its architecture, and core flows. Diagrams use Mermaid and a soft pastel color palette for readability.

**Highlights**
- **Purpose**: Backend API for creating, managing and verifying pacts and circles.
- **Stack**: FastAPI (or similar ASGI), SQL database, modular `app` package.
- **Key folders**: See code map below for important modules.

**Code map**
- **File**: [pact-project-backend/app/main.py](pact-project-backend/app/main.py) — application entry
- **APIs**: [pact-project-backend/app/api](pact-project-backend/app/api) — route handlers (pacts, circles, auth, wallet)
- **Core**: [pact-project-backend/app/core/config.py](pact-project-backend/app/core/config.py) and [pact-project-backend/app/core/database.py](pact-project-backend/app/core/database.py)
- **Models / Schemas**: [pact-project-backend/app/models/models.py](pact-project-backend/app/models/models.py), [pact-project-backend/app/schemas/schemas.py](pact-project-backend/app/schemas/schemas.py)
- **Services**: [pact-project-backend/app/services/user_service.py](pact-project-backend/app/services/user_service.py)

---

**Color palette (used in diagrams)**
- API / Gateway: #FFEDD5 (warm apricot)
- Core / Business Logic: #DBEAFE (light blue)
- Models / Persistence: #ECFCCB (soft green)
- Services / Workers: #FDE68A (soft amber)
- Database / Storage: #FCE7F3 (pale pink)
- External / Clients: #E6E6FA (lavender)

---

## Architecture Overview

```mermaid
flowchart TD
  subgraph client [Client]
    direction TB
    web["Web / Mobile\n(Client)"]
  end

  subgraph api [API Layer]
    direction TB
    gateway[["API Gateway\n(routers / auth)"]]
  end

  subgraph services [Business Layer]
    direction TB
    auth["Auth Service"]
    pacts["Pacts Controller"]
    circles["Circles Controller"]
    wallet["Wallet Controller"]
  end

  subgraph core [Core / Shared]
    direction TB
    corecfg["Config / Security"]
    models["ORM Models / Schemas"]
  end

  subgraph db [Database]
    direction TB
    postgres[("Postgres / RDS")]
  end

  web -->|HTTPS| gateway
  gateway --> auth
  gateway --> pacts
  gateway --> circles
  gateway --> wallet

  pacts --> models
  circles --> models
  wallet --> models
  auth --> corecfg
  models --> postgres

  classDef clientStyle fill:#E6E6FA,stroke:#bdb9f5,stroke-width:1px
  classDef apiStyle fill:#FFEDD5,stroke:#ffd0a8,stroke-width:1px
  classDef coreStyle fill:#DBEAFE,stroke:#a6c8ff,stroke-width:1px
  classDef modelStyle fill:#ECFCCB,stroke:#c7f089,stroke-width:1px
  classDef serviceStyle fill:#FDE68A,stroke:#f8d36b,stroke-width:1px
  classDef dbStyle fill:#FCE7F3,stroke:#f7c2e0,stroke-width:1px

  class web clientStyle
  class gateway apiStyle
  class auth,corecfg coreStyle
  class pacts,circles,wallet serviceStyle
  class models modelStyle
  class postgres dbStyle
```

> Legend: soft pastel palette keeps diagrams readable in dark or light themes.

---

## Typical Request Flow (Create Pact)

```mermaid
sequenceDiagram
  participant Client
  participant API
  participant Auth
  participant Service
  participant DB

  Client->>API: POST /pacts {payload, token}
  API->>Auth: verify(token)
  Auth-->>API: 200 OK (user id)
  API->>Service: create_pact(user_id, payload)
  Service->>DB: INSERT pact
  DB-->>Service: 201 created
  Service-->>API: pact object
  API-->>Client: 201 Created (pact)
```

---

## Data Model (ER)

```mermaid
erDiagram
  USER {
    integer id PK
    string username
    string email
  }
  PACT {
    integer id PK
    string title
    integer owner_id FK
    datetime created_at
  }
  CIRCLE {
    integer id PK
    string name
    integer owner_id FK
  }
  PACT_JOIN_REQUEST {
    integer id PK
    integer pact_id FK
    integer user_id FK
    string status
  }

  USER ||--o{ PACT: "owns"
  USER ||--o{ CIRCLE: "owns"
  PACT ||--o{ PACT_JOIN_REQUEST: "has"
  USER ||--o{ PACT_JOIN_REQUEST: "requests"
```

---

## Where to look in the code
- Entry point: [pact-project-backend/app/main.py](pact-project-backend/app/main.py)
- API routes: [pact-project-backend/app/api](pact-project-backend/app/api)
- Models: [pact-project-backend/app/models/models.py](pact-project-backend/app/models/models.py)
- Schemas: [pact-project-backend/app/schemas/schemas.py](pact-project-backend/app/schemas/schemas.py)
- Core config & DB: [pact-project-backend/app/core](pact-project-backend/app/core)

---

## Contribution & Local Run
- Create virtualenv and install: `pip install -r pact-project-backend/requirements.txt`
- Run server (example): `uvicorn app.main:app --reload --port 8000`

---

If you'd like, I can:
- generate a PNG/SVG export of the mermaid diagrams,
- add a short README badge section, or
- expand the Data Model with more fields from `models.py`.
