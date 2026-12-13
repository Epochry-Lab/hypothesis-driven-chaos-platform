
from sqlalchemy.orm import Session
from sqlalchemy import select

from app.models import Inventory, Reservation


def add_inventory(db: Session, product_id: str, quantity: int):
    if quantity < 0:
        raise ValueError("Stock quantity cannot be negative")

    inventory = db.get(Inventory, product_id)

    if inventory:
        inventory.total_stock += quantity
    else:
        inventory = Inventory(
            product_id=product_id,
            total_stock=quantity,
            reserved_stock=0
        )
        db.add(inventory)

    db.commit()
    db.refresh(inventory)

    return inventory


def reserve_stock(
    db: Session,
    order_id: str,
    product_id: str,
    quantity: int
):
    if quantity <= 0:
        raise ValueError("Quantity must be greater than zero")

    try:
        inventory = db.execute(
            select(Inventory)
            .where(Inventory.product_id == product_id)
            .with_for_update()
        ).scalar_one_or_none()

        if not inventory:
            raise ValueError("Product does not exist")

        existing = db.execute(
            select(Reservation).where(
                Reservation.order_id == order_id,
                Reservation.product_id == product_id
            )
        ).scalar_one_or_none()

        if existing:
            if existing.quantity != quantity:
                raise ValueError("Order already has a different reservation")

            if existing.status != "RESERVED":
                raise ValueError("Reservation is no longer active")

            return existing

        available = inventory.total_stock - inventory.reserved_stock

        if available < quantity:
            raise ValueError("Insufficient stock")

        inventory.reserved_stock += quantity

        reservation = Reservation(
            order_id=order_id,
            product_id=product_id,
            quantity=quantity,
            status="RESERVED"
        )

        db.add(reservation)
        db.commit()
        db.refresh(reservation)

        return reservation

    except Exception:
        db.rollback()
        raise


def confirm_reservation(db: Session, reservation_id: int):
    try:
        reservation = db.execute(
            select(Reservation)
            .where(Reservation.id == reservation_id)
            .with_for_update()
        ).scalar_one_or_none()

        if not reservation:
            raise ValueError("Reservation not found")

        if reservation.status == "CONFIRMED":
            return reservation

        if reservation.status != "RESERVED":
            raise ValueError("Reservation cannot be confirmed")

        inventory = db.execute(
            select(Inventory)
            .where(Inventory.product_id == reservation.product_id)
            .with_for_update()
        ).scalar_one()

        inventory.total_stock -= reservation.quantity
        inventory.reserved_stock -= reservation.quantity

        reservation.status = "CONFIRMED"

        db.commit()
        db.refresh(reservation)

        return reservation

    except Exception:
        db.rollback()
        raise


def release_reservation(db: Session, reservation_id: int):
    try:
        reservation = db.execute(
            select(Reservation)
            .where(Reservation.id == reservation_id)
            .with_for_update()
        ).scalar_one_or_none()

        if not reservation:
            raise ValueError("Reservation not found")

        if reservation.status == "RELEASED":
            return reservation

        if reservation.status != "RESERVED":
            raise ValueError("Reservation cannot be released")

        inventory = db.execute(
            select(Inventory)
            .where(Inventory.product_id == reservation.product_id)
            .with_for_update()
        ).scalar_one()

        inventory.reserved_stock -= reservation.quantity
        reservation.status = "RELEASED"

        db.commit()
        db.refresh(reservation)

        return reservation

    except Exception:
        db.rollback()
        raise

def get_inventory(db: Session, product_id: str):
    return db.get(Inventory, product_id)


def get_reservation(db: Session, reservation_id: int):
    return db.get(Reservation, reservation_id)