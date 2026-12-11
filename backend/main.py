
"""FuelWise API entry point. Run from the project root:
uvicorn backend.main:app --reload
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError

from backend import config
from backend.database.init_db import init_db
from backend.auth_service import bootstrap_admin
from backend.database.connection import SessionLocal
from backend.routes import (
    admin, ai, auth, calculate, dashboard, demo, health,
    maps, settings, trips, vehicles, fuel_alerts,
    notifications,
)
from backend.services.scheduler import (
    start_scheduler,
    stop_scheduler,
    scheduler,
)

logger = logging.getLogger("fuelwise")
logging.getLogger("apscheduler").setLevel(logging.INFO)

@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()

    db = SessionLocal()
    try:
        bootstrap_admin(db)
    finally:
        db.close()

    start_scheduler()

    print("===================================")
    print("FUELWISE SCHEDULER STATUS")
    print("Running:", scheduler.running)

    for job in scheduler.get_jobs():
        print("Job ID:", job.id)
        print("Next execution:", job.next_run_time)

    print("===================================")

    logger.info("Scheduler running: %s", scheduler.running)

    try:
        yield
    finally:
        stop_scheduler()


app = FastAPI(
    title=config.APP_NAME,
    version=config.APP_VERSION,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ORIGINS,
    allow_methods=["*"],
    allow_headers=["*"],
    allow_credentials=True,
)

for module in (
    health, dashboard, calculate, trips, vehicles, ai, maps,
    auth, settings, demo, admin, fuel_alerts,
    notifications,
):
    app.include_router(module.router, prefix="/api")


@app.exception_handler(SQLAlchemyError)
async def database_error_handler(_request: Request, exc: SQLAlchemyError):
    logger.exception("Database error: %s", exc)
    return JSONResponse(
        status_code=500,
        content={"detail": "A database error occurred. Please try again."},
    )
