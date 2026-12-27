# Deployment guide (submission/demo)

## Recommended deployment: one Docker host / VPS

This repository now includes a Docker Compose deployment for the React frontend, FastAPI commerce API, and MCP server. Use a Linux VPS with Docker Engine + Compose plugin. Configure DNS and HTTPS with a reverse proxy (Caddy/Traefik/Nginx) before exposing it publicly.

### 1. Configure secrets and public URLs

Copy `.env.example` to `.env` and set:

- `LLM_API_KEY`: provider API key (server-side only; never put it in `genie/.env` or browser code).
- `LLM_MODEL`: model available to your provider account.
- `VITE_API_URL`: public HTTPS URL of the backend, e.g. `https://api.example.com` (this is embedded at frontend build time).
- `CORS_ORIGINS`: exact frontend origin(s), comma-separated, e.g. `https://app.example.com`.

The Compose file uses the local development URL by default. Do not deploy with localhost URLs for a remote browser.

### 2. Build and start

```bash
docker compose up --build -d
docker compose ps
docker compose logs -f backend mcp frontend
```

Frontend: `http://YOUR_HOST:8080`  
Backend health: `http://YOUR_HOST:8000/health`  
Backend docs: `http://YOUR_HOST:8000/docs`  
MCP Streamable HTTP: `http://YOUR_HOST:8001/mcp`

The SQLite database is stored in the named `twiggy_data` volume. Back it up before upgrades. The dataset is imported when the backend image is built.

### 3. Production exposure

Put a TLS reverse proxy in front of the services. Publish only the frontend and backend publicly unless your MCP client needs remote MCP access. Restrict CORS to the actual frontend origin. Add rate limiting, request-size limits, monitoring, backups, and a managed database before real users or payments.

## Deployment limitations (must be disclosed in a submission)

- This is a demonstration ordering simulator, not connected to real restaurants, payment gateways, maps, or delivery providers.
- SQLite is suitable for a single-instance demo; use PostgreSQL for concurrent production workloads.
- MCP transport and bearer-token behavior must be verified with the target MCP client/Inspector in the deployment environment.
- LLM provider calls require a valid account key, enabled model, and provider quota. Run a real live chat test after deployment.
- The evaluation runner uses heuristic checks, not a human-rated benchmark; it does not calculate provider billing cost.
- Do not use real payment details or sensitive personal data in this demo.
