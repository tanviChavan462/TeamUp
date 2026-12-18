# TeamUp

TeamUp helps college students find hackathon teammates based on the specific roles and skills each hackathon needs.

## Project Phases

We are building TeamUp incrementally in phases. **Never build features belonging to future phases.**

- **Phase 1 (Complete):** Project setup, Supabase Postgres connection, SQLAlchemy 2.x schema, table creation script, idempotent seed script, and `GET /health` check.
- **Phase 2 (Complete):** Phone + PIN authentication (`PyJWT` + `bcrypt`), account lockout, `/profile/me` upsert/read, public `/hackathons` endpoints, CORS for Vite (`localhost:5173` / `127.0.0.1:5173`), shared vocabulary in `backend/constants.py`, and `pytest` integration suite.
- **Phase 3 (Complete):** React + Vite + Tailwind CSS shell in `/frontend`, landing page with SVG mascot, 5-step onboarding wizard with atomic signup, login page, and protected `/home` placeholder.
- **Phase 4 (Complete):** Shared logged-in `AppLayout` navigation shell, `/profile` view & edit page with completeness bar and backend 422 field error mapping, `/hackathons` card grid with filtering and deadline sorting, `/hackathons/:id` detail view with eligibility check & roles table, `/hackathons/:id/team` coming-soon placeholder, and updated `/home` summary dashboard.
- **Phase 5 (Complete):** Pure Python eligibility filter & role-coverage matching engine (`backend/matching/`), authenticated endpoints (`/eligibility`, `/candidates`, `/suggest-team`), matching `pytest` suite, and `/hackathons/:id/team` suggested-team & ranked-candidates UI.
- **Phase 6 (Complete):** Ikigai 4-circle ("sweet spot") matching (`love`, `good_at`, `need`, `fit`), `profiles.love_keywords` & `profiles.good_at_keywords` columns, `profile_answers` table via idempotent `migrate_phase6.py`, deterministic seed Ikigai keywords, `backend/llm.py` (`complete_json`), Discover API (`/discover/me`, `/discover/answers`, `/discover/extract`, `/discover/keywords`) with 10/hr rate limit & fallback, `/discover` 4-step UI, Home/Team Discover banners, and 4-circle SVG Venn + breakdown panel on `/hackathons/:id/team`.
- **Later Phases (Do Not Build Yet):** Applications/invites workflows, Kanban team builder, and team messaging/agent orchestration.

## Stack

- **Backend:** Python + FastAPI in `/backend`; SQLAlchemy 2.x (`postgresql+psycopg2://`); `psycopg2-binary`; `bcrypt`; `PyJWT`; `uvicorn`; `pytest` + `httpx`.
- **Database:** PostgreSQL on Supabase.
  - `DATABASE_URL` and `JWT_SECRET` live in `backend/.env` and are loaded via `backend/config.py` using `python-dotenv` (startup fails fast if either is missing).
  - Never hardcode or print `DATABASE_URL`, `JWT_SECRET`, PINs, or JWTs.
  - Use `sslmode=require` when connecting to non-local Postgres hosts if not already set in `DATABASE_URL`.
- **Frontend:** React + Vite + Tailwind CSS + React Router (JavaScript) in `/frontend`; `VITE_API_URL` lives in `frontend/.env` (defaults to `http://127.0.0.1:8000`).

## Database Schema & Phase 6 Migration

All list columns use PostgreSQL `TEXT[]` (`ARRAY(Text)`):

