# TeamUp Backend (Phase 1)

FastAPI + SQLAlchemy 2.x backend connected to Supabase PostgreSQL.

## Virtual Environment Setup

Create and activate an isolated `venv` inside `backend/` so dependencies do not pollute global Python:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

If `Activate.ps1` is blocked by execution policy:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

## Environment Configuration

Ensure `backend/.env` contains `DATABASE_URL` (see `.env.example` for format). Never commit `.env` or print `DATABASE_URL`.

## Run Phase 1 Scripts & Server

```powershell
python create_tables.py
python seed.py
uvicorn main:app --reload
```

Verify with `GET http://127.0.0.1:8000/health`.
