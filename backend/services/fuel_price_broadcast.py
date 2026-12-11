
"""Reliable fuel-price broadcasts with atomic claims and retry support."""

import logging
from datetime import datetime, timedelta, timezone
from typing import Optional

from sqlalchemy import or_, update
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.orm import Session

from backend.mailer import send_email, smtp_configured
from backend.models.tables import (
    FuelPrice,
    FuelPriceBroadcastDelivery,
    Notification,
    User,
    UserSettings,
)

logger = logging.getLogger("fuelwise.broadcast")

STALE_CLAIM_MINUTES = 30


def _utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def broadcast_fuel_price_update(
    db: Session,
    fuel_price_id: int,
    recipient_user_id: Optional[int] = None,
    retry_failed: bool = False,
) -> dict:
    """Create notifications and reliably deliver opted-in emails."""

    price = db.get(FuelPrice, fuel_price_id)
    if price is None:
        raise ValueError("Fuel-price record not found.")

    fuel_label = price.fuel_type.capitalize()
    region = price.region or "All regions"
    title = f"New {fuel_label} Price Update"

    message = (
        f"Updated {fuel_label} price: Rs. "
        f"{price.price_per_litre:.2f} per litre. "
        f"Region: {region}. "
        f"Effective date: {price.effective_date}."
    )

    users_query = (
        db.query(User, UserSettings)
        .outerjoin(UserSettings, UserSettings.user_id == User.id)
        .filter(
            User.email_verified.is_(True),
            User.account_status == "active",
        )
    )

    if recipient_user_id is not None:
        users_query = users_query.filter(User.id == recipient_user_id)

    users = users_query.all()

    if recipient_user_id is not None and not users:
        raise ValueError("Test recipient not found, verified, or active.")

    result = {
        "eligible_users": len(users),
        "notifications_created": 0,
        "emails_sent": 0,
        "emails_failed": 0,
        "emails_skipped": 0,
        "emails_already_sent": 0,
        "emails_already_claimed": 0,
    }

    now = _utcnow()
    stale_before = now - timedelta(minutes=STALE_CLAIM_MINUTES)

    for user, settings in users:
        notifications_enabled = (
            settings is None or settings.notifications_enabled
        )
        email_enabled = settings is not None and settings.email_alerts

        # Create the delivery row safely, even under concurrent requests.
        stmt = sqlite_insert(FuelPriceBroadcastDelivery).values(
            fuel_price_id=price.id,
            user_id=user.id,
            status="pending" if email_enabled else "skipped",
            attempts=0,
            notification_created=False,
        ).on_conflict_do_nothing(
            index_elements=["fuel_price_id", "user_id"]
        )
        db.execute(stmt)
        db.commit()

        delivery = (
            db.query(FuelPriceBroadcastDelivery)
            .filter_by(fuel_price_id=price.id, user_id=user.id)
            .first()
        )

        if delivery is None:
            continue

        # Atomically create an in-app notification only once.
        if notifications_enabled:
            notification_claim = db.execute(
                update(FuelPriceBroadcastDelivery)
                .where(
                    FuelPriceBroadcastDelivery.id == delivery.id,
                    FuelPriceBroadcastDelivery.notification_created.is_(False),
                )
                .values(notification_created=True)
            )

            if notification_claim.rowcount == 1:
                db.add(Notification(
                    user_id=user.id,
                    title=title,
                    message=message,
                    notification_type="fuel_price_update",
                ))
                result["notifications_created"] += 1
                db.commit()

        # Respect the user's email preference.
        if not email_enabled:
            db.execute(
                update(FuelPriceBroadcastDelivery)
                .where(
                    FuelPriceBroadcastDelivery.id == delivery.id,
                    FuelPriceBroadcastDelivery.status != "sent",
                )
                .values(status="skipped", claimed_at=None)
            )
            db.commit()
            result["emails_skipped"] += 1
            continue

        # Atomically claim pending, explicitly retried failed, or stale work.
        eligible = [
            FuelPriceBroadcastDelivery.status == "pending",
        ]

        if retry_failed:
            eligible.append(
                FuelPriceBroadcastDelivery.status == "failed"
            )

        eligible.append(
            (FuelPriceBroadcastDelivery.status == "sending")
            & (FuelPriceBroadcastDelivery.claimed_at < stale_before)
        )

        claim = db.execute(
            update(FuelPriceBroadcastDelivery)
            .where(
                FuelPriceBroadcastDelivery.id == delivery.id,
                or_(*eligible),
            )
            .values(
                status="sending",
                claimed_at=now,
                attempts=FuelPriceBroadcastDelivery.attempts + 1,
                last_error=None,
            )
        )
        db.commit()

        if claim.rowcount != 1:
            db.refresh(delivery)
            if delivery.status == "sent":
                result["emails_already_sent"] += 1
            elif delivery.status == "sending":
                result["emails_already_claimed"] += 1
            elif delivery.status == "failed":
                result["emails_failed"] += 1
            else:
                result["emails_skipped"] += 1
            continue

        if not smtp_configured():
            delivery.status = "failed"
            delivery.last_error = "SMTP is not configured."
            delivery.claimed_at = None
            db.commit()
            result["emails_failed"] += 1
            continue

        body = (
            f"Hello {user.name},\n\n"
            "FuelWise has published a new fuel-price update.\n\n"
            f"Fuel type: {fuel_label}\n"
            f"Price: Rs. {price.price_per_litre:.2f} per litre\n"
            f"Region: {region}\n"
            f"Effective date: {price.effective_date}\n\n"
            "Thank you for using FuelWise!\n\n"
            "Regards,\nFuelWise Team"
        )

        try:
            send_email(
                user.email,
                f"FuelWise: New {fuel_label} Price Update",
                body,
            )

            delivery.status = "sent"
            delivery.sent_at = _utcnow()
            delivery.last_error = None
            result["emails_sent"] += 1

            logger.info("Broadcast email sent to user %s", user.id)

        except Exception as exc:
            delivery.status = "failed"
            delivery.last_error = str(exc)[:1000]
            result["emails_failed"] += 1

            logger.exception(
                "Broadcast email failed for user %s", user.id
            )

        finally:
            delivery.claimed_at = None
            db.commit()

    return result