- `users`: `id`, `name`, `phone` (unique), `pin_hash`, `college`, `is_seed` (bool), `failed_attempts` (int, default `0`), `locked_until` (nullable), `created_at`
- `profiles`: `user_id` (PK & FK -> `users.id`, unique), `skills` (`text[]`), `tools` (`text[]`), `love_keywords` (`text[]`, default `'{}'`), `good_at_keywords` (`text[]`, default `'{}'`), `role_wanted`, `working_style`, `availability`, `past_hackathons` (int), `github_url`, `bio`
- `profile_answers`: `id`, `user_id` (FK -> `users.id`, `ON DELETE CASCADE`), `question_no` (`1..4`), `answer` (`text`, `char_length(answer) <= 500`), `updated_at` (`TIMESTAMPTZ`), unique `(user_id, question_no)`
- `hackathons`: `id`, `name`, `deadline`, `mode`, `location`, `team_size_min`, `team_size_max`, `open_to_all_colleges` (bool), `eligible_college` (nullable), `description`
- `hackathon_roles`: `id`, `hackathon_id` (FK -> `hackathons.id`), `role_name`, `skills_needed` (`text[]`), `count_needed`
- `applications`: `id`, `user_id` (FK -> `users.id`), `hackathon_id` (FK -> `hackathons.id`), `status` (`interested` | `invited` | `team_formed` | `applied` | `result`), `created_at`
- `invites`: `id`, `from_user_id` (FK -> `users.id`), `to_user_id` (FK -> `users.id`), `hackathon_id` (FK -> `hackathons.id`), `role_name`, `status` (`pending` | `accepted` | `declined`), `created_at`

**Phase 6 Migration (`backend/migrate_phase6.py`):**
- Idempotent SQL script using `ALTER TABLE profiles ADD COLUMN IF NOT EXISTS love_keywords / good_at_keywords` (`TEXT[] NOT NULL DEFAULT '{}'::text[]`), `CREATE TABLE IF NOT EXISTS profile_answers`, and `CREATE INDEX IF NOT EXISTS ix_profile_answers_user_id`. Never drops or alters existing data.
- Run with: `python migrate_phase6.py` (inside `/backend` venv).

## Allowed Profile Vocabulary (`backend/constants.py`)

- `ALLOWED_ROLES`: `"Frontend Developer"`, `"Backend Developer"`, `"Full-Stack Developer"`, `"ML Engineer"`, `"AI Engineer"`, `"AI / Computer Vision Engineer"`, `"Mobile App Developer"`, `"UI/UX Designer"`, `"Pitch & Product Lead"`, `"Product & Pitch Lead"`
- `ALLOWED_WORKING_STYLES`: `"Rapid prototyper"`, `"Structured planner & communicator"`, `"Research-oriented experimenter"`, `"Design-first collaborator"`, `"Async nocturnal builder"`, `"Sprint-driven generalist"`, `"Deep-focus coder"`
- `ALLOWED_AVAILABILITIES`: `"Weekends + Evenings (20 hrs/wk)"`, `"Weekends + Evenings (15 hrs/wk)"`, `"Full 36-hour hackathon sprint"`, `"Evenings after 6 PM"`, `"Flexible full-weekend"`, `"Night owl + Full weekend"`

## API Reference

Base URL (local dev): `http://127.0.0.1:8000`  
CORS allowed origins: `http://localhost:5173`, `http://127.0.0.1:5173`  
All errors return JSON in the shape `{"detail": "..."}`.

### `GET /health`
- **Auth:** Public (none)
- **Request Body:** None
- **Response (`200 OK`):**
  ```json
  {"status": "ok", "database": "connected"}
  ```
- **Errors:** `503` `{"detail": "Database connection failed"}`

### `POST /auth/signup`
- **Auth:** Public (none)
- **Request Body:**
  ```json
  {
    "name": "Asha Demo",
    "phone": "9876543210",
    "pin": "4829",
    "college": "IIT Bombay",
    "profile": {
      "skills": ["react", "typescript"],
      "tools": ["vs code", "git"],
      "role_wanted": "Frontend Developer",
      "working_style": "Rapid prototyper",
      "availability": "Weekends + Evenings (20 hrs/wk)",
      "past_hackathons": 2,
      "github_url": "https://github.com/asha-demo",
      "bio": "Optional short bio up to 500 chars"
    }
  }
  ```
  - `name`: 2–60 chars (trimmed); `college`: 2–100 chars (trimmed).
  - `phone`: accepts `"9876543210"`, `"+919876543210"`, or with spaces; normalized to `"+91XXXXXXXXXX"`; must be 10 Indian mobile digits starting `6-9`.
  - `pin`: 4–6 digits; rejects all-same digits (`1111`, etc.) and trivial sequences (`1234`, `123456`, `0000`, `000000`).
  - `profile`: optional; created atomically with the user in one DB transaction.
- **Response (`201 Created`):**
  ```json
  {
    "access_token": "<jwt>",
    "token_type": "bearer",
    "user": {"id": 21, "name": "Asha Demo", "college": "IIT Bombay"}
  }
  ```
