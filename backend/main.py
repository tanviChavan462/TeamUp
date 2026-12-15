"""FastAPI application entrypoint for TeamUp (Phase 1)."""

from fastapi import Depends, FastAPI, HTTPException
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from db import get_db

app = FastAPI(title="TeamUp API", version="0.1.0")


@app.get("/health")
def health_check(db: Session = Depends(get_db)) -> dict[str, str]:
    """Confirm the API is up and Postgres responds to a trivial query."""
    try:
        db.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        # Return a generic 503 so connection errors never leak credentials or host details.
        raise HTTPException(status_code=503, detail="Database connection failed") from exc
    return {"status": "ok", "database": "connected"}
