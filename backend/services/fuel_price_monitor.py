
import logging

from sqlalchemy.orm import Session

from backend.models.tables import (
    FuelPrice,
    FuelPriceAlert,
    Notification,
    User,
)
from backend.mailer import send_fuel_price_alert

logger = logging.getLogger("fuelwise.fuel_price_monitor")


def check_fuel_price_alerts(
    db: Session,
    alert_ids: list[int] | None = None,
) -> dict:
    """
    Check active fuel-price alerts.

    In-app notifications and email delivery are tracked independently.
    Failed emails remain eligible for retry on subsequent checks.
    """

    query = db.query(FuelPriceAlert).filter(
        FuelPriceAlert.is_active.is_(True)
    )

    if alert_ids is not None:
        query = query.filter(FuelPriceAlert.id.in_(alert_ids))

    alerts = query.all()

    checked = 0
    notifications_created = 0
    emails_sent = 0
    skipped = 0
    errors = 0

    for alert in alerts:
        checked += 1

        try:
            user = (
                db.query(User)
                .filter(User.id == alert.user_id)
                .first()
            )

            if not user or not user.settings:
                skipped += 1
                continue

            settings = user.settings

            if (
                not settings.notifications_enabled
                or not settings.price_alerts
            ):
                skipped += 1
                continue

            # Find the latest matching fuel price.
            price_query = db.query(FuelPrice).filter(
                FuelPrice.fuel_type == alert.fuel_type
            )

            if alert.region:
                price_query = price_query.filter(
                    FuelPrice.region.ilike(alert.region)
                )

            current_price = (
                price_query
                .order_by(FuelPrice.effective_date.desc())
                .first()
            )

            if not current_price:
                skipped += 1
                continue

            price = current_price.price_per_litre

            # Target price has not been reached.
            if price > alert.target_price:
                continue

            # Create an in-app notification only once per price.
            if alert.last_notified_price != price:
                notification = Notification(
                    user_id=user.id,
                    title="Fuel Price Alert",
                    message=(
                        f"{alert.fuel_type.capitalize()} price in "
                        f"{alert.region or 'your region'} has reached "
                        f"₹{price:.2f}/litre. "
                        f"Your target price was "
                        f"₹{alert.target_price:.2f}/litre."
                    ),
                    notification_type="fuel_price_alert",
                    is_read=False,
                )

                db.add(notification)
                alert.last_notified_price = price
                db.commit()

                notifications_created += 1

            # Independently retry email until successfully sent.
            if (
                settings.email_alerts
                and alert.last_email_sent_price != price
            ):
                try:
                    result = send_fuel_price_alert(
                        to=user.email,
                        name=user.name,
                        fuel_type=alert.fuel_type,
                        current_price=price,
                        target_price=alert.target_price,
                        region=alert.region,
                    )

                    if result == "sent":
                        alert.last_email_sent_price = price
                        db.commit()
                        emails_sent += 1

                        logger.info(
                            "Fuel alert email sent for alert ID %s",
                            alert.id,
                        )

                    elif result == "failed":
                        errors += 1
                        logger.error(
                            "Email failed for alert ID %s. "
                            "It will be retried.",
                            alert.id,
                        )

                    else:
                        skipped += 1
                        logger.warning(
                            "Email not sent for alert ID %s: %s",
                            alert.id,
                            result,
                        )

                except Exception:
                    db.rollback()
                    errors += 1
                    logger.exception(
                        "Email delivery failed for alert ID %s. "
                        "It will be retried.",
                        alert.id,
                    )

        except Exception:
            db.rollback()
            errors += 1
            logger.exception(
                "Failed to process fuel alert ID %s",
                alert.id,
            )

    return {
        "checked": checked,
        "notifications_created": notifications_created,
        "emails_sent": emails_sent,
        "skipped": skipped,
        "errors": errors,
    }