- **Errors:** `409` `{"detail": "An account with this phone already exists"}`, `422` `{"detail": "<field>: ..."}`

### `POST /auth/login`
- **Auth:** Public (none)
- **Request Body:**
  ```json
  {"phone": "9876543210", "pin": "4829"}
  ```
- **Response (`200 OK`):**
  ```json
  {
    "access_token": "<jwt>",
    "token_type": "bearer",
    "user": {"id": 21, "name": "Asha Demo", "college": "IIT Bombay"}
  }
  ```
- **Errors:**
  - `401` `{"detail": "Invalid phone or PIN"}` (same message for unknown phone or wrong PIN)
  - `423` `{"detail": "Account temporarily locked. Try again in <N> minute(s)."}` (triggers at 5 failed attempts for 15 minutes; PIN is not checked while locked)
  - `422` `{"detail": "<field>: ..."}`

### `GET /profile/me`
- **Auth:** Required (`Authorization: Bearer <token>`)
- **Request Body:** None
- **Response (`200 OK`):** Returns saved profile, or an empty-but-valid placeholder if not yet created:
  ```json
  {
    "user_id": 21,
    "name": "Asha Demo",
    "college": "IIT Bombay",
    "skills": [],
    "tools": [],
    "role_wanted": null,
    "working_style": null,
    "availability": null,
    "past_hackathons": 0,
    "github_url": null,
    "bio": null
  }
  ```
- **Errors:** `401` on missing, malformed, expired, or tampered token, or deleted user.

### `PUT /profile/me`
- **Auth:** Required (`Authorization: Bearer <token>`)
- **Request Body:**
  ```json
  {
    "skills": ["python", "fastapi"],
    "tools": ["git", "docker"],
    "role_wanted": "Backend Developer",
    "working_style": "Structured planner & communicator",
    "availability": "Full 36-hour hackathon sprint",
    "past_hackathons": 3,
    "github_url": "https://github.com/asha-demo",
    "bio": "Backend engineer"
  }
  ```
  - `skills`, `tools`: max 20 items each; each item trimmed, 1–40 chars, lowercased, deduplicated.
  - `role_wanted`, `working_style`, `availability`: must match `backend/constants.py`.
  - `past_hackathons`: `0–100`.
  - `github_url`: optional; if non-empty must start with `https://github.com/`.
  - `bio`: optional; max 500 chars.
  - Never accepts `user_id` in body (extra fields are rejected with `422`).
- **Response (`200 OK`):** Same shape as `GET /profile/me`.
- **Errors:** `401` if unauthenticated, `422` `{"detail": "<field>: ..."}`.

### `GET /hackathons`
- **Auth:** Public (none)
- **Request Body:** None
- **Response (`200 OK`):** Array sorted by `deadline` ascending (upcoming first):
  ```json
  [
    {
      "id": 2,
      "name": "FinTech Blitz - NIT Surathkal",
      "deadline": "2027-01-25T18:29:00Z",
      "mode": "in-person",
      "location": "NIT Surathkal, Mangalore",
      "team_size_min": 2,
      "team_size_max": 4,
      "open_to_all_colleges": false,
      "eligible_college": "NIT Surathkal",
      "roles_count": 4
    }
  ]
  ```

### `GET /hackathons/{id}`
- **Auth:** Public (none)
- **Request Body:** None
- **Response (`200 OK`):**
  ```json
  {
    "id": 2,
    "name": "FinTech Blitz - NIT Surathkal",
    "deadline": "2027-01-25T18:29:00Z",
    "mode": "in-person",
    "location": "NIT Surathkal, Mangalore",
    "team_size_min": 2,
    "team_size_max": 4,
    "open_to_all_colleges": false,
    "eligible_college": "NIT Surathkal",
    "description": "...",
    "roles": [
      {
        "id": 6,
        "role_name": "Backend Developer",
        "skills_needed": ["Node.js", "PostgreSQL", "Docker"],
        "count_needed": 1
      }
    ]
  }
  ```
- **Errors:** `404` `{"detail": "Hackathon not found"}`

