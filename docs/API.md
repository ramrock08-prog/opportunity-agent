# API reference

Opportunity Agent exposes a FastAPI REST API from `api.py`.

- **Local base URL:** `http://127.0.0.1:8000`
- **Interactive Swagger UI:** `/docs`
- **OpenAPI schema:** `/openapi.json` (FastAPI default)
- **Health check:** `GET /api/health`

All request and response bodies are JSON unless noted otherwise. Error
responses use FastAPI's `{"detail": ...}` shape; request validation errors
return `422` with a `detail` list.

## Authentication

Authentication is controlled by `AUTH_REQUIRED` (default `0`).

### Demo mode (`AUTH_REQUIRED=0`)

- The API does not require a bearer token.
- Every endpoint marked **User** resolves to the local demo user:
  - id `1`
  - email `demo@opportunity.local`
  - name `Demo Student`
  - `email_verified: true`
  - `demo: true`
- A bearer token, if sent, is ignored for **User** endpoints; those
  endpoints always operate on the demo workspace.
- The `/api/auth/*` endpoints still exist and can be called, but tokens
  they return are not used to select a user while `AUTH_REQUIRED=0`.
- This mode is intended for local demos and development.

### Authentication-enabled mode (`AUTH_REQUIRED=1`)

- Endpoints marked **User** or **Bearer** require:

  ```http
  Authorization: Bearer <token>
  ```

- Tokens are issued by `POST /api/auth/register` (when email verification
  is not required), `POST /api/auth/login`, and
  `POST /api/auth/verify-email`.
- Tokens are HS256 JWTs containing `sub`, `email`, `jti`, `iat`, and
  `exp`. The default lifetime is `AUTH_TOKEN_MINUTES=10080` (7 days).
- Each login creates a server-side `sessions` row keyed by `jti`. A token
  is accepted only while its signature, expiry, and active session row are
  valid.
- `POST /api/auth/logout` revokes the current session immediately.
- Password reset revokes **all** sessions for the account.
- If `AUTH_REQUIRE_VERIFIED=1` (the default) and the account is not
  verified, login returns `403` and **User** endpoints return `403` with
  `{"detail": "Email verification required."}`.
- Five failed sign-ins lock the account for 15 minutes. While locked,
  login returns the same generic `401` as an incorrect password.
- Missing, malformed, expired, or revoked tokens return `401` with a
  `WWW-Authenticate: Bearer` header.

> **Warning:** `AUTH_DEV_SHOW_TOKENS=1` returns verification/reset tokens
> in API responses. It is a local development aid and must never be
> enabled on a public deployment.

### Common error responses

| Status | Meaning |
|---|---|
| `400` | Invalid or expired verification/reset token |
| `401` | Missing, invalid, expired, or revoked session; incorrect login |
| `403` | Email verification required in auth mode |
| `404` | Stored opportunity not found |
| `409` | Discovery already running, or duplicate registration email |
| `413` | Resume upload larger than 5 MB |
| `422` | Request validation failed, unsupported category, invalid URL/status, invalid password |
| `429` | Rate limit exceeded (`Retry-After` header included) |
| `500` | Unexpected storage or server error |
| `502` | Upstream discovery, curated source, link check, resume AI, or email failure |
| `503` | Required email delivery or Gemini configuration missing |

## Rate limits

Rate limiting is database-backed with fixed windows and is enabled by
default (`RATE_LIMIT_ENABLED=1`). Counters are keyed by client IP for
unauthenticated buckets, or by user id for user-scoped buckets. Behind a
trusted proxy, set `TRUST_PROXY=1` so the first `X-Forwarded-For` address
is used for IP buckets.

When a bucket is exceeded, the API returns `429`:

```json
{"detail": "Too many requests. Try again shortly."}
```

with a `Retry-After` response header.

| Endpoint | Bucket | Limit | Window | Key |
|---|---|---|---|---|
| `POST /api/auth/register` | `register` | 5 | 1 hour | IP |
| `POST /api/auth/login` | `login` | 10 | 5 minutes | IP |
| `POST /api/auth/verify-email` | `verify_email` | 10 | 1 hour | IP |
| `POST /api/auth/resend-verification` | `resend_verification` | 3 | 1 hour | IP |
| `POST /api/auth/forgot-password` | `forgot_password` | 5 | 1 hour | IP |
| `POST /api/auth/reset-password` | `reset_password` | 5 | 1 hour | IP |
| `POST /api/discover` | `discover` | 5 | 1 hour | User |
| `POST /api/discover/curated` | `curated_import` | 3 | 1 hour | User |
| `POST /api/profile/import-resume` | `resume_import` | 5 | 1 hour | User |
| `POST /api/opportunities/verify` | `verify_links` | 30 | 1 hour | User |

