# TeamUp Frontend (Phase 3)

React + Vite + Tailwind CSS client for TeamUp.

## Setup & Run

```powershell
cd frontend
Copy-Item .env.example .env   # if frontend/.env does not exist yet
npm install
npm run dev
```

The dev server starts at `http://localhost:5173`. Make sure the FastAPI backend is running at `http://127.0.0.1:8000` (configured via `VITE_API_URL` in `frontend/.env`).

## Build for Production

```powershell
npm run build
```
