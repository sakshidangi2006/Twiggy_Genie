# Twiggy Genie — System Architecture

## 1. Overview

Twiggy Genie follows a layered architecture in which the React frontend communicates with a FastAPI backend. The backend manages authentication, user preferences, restaurants, menus, carts, and orders.

A Gemini-powered agent interprets natural-language requests and uses MCP tools to perform food-ordering operations.

PostgreSQL stores persistent application data.

## 2. High-Level Architecture

```mermaid
flowchart TD
    U[User] --> FE[React Frontend]

    FE -->|REST API / Bearer Token| BE[FastAPI Backend]

    FE -->|Chat Request| AG[AI Agent - Gemini]

    AG -->|Tool Calls| MCP[MCP Server]

    MCP -->|Tool Execution| S[Application Services]

    BE --> S

    S --> DB[(PostgreSQL / Neon)]

    DB --> S
    S --> BE
    BE --> FE

    MCP --> S
    S --> MCP
    MCP --> AG
    AG --> FE
```

## 3. Technology Layers

### A. Frontend Layer

**Technology:** React 19, Vite, JavaScript, Lucide React.

Responsibilities:

- Display restaurant discovery and menu pages.
- Collect user profile and dietary preferences.
- Manage cart interactions.
- Display order previews and order status.
- Provide the conversational AI interface.
- Communicate with backend APIs.

### B. Backend Layer

**Technology:** Python, FastAPI, SQLAlchemy.

Responsibilities:

- Handle HTTP requests and responses.
- Authenticate users using bearer tokens.
- Validate incoming request data.
- Manage restaurants, dishes, carts, and orders.
- Enforce dietary and allergen restrictions.
- Validate order confirmation before placement.
- Communicate with PostgreSQL.

Main backend modules:

| Module | Responsibility |
|---|---|
| `agents/` | AI agent and conversation management |
| `api/` | REST API routes |
| `core/` | Database, authentication, dependencies, confirmation logic |
| `mcp/` | MCP server and tool definitions |
| `models/` | SQLAlchemy database models |
| `schemas/` | Pydantic request and response schemas |
| `services/` | Business logic and order operations |

### C. AI Agent Layer

**Technology:** Google Gemini.

The AI agent interprets user requests and decides which available tools are needed.

Example:

```text
User:
Find vegetarian food under ₹300.

AI Agent:
1. Understands dietary and budget constraints.
2. Selects the restaurant-search tool.
3. Receives matching restaurants.
4. Retrieves menus when needed.
5. Presents suitable dishes.
```

The agent is intended to ask clarifying questions when required and obtain explicit confirmation before placing an order.

### D. MCP Layer

**Technology:** Model Context Protocol, Streamable HTTP.

The MCP server exposes application functionality as structured tools.

| Tool | Purpose |
|---|---|
| `search_restaurants` | Search restaurants |
| `get_menu` | Retrieve restaurant menus |
| `add_to_cart` | Add dishes to cart |
| `view_cart` | Retrieve cart contents |
| `preview_order` | Generate an order preview |
| `place_order` | Confirm and place an order |
| `track_order` | Retrieve order status |
| `cancel_order` | Cancel an eligible order |

MCP endpoint:

```text
/mcp
```

### E. Database Layer

**Technology:** PostgreSQL hosted on Neon, accessed through SQLAlchemy.

Main entities:

- Users
- Restaurants
- Dishes
- Carts
- Cart Items
- Orders
- Order Items

Simplified entity relationships:

```mermaid
erDiagram
    USERS ||--o{ CARTS : owns
    USERS ||--o{ ORDERS : places
    RESTAURANTS ||--o{ DISHES : offers
    RESTAURANTS ||--o{ CARTS : associated_with
    CARTS ||--o{ CART_ITEMS : contains
    DISHES ||--o{ CART_ITEMS : selected_as
    ORDERS ||--o{ ORDER_ITEMS : contains
    DISHES ||--o{ ORDER_ITEMS : ordered_as
```

## 4. Main Request Flow

### Restaurant Discovery

1. User enters search preferences.
2. Frontend sends a request to the FastAPI backend.
3. Backend applies the requested filters.
4. Database returns matching restaurants.
5. Frontend displays the results.

### AI-Assisted Ordering

1. User sends a natural-language message.
2. The backend passes the request to the AI agent.
3. The agent selects the appropriate MCP tool.
4. The MCP tool executes the requested operation.
5. Results are returned to the agent.
6. The agent generates a natural-language response.
7. Frontend displays the response.

### Order Placement

1. User adds dishes to a cart.
2. Backend validates the cart and applicable restrictions.
3. User requests an order preview.
4. Backend generates a confirmation associated with the preview.
5. User explicitly confirms the order.
6. Backend validates the confirmation and places the order.
7. Order information is stored in PostgreSQL.

## 5. Security and Guardrails

The application uses several layers of validation:

- Bearer-token authentication for protected operations.
- Server-side validation of user and cart data.
- Dietary and allergen checks.
- Restaurant availability checks.
- Confirmation validation before order placement.
- Expiry checks for pending order confirmations.
- Validation of order operations on the backend.

Secrets and credentials are supplied through environment variables and must not be committed to source control.

## 6. State Management and Limitations

- Persistent application data is stored in PostgreSQL.
- Conversation state is currently maintained in process memory with an expiry mechanism.
- Process-local conversation state is not shared between multiple backend workers.
- Order status updates currently use periodic frontend polling rather than SSE or WebSockets.
- Actual restaurant and dish images require configured image assets or image URLs.

## 7. Engineering Trade-offs

| Decision | Reason |
|---|---|
| FastAPI | Lightweight asynchronous Python API framework |
| PostgreSQL | Relational storage for users and order transactions |
| SQLAlchemy | Structured database interaction |
| Gemini | Natural-language understanding and tool selection |
| MCP | Standardized interface between AI and application tools |
| React | Component-based interactive frontend |
| Confirmation-based ordering | Prevent accidental order placement |

## 8. Future Architecture Improvements

- Redis or another shared store for conversation state.
- SSE/WebSocket-based order tracking.
- Automated end-to-end tests.
- More detailed observability and structured logging.
- Improved AI evaluation and cost tracking.
- Production deployment with secure secret management.