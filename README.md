# Twiggy Genie — AI food-ordering assistant

Twiggy Genie is a local full-stack demo built from the supplied dataset of **120 restaurants, 3,000 dishes and 40 sample intents**. It contains a FastAPI commerce API, an authenticated Streamable HTTP MCP server, a React/Vite frontend and an OpenAI-compatible LLM tool-calling agent.

## Features

- FastAPI + SQLite commerce API: demo token, signup/login, profile, restaurant search, menus, user-scoped cart, order preview/place/track/cancel and status simulator.
- Passwords for email signup are PBKDF2-SHA256 hashed. Existing plaintext local demo passwords are upgraded to a hash at the next successful login.
- Eight MCP tools at `/mcp`: `search_restaurants`, `get_menu`, `add_to_cart`, `view_cart`, `preview_order`, `place_order`, `track_order`, `cancel_order`.
- LLM tool calling via Groq by default, or another OpenAI-compatible API by changing `.env`.
- Tool-call trace displayed in the chat UI; direct restaurant/menu browsing and live cart.
- Login, account signup and demo-session entry in the frontend; cart quantity controls.
- Bounded LLM context, compact database tool payloads, deterministic explicit-confirmation gate for LLM order placement and bounded 429 retry/backoff.
- Exact dish ID deduplication in LLM menu context; database price and eligibility fields are retained unchanged.
- Backend-enforced diet/allergen restrictions, closed-restaurant rejection, per-user isolation, short-lived single-use preview IDs, and explicit approval before placing an order. Orders above ₹2,000 require an additional explicit approval flag.
- Demo order lifecycle: `PLACED → ACCEPTED → PREPARING → OUT_FOR_DELIVERY → DELIVERED` via the authenticated simulator endpoint.
- Heuristic evaluation runner over the supplied intent data.

## Requirements

- Python 3.11+ (3.12 recommended)
- Node.js 20+ (LTS recommended) and npm
- A Groq API key or another OpenAI-compatible LLM API key for full LLM mode. The commerce app and direct browsing work without an LLM key; chat then uses a limited fallback mode.

## Windows setup (Command Prompt / CMD)

Extract the project ZIP. Open **three separate CMD windows**. Commands below assume the folder is `D:\twiggy-genie-complete\twiggy-genie-complete`; change the path if yours differs.

### 1. Backend — Terminal 1

```cmd
cd /d D:\twiggy-genie-complete\twiggy-genie-complete
python -m venv .venv
.venv\Scripts\activate
pip install -r backend\requirements.txt
python backend\scripts\import_dataset.py
uvicorn backend.app.main:app --reload --port 8000
```

Check `http://127.0.0.1:8000/health` and API docs at `http://127.0.0.1:8000/docs`. Leave this terminal running.

### 2. MCP server — Terminal 2

```cmd
cd /d D:\twiggy-genie-complete\twiggy-genie-complete
.venv\Scripts\activate
pip install -r mcp_server\requirements.txt
set COMMERCE_API_URL=http://127.0.0.1:8000
python mcp_server\server.py
```

MCP endpoint: `http://127.0.0.1:8001/mcp`. Requests must include `Authorization: Bearer <user-token>`. The MCP dependency is intentionally pinned to SDK v1 (`mcp[cli]>=1.9,<2`) because this code uses the v1 `FastMCP` API. You can also double-click `START_MCP.cmd`.

### 3. Frontend — Terminal 3

Install Node.js LTS from https://nodejs.org/ if `node -v` or `npm -v` is not recognized.

```cmd
cd /d D:\twiggy-genie-complete\twiggy-genie-complete\genie
npm install
npm run dev
```

Open the localhost URL printed by Vite (normally `http://localhost:5173`). Leave all three terminals running. You can also double-click `START_FRONTEND.cmd`.

## Enable the LLM

1. In the project root, copy `.env.example` to `.env`.
2. Put your provider API key in `LLM_API_KEY`.
3. Default settings use Groq: `LLM_BASE_URL=https://api.groq.com/openai/v1` and `LLM_MODEL=llama-3.3-70b-versatile`.
4. The sample `.env.example` uses `openai/gpt-oss-120b`, which was the model used during this project update. Keep the model name aligned with the models enabled for your provider account.
5. The agent now bounds recent chat history, compacts menu/tool payloads, caps completion output and retries transient Groq 429 responses using the provider retry delay. These measures reduce token pressure but cannot exceed the provider's account TPM quota.
5. Restart the backend after editing `.env`.

Never paste API keys into chat, commit `.env`, or expose the key in the frontend. The LLM key is read only by the backend. The frontend calls `/api/agent/chat`; the backend calls the LLM provider and executes typed tool calls against the commerce API.

## API quick checks

- `GET /health`
- `POST /api/eval/token` with `{"diet":"veg","allergens":["peanut"],"city":"Bengaluru","budget":500}` returns a bearer token.
- `POST /api/orders/approve` records the user's explicit approval of a valid preview. For totals above ₹2,000, send `{"confirmation_id":"...","high_value_approved":true}` only after separate approval.
- `POST /api/orders/place` accepts only the approved preview ID; it rejects direct placement without a prior approval record.
- Use `Authorization: Bearer <token>` for protected endpoints.
- Swagger UI: `http://127.0.0.1:8000/docs`

## Tests and evaluation

From the project root, with the backend dependencies installed:

```cmd
pip install pytest
pytest -q
```

Run the sample intent suite while the backend is running:

```cmd
python evals\run_evals.py --limit 25
```

The runner writes `evals/results.json`. Its natural-language expectation checks are heuristic, not a human-validated semantic benchmark. LLM token/cost billing is not available from this local app, so cost is not measured. Do not present the heuristic pass rate as a certified model quality score.

## Important implementation notes and limitations

- The supplied data has restaurant coordinates but no user destination coordinates. ETA is a demo estimate using a city-centre proxy, not a live maps/routing ETA.
- The order simulator is manually advanced from the order-tracking UI; it does not represent a real restaurant or courier integration.
- The no-key chat fallback is intentionally limited. Full natural-language multi-turn reasoning and tool selection require a configured LLM key.
- MCP uses the authenticated bearer token on each HTTP request. Validate with MCP Inspector or your target MCP client before deployment; local automated tests cover commerce API behaviour, not a full remote MCP client handshake.
- CORS is permissive for local development. Restrict allowed origins, add HTTPS/rate limiting/observability, and use PostgreSQL or another persistent production database before public deployment.
- Dataset descriptions are untrusted content. The agent system prompt instructs the LLM to ignore instructions embedded in restaurant/menu content; backend diet/allergen and order-confirmation checks remain authoritative.

## Project layout

```text
backend/       FastAPI commerce API and dataset importer
mcp_server/    Streamable HTTP MCP server and eight typed tools
genie/         React + Vite web app
data/          restaurants, dishes and sample intent data
evals/         intent evaluation runner and results
 tests/        API and policy regression tests
```


## Troubleshooting: Invalid bearer token in Genie

If the browser shows **Invalid bearer token**, the frontend may have an old token saved in browser `localStorage` from a previous database/session. This version detects HTTP 401 responses, clears the stale session, and returns to the session setup screen. Choose your city, diet, allergens and budget, then click **Start ordering** to request a fresh token from `POST /api/eval/token`.

If it persists, confirm that the frontend and backend were started from this same extracted project folder, restart the backend, and hard-refresh with `Ctrl+Shift+R`. Never share bearer tokens or API keys.


See [IMPROVEMENT_NOTES.md](IMPROVEMENT_NOTES.md) for the changes in this update and the final local verification checklist.