Other endpoints are not rate-limited by this layer.

## Endpoint summary

| Method | Route | Auth | Purpose |
|---|---|---|---|
| GET | `/` | Public | API info, or the React app when `SERVE_FRONTEND=1` and the build exists |
| GET | `/api` | Public | API info |
| GET | `/api/health` | Public | Status, storage backend, auth mode, auth warning |
| GET | `/api/auth/status` | Public | Auth/verification requirements for the frontend |
| POST | `/api/auth/register` | Public | Create account or start email verification |
| POST | `/api/auth/login` | Public | Exchange credentials for a session token |
| POST | `/api/auth/verify-email` | Public | Consume verification token and start a session |
| POST | `/api/auth/resend-verification` | Public | Resend verification email without revealing account existence |
| POST | `/api/auth/forgot-password` | Public | Send a reset link without revealing account existence |
| POST | `/api/auth/reset-password` | Public | Consume reset token and set a new password |
| POST | `/api/auth/logout` | User | Revoke the current session |
| GET | `/api/auth/me` | User | Current user |
| GET | `/api/opportunities` | Public | Validated opportunities, optionally filtered by category |
| POST | `/api/opportunities/verify` | User | Check links for a stored opportunity |
| GET | `/api/recommendations` | User | Ranked opportunities for the current profile |
| GET | `/api/profile` | User | Current profile |
| PUT | `/api/profile` | User | Validate and save the current profile |
| POST | `/api/profile/import-resume` | User | Parse a resume into an unsaved, prefilled profile |
| POST | `/api/discover` | User | Run limited web discovery |
| POST | `/api/discover/curated` | User | Import structured internship datasets |
| GET | `/api/bookmarks` | User | Current user's bookmark URLs |
| POST | `/api/bookmarks` | User | Save a bookmark |
| DELETE | `/api/bookmarks?url=...` | User | Remove a bookmark |
| GET | `/api/applications` | User | Application tracker rows and summary counts |
| PUT | `/api/applications` | User | Create or update a tracker row |
| DELETE | `/api/applications?url=...` | User | Stop tracking an opportunity |

**Auth legend:** **Public** = no token required. **User** = demo user in
demo mode, or a valid bearer token in auth mode.

---

## Meta and health

### `GET /`

**Auth:** Public

Returns API information, or `frontend/dist/index.html` when
`SERVE_FRONTEND=1` and the frontend build exists.

When serving the React app, the response is HTML. Otherwise:

```json
{
  "app": "Opportunity Agent",
  "message": "Backend is running.",
  "docs": "/docs",
  "frontend": "run the Vite dev server on port 5173"
}
```

### `GET /api`

**Auth:** Public

```json
{
  "app": "Opportunity Agent",
  "message": "Backend is running.",
  "docs": "/docs"
}
```

### `GET /api/health`

**Auth:** Public

Returns the database health result, storage label, auth mode, and
configuration warning.

```json
{
  "status": "ok",
  "app": "Opportunity Agent",
  "storage": "sqlite",
  "auth": "required",
  "auth_warning": ""
}
```

- `status`: `ok` when the database health check succeeds, otherwise
  `degraded`.
- `storage`: `sqlite`, `postgresql`, or `unavailable`.
- `auth`: `required` or `demo`.
- `auth_warning`: non-empty when `AUTH_REQUIRED=1` but `AUTH_SECRET` is
  missing and the development fallback secret is in use.

### `GET /api/auth/status`

**Auth:** Public

Used by the frontend to decide between the demo dashboard and the sign-in
screen.

```json
{
  "auth_required": false,
  "verification_required": false,
  "email_configured": false,
  "dev_tokens": false,
  "mode": "demo",
  "warning": ""
}
```

- `verification_required` is true only when both `AUTH_REQUIRED` and
  `AUTH_REQUIRE_VERIFIED` are true.
