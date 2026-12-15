# TeamUp

TeamUp helps college students find hackathon teammates based on the specific roles and skills each hackathon needs.

## Project Phases

We are building TeamUp incrementally in phases. **Never build features belonging to future phases.**

- **Phase 1 (Current):** Project setup, Supabase Postgres connection, SQLAlchemy 2.x schema, table creation script, idempotent seed script, and `GET /health` check.
- **Later Phases (Do Not Build Yet):** Phone + PIN auth & lockout handling, endpoints beyond `/health`, React/Vite/Tailwind frontend in `/frontend`, teammate matching, and AI features.

## Stack

- **Backend:** Python + FastAPI in `/backend`; SQLAlchemy 2.x; `psycopg2-binary`; `bcrypt`; `uvicorn`.
- **Database:** PostgreSQL on Supabase.
  - `DATABASE_URL` lives in `backend/.env` and is loaded with `python-dotenv`.
  - Never hardcode or print `DATABASE_URL` or any secret.
  - Use `sslmode=require` when connecting to non-local Postgres hosts if not already set in `DATABASE_URL`.
- **Frontend (Later Phases):** React + Vite + Tailwind CSS in `/frontend`.

## Phase 1 Database Schema

All list columns use PostgreSQL `TEXT[]` (`ARRAY(Text)`):

- `users`: `id`, `name`, `phone` (unique), `pin_hash`, `college`, `is_seed` (bool), `failed_attempts` (int, default `0`), `locked_until` (nullable), `created_at`
- `profiles`: `user_id` (PK & FK -> `users.id`, unique), `skills` (`text[]`), `tools` (`text[]`), `role_wanted`, `working_style`, `availability`, `past_hackathons` (int), `github_url`, `bio`
- `hackathons`: `id`, `name`, `deadline`, `mode`, `location`, `team_size_min`, `team_size_max`, `open_to_all_colleges` (bool), `eligible_college` (nullable), `description`
- `hackathon_roles`: `id`, `hackathon_id` (FK -> `hackathons.id`), `role_name`, `skills_needed` (`text[]`), `count_needed`
- `applications`: `id`, `user_id` (FK -> `users.id`), `hackathon_id` (FK -> `hackathons.id`), `status` (`interested` | `invited` | `team_formed` | `applied` | `result`), `created_at`
- `invites`: `id`, `from_user_id` (FK -> `users.id`), `to_user_id` (FK -> `users.id`), `hackathon_id` (FK -> `hackathons.id`), `role_name`, `status` (`pending` | `accepted` | `declined`), `created_at`

## Engineering Rules

1. **Keep files small and readable.** Add brief comments explaining *why*, not *what*.
2. **Protect secrets.** Always read configuration via `python-dotenv` from `backend/.env`; keep `backend/.env.example` free of real credentials; never print `DATABASE_URL`.
3. **Idempotent seeding.** `backend/seed.py` seeds 20 clearly fake student profiles (`is_seed = true`, test PIN `1234` hashed with `bcrypt`) and 3 hackathons with 4–5 roles each. Re-running `seed.py` clears seed rows first and never touches rows belonging to `is_seed = false`.
4. **Stay in scope for the active phase.** Do not add unrequested endpoints, auth middleware, frontend scaffolding, matching logic, or AI integrations ahead of their phase.
