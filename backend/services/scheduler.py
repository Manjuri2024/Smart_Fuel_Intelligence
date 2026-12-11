
"""Background scheduler for FuelWise automated tasks."""

import logging

from apscheduler.schedulers.background import BackgroundScheduler

from backend.database.connection import SessionLocal
from backend.services.fuel_price_monitor import check_fuel_price_alerts

logger = logging.getLogger("fuelwise.scheduler")

scheduler = BackgroundScheduler()


def run_fuel_price_alert_job():
    """Run the fuel-price alert checker using a dedicated DB session."""

    logger.info("FUEL ALERT JOB STARTED: %s",
                __import__("datetime").datetime.now())

    db = SessionLocal()

    try:
        result = check_fuel_price_alerts(db)
        logger.info("FUEL PRICE ALERT RESULT: %s", result)

    except Exception:
        logger.exception("Scheduled fuel-price alert check failed.")

    finally:
        db.close()
        logger.info("FUEL ALERT JOB FINISHED")


def start_scheduler():
    """Start periodic background jobs."""

    if scheduler.running:
        return

    scheduler.add_job(
        run_fuel_price_alert_job,
        trigger="interval",
        minutes=5,
        id="fuel_price_alert_checker",
        replace_existing=True,
        max_instances=1,
        coalesce=True,
        misfire_grace_time=300,
    )

    scheduler.start()
    logger.info("FuelWise scheduler started. Alert checks run every 5 minutes.")


def stop_scheduler():
    """Stop the scheduler gracefully."""

    if scheduler.running:
        scheduler.shutdown(wait=False)
        logger.info("FuelWise scheduler stopped.")