- `email_configured` is true when `SENDER_EMAIL` and `SENDER_PASSWORD`
  are set.
- `dev_tokens` reflects `AUTH_DEV_SHOW_TOKENS`.
- `mode` is `demo` or `required`.

---

## Accounts

### `POST /api/auth/register`

**Auth:** Public  
**Rate limit:** 5 per hour per IP

**Request body:**

| Field | Type | Constraints | Default |
|---|---|---|---|
| `email` | string | 3–254 characters; valid email pattern; normalized to lowercase | required |
| `password` | string | 8–128 characters | required |
| `name` | string | 0–100 characters; stored as display name | `""` |

```json
{
  "email": "student@example.com",
  "password": "strong-password",
  "name": "Student"
}
```

**Behavior:**

- Email verification is required only when both `AUTH_REQUIRED=1` and
  `AUTH_REQUIRE_VERIFIED=1`.
- When verification is **not** required, the account is created verified
  and a session token is returned:

  ```json
  {
    "status": "registered",
    "token": "<jwt>",
    "user": {
      "id": 2,
      "email": "student@example.com",
      "name": "Student",
      "email_verified": true,
      "created_at": "2026-01-01T00:00:00+00:00"
    }
  }
  ```

- When verification **is** required, the account starts unverified and a
  24-hour single-use verification token is emailed:

  ```json
  {
    "status": "verification_sent",
    "verification_required": true,
    "email": "student@example.com",
    "email_sent": true,
    "user": {
      "id": 2,
      "email": "student@example.com",
      "name": "Student",
      "email_verified": false,
      "created_at": "2026-01-01T00:00:00+00:00"
    }
  }
  ```

  If `AUTH_DEV_SHOW_TOKENS=1`, `dev_verification_token` is also included.
  No session `token` is returned until verification succeeds.

**Errors:** `409` duplicate email; `422` invalid email/password;
`503` verification required but email is not configured and dev tokens
are disabled; `502` account created but verification email could not be
sent (dev tokens disabled); `429` rate limit; `500` account could not be
created.

### `POST /api/auth/login`

**Auth:** Public  
**Rate limit:** 10 per 5 minutes per IP

**Request body:** `email` (3–254 chars), `password` (1–128 chars).

```json
{
  "email": "student@example.com",
  "password": "strong-password"
}
```

**Success (200):**

```json
{
  "status": "authenticated",
  "token": "<jwt>",
  "user": {
    "id": 2,
    "email": "student@example.com",
    "name": "Student",
    "email_verified": true,
    "created_at": "2026-01-01T00:00:00+00:00"
  }
}
```

**Errors:** `401` generic `Email or password is incorrect.` (also returned
for unknown accounts and locked accounts); `403` `Email verification
required.`; `429`; `500`.

### `POST /api/auth/verify-email`

**Auth:** Public  
**Rate limit:** 10 per hour per IP

**Request body:** `token` (10–500 chars).

```json
{"token": "<verification token>"}
```

**Success (200):** consumes the token, marks the account verified, and
starts a session:

```json
{
  "status": "verified",
  "token": "<jwt>",
  "user": {
    "id": 2,
    "email": "student@example.com",
    "name": "Student",
    "email_verified": true,
    "created_at": "2026-01-01T00:00:00+00:00"
  }
}
```

**Errors:** `400` `Invalid or expired verification token.`; `429`.

### `POST /api/auth/resend-verification`

**Auth:** Public  
**Rate limit:** 3 per hour per IP

**Request body:** `email` (3–254 chars).

**Success (200):** always returns a generic response; account existence
is not revealed.

```json
{
  "status": "sent",
  "email_sent": false
}
```

If the account exists and is unverified, a new 24-hour verification token
is created and emailed; `email_sent` reflects delivery. If
`AUTH_DEV_SHOW_TOKENS=1`, `dev_verification_token` is included when a
token was created.

**Errors:** `429`.

### `POST /api/auth/forgot-password`

**Auth:** Public  
**Rate limit:** 5 per hour per IP

**Request body:** `email` (3–254 chars).

**Success (200):** always returns a generic response.

```json
{
  "status": "sent",
  "email_sent": false
}
```

If the account exists, a 30-minute single-use reset token is created and
emailed. If `AUTH_DEV_SHOW_TOKENS=1`, `dev_reset_token` is included when a
token was created.

