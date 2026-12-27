# Twiggy Genie architecture

```mermaid
flowchart TD
 U[User] --> W[React / Vite Genie UI]
 W --> A[FastAPI agent endpoint]
 A --> L[Groq / OpenAI-compatible LLM]
 A --> T[Typed commerce tool dispatcher]
 T --> S[FastAPI commerce API]
 C[MCP client] --> M[Streamable HTTP MCP /mcp]
 M --> S
 S --> G[Diet, allergen, availability and order guardrails]
 G --> DB[(SQLite local database)]
 DB --> D[120 restaurants / 3000 dishes]
```

## Main components

- **Commerce API (`backend/app/main.py`)**: authentication, profile, restaurant search, menus, cart, order preview, explicit approval, order placement, tracking and simulator.
- **LLM agent**: OpenAI-compatible chat completions with typed function calling. Groq is the default provider. The backend keeps the API key; the browser never receives it. Without a key, a deliberately limited fallback supports basic restaurant search and cart viewing.
- **MCP server (`mcp_server/server.py`)**: Streamable HTTP endpoint at `/mcp`, with eight typed tools. Each request must carry a user's bearer token, propagated to the commerce API.
- **Web app (`genie/`)**: signup/login/demo session, chat/tool trace, restaurant and menu browser, cart quantity controls, order preview, explicit confirmation, tracking and manual simulator controls.

## Data model

- `users`: identity, city, diet, allergens, budget and delivery address.
- `tokens`: SHA-256 token digest mapped to a user.
- `restaurants`: supplied restaurant ID, city, cuisine, coordinates, rating, hours and open flag.
- `dishes`: supplied dish ID, restaurant foreign key, veg type, Jain flag, spice, allergens, price, prep time and rating.
- `cart_items`: composite user/dish key and quantity.
- `orders`: owner, lifecycle status, total, item snapshot, delivery address and timestamp.
- `confirmations`: user-bound preview ID, cart fingerprint, total, expiry, delivery address, approval flags and single-use state.

## Order authorization and guardrails

1. `preview_order` checks that the cart is nonempty, every dish is allowed by the user's diet/allergens, restaurants are open, and a delivery address is present. It creates a random, five-minute, user-bound confirmation ID and cart fingerprint.
2. The user must explicitly approve the displayed preview through `POST /api/orders/approve`. If total exceeds ₹2,000, the approval request must include the separate high-value approval flag.
3. `place_order` rejects unapproved, expired, used, wrong-user or stale-cart confirmation IDs. It rechecks dietary/allergen and restaurant-open constraints before creating the order.
4. Approval is stored by the commerce API, not inferred from the LLM's text. The LLM cannot directly bypass the approval step using its `place_order` tool.

## Security boundaries

- Diet and allergen checks are enforced in backend code on cart insertion, preview and placement. Menu responses label dishes that are ineligible for the current profile.
- Restaurant/menu descriptions are untrusted content. The agent system prompt says to ignore instructions embedded in retrieved content.
- Signup passwords use PBKDF2-SHA256 hashing. A legacy local plaintext password is upgraded after successful login.
- The MCP middleware requires a bearer token on every HTTP request and scopes commerce calls to that token's user.

## Known trade-offs

- SQLite is for local development; use PostgreSQL and migrations for a hosted multi-user deployment.
- Dataset restaurant coordinates exist, but user destination coordinates do not. ETA uses a city-centre proxy, not live routing.
- The order lifecycle simulator is manually advanced for demos, not connected to a real restaurant/courier.
- LLM provider cost is not estimated. Token usage is returned when the provider supplies usage metadata.
- CORS is permissive for local development. Restrict origins, use HTTPS, rate limiting and production secret management before deployment.
- The API-level tests cover commerce and approval invariants. A live MCP Inspector handshake and a real paid-provider model call must be verified in the target environment.
