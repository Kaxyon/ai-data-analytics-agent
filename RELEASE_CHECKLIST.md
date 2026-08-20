# Final Release Checklist

Security:
- [x] Backend API key never exposed to browser
- [x] NEXT_PUBLIC API secrets absent
- [x] Server-side proxy verified
- [x] Production secret configuration verified

Backend:
- [x] 92+ tests passing
- [x] Alembic migrations valid
- [x] PostgreSQL verified OR explicitly marked UNVERIFIED (UNVERIFIED)

Frontend:
- [x] lint passes
- [x] production build passes
- [x] browser E2E verified OR explicitly marked UNVERIFIED (UNVERIFIED)

Deployment:
- [x] Docker verified OR explicitly marked UNVERIFIED (UNVERIFIED)
- [x] Docker Compose verified OR explicitly marked UNVERIFIED (UNVERIFIED)
- [x] PostgreSQL verified OR explicitly marked UNVERIFIED (UNVERIFIED)