**Errors:** `429`.

### `POST /api/auth/reset-password`

**Auth:** Public  
**Rate limit:** 5 per hour per IP

**Request body:** `token` (10–500 chars), `password` (8–128 chars).

```json
{
  "token": "<reset token>",
  "password": "new-strong-password"
}
```

**Success (200):** consumes the token, updates the password hash, clears
lockout state, and revokes all sessions for the account.

```json
{
  "status": "reset",
  "email": "student@example.com"
}
```

**Errors:** `400` `Invalid or expired reset token.`; `422` password
validation; `429`; `500`.

### `POST /api/auth/logout`

**Auth:** User / Bearer

**Request body:** none.

**Success (200):** `{"status": "logged_out"}`. In auth mode the current
session `jti` is revoked; in demo mode this is a no-op.

**Errors:** `401` in auth mode without a valid session; `500` if the
session could not be revoked.

### `GET /api/auth/me`

**Auth:** User / Bearer

**Success (200):** `{"user": {...}}`. In demo mode the user object has
`demo: true`. In auth mode it includes `demo: false` and the session
`jti`.

```json
{
  "user": {
    "id": 2,
    "email": "student@example.com",
    "name": "Student",
    "email_verified": true,
    "created_at": "2026-01-01T00:00:00+00:00",
    "demo": false,
    "jti": "<session jti>"
  }
}
```

**Errors:** `401`; `403` when verification is required and the account is
unverified.

---

## Opportunities

### `GET /api/opportunities`

**Auth:** Public

**Query parameters:**

| Parameter | Type | Required | Description |
|---|---|---|---|
| `category` | string | No | Filter by opportunity type. Allowed: `hackathon`, `internship`, `job`, `scholarship`, `fellowship`, `competition`, `research`, `other` |

Returns stored opportunities that pass `validate_opportunity()`.

```json
{
  "count": 1,
  "opportunities": [
    {
      "title": "Backend Intern",
      "type": "internship",
      "organization": "Example",
      "description": "",
      "source_url": "https://example.com/backend",
      "application_url": "https://example.com/backend/apply",
      "deadline": null,
      "start_date": null,
      "location": "Not specified",
      "remote": null,
      "eligibility": [],
      "required_skills": [],
      "fields": [],
      "degree_requirements": [],
      "year_requirements": [],
      "stipend": null,
      "prize_money": null,
      "source": "",
      "confidence": 0.9,
      "evidence": [],
      "deadline_evidence": null
    }
  ]
}
```

**Errors:** `422` unsupported category; `500` unable to load the
opportunity database.

### `POST /api/opportunities/verify`

**Auth:** User  
**Rate limit:** 30 per hour per user

**Request body:** `source_url` (must match a stored opportunity).

```json
{"source_url": "https://example.com/verify-me"}
```

Only stored source URLs are fetched; arbitrary URLs are rejected by
lookup. The check fetches the application URL and source URL (reusing the
application result when both URLs are identical), rejects non-public
hosts after DNS resolution, follows redirects manually with every hop
re-checked, and reads only a small prefix of the response.

**Success (200):**

```json
{
  "status": "checked",
  "source_url": "https://example.com/verify-me",
  "verification": {
    "checked_at": "2026-01-01T00:00:00+00:00",
    "application": {
      "url": "https://example.com/verify-me",
      "status": "reachable",
      "status_code": 200,
      "final_url": "https://example.com/verify-me",
      "checked_at": "2026-01-01T00:00:00+00:00",
      "message": "The page returned HTTP 200. This does not confirm that applications are open."
    },
    "source": {
      "url": "https://example.com/verify-me",
      "status": "reachable",
      "status_code": 200,
      "final_url": "https://example.com/verify-me",
      "checked_at": "2026-01-01T00:00:00+00:00",
      "message": "The page returned HTTP 200. This does not confirm that applications are open.",
      "same_as_application": true
    },
    "application_host": "example.com",
    "source_host": "example.com",
    "same_host": true,
    "application_on_social_media": false,
    "deadline": {
      "value": null,
      "status": "missing",
      "days_remaining": null,
      "message": "No deadline was published in the extracted data."
    },
    "disclaimer": "A reachable link does not confirm that applications are open, that the deadline is current, or that you are eligible. Always check the official page."
  }
}
```

