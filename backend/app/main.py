import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError

from app.config import settings
from app.db import Base, engine
from app.errors import BusinessError
from app.migrations import migrate_notifications
from app.routers import account, assistant, travel
from app.security import _secret
from app.services.travel_reminders import travel_reminder_scheduler

log = logging.getLogger("marzeitrip")

@asynccontextmanager
async def lifespan(_: FastAPI):
    _secret()
    Base.metadata.create_all(engine)
    migrate_notifications(engine)
    reminder_task = None
    if settings.travel_reminders_enabled:
        reminder_task = asyncio.create_task(
            travel_reminder_scheduler(), name="travel-reminder-scheduler"
        )
    try:
        yield
    finally:
        if reminder_task is not None:
            reminder_task.cancel()
            try:
                await reminder_task
            except asyncio.CancelledError:
                pass


app = FastAPI(lifespan=lifespan, title="MarZeitrip API", version="1.0.0",
              description="Planificateur de voyages intelligent. Toutes les réservations et tous les prix sont simulés.")
app.add_middleware(CORSMiddleware, allow_origins=[o.strip() for o in settings.frontend_origins.split(",")],
                   allow_methods=["*"], allow_headers=["*"])


def error(status: int, code: str, message: str):
    return JSONResponse({"error": code, "message": message}, status_code=status)


@app.exception_handler(BusinessError)
def business(_: Request, e: BusinessError):
    return error(e.status, e.code, e.message)


@app.exception_handler(RequestValidationError)
def invalid(_: Request, e: RequestValidationError):
    details = "; ".join(f"{'.'.join(map(str, x['loc'][1:]))}: {x['msg']}" for x in e.errors())
    return error(422, "donnees_invalides", details)


@app.exception_handler(SQLAlchemyError)
def database(_: Request, e: SQLAlchemyError):
    log.error("Erreur base de données", exc_info=e)
    return error(503, "base_indisponible", "La base de données est indisponible ou a refusé l'opération.")


@app.get("/", tags=["système"])
def root():
    return {"status": "ok", "service": "MarZeitrip API", "docs": "/docs", "health": "/health"}


@app.get("/health", tags=["système"])
def health():
    return {"status": "ok"}


for module in (account, travel, assistant):
    app.include_router(module.router)
