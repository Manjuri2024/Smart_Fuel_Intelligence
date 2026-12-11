
"""Create the SQLite database/tables and upgrade older databases. Safe to run many times.

Run from the project root:   python -m backend.database.init_db
"""

from backend.database.connection import Base, engine
from backend.database.migrations import (
    USER_COLUMNS_ADDED_IN_1_1,
    USER_COLUMNS_ADDED_IN_1_2,
    FUEL_ALERT_COLUMNS_ADDED_IN_1_4,
    FUEL_PRICE_COLUMNS_ADDED_IN_1_3,
    FUEL_PRICE_BROADCAST_COLUMNS,
    add_missing_columns,
)
from backend.models import tables  # noqa: F401 (registers the models)


def init_db() -> None:
    # Create any missing tables without dropping existing data
    Base.metadata.create_all(bind=engine)

    raw = engine.raw_connection()

    try:
        cursor = raw.cursor()

        # Upgrade older database versions
        add_missing_columns(
            cursor,
            "users",
            USER_COLUMNS_ADDED_IN_1_1
        )

        # Add email verification column
        add_missing_columns(
            cursor,
            "users",
            USER_COLUMNS_ADDED_IN_1_2
        )
        # Add independent email delivery tracking for fuel alerts
        add_missing_columns(
            cursor,
            "fuel_price_alerts",
            FUEL_ALERT_COLUMNS_ADDED_IN_1_4
        )
        # Add petrol/diesel fuel type support
        add_missing_columns(
            cursor,
            "fuel_prices",
            FUEL_PRICE_COLUMNS_ADDED_IN_1_3
        )
         # Add notification tracking for fuel-price broadcasts
        add_missing_columns(
            cursor,
            "fuel_price_broadcast_deliveries",
            FUEL_PRICE_BROADCAST_COLUMNS
        )
        raw.commit()

    finally:
        raw.close()


if __name__ == "__main__":
    init_db()
    print("FuelWise database is ready.")