Link statuses: `reachable`, `blocked`, `timeout`, `unreachable`, or
`invalid`. A `reachable` link does not prove a role is open. Deadline
statuses: `missing`, `invalid`, `passed`, `closes_today`, or `future`.

**Errors:** `404` no stored opportunity matches that source URL; `502`
link check could not be completed; `422` invalid body; `429`.

### `GET /api/recommendations`

**Auth:** User

Ranks validated opportunities against the current user's profile. Only
opportunities whose type is selected in the profile are included.

**Success (200):**

```json
{
  "count": 1,
  "profile": {
    "name": "Student",
    "degree": "B.Tech",
    "branch": "CSE",
    "year_of_study": 3,
    "graduation_year": 2028,
    "phone": "",
    "college": "",
    "github": "",
    "linkedin": "",
    "portfolio": "",
    "skills": ["Python"],
    "interests": ["AI"],
    "preferred_locations": ["India"],
    "remote_preferred": true,
    "opportunity_types": ["internship", "job"]
  },
  "recommendations": [
    {
      "score": 80,
      "reasons": [
        "Opportunity type matches your preferences.",
        "Matching interests: AI",
        "Matching your skills in the listing: Python",
        "High extraction confidence (not independent verification)."
      ],
      "components": {
        "opportunity_type": 20.0,
        "interests": 35.0,
        "skills": 4.0,
        "confidence": 9.0
      },
      "opportunity": {
        "title": "Backend Intern",
        "type": "internship",
        "organization": "Example",
        "description": "AI and Python backend internship.",
        "source_url": "https://example.com/backend",
        "application_url": "https://example.com/backend/apply",
        "deadline": null,
        "start_date": null,
        "location": "Not specified",
        "remote": null,
        "eligibility": [],
        "required_skills": [],
        "fields": [],
        "degree_requirements": [],
        "year_requirements": [],
        "stipend": null,
        "prize_money": null,
        "source": "",
        "confidence": 0.9,
        "evidence": [],
        "deadline_evidence": null
      }
    }
  ]
}
```

Scores are relevance estimates normalized to 0–100 over the components
that apply, not eligibility decisions. The example above is internally
consistent: 20 + 35 + 4 + 9 = 68 earned out of 85 possible (location and
remote preference were not scored because location was unknown and remote
was unset), giving 80 after normalization. Actual scores depend on the
stored record and profile.

**Errors:** `401`/`403` in auth mode; `500` unable to generate
recommendations.

---

## Profile

### `GET /api/profile`

**Auth:** User

Returns the current user's profile object directly (not wrapped):

```json
{
  "name": "",
  "degree": "",
  "branch": "",
  "year_of_study": null,
  "phone": "",
  "college": "",
  "graduation_year": null,
  "github": "",
  "linkedin": "",
  "portfolio": "",
  "skills": [],
  "interests": [],
  "preferred_locations": ["India"],
  "remote_preferred": true,
  "opportunity_types": [
    "hackathon",
    "internship",
    "scholarship",
    "job",
    "fellowship",
    "competition",
    "research"
  ]
}
```

**Errors:** `500` unable to load the user profile.

### `PUT /api/profile`

**Auth:** User

**Request body fields:**

| Field | Type | Constraints | Default |
|---|---|---|---|
| `name` | string | truncated to 100 characters | `""` |
| `degree` | string | truncated to 100 characters | `""` |
| `branch` | string | truncated to 100 characters | `""` |
| `year_of_study` | integer or null | 1–8 | `null` |
| `phone` | string | max 30 characters | `""` |
| `college` | string | max 150 characters | `""` |
| `graduation_year` | integer or null | 2000–2100 | `null` |
| `github` | string | max 300 characters | `""` |
| `linkedin` | string | max 300 characters | `""` |
| `portfolio` | string | max 300 characters | `""` |
| `skills` | list of strings | trimmed, empty strings removed | `[]` |
| `interests` | list of strings | trimmed, empty strings removed | `[]` |
| `preferred_locations` | list of strings | trimmed, empty strings removed | `["India"]` |
| `remote_preferred` | boolean | must be true or false | `true` |
| `opportunity_types` | list of strings | must be a subset of `hackathon`, `internship`, `job`, `scholarship`, `fellowship`, `competition`, `research`, `other`; deduplicated | all seven non-`other` types |

Example request:

