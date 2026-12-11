
"""Sends account and password-related emails through SMTP."""

import logging
import smtplib
import ssl
from email.message import EmailMessage

from backend import config

logger = logging.getLogger("fuelwise.mail")


def smtp_configured() -> bool:
    """Check whether the basic SMTP settings are available."""
    return bool(config.SMTP_HOST and config.SMTP_FROM)


def send_email(to: str, subject: str, body: str) -> None:
    """Send an email using Gmail SMTP or another configured SMTP server."""

    msg = EmailMessage()
    msg["From"] = config.SMTP_FROM
    msg["To"] = to
    msg["Subject"] = subject
    msg.set_content(body)

    context = ssl.create_default_context()

    if config.SMTP_PORT == 465:
        # SSL connection (port 465)
        with smtplib.SMTP_SSL(
            config.SMTP_HOST,
            config.SMTP_PORT,
            timeout=30,
            context=context,
        ) as server:

            if config.SMTP_USER:
                server.login(config.SMTP_USER, config.SMTP_PASSWORD)

            server.send_message(msg)

    else:
        # STARTTLS connection (Gmail port 587)
        with smtplib.SMTP(
            config.SMTP_HOST,
            config.SMTP_PORT,
            timeout=30,
        ) as server:

            server.ehlo()

            if config.SMTP_USE_TLS:
                server.starttls(context=context)
                server.ehlo()

            if config.SMTP_USER:
                server.login(config.SMTP_USER, config.SMTP_PASSWORD)

            server.send_message(msg)

    logger.info("Email sent successfully to %s", to)

def send_trip_notification(
    to: str,
    name: str,
    trip_date: str,
    vehicle_type: str,
    distance_km: float,
    energy_used: float,
    cost: float,
    price_per_unit: float | None = None,
) -> str:
    """Send a trip summary notification email."""

    if not smtp_configured():
        logger.warning("Trip notification skipped: SMTP is not configured.")
        return "not_configured"

    energy_unit = "litres" if vehicle_type == "petrol" else "kWh"
    vehicle_label = "Petrol" if vehicle_type == "petrol" else "Electric"

    message = (
        f"Hello {name},\n\n"
        "Your trip has been successfully saved in FuelWise!\n\n"
        "TRIP SUMMARY\n"
        "--------------------------------\n"
        f"Date: {trip_date}\n"
        f"Vehicle type: {vehicle_label}\n"
        f"Distance travelled: {distance_km:.2f} km\n"
        f"Energy consumed: {energy_used:.2f} {energy_unit}\n"
        f"Total trip cost: Rs. {cost:.2f}\n"
    )

    if price_per_unit is not None:
        message += f"Energy price per unit: Rs. {price_per_unit:.2f}\n"

    message += (
        "\nThank you for using FuelWise!\n"
        "Track your journeys and manage your fuel expenses smarter.\n\n"
        "Regards,\n"
        "FuelWise Team\n"
    )

    try:
        send_email(
            to,
            "Your FuelWise Trip Summary",
            message,
        )
        return "sent"

    except Exception:
        logger.exception("Could not send trip notification to %s", to)
        return "failed"


def send_reset_email(to: str, link: str) -> str:
    """Send a password-reset email."""

    message = (
        "Hello,\n\n"
        "Use this link to choose a new FuelWise password "
        f"(valid for {config.RESET_TOKEN_MINUTES} minutes, one use only):\n\n"
        f"{link}\n\n"
        "If you did not request this, you can ignore this email.\n"
    )

    if smtp_configured():
        try:
            send_email(
                to,
                "Reset your FuelWise password",
                message,
            )
            return "sent"

        except Exception:
            logger.exception("Could not send password-reset email")

    if config.DEV_PRINT_RESET_LINKS:
        print(
            f"\n[FuelWise DEV ONLY] Password reset link for {to}:\n"
            f"{link}\n"
        )
        return "dev_console"

    return "not_configured"


def send_verification_email(to: str, link: str) -> str:
    """Send an account verification email."""

    message = (
        "Hello,\n\n"
        "Thanks for creating a FuelWise account.\n"
        "Please verify your email address using the link below "
        f"(valid for {config.VERIFY_TOKEN_MINUTES} minutes, one use only):\n\n"
        f"{link}\n\n"
        "If you did not create this account, you can ignore this email.\n"
    )

    if smtp_configured():
        try:
            send_email(
                to,
                "Verify your FuelWise email address",
                message,
            )
            return "sent"

        except Exception:
            logger.exception("Could not send verification email")

    if config.DEV_PRINT_VERIFICATION_LINKS:
        print(
            f"\n[FuelWise DEV ONLY] Email verification link for {to}:\n"
            f"{link}\n"
        )
        return "dev_console"

    return "not_configured"

def send_fuel_price_alert(
    to: str,
    name: str,
    fuel_type: str,
    current_price: float,
    target_price: float,
    region: str | None = None,
) -> str:
    """Send a notification when fuel reaches the user's target price."""

    if not smtp_configured():
        logger.warning("Fuel price alert skipped: SMTP is not configured.")
        return "not_configured"

    fuel_label = fuel_type.capitalize()
    region_text = region or "your selected area"

    message = (
        f"Hello {name},\n\n"
        "Your FuelWise fuel-price alert has been triggered!\n\n"
        "FUEL PRICE ALERT\n"
        "--------------------------------\n"
        f"Fuel type: {fuel_label}\n"
        f"Region: {region_text}\n"
        f"Current price: Rs. {current_price:.2f} per litre\n"
        f"Your target price: Rs. {target_price:.2f} per litre\n\n"
        "The current fuel price has reached or fallen below your target.\n\n"
        "Thank you for using FuelWise!\n\n"
        "Regards,\n"
        "FuelWise Team\n"
    )

    try:
        send_email(
            to,
            f"FuelWise {fuel_label} Price Alert",
            message,
        )
        return "sent"

    except Exception:
        logger.exception("Could not send fuel price alert to %s", to)
        return "failed"