### `GET /hackathons/{id}/eligibility`
- **Auth:** Required (`Authorization: Bearer <token>`)
- **Request Body:** None
- **Response (`200 OK`):**
  ```json
  {
    "hackathon_id": 5,
    "eligible": false,
    "reason": "This hackathon is restricted to NIT Surathkal students (your account lists IIT Bombay)."
  }
  ```
- **Errors:** `401` if unauthenticated, `404` `{"detail": "Hackathon not found"}`.

### `GET /hackathons/{id}/candidates?role=<optional>&limit=20`
- **Auth:** Required (`Authorization: Bearer <token>`)
- **Query Params:** `role` (optional role name, case-insensitive), `limit` (1–100, default `20`).
- **Privacy:** Candidate objects expose only `id`, `name`, `college`, `skills`, `tools`, `role_wanted`, `working_style`, `github_url`, `bio` (never `phone` or `pin_hash`).
- **Response (`200 OK`):**
  ```json
  {
    "hackathon_id": 5,
    "role_filter": null,
    "candidates": [
      {
        "user": {"id": 22, "name": "Diya Mock", "college": "NIT Surathkal", "skills": ["Python"], "tools": ["Docker"], "role_wanted": "Backend Developer", "working_style": "Structured planner & communicator", "github_url": "...", "bio": "..."},
        "role_id": 10,
        "role_name": "Backend Developer",
        "skills_needed": ["Node.js", "PostgreSQL", "Docker"],
        "score": 0.7793,
        "sweet_spot": 77.9,
        "circles": {"love": 0.6667, "good_at": 0.6667, "need": 0.85, "fit": 0.98},
        "discover_pending": false,
        "matched_love_keywords": ["backend", "apis"],
        "components": {"skill_overlap": 0.3333, "role_preference": 1, "availability_ok": 1, "matched_skills": ["docker"], "matched_tools": []},
        "reason": "Strongest circle: Fits you (98%) — covers docker and loves backend, apis for Backend Developer."
      }
    ],
    "excluded": [
      {"id": 21, "name": "Aarav Demo", "college": "IIT Bombay", "reason": "Restricted to NIT Surathkal (student is from IIT Bombay)"}
    ]
  }
  ```
- **Errors:** `401` if unauthenticated, `403` if the requester is ineligible, `404` if hackathon or requested `role` is not found.

### `GET /hackathons/{id}/suggest-team`
- **Auth:** Required (`Authorization: Bearer <token>`)
- **Request Body:** None
- **Response (`200 OK`):**
  ```json
  {
    "hackathon_id": 4,
    "hackathon_name": "Smart Campus AI Hack 2027",
    "team_size": 4,
    "team_size_min": 3,
    "team_size_max": 4,
    "roles_needed_total": 5,
    "roles_covered_total": 4,
    "coverage_percent": 80,
    "warning": null,
    "members": [
      {
        "user": {"id": 99, "name": "...", "college": "...", "skills": [], "tools": [], "role_wanted": "...", "working_style": "...", "github_url": null, "bio": null},
        "is_requester": true,
        "role_id": 1,
        "role_name": "Backend Developer",
        "skills_needed": ["Python", "FastAPI", "PostgreSQL"],
        "score": 0.865,
        "sweet_spot": 86.5,
        "circles": {"love": 0.75, "good_at": 1.0, "need": 0.65, "fit": 1.0},
        "discover_pending": false,
        "matched_love_keywords": ["backend", "apis"],
        "components": {"skill_overlap": 1.0, "role_preference": 1, "availability_ok": 1, "matched_skills": ["python", "fastapi", "postgresql"], "matched_tools": []},
        "reason": "..."
      }
    ],
    "uncovered_roles": [
      {"role_id": 5, "role_name": "Pitch & Product Lead", "skills_needed": ["Pitching", "Product Strategy", "Storytelling"], "needed": 1, "filled": 0, "reason": "Team size cap (4) reached"}
    ]
  }
  ```
- **Errors:** `401` if unauthenticated, `403` if the requester is ineligible, `404` `{"detail": "Hackathon not found"}`.

### `GET /discover/me`
- **Auth:** Required (`Authorization: Bearer <token>`)
- **Request Body:** None
- **Response (`200 OK`):**
  ```json
  {
    "answers": ["...", "...", "...", "..."],
    "love": ["python", "ai", "apis"],
    "good_at": ["fastapi", "postgresql", "debugging"],
    "completed": true
  }
  ```