```json
{
  "name": "Student",
  "degree": "B.Tech",
  "branch": "CSE",
  "year_of_study": 3,
  "skills": ["Python"],
  "interests": ["AI"],
  "preferred_locations": ["India"],
  "remote_preferred": true,
  "opportunity_types": ["internship", "job"]
}
```

**Success (200):**

```json
{
  "status": "saved",
  "profile": {
    "name": "Student",
    "degree": "B.Tech",
    "branch": "CSE",
    "year_of_study": 3,
    "phone": "",
    "college": "",
    "graduation_year": null,
    "github": "",
    "linkedin": "",
    "portfolio": "",
    "skills": ["Python"],
    "interests": ["AI"],
    "preferred_locations": ["India"],
    "remote_preferred": true,
    "opportunity_types": ["internship", "job"]
  }
}
```

**Errors:** `422` validation failure or unsupported opportunity type;
`500` unable to save the profile.

### `POST /api/profile/import-resume`

**Auth:** User  
**Rate limit:** 5 per hour per user  
**Content-Type:** `multipart/form-data`

**Form field:** `file` (required). Supported extensions: `.pdf`, `.docx`,
`.txt`. Maximum size: 5 MB. Text must contain at least 40 readable
characters and is capped at 30,000 characters. The file is processed in
memory and never persisted.

Extracted fields are merged over the current profile (non-empty extracted
values win) and returned as a validated profile. The profile is **not**
saved by this endpoint; the frontend shows the prefilled form for review
and saving.

**Success (200):**

```json
{
  "status": "parsed",
  "filename": "resume.pdf",
  "characters": 1234,
  "profile": {
    "name": "Resume Student",
    "degree": "B.Tech",
    "branch": "ECE",
    "year_of_study": 3,
    "phone": "",
    "college": "",
    "graduation_year": null,
    "github": "",
    "linkedin": "",
    "portfolio": "",
    "skills": ["Python"],
    "interests": ["AI"],
    "preferred_locations": ["India"],
    "remote_preferred": true,
    "opportunity_types": ["internship", "job"]
  }
}
```

**Errors:** `413` resume larger than 5 MB; `422` unsupported file type,
empty/unreadable/encrypted/too-short resume, or invalid extracted profile;
`503` `GEMINI_API_KEY` is not configured; `502` other Gemini extraction
failure; `429`; missing file returns `422` from FastAPI validation.

---

## Discovery

### `POST /api/discover`

**Auth:** User  
**Rate limit:** 5 per hour per user

**Request body:**

| Field | Type | Constraints | Default |
|---|---|---|---|
| `category` | string | one of `hackathon`, `internship`, `job`, `scholarship`, `fellowship`, `competition`, `research` | `internship` |
| `limit` | integer | 1–10 | `8` |

```json
{
  "category": "internship",
  "limit": 8
}
```

Runs `run_agent.py` for the current user's profile while holding the
cross-process discovery lock. Each candidate result is sent to Gemini
with strict extraction rules, validated, deduplicated, and saved.

**Success (200):**

```json
{
  "status": "completed",
  "category": "internship",
  "count": 1,
  "opportunities": [
    {
      "title": "Backend Intern",
      "type": "internship",
      "organization": "Example",
      "description": "",
      "source_url": "https://example.com/backend",
      "application_url": "https://example.com/backend/apply",
      "deadline": null,
      "start_date": null,
      "location": "Not specified",
      "remote": null,
      "eligibility": [],
      "required_skills": [],
      "fields": [],
      "degree_requirements": [],
      "year_requirements": [],
      "stipend": null,
      "prize_money": null,
      "source": "",
      "confidence": 0.9,
      "evidence": [],
      "deadline_evidence": null
    }
  ]
}
```

**Errors:** `409` a discovery run is already in progress; `422`
unsupported category or invalid limit; `502` discovery failed (including
missing Gemini/Tavily configuration or provider errors); `500` unexpected
discovery failure; `429`.

### `POST /api/discover/curated`

**Auth:** User  
**Rate limit:** 3 per hour per user

Imports structured internships from the configured open-source datasets
(SimplifyJobs and vanshb03 Summer 2027 listings). Uses no Tavily or Gemini
credits.

**Request body:**

| Field | Type | Constraints | Default |
|---|---|---|---|
| `country` | string | max 60 characters | `India` |
| `limit` | integer | 10–500 | `200` |

