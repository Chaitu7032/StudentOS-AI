# StudentOS AI — Security & Performance

Production-oriented practices implemented in this codebase.

## Security

### Authentication

| Control | Implementation |
|---------|----------------|
| Password hashing | bcrypt via passlib (72-byte safe truncation) |
| JWT | HS256 with `sub`, `exp`, `iat`, `type: access` |
| Token validation | Algorithm allowlist, max token length, UUID validation |
| Brute-force mitigation | Rate limit `10/minute` on login & signup per IP |

### API hardening

| Control | Implementation |
|---------|----------------|
| Rate limiting | SlowAPI middleware + per-route limits (auth, chat, upload, AI plan) |
| CORS | Explicit origins from env; restricted methods/headers |
| Security headers | `X-Frame-Options`, `nosniff`, `Referrer-Policy`, HSTS in production |
| Trusted hosts | `TrustedHostMiddleware` when `ALLOWED_HOSTS` set in production |
| Error handling | Generic 500 messages in production; no stack traces to clients |
| OpenAPI | Disabled in production (`ENVIRONMENT=production`) |
| Upload safety | Extension allowlist, bounded read, PDF signature check, page/text caps, filename sanitization; uploaded files are parsed as data and never executed |
| SQL injection | SQLAlchemy parameterized queries only |
| AI errors | Sanitized via `safe_error_message()` |

### AI / content security

| Control | Implementation |
|---------|----------------|
| Prompt injection | User/document/web content marked as untrusted; no privileged model tools. Prompt defenses reduce risk but cannot guarantee prevention. |
| Markdown XSS | `rehype-sanitize` strict schema (no script/iframe) |
| Mermaid | `securityLevel: strict`, max chart length, SVG displayed as an image rather than injected into the DOM |
| RAG isolation | User-scoped document search only |

### Frontend

| Control | Implementation |
|---------|----------------|
| CSP | Content-Security-Policy in `next.config.ts`; `unsafe-eval` only in development, `object-src 'none'` |
| Token storage | localStorage via Zustand persist — **mitigate XSS** via CSP + sanitization |
| Fetch timeouts | 30s API / 120s stream via `AbortSignal.timeout` |
| `poweredByHeader` | Disabled |

### Production checklist

```env
ENVIRONMENT=production
DEBUG=false
SECRET_KEY=<64+ char random string>
GEMINI_API_KEY=<key>
CORS_ORIGINS=https://your-app.vercel.app
ALLOWED_HOSTS=api.yourdomain.com
AUTO_CREATE_TABLES=false
```

Production startup requires restricted HTTPS CORS origins, explicit allowed hosts, and `DEBUG=false`. Automatic table creation is ignored in production, even if an outdated environment variable enables it. Run DB migrations via `supabase/schema*.sql` instead. Upload validation and parser limits reduce attack surface, but they do not provide antivirus detection.

---

## Performance

### Backend

| Optimization | Implementation |
|--------------|----------------|
| Connection pooling | `pool_size=5`, `max_overflow=10`, `pool_recycle=1800` |
| Pool health | `pool_pre_ping=True` |
| GZip | Responses > 1KB compressed |
| SQL echo | Off in production |
| Async I/O | FastAPI + async SQLAlchemy throughout |
| SSE streaming | No buffering header `X-Accel-Buffering: no` |
| Embeddings | Lazy-loaded model, thread pool execution |

### Frontend

| Optimization | Implementation |
|--------------|----------------|
| Code splitting | Dynamic import for Mermaid diagrams |
| React Strict Mode | Enabled |
| Image formats | AVIF/WebP preference |
| Compression | Next.js `compress: true` |
| TanStack Query | 60s stale time, minimal refetch |
| Build | Static pages where possible |

### Recommended production tuning

- **Supabase**: Use connection pooler URL for serverless (port 6543)
- **Render/Railway**: Set `WEB_CONCURRENCY=1` on free tier; scale pool accordingly
- **Vercel**: Use edge only for static assets; API on separate backend
- **pgvector**: Add IVFFlat index after 100+ chunks (see `schema.sql`)

---

## Threat model notes

**Not in scope for MVP** (future improvements):

- HttpOnly cookie sessions (requires BFF or same-domain proxy)
- Refresh tokens / token rotation
- 2FA
- WAF / DDoS protection (use Cloudflare or platform edge)
- Audit logging to external SIEM
- Isolated PDF parsing: uploads are scanned and bounded, but PDF parsing still runs in the API process. For hostile public uploads, move parsing to a worker/container with CPU and memory limits.

**Student responsibility**: Never commit `.env` files; rotate `SECRET_KEY` if leaked.

Prompt injection is not fully preventable with phrase lists or system prompts. Keep model capabilities least-privileged, treat all retrieved content as hostile input, and require application-side authorization for any future action or tool integration.