- **Notes:** `completed` is `true` when at least one `love_keyword` is saved on the user's profile. Always returns 4 answer slots (`""` when unset).

### `POST /discover/answers`
- **Auth:** Required (`Authorization: Bearer <token>`)
- **Request Body:** `{"answers": [str, str, str, str]}` (exactly 4 non-empty strings after trim, each at most 500 characters).
- **Response (`200 OK`):** `DiscoverMeResponse` after upserting `(user_id, question_no)` rows in `profile_answers`.
- **Errors:** `401` if unauthenticated, `422` if answer count != 4, empty, or exceeds 500 chars.

### `POST /discover/extract`
- **Auth:** Required (`Authorization: Bearer <token>`)
- **Request Body:** Optional `{}` or `{"answers": [str, str, str, str]}`. When omitted, reads the 4 saved answers from `profile_answers` (`400` if fewer than 4 are saved).
- **Rate Limit:** At most `10` calls per user per sliding 1-hour window; the 11th call returns `429` `{"detail": "Rate limit exceeded: at most 10 keyword extractions per hour are allowed."}`.
- **Response (`200 OK`, draft only — nothing saved until `PUT /discover/keywords`):**
  ```json
  {
    "love": ["python", "ai", "backend", "apis"],
    "good_at": ["fastapi", "postgresql", "docker"],
    "source": "llm"
  }
  ```
  `source` is `"llm"` when Gemini/Anthropic succeeded, or `"fallback"` when no key is configured or the LLM call fails.

### `PUT /discover/keywords`
- **Auth:** Required (`Authorization: Bearer <token>`)
- **Request Body:** `{"love": ["..."], "good_at": ["..."]}` (validated with the exact same `sanitize_keywords` rules: max `10` strings per list, lowercase, trimmed, control chars stripped, max `40` chars, normalized and deduplicated).
- **Response (`200 OK`):** `DiscoverMeResponse` (creates a default `Profile` row if none exists yet). Only updates the caller's own profile (`current_user.id`).

## Matching Design (`backend/matching/` & `backend/llm.py`)

Pure Python deterministic matching with **no LLM calls during matching or team suggestion**:

- **"Committed to a team" definition:** A user is treated as already committed to a team for a hackathon if they have an `Invite` for that hackathon with `status = 'accepted'` (as either `from_user_id` or `to_user_id`), OR an `Application` for that hackathon with `status IN ('team_formed', 'applied', 'result')`.
- **Hard eligibility filters (`filters.py`):** Excludes the requester, students from non-matching colleges on college-restricted hackathons, users committed to a team for the hackathon, users who declined an invite from the requester for the hackathon, and users with no profile. Seed users (`is_seed = true`) are included as demo candidates. Every excluded user receives a reason.
- **Skill normalization (`normalize.py`):** Lowercases, trims, collapses whitespace, and resolves a small alias table (`reactjs` → `react`, `node.js` → `node`, `js` → `javascript`, `py` → `python`, etc.).
- **Phase 5 `good_at` Circle (`config.py`, `scoring.py`):**
  - `skill_overlap`: fraction of `role.skills_needed` covered by normalized candidate `skills` (`1.0` credit per skill) or `tools` (`0.5` credit when not already in `skills`), capped at `1.0` (`0.0` if `skills_needed` is empty).
  - `role_preference`: `1` if normalized `profile.role_wanted == role.role_name`, else `0`.
  - `availability_ok`: `1` for weekend/36-hour sprint options (`Weekends + Evenings (20 hrs/wk)`, `Weekends + Evenings (15 hrs/wk)`, `Full 36-hour hackathon sprint`, `Flexible full-weekend`, `Night owl + Full weekend`), `0` for `Evenings after 6 PM`.
  - `good_at = 0.5 * skill_overlap + 0.3 * role_preference + 0.2 * availability_ok` (`SCORING_WEIGHTS` sums to `1.0`).