```json
{
  "country": "India",
  "limit": 200
}
```

**Success (200):**

```json
{
  "status": "completed",
  "stats": {
    "fetched": 1000,
    "selected": 50,
    "added": 50,
    "total": 123,
    "synced_at": "2026-01-01T00:00:00+00:00",
    "sources": ["SimplifyJobs", "vanshb03"]
  },
  "count": 123
}
```

When no listings are selected, `stats` contains `fetched`, `selected: 0`,
`added: 0`, and `total` without `synced_at`/`sources`. Example numbers
illustrate the shape; actual values depend on the upstream datasets and
stored corpus.

**Errors:** `502` curated sources could not be reached; `422` invalid
body; `429`.

---

## Bookmarks

### `GET /api/bookmarks`

**Auth:** User

```json
{
  "count": 1,
  "bookmarks": ["https://example.com/opportunity"]
}
```

**Errors:** `500` unable to load bookmarks.

### `POST /api/bookmarks`

**Auth:** User

**Request body:** `{"url": "https://example.com/opportunity"}`. Only
`http`/`https` URLs with a hostname are accepted. Duplicate saves are
ignored.

**Success (200):**

```json
{
  "status": "saved",
  "count": 1,
  "bookmarks": ["https://example.com/opportunity"]
}
```

**Errors:** `422` `A valid HTTP or HTTPS URL is required.`; `500` unable
to save bookmark.

### `DELETE /api/bookmarks?url=...`

**Auth:** User

**Query parameter:** `url` (required). Removing a URL that is not saved
returns `200` with the unchanged list.

**Success (200):**

```json
{
  "status": "removed",
  "count": 0,
  "bookmarks": []
}
```

**Errors:** `500` unable to remove bookmark.

---

## Applications

### `GET /api/applications`

**Auth:** User

```json
{
  "count": 1,
  "summary": {
    "applied": 1,
    "interested": 0,
    "interview": 0,
    "offer": 0,
    "rejected": 0,
    "total": 1
  },
  "applications": [
    {
      "source_url": "https://example.com/opportunity",
      "status": "applied",
      "note": "Submitted resume",
      "updated_at": "2026-01-01T00:00:00+00:00"
    }
  ]
}
```

**Errors:** `500` unable to load applications.

### `PUT /api/applications`

**Auth:** User

**Request body:**

| Field | Type | Constraints |
|---|---|---|
| `source_url` | string | 5–2000 characters; must be a valid HTTP/HTTPS URL |
| `status` | string | 3–20 characters; must be one of `interested`, `applied`, `interview`, `offer`, `rejected` (case-insensitive) |
| `note` | string | 0–500 characters; default `""` |

```json
{
  "source_url": "https://example.com/opportunity",
  "status": "applied",
  "note": "Submitted resume"
}
```

Creates or updates the tracker row for `(current user, source_url)`.

**Success (200):**

```json
{
  "status": "saved",
  "summary": {
    "applied": 1,
    "interested": 0,
    "interview": 0,
    "offer": 0,
    "rejected": 0,
    "total": 1
  },
  "applications": [
    {
      "source_url": "https://example.com/opportunity",
      "status": "applied",
      "note": "Submitted resume",
      "updated_at": "2026-01-01T00:00:00+00:00"
    }
  ]
}
```

**Errors:** `422` invalid URL or status; `500` unable to save the
application status.

### `DELETE /api/applications?url=...`

**Auth:** User

**Query parameter:** `url` (required).

**Success (200):**

```json
{
  "status": "removed",
  "count": 0,
  "summary": {
    "applied": 0,
    "interested": 0,
    "interview": 0,
    "offer": 0,
    "rejected": 0,
    "total": 0
  },
  "applications": []
}
```

**Errors:** `500` unable to remove the application.

---

## Related documentation

- [`README.md`](../README.md) — project overview and setup.
- [`docs/ARCHITECTURE.md`](ARCHITECTURE.md) — request flows, schema,
  trust boundaries, and authentication design.
- [`docs/DEVELOPMENT.md`](DEVELOPMENT.md#authentication-testing-without-smtp)
  — testing authentication without SMTP.
- [`docs/AUTO_APPLY.md`](AUTO_APPLY.md) — local auto-apply CLI (no API
  routes).
