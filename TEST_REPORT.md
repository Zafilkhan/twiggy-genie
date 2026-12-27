# Twiggy Genie verification report

Verification performed on the updated project copy before packaging.

## Passed

| Check | Result |
|---|---:|
| Python syntax compilation (`backend`, `mcp_server`, `evals`) | PASS |
| Automated commerce API regression tests | **16 passed** |
| Dataset importer | **120 restaurants and 3,000 dishes imported** |
| Live FastAPI health/profile/restaurant API smoke test | PASS |
| No-key chat fallback calling the commerce API | PASS |
| Mock OpenAI-compatible LLM tool-call loop (`view_cart`) | PASS |
| React JSX syntax transpilation | PASS |
| MCP tool declarations | **8 tools found** |
| 25 supplied intent requests through the local fallback API | 25/25 responses received |

The API regression tests cover authentication, user isolation, profile updates, restaurant/menu access, unique dish IDs and exact database prices, cart quantity limits and totals, diet and allergen checks, closed-restaurant rejection, delivery-address validation, preview/approval/place, the additional approval required above ₹2,000, single-use confirmations, tracking, simulator progression, cancellation, password hashing and the LLM explicit-confirmation gate.

The 25-intent fallback evaluation is recorded in `evals/results.json`. Its heuristic expected-check pass rate is not a validated LLM quality score; the fallback has no full language understanding and should not be used to claim semantic task success.

## Not verified in this build environment

- `npm install` / production `npm run build`: package registry access was unavailable in the build environment. The React JSX syntax check passed, but a complete Vite bundle was not produced here.
- Live MCP Inspector/client handshake: the build environment could not download the MCP SDK. The project pins `mcp[cli]>=1.9,<2` to match the v1 `FastMCP` API; run the MCP server and verify `/mcp` using MCP Inspector on the target Windows machine.
- Real Groq/OpenAI provider call: no private provider API key was supplied. The OpenAI-compatible tool-call loop was exercised against a local mock provider; configure your own key in `.env` to test the actual provider.
- Production deployment, real payment, restaurant dispatch and live courier tracking are outside this local demo.

Do not treat this report as a production certification. Complete the three environment-dependent checks above on the target machine before submission/deployment.

## Follow-up audit patch

- Added `GET /api/agent/status`, which reports whether the backend loaded a non-placeholder LLM key, provider/model/base URL, expected `.env` path, and whether that file exists. It never returns the key.
- Updated Windows launch scripts to share the project `.venv`, fail visibly on dependency-install errors, print service URLs, and pause on exit so errors remain visible.
- Re-ran backend regression tests after this patch: **16 passed**.
- Python compile check: passed.
- Frontend production build remains unverified because the package installation timed out in this environment.


## Accuracy and reliability update

- Replaced the agent instructions with explicit database source-of-truth rules for dish IDs, prices, eligibility and duplicate handling.
- Bounded conversation history to the last 8 messages (1,400 characters each), compacted tool payloads, capped generated output at 700 tokens and added bounded retry handling for provider HTTP 429 responses.
- Added deterministic order-confirmation validation before the LLM tool dispatcher can place an order.
- `place_order` now rejects every unapproved preview at the commerce API layer, including low-value orders.
- MCP `place_order` now records approval through the commerce approval endpoint before placement; high-value approval remains separately required.
- Added frontend signup/login/demo entry and cart quantity controls.
- Backend regression suite after these changes: **16 passed**. Python compileall: **passed**.
- Frontend production build remains unverified in this environment: npm package installation did not complete within the available execution window. Run `npm install` and `npm run build` locally before submission.
