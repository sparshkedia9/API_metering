# AGENTS.md — API Key and Usage Metering Service

Guide for AI coding agents working in this repository.

## Project overview

A backend platform where developers register, log in, generate API keys, and use
those keys to call protected APIs. The backend validates every request, records
usage, enforces quotas and rate limits, and shows usage on a dashboard.
(A simplified version of the API key systems used by OpenAI and Stripe.)

## ⚠️ This is a LEARNING project — follow these rules strictly

The owner is learning Python backend development and FastAPI. The goal is
understanding, not just finished code.

1. **Explain before coding.** Before implementing anything, explain what will be
   built, why, how it works, which concepts are involved, and how it connects to
   the rest of the project. Do not write or modify code until the owner approves.
2. **Explain every file.** For every file created or modified: what it does, why
   it's needed, why the code is written that way, and how it interacts with other files.
3. **Keep code beginner-friendly.** Simple, readable Python. No unnecessary
   abstractions or design patterns. Clean, modular structure.
4. **One task at a time.** Do not start the next task until the current one is
   understood and approved. Large phases are split into small numbered features.
5. **Never overwrite blindly.** Inspect an existing file before changing it,
   explain the intended change, and preserve existing functionality.
6. **No extra features.** Only implement what the current phase asks for.
   Do not jump ahead to future phases.
7. **No new technologies or packages without explaining why and getting approval.**
8. **Ask before major architectural decisions.** When there are several options,
   explain them and recommend the simplest appropriate one.

### Workflow for every task
1. Explain the task and concepts → 2. List files to create/modify → 3. Wait for
approval → 4. Implement → 5. Explain the code section by section → 6. Explain how
to test → 7. Show how to try any endpoint in Swagger UI → 8. Check for errors →
9. Summarize what was learned and what comes next.

### Explaining and testing endpoints
For each new or changed endpoint, explain: purpose, HTTP method and URL, body,
headers and parameters, expected response and status code, and possible error
responses. Explain HTTP concepts (methods, status codes, headers, Bearer tokens,
JSON) as they become relevant.

**Do not use or mention Postman.** The owner decided (2026-12-02) not to learn it.
For hands-on testing, use FastAPI's built-in **Swagger UI at `/docs`**
("Try it out" → "Execute"; the 🔓 Authorize button has separate `JWT` and
`APIKey` boxes). Agents verify endpoints themselves with scripts (see
"Verifying changes"), but report results honestly; never just claim it works.

## Tech stack

Python 3.13 · FastAPI · PostgreSQL 18 · SQLAlchemy 2.x (**synchronous**) ·
Pydantic v2 · JWT · Redis (rate limiting, later phase) · HTML/CSS/JS frontend
(later phase) · Swagger UI (`/docs`) for manual testing · Git/GitHub · Docker (later phase).

Approved packages so far (see `requirements.txt`): `fastapi`, `uvicorn`,
`SQLAlchemy`, `psycopg2-binary`, `pydantic`, `pydantic-settings`,
`email-validator`, `pwdlib[argon2]`, `PyJWT`. Pin exact versions with `==`.

## Project structure

```
app/
├── main.py          # creates FastAPI app, runs create_all, registers routers under /api
├── config.py        # Settings (pydantic-settings) loaded from .env
├── database.py      # engine, SessionLocal, Base, get_db() dependency
├── security.py      # password hashing, JWT create/decode, generate_api_key, hash_api_key
├── dependencies.py  # get_current_user (JWT guard), get_current_api_key (API key guard)
├── models/          # user.py, api_key.py; every model must be imported in models/__init__.py
├── schemas/         # user.py, api_key.py (Pydantic request/response schemas)
└── routers/         # health.py, auth.py, api_keys.py, products.py (one router per feature area)
```

## Commands (Windows, PowerShell, run from the project root)

```powershell
.\venv\Scripts\Activate.ps1                  # activate the virtual environment
pip install -r requirements.txt              # install dependencies
uvicorn app.main:app --reload                # run the server (NOT "main:app")
```

- API docs (Swagger): http://127.0.0.1:8000/docs
- `psql` is not on PATH: use `& "C:\Program Files\PostgreSQL\18\bin\psql.exe"`.

## Current endpoints

| Method | URL | Auth | Success | Errors |
|---|---|---|---|---|
| GET | `/api/health` | — | 200 | 503 (DB down) |
| POST | `/api/auth/register` | — | 201 | 409, 422 |
| POST | `/api/auth/login` | — | 200 + JWT | 401, 403, 422 |
| GET | `/api/auth/me` | Bearer JWT | 200 | 401, 403 |
| POST | `/api/keys` | Bearer JWT | 201 + full key (shown once) | 401, 422 |
| GET | `/api/keys` | Bearer JWT | 200 (list, newest first) | 401 |
| GET | `/api/keys/{key_id}` | Bearer JWT | 200 | 401, 403, 404, 422 |
| DELETE | `/api/keys/{key_id}` | Bearer JWT | 200 (soft revoke, idempotent) | 401, 403, 404, 422 |
| GET | `/api/v1/products` | Bearer API key | 200 (list) | 401, 403 |
| GET | `/api/v1/products/{product_id}` | Bearer API key | 200 | 401, 403, 404, 422 |

## Coding conventions

- **SQLAlchemy 2.0 style:** `Mapped[...]` + `mapped_column(...)`, `select(...)`,
  `db.scalars(...)`, `db.get(Model, id)`. Synchronous sessions only.
- **Models vs schemas are separate.** Never return a model directly without a
  `response_model`; secrets (`hashed_password`, key hashes) must never appear in responses.
