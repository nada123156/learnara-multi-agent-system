"""FastAPI application entry point.

Run locally (from the backend/ folder):

    uv run uvicorn app.main:app --reload

Then open http://localhost:8000/health or the interactive docs at http://localhost:8000/docs
"""

from typing import Annotated

from fastapi import Depends, FastAPI
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.database import get_db_session

app = FastAPI(title="Learnara Operations API", version="0.1.0")


@app.get("/health")
def health(db: Annotated[Session, Depends(get_db_session)]) -> JSONResponse:
    """Report whether the API is running and can reach the database.

    - 200 {"status": "ok", "database": "ok"} when everything works.
    - 503 {"status": "degraded", "database": "unavailable"} when the database
      cannot be reached. We do not include the error text in the response,
      so internal details are never shown to callers.
    """
    try:
        db.execute(text("SELECT 1"))
    except SQLAlchemyError:
        return JSONResponse(
            status_code=503,
            content={"status": "degraded", "database": "unavailable"},
        )
    return JSONResponse(status_code=200, content={"status": "ok", "database": "ok"})
