# Twiggy Genie 🍽️
### AI-Powered Food Ordering Assistant

Twiggy Genie is a full-stack AI food-ordering demo that allows users to discover restaurants, browse menus, manage their cart, preview orders and track simulated orders through a conversational assistant.

**Project status:** Academic demonstration/prototype. It uses sample restaurant data and simulated order progression. It does not integrate with real restaurants, payment gateways or delivery partners.

## Features

- Restaurant search by city, cuisine, rating, vegetarian preference, price and ETA.
- Restaurant menu browsing and dish selection.
- User signup, login and demo-session access.
- Add dishes, view cart, update quantities and remove items.
- Order preview and explicit confirmation before placement.
- Order tracking and cancellation.
- AI conversational assistant using Groq / OpenAI-compatible APIs.
- MCP server with eight typed tools.
- Backend-enforced dietary and allergen restrictions.
- Order confirmation and validation safeguards.

## Dataset

The project includes:
- 120 restaurants
- 3,000 dishes
- 40 sample evaluation intents

This is demonstration data, not live restaurant inventory.

## Architecture

```mermaid
flowchart TD
    U[User] --> FE[React + Vite Frontend]
    FE --> API[FastAPI Backend]
    FE --> AGENT[AI Agent]
    AGENT --> LLM[Groq LLM]
    AGENT --> API
    MCP[MCP Server] --> API
    API --> DB[(SQLite Database)]
    API --> DATA[Restaurant Dataset]
```

## Technology Stack

| Component | Technology |
|---|---|
| Frontend | React, Vite, JavaScript |
| Backend | Python, FastAPI |
| Database | SQLite |
| AI Model | Groq / OpenAI-compatible LLM |
| Agent | LLM Function Calling |
| MCP | Python MCP SDK |
| Testing | Pytest |

## Project Structure

```text
twiggy-genie/
├── backend/
│   ├── app/main.py
│   ├── scripts/import_dataset.py
│   └── requirements.txt
├── mcp_server/
│   ├── server.py
│   └── requirements.txt
├── genie/
│   ├── src/
│   │   ├── App.jsx
│   │   ├── main.jsx
│   │   ├── services/api.js
│   │   └── style.css
│   └── package.json
├── data/
├── evals/
├── tests/
├── .env.example
├── ARCHITECTURE.md
├── DEPLOYMENT.md
└── README.md
```

## Requirements

- Python 3.11+
- Node.js 20+
- npm
- Git
- Groq API key for full conversational AI functionality.

## Installation and Execution (Windows)

Clone the repository:

```cmd
git clone https://github.com/Zafilkhan/twiggy-genie.git
cd twiggy-genie
```

### 1. Backend

Open Terminal 1:

```cmd
python -m venv .venv
.venv\Scripts\activate
pip install -r backend\requirements.txt
python backend\scripts\import_dataset.py
uvicorn backend.app.main:app --reload --port 8000
```

Backend: http://127.0.0.1:8000

API documentation: http://127.0.0.1:8000/docs

### 2. MCP Server

Open Terminal 2:

```cmd
cd twiggy-genie
.venv\Scripts\activate
pip install -r mcp_server\requirements.txt
set COMMERCE_API_URL=http://127.0.0.1:8000
python mcp_server\server.py
```

MCP endpoint: http://127.0.0.1:8001/mcp

### 3. Frontend

Open Terminal 3:

```cmd
cd twiggy-genie\genie
npm install
npm run dev
```

Open http://localhost:5173

Keep all three terminals running.

## Configure the LLM

Create `.env` in the project root using `.env.example` as a template.

```env
LLM_API_KEY=your_api_key
LLM_PROVIDER=groq
LLM_BASE_URL=https://api.groq.com/openai/v1
LLM_MODEL=llama-3.3-70b-versatile
```

Use a model enabled for your provider account. Never commit `.env` or expose your API key in frontend code.

## Demo Workflow

1. Start the backend, MCP server and frontend.
2. Start a demo session or log in.
3. Search restaurants in a city.
4. Open a restaurant menu.
5. Select a dish and add it to the cart.
6. View and verify the cart.
7. Enter a delivery address.
8. Request an order preview.
9. Explicitly approve the preview before placing the order.
10. Track or cancel an eligible demo order.

Example prompts:

```text
Find vegetarian restaurants in Bengaluru
Show me the menu of Chaat Hub 1
Add Medu Vada to my cart
Show my cart
Preview my order
```

## MCP Tools

1. search_restaurants
2. get_menu
3. add_to_cart
4. view_cart
5. preview_order
6. place_order
7. track_order
8. cancel_order

## Main API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | /health | Backend health |
| POST | /api/auth/signup | Register user |
| POST | /api/auth/login | Login |
| GET | /api/profile | User profile |
| GET | /api/restaurants | Search restaurants |
| GET | /api/restaurants/{id}/menu | Get menu |
| POST | /api/cart/items | Add dish |
| GET | /api/cart | View cart |
| PUT | /api/cart/items/{id} | Update cart item |
| DELETE | /api/cart/items/{id} | Remove cart item |
| POST | /api/orders/preview | Preview order |
| POST | /api/orders/approve | Approve preview |
| POST | /api/orders/place | Place approved order |
| GET | /api/orders/{id} | Track order |
| POST | /api/agent/chat | AI assistant |

Protected API routes require a Bearer token.

## Testing and Evaluation

Run tests from the project root:

```cmd
.venv\Scripts\activate
pip install pytest
pytest -q
```

Run the sample intent evaluation while the backend is running:

```cmd
python evals\run_evals.py --limit 25
```

Results are saved in `evals/results.json`.

**Evaluation note:** The sample intent runner uses heuristic expectation checks. Its pass rate is not a certified semantic model-quality benchmark.

## Security and Limitations

- Passwords are hashed using PBKDF2-SHA256.
- Dietary and allergen restrictions are validated by the backend.
- Order placement requires explicit approval.
- SQLite is used for local demonstration; persistent PostgreSQL is recommended for production.
- ETA is a demo estimate, not a live routing calculation.
- Order status is simulated; there is no real courier or restaurant integration.
- No real payment processing is implemented.
- Configure HTTPS, restricted CORS and production monitoring before public deployment.

## Deployment

See [DEPLOYMENT.md](DEPLOYMENT.md) for deployment guidance. Live deployment should only be considered complete after all service URLs have been tested.

---

**Repository:** https://github.com/Zafilkhan/twiggy-genie

**Made for academic demonstration and learning.**