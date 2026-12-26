# Twiggy Genie 🍃
### AI-Powered Food Discovery and Ordering Assistant

Twiggy Genie is an AI-powered food ordering assistant that helps users discover restaurants, explore menus, manage carts, and place orders through natural-language conversations.

It combines a React frontend, FastAPI backend, PostgreSQL database, Gemini-powered AI agent, and a remote MCP server to connect conversational AI with food-ordering operations.

## ✨ Key Features

- **Restaurant Discovery:** Search restaurants by city, cuisine, rating, and availability.
- **Menu Exploration:** Browse restaurant menus and filter dishes.
- **Personalized Preferences:** Store dietary preferences, allergens, budget, and delivery address.
- **Smart Food Assistant:** Interact with the assistant using natural language.
- **Cart Management:** Add, update, and remove dishes from a cart.
- **Order Preview:** Review order details before confirmation.
- **Order Confirmation:** Place orders after explicit user confirmation.
- **Order Tracking:** View order status and updates.
- **Dietary Guardrails:** Validate dietary preferences and allergen restrictions.
- **MCP Integration:** Expose food-ordering operations through Model Context Protocol tools.

## 🧠 Technology Stack

| Component | Technology |
|---|---|
| Frontend | React 19, Vite, JavaScript |
| Backend | Python, FastAPI |
| Database | PostgreSQL (Neon) |
| ORM | SQLAlchemy |
| AI Model | Google Gemini |
| AI Tool Integration | Model Context Protocol (MCP) |
| API Communication | REST, HTTP |
| Authentication | Bearer-token based authentication |

## 🏗️ Project Structure

```text
Twiggy_Genie/
├── README.md
├── ARCHITECTURE.md
├── AI_USAGE.md
├── .gitignore
├── backend/
│   ├── app/
│   │   ├── agents/
│   │   ├── api/
│   │   ├── core/
│   │   ├── mcp/
│   │   ├── models/
│   │   ├── schemas/
│   │   └── services/
│   ├── data/
│   ├── scripts/
│   ├── requirements.txt
│   └── create_tables.py
└── frontend/
    ├── src/
    ├── public/
    ├── package.json
    └── vite.config.js
```

## ⚙️ Setup and Installation

### Prerequisites

- Python 3.11 or a compatible Python version
- Node.js and npm
- PostgreSQL database
- Google Gemini API key

### 1. Clone the repository

```bash
git clone <YOUR_GITHUB_REPOSITORY_URL>
cd Twiggy_Genie
```

### 2. Backend setup

```powershell
cd backend

python -m venv .venv
.venv\Scripts\Activate.ps1

pip install -r requirements.txt
```

Create a `backend/.env` file containing your own configuration values:

```env
DATABASE_URL=your_postgresql_connection_string
GEMINI_API_KEY=your_gemini_api_key
AUTH_SECRET_KEY=your_auth_secret
ORDER_CONFIRMATION_SECRET=your_confirmation_secret
TWIGGY_TOKEN=your_evaluation_token
```

Do not commit this file or share its contents.

Create the database tables and seed the dataset:

```powershell
python create_tables.py
python -m scripts.seed_dataset
```

Start the backend:

```powershell
uvicorn app.main:app --reload
```

Backend API documentation:

```text
http://127.0.0.1:8000/docs
```

### 3. Frontend setup

Open another terminal:

```powershell
cd frontend
npm install
```

Create or update `frontend/.env`:

```env
VITE_API_BASE_URL=http://127.0.0.1:8000
```

Start the frontend:

```powershell
npm run dev
```

Open the local URL printed by Vite in your terminal.

## 🔌 MCP Tools

The MCP server provides food-ordering capabilities to the AI assistant through tools such as:

- `search_restaurants`
- `get_menu`
- `add_to_cart`
- `view_cart`
- `preview_order`
- `place_order`
- `track_order`
- `cancel_order`

The MCP server uses Streamable HTTP transport. Its endpoint is:

```text
http://127.0.0.1:8000/mcp
```

## 🛡️ Safety and Validation

Twiggy Genie is designed with ordering safeguards:

- Dietary and allergen validation before adding items to a cart.
- Explicit confirmation before placing an order.
- Confirmation IDs with expiry for order placement.
- Server-side validation of cart and order operations.
- Restaurant availability checks.
- Protection against untrusted instructions embedded in restaurant data.

## 🧪 Testing and Evaluation

The project includes backend test scripts and a dataset-driven evaluation script:

```powershell
python -m scripts.evaluate
```

Use the evaluation dataset and script configuration provided in the repository. Record actual evaluation results before publishing performance claims.

The frontend production build can be checked with:

```powershell
cd frontend
npm run build
```

## 📌 Current Implementation Notes

- Order tracking currently uses periodic polling; it should not be described as SSE or WebSocket streaming.
- Restaurant and dish visuals may use emoji or gradient placeholders where actual image assets are not configured.
- The evaluation script is included, but evaluation metrics should only be published after running it.
- Full integration with the database, Gemini API, MCP client, and deployed frontend should be verified in the target environment.

## 🔮 Future Improvements

- Real-time order tracking using Server-Sent Events or WebSockets.
- Restaurant and dish image integration.
- Persistent conversation history.
- Shared conversation storage for multi-worker deployments.
- More comprehensive automated integration tests.
- Improved evaluation reporting, including latency and tool-call metrics.

## 👩‍💻 Project

**Twiggy Genie** — AI-powered food discovery and ordering assistant.

Built as an AI engineering project demonstrating conversational AI, tool calling, MCP integration, backend APIs, database operations, and frontend development.