- **New models** must be imported in `app/models/__init__.py`, or `create_all` won't create them.
- **`create_all` only creates missing tables** — it never alters existing ones.
  Changing an existing table needs a migration tool (Alembic — requires approval first).
- **Routers** use a feature prefix (e.g. `/auth`) and are included in `main.py` with `prefix="/api"`.
- **JWT-protected endpoints** (account/key management) use
  `current_user: User = Depends(get_current_user)`.
- **API-key-protected endpoints** (the public `/api/v1/...` API) use
  `api_key: ApiKey = Depends(get_current_api_key)`; the owner is `api_key.user`.
- The two `HTTPBearer` instances have different `scheme_name`s (`JWT`, `APIKey`) so Swagger
  shows separate Authorize boxes. Keep it that way for any new bearer scheme.
- **Emails are lowercased** before storing and before lookup.
- **Ownership:** never return or change another user's resources. Owner's choice for
  API keys: **404** if the key ID doesn't exist, **403** if it exists but belongs to
  another user (a deliberate trade-off: clearer errors, but it reveals that the ID exists).
- Use `status.HTTP_...` constants and `HTTPException` for errors; 401 responses
  include `headers={"WWW-Authenticate": "Bearer"}`.
- Write docstrings and short comments that explain *why*, aimed at a learner.

## Security rules

- All secrets live in `.env` (git-ignored). Never hard-code passwords, JWT secrets
  or API keys. Keep `.env.example` updated with placeholder values only.
- **Never print, log or display the contents of `.env`.** Generate secrets with
  `secrets.token_hex(32)` and write them directly to `.env`.
- `DATABASE_URL` must use `postgresql+psycopg2://` (SQLAlchemy 2.1 otherwise defaults to psycopg 3, which isn't installed).
- Passwords: Argon2id via `pwdlib`. JWT: HS256, `sub` = user id (string), 30-minute expiry,
  decode with a fixed `algorithms=[...]` list and `require: ["exp", "sub"]`.
- Login errors use one generic message ("Incorrect email or password") to avoid user enumeration.

## Verifying changes (for agents)

- Test on **port 8001** so you don't clash with the owner's server on 8000.
- Use the throwaway user `claude-check@example.com` and **delete it afterwards**
  so the owner's database stays clean.
- Read the `.env` value only inside a script when needed (e.g. `PGPASSWORD`), never echo it.

## Git

- Commit or push only when the owner asks.
- Never commit `.env`, `venv/`, or conversation exports (`*.txt` files created by `/export`
  may contain credentials).

## Roadmap and status

| Phase | Scope | Status |
|---|---|---|
| 1 | Project setup, FastAPI, PostgreSQL, SQLAlchemy, `/api/health` | ✅ Done |
| 2 | User model, schemas, Argon2 hashing, register/login, JWT, `/api/auth/me` | ✅ Done |
| 3 | API key management (create, list, view, revoke; SHA-256 hashes; ownership) | ✅ Done |
| 4 | Protected APIs (`/api/v1/products`) + API key authentication (`Authorization: Bearer amk_...`) | ✅ Done |
| 5 | Usage metering: record every API request (moved here from Phase 4) | Not started |
| 6 | Monthly quotas, Redis rate limiting (429) | Not started |
| 7 | Usage statistics and analytics | Not started |
| 8 | Frontend dashboard (HTML/CSS/JS) | Not started |
| 9 | Testing (pytest), Docker, deployment | Not started |

(The exact scope and split of phases 5+ is confirmed with the owner at the start of each phase.)

### Phase 3 design (implemented)
- `api_keys` table: `id`, `user_id` (FK → users.id, `ondelete="CASCADE"`, indexed), `name`,
  `key_prefix` (first 12 chars), `key_hash` (SHA-256 hex, unique, indexed), `is_active`,
  `created_at`, `revoked_at` (nullable). `User.api_keys` ↔ `ApiKey.user` relationship.
- Keys: `"amk_" + secrets.token_urlsafe(32)`; only the SHA-256 hash is stored; the full key
  is returned once at creation.
- Endpoints (JWT-protected): `POST /api/keys` (201), `GET /api/keys`, `GET /api/keys/{key_id}`,
  `DELETE /api/keys/{key_id}` (soft revoke, idempotent, returns 200 + metadata).
- Decisions (approved): soft delete; `DELETE /api/keys/{key_id}`; prefix `amk_`;
  the list shows revoked keys with `is_active: false`; another user's key → **403**,
  missing key → **404** (applies to `GET /api/keys/{key_id}` and `DELETE /api/keys/{key_id}`).
- Ownership check lives in one helper, `get_owned_key()` in `app/routers/api_keys.py`.
- Features 3.1–3.7 all done: model + relationship → key generation/hashing → schemas →
  create → list/view → revoke → two-user ownership test.

### Phase 4 design (implemented)
- API keys are sent as `Authorization: Bearer amk_...` (owner's choice; same header as the JWT,
  but `/api/v1/...` only accepts API keys and the JWT endpoints only accept JWTs).
- Sample products: a hard-coded Python list `PRODUCTS` in `app/routers/products.py`
  (fields: id, name, description, price, category, in_stock). No products table.
- Dependency `get_current_api_key` (in `app/dependencies.py`) returns the `ApiKey`
  (owner via `api_key.user`): missing → 401 "API key missing"; unknown hash → 401
  "Invalid API key"; revoked → 401 "API key has been revoked"; owner disabled → 403.
- The API key is checked before the product lookup (invalid key + missing product → 401, not 404).
- Features 4.1–4.4 all done: product schema/data/endpoints → `get_current_api_key`
  dependency → endpoints protected → separate `JWT` / `APIKey` schemes in Swagger.
- Not in Phase 4: usage metering, `last_used_at`, Redis, quotas.
