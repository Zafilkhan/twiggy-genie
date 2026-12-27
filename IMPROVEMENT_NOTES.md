# Twiggy Genie — Improvement Notes

## Changes in this update

### AI agent accuracy
- Reworked the agent system instructions around database-grounded facts.
- Prohibits invented dish names, IDs, prices, eligibility, availability and order states.
- Requires menu retrieval before recommending or adding a dish.
- Requires exact dish ID selection and clarification for ambiguous variants.
- Deduplicates menu context by exact dish ID, not by dish name.

### Groq token and rate-limit handling
- Keeps only the last 8 chat turns and caps each historical message at 1,400 characters.
- Compacts menu, restaurant and cart tool results before sending them back to the model.
- Caps each model completion at 700 tokens.
- Retries HTTP 429 responses up to two times after the provider's retry delay (bounded to 20 seconds).
- This reduces token pressure but cannot override your Groq account's TPM quota.

### Order safety
- The commerce API now rejects order placement unless the exact preview has an approval record.
- The LLM dispatcher requires an explicit affirmative in the current user message before invoking order placement.
- Orders above ₹2,000 require separate high-value approval.
- Delivery address is mandatory before preview creation.
- MCP `place_order` records approval before attempting placement.

### Frontend
- Added account signup and login alongside demo-session entry.
- Added cart quantity increase/decrease controls.
- Preserved verified preview IDs in chat history so a follow-up confirmation can refer to the pending preview.
- Added account and quantity-control styling refinements.

### Verification
- Backend API regression tests: 16 passed.
- Python compileall: passed.
- Dataset import: 120 restaurants and 3,000 dishes imported.
- Supplied evaluation dataset: 40 unique intents.
- Exactly 8 MCP tool declarations remain in the server source.

## Run locally (Windows CMD)

1. Extract this ZIP.
2. In the project root, create `.env` from `.env.example` and add your own `LLM_API_KEY`. Do not share the key.
3. Backend terminal:
   `pip install -r backend\requirements.txt`
   `python backend\scripts\import_dataset.py`
   `uvicorn backend.app.main:app --reload --port 8000`
4. MCP terminal:
   `pip install -r mcp_server\requirements.txt`
   `set COMMERCE_API_URL=http://127.0.0.1:8000`
   `python mcp_server\server.py`
5. Frontend terminal:
   `cd genie`
   `npm install`
   `npm run dev`
6. Open the Vite URL, usually `http://localhost:5173`.

## Before final submission
- Run `pytest -q` from the project root.
- Run `python evals\run_evals.py --limit 40` with backend and an LLM key configured.
- Run `npm run build` in `genie`.
- Verify `/mcp` using MCP Inspector or your intended MCP client.
- Test the eight tools and the complete preview → explicit approval → place workflow.

## Honest limitations
The Vite production build and live MCP Inspector handshake could not be verified in this build environment. The project remains a local demo/prototype: payments, real restaurant dispatch and live courier tracking are not implemented. ETA is an approximation based on the supplied dataset and city-centre proxy.