- **Phase 6 Four-Circle Ikigai Formula (`config.py`, `ikigai.py`):**
  - `love` (`IKIGAI_WEIGHTS["love"] = 0.25`): `min(1.0, matched_love / len(love_keywords))` comparing normalized `profile.love_keywords` against normalized unigrams/bigrams from `role.role_name`, `role.skills_needed`, and `hackathon.description` (minus `_DESCRIPTION_STOPWORDS`).
  - `good_at` (`IKIGAI_WEIGHTS["good_at"] = 0.35`): exact `role_fit` total above (components preserved verbatim in API output).
  - `need` (`IKIGAI_WEIGHTS["need"] = 0.20`): `0.5 * unfilled + 0.5 * scarcity` (`NEED_WEIGHTS` sums to `1.0`), where `unfilled` is `1.0` if open slots remain (`1.0` outside team building) else `0.0`, and `scarcity = clamp(1.0 - (eligible_with_skill_overlap / eligible_pool_size), 0, 1)` (`1.0` if pool empty).
  - `fit` (`IKIGAI_WEIGHTS["fit"] = 0.20`): `0.6 * availability_ok + 0.4 * working_style_compat` (`FIT_WEIGHTS` sums to `1.0`), averaging `WORKING_STYLE_COMPATIBILITY` against teammates already selected (`1.0` when team is empty; complementary styles e.g. `Structured planner & communicator` + `Rapid prototyper` = `0.95`, same style = `0.80`, clashing e.g. `Structured planner & communicator` + `Async nocturnal builder` = `0.35`).
  - `sweet_spot = clamp(sum(w_i * circle_i), 0, 1) * 100` (rounded to 1 decimal).
  - **Missing Love Keywords:** When `love_keywords` is empty, `discover_pending = true` and `get_ikigai_weights(has_love_keywords=False)` drops `love` and renormalizes the other three weights (`good_at: 0.4667`, `need: 0.2667`, `fit: 0.2667`, summing to `1.0`).
- **Greedy scarcity team builder (`team.py`):** Places the requester in their best-fitting role first using `sweet_spot_raw`, then iteratively fills remaining role slots in order of scarcity (fewest remaining qualifying candidates, tie-broken by `role.id`), breaking candidate ties by `(-sweet_spot_raw, -skill_overlap, user.id)`, skipping candidates where both `skill_overlap == 0` and `role_preference == 0`, never duplicating a user, and capping at `team_size_max`. Deterministic `explain()` names the strongest circle and matched skills/keywords.
- **LLM Keyword Extraction (`backend/llm.py`, `backend/routers/discover.py`):**
  - Exposes one public function `complete_json(system, user) -> Any`.
  - Uses Google Gemini (`gemini-3.5-flash-lite`) via `GEMINI_API_KEY` (`x-goog-api-key`) as primary and Anthropic (`claude-haiku-4-5-20251001`) via `ANTHROPIC_API_KEY` as secondary; `15.0s` timeout, `256` max output tokens, at most `1` retry (`_MAX_ATTEMPTS = 2`).
  - Wraps user answers in `<user_answers>` with an untrusted-input system prompt ignoring prompt injections, strictly sanitizes output (`<= 10` lowercase strings, `<= 40` chars, control chars dropped, deduplicated), never logs answers or API keys, and falls back cleanly on missing keys or LLM failures by matching answer words/phrases against DB `HackathonRole.skills_needed` + `role_name` + `Profile.skills`/`tools` + `ALLOWED_ROLES` + `_BASE_INTEREST_WORDS` (`source: "fallback"`).

## Frontend

### Folder Structure (`frontend/`)

