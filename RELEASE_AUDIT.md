# Twiggy Genie release audit

Audit scope: source files contained in the supplied `twiggy-genie-audited.zip` plus deployment packaging changes in this release.

## Verified in this environment

- Python compilation: passed (`compileall` for backend, MCP server, evaluation and tests).
- Backend/API regression suite: 16 passed.
- Dataset files are present: 120 restaurants, 3,000 dishes, and 40 sample intents (source dataset README and JSON payloads).
- Environment secrets are not bundled; `.env` is excluded and `.env.example` contains placeholders only.
- Docker Compose, backend persistent-volume entrypoint, frontend container build, and deployment guide added.

## Not verified / must be tested before claiming production readiness

- Frontend `npm install` did not complete within the available build window; consequently `npm run build` is not certified in this audit.
- No live provider API key was available for an end-to-end Groq/OpenAI call.
- MCP Inspector/client handshake was not run; test against the intended MCP client after deployment.
- Docker image build and public-host deployment were not run in this environment.
- Security hardening for public production (rate limiting, HTTPS termination, CSRF strategy where applicable, monitoring, backups, managed PostgreSQL, abuse controls) remains an operator/deployment task.

## Submission claims

Describe this as a full-stack AI food-ordering **demo/prototype** with an LLM tool-calling integration, commerce API, MCP server, and simulated order lifecycle. Do not claim real restaurant fulfillment, payment processing, live courier tracking, production SLA, or fully verified cloud deployment.


## Follow-up accuracy and workflow fixes

- LLM system instructions now require database-grounded dish IDs, prices and eligibility; prohibit invented values; and define the menu-to-cart workflow.
- LLM context is bounded and tool results are compacted to reduce Groq TPM pressure; output length is capped and 429 responses use bounded retry/backoff.
- Order placement now requires an explicit backend approval record for all order totals. The LLM dispatcher also checks for an unambiguous affirmative in the current user turn before invoking placement.
- MCP placement records approval through the approval endpoint before placement; high-value orders still require separate approval.
- Frontend now exposes signup/login as well as demo session entry, and supports cart quantity updates.
- Reverification: **16 backend tests passed**, Python compileall passed. Frontend Vite build and live MCP Inspector handshake remain unverified because dependency installation/client tooling were not available in this run.
