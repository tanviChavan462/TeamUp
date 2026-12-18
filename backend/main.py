"""FastAPI application entrypoint for TeamUp (Phase 2)."""

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from config import settings
from deps import get_db
from routers import auth, discover, hackathons, matching, profile

app = FastAPI(title="TeamUp API", version="0.2.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.cors_origins),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    _request: Request, exc: RequestValidationError
) -> JSONResponse:
    """Normalize Pydantic 422 errors into {"detail": "..."} while naming every failing field."""
    messages: list[str] = []
    for err in exc.errors():
        loc = [str(part) for part in err.get("loc", ()) if part != "body"]
        field_name = ".".join(loc) if loc else "request"
        msg = str(err.get("msg", "Invalid value")).removeprefix("Value error, ")
        messages.append(f"{field_name}: {msg}")
    return JSONResponse(status_code=422, content={"detail": "; ".join(messages)})


@app.get("/health")
def health_check(db: Session = Depends(get_db)) -> dict[str, str]:
    """Confirm the API is up and Postgres responds to a trivial query."""
    try:
        db.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        # Return a generic 503 so connection errors never leak credentials or host details.
        raise HTTPException(status_code=503, detail="Database connection failed") from exc
    return {"status": "ok", "database": "connected"}


app.include_router(auth.router)
app.include_router(profile.router)
app.include_router(hackathons.router)
app.include_router(matching.router)
app.include_router(discover.router)