- `index.html`, `package.json`, `vite.config.js`, `postcss.config.js`, `tailwind.config.js` (single-place accent color, font, and spacing theme tokens)
- `.env.example` (`VITE_API_URL=http://127.0.0.1:8000`), `README.md`
- `src/constants.js` — mirrors `backend/constants.py` (`ALLOWED_ROLES`, `ALLOWED_WORKING_STYLES`, `ALLOWED_AVAILABILITIES`, `DISALLOWED_PINS`)
- `src/api.js` — fetch wrapper reading `VITE_API_URL`, attaching Bearer JWT, formatting `{"detail": "..."}` errors, and clearing auth + redirecting to `/login` on protected `401`
- `src/auth.jsx` — `AuthContext` (`user`, `token`, `login`, `signup`, `logout`) backed by safe `localStorage` reads/writes
- `src/validation.js` — client-side Indian phone, PIN strength, profile form validators, and backend 422 error parser (`parseBackendFieldErrors`)
- `src/dateUtils.js` — `en-IN` local-timezone date formatting, `X days left` / `Closed` deadline helpers, and deadline sorting
- `src/profileUtils.js` — 9-field profile completeness calculator, college-eligibility checker, and `normalizeSkillLabel` chip highlighter
- `src/components/`: `AppLayout.jsx` (shared top navbar + mobile menu + unsaved-changes guard, includes Discover nav link), `ProtectedRoute.jsx`, `ScoutMascot.jsx`, `ChipInput.jsx` (parameterized `maxItems`), `ChoiceGroup.jsx`, `PinInput.jsx`, `StatusBlocks.jsx` (`ErrorRetryCard`, `CardGridSkeleton`, `DetailSkeleton`), `DiscoverBanner.jsx`, `IkigaiVenn.jsx` (accessible 4-circle SVG Venn + `%` legend)
- `src/pages/`: `LandingPage.jsx`, `OnboardingPage.jsx`, `LoginPage.jsx`, `HomePage.jsx`, `DiscoverPage.jsx`, `ProfilePage.jsx`, `HackathonsPage.jsx`, `HackathonDetailPage.jsx`, `TeamSuggestionPage.jsx`, `PlaceholderPage.jsx`
- `src/App.jsx`, `src/main.jsx`, `src/index.css`

### Starting Both Servers (Windows PowerShell)

1. **Backend (`http://127.0.0.1:8000`):**
   ```powershell
   cd backend
   .\.venv\Scripts\Activate.ps1
   uvicorn main:app --reload
   ```
2. **Frontend (`http://localhost:5173`):**
   ```powershell
   cd frontend
   npm install
   npm run dev
   ```

### Routes

- `/` — Landing page (SVG scout mascot, tagline, Get started, Login, placeholder links)
- `/onboarding` — 5-step onboarding wizard saving answers in React state until atomic `POST /auth/signup` on Step 5
- `/login` — Phone + PIN login (`POST /auth/login` with `{ phone, pin }` only)
- `/how-it-works` — Public placeholder route explaining matching
- `/home` — Protected (`AppLayout`) dashboard summary card (profile completeness, upcoming hackathons count, Discover banner if incomplete, quick links)
- `/discover` — Protected (`AppLayout`) 4-step Ikigai Discover wizard, AI disclosure note, Gemini/fallback extraction, editable Love & Good at chip groups (max 10 each), and `PUT /discover/keywords` save
- `/profile` — Protected (`AppLayout`) profile view/edit form (`GET` / `PUT /profile/me`), completeness meter, inline 422 errors, and unsaved-changes guard
- `/hackathons` — Protected (`AppLayout`) hackathon card grid (`GET /hackathons`) with mode, open-to-all, and name filters plus deadline sorting
- `/hackathons/:id` — Protected (`AppLayout`) hackathon detail (`GET /hackathons/{id}`), college eligibility banner, roles table, and `404` state
- `/hackathons/:id/team` — Protected (`AppLayout`) Ikigai sweet-spot suggested team cards, 4-circle SVG Venn diagram + click-to-expand breakdown panel, Discover pending tags, coverage meter, uncovered roles warnings, ranked candidates tab with role dropdown, Discover banner if incomplete, and eligibility guard

## Engineering Rules

1. **Keep files small and readable.** Add brief comments explaining *why*, not *what*.
2. **Protect secrets.** Always read configuration via `python-dotenv` from `backend/.env`; keep `backend/.env.example` free of real credentials; never print `DATABASE_URL`, `JWT_SECRET`, PINs, or JWTs.
3. **Idempotent seeding.** `backend/seed.py` seeds 20 clearly fake student profiles (`is_seed = true`, test PIN `1234` hashed with `bcrypt`) and 3 hackathons with 4–5 roles each. Re-running `seed.py` clears seed rows first and never touches rows belonging to `is_seed = false`.
4. **Stay in scope for the active phase.** Do not add unrequested endpoints, frontend scaffolding, matching logic, or AI integrations ahead of their phase.
5. **Safe live-DB testing.** `pytest` tests create users only in `+919999900000..+919999900099` (`is_seed = false`) and clean up only those rows after every test.
