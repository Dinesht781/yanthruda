# Yanthruda Production Readiness & Security Checklist

Future work required before deploying **Yanthruda** to a public or multi-user production environment.

---

## 1. API Key & Secrets Management (Critical)
- [ ] **Remove client-side API key input for public SaaS deployments:**
  - Remove the per-request `api_key` field from `ChatRequest` in `backend/app/models.py`.
  - Remove the API key input and `localStorage` (`yanthruda_api_key`) persistence from `SettingsModal` / `App` in `frontend/` and `backend/static/index.html`.
- [ ] **Use server-side secrets only:**
  - Configure `GEMINI_API_KEY` solely via environment variables or a cloud secret manager (e.g., AWS Secrets Manager, GCP Secret Manager, Azure Key Vault) on the backend.
  - Ensure no endpoint or error message ever echoes back API keys or secret values.
- [ ] **If keeping BYOK (Bring Your Own Key) for a self-hosted/developer mode:**
  - Clearly label the deployment as local/self-hosted.
  - Avoid storing raw API keys in `localStorage` (keep in memory for the current session only, or encrypt server-side behind authenticated user sessions).
  - Ensure reverse proxies, APMs, and backend logs never log `api_key` or request bodies.

## 2. Authentication, Authorization & Multi-User Isolation
- [ ] **Add user authentication** (e.g., OAuth2 / OIDC / JWT sessions) before exposing `/api/*` endpoints publicly.
- [ ] **Isolate user data & conversations:**
  - Move conversation history from browser `localStorage` to a per-user server database (PostgreSQL / SQLite / etc.) scoped by authenticated user ID.
  - Replace the single shared `backend/data/notes.json` in `backend/mcp_server/server.py` with per-user storage so users cannot read or overwrite each other's notes.

## 3. Network, CORS & Transport Security
- [ ] **Restrict CORS origins** in `backend/main.py` (replace `allow_origins=["*"]` with explicit production frontend domain(s)).
- [ ] **Enforce HTTPS / TLS** at the reverse proxy / load balancer so all API calls and SSE streams are encrypted in transit.
- [ ] **Add rate limiting & usage quotas** per user/IP on `/api/chat`, `/api/chat/stream`, and `/api/tools/execute` to prevent abuse and unexpected LLM billing spikes.

## 4. Frontend & Supply-Chain Hardening
- [ ] **Eliminate unpinned external CDN scripts** in `backend/static/index.html` (`unpkg.com`, `cdn.tailwindcss.com`, etc.) — serve the compiled Vite bundle (`frontend/dist`) directly from FastAPI in production.
- [ ] **Add Content Security Policy (CSP)** headers (and Subresource Integrity if any external assets remain) to mitigate XSS attacks.
- [ ] **Sanitize rendered Markdown HTML** (e.g., pass `marked.parse(...)` output through `DOMPurify.sanitize(...)`) before rendering via `dangerouslySetInnerHTML` to prevent stored/reflected XSS from LLM or fetched web content.

## 5. Observability, Reliability & Testing
- [ ] **Structured logging & health probes** (separate liveness vs. readiness checks, including MCP server health without exposing sensitive diagnostics).
- [ ] **Automated tests** covering authentication, rate limiting, error responses, and end-to-end UI flows.
