from backend.routes.deps import get_current_user, require_admin
from backend.services.fuel_price_monitor import check_fuel_price_alerts
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.database.connection import get_db
from backend.models.tables import FuelPriceAlert, User
from backend.models.schemas import (
    FuelPriceAlertCreate,
    FuelPriceAlertResponse,
)


router = APIRouter(
    prefix="/fuel-alerts",
    tags=["Fuel Price Alerts"],
)


# 1. Create a new fuel price alert
@router.post(
    "",
    response_model=FuelPriceAlertResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_fuel_alert(
    alert_data: FuelPriceAlertCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    alert = FuelPriceAlert(
        user_id=current_user.id,
        fuel_type=alert_data.fuel_type,
        target_price=alert_data.target_price,
        region=alert_data.region,
        is_active=True,
    )

    db.add(alert)
    db.commit()
    db.refresh(alert)

    return alert


# 2. Get all alerts belonging to the logged-in user
@router.get("", response_model=List[FuelPriceAlertResponse])
def get_fuel_alerts(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return (
        db.query(FuelPriceAlert)
        .filter(FuelPriceAlert.user_id == current_user.id)
        .order_by(FuelPriceAlert.created_at.desc())
        .all()
    )


# 3. Update an existing alert
@router.put("/{alert_id}", response_model=FuelPriceAlertResponse)
def update_fuel_alert(
    alert_id: int,
    alert_data: FuelPriceAlertCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    alert = (
        db.query(FuelPriceAlert)
        .filter(
            FuelPriceAlert.id == alert_id,
            FuelPriceAlert.user_id == current_user.id,
        )
        .first()
    )

    if not alert:
        raise HTTPException(
            status_code=404,
            detail="Fuel price alert not found.",
        )

    alert.fuel_type = alert_data.fuel_type
    alert.target_price = alert_data.target_price
    alert.region = alert_data.region

    db.commit()
    db.refresh(alert)

    return alert


# 4. Delete an existing alert
@router.delete("/{alert_id}")
def delete_fuel_alert(
    alert_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    alert = (
        db.query(FuelPriceAlert)
        .filter(
            FuelPriceAlert.id == alert_id,
            FuelPriceAlert.user_id == current_user.id,
        )
        .first()
    )

    if not alert:
        raise HTTPException(
            status_code=404,
            detail="Fuel price alert not found.",
        )

    db.delete(alert)
    db.commit()

    return {"message": "Fuel price alert deleted successfully."}


# 5. Activate or deactivate an alert
@router.patch("/{alert_id}/toggle", response_model=FuelPriceAlertResponse)
def toggle_fuel_alert(
    alert_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    alert = (
        db.query(FuelPriceAlert)
        .filter(
            FuelPriceAlert.id == alert_id,
            FuelPriceAlert.user_id == current_user.id,
        )
        .first()
    )

    if not alert:
        raise HTTPException(
            status_code=404,
            detail="Fuel price alert not found.",
        )

    alert.is_active = not alert.is_active

    db.commit()
    db.refresh(alert)

    return alert
@router.post("/check")
def run_fuel_price_alert_check(
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_admin),
):
    return check_fuel_price_alerts(db)