# TeamUp

College hackathon teammate finder built in phases. See [PROJECT.md](PROJECT.md) for architecture, stack, and phase rules.

## Backend Virtual Environment Setup (Windows PowerShell)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

If PowerShell blocks activation scripts, run once in the current shell:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

Copy `backend/.env.example` to `backend/.env` and set your Supabase `DATABASE_URL` before running the database scripts or server. See [backend/README.md](backend/README.md) for full Phase 1 commands.
