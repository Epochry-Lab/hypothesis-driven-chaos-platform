
from contextlib import asynccontextmanager

from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
from prometheus_fastapi_instrumentator import Instrumentator

from app.database import Base, engine, get_db
from app import models, schemas, service


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Create database tables if they do not already exist.
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="Inventory Reservation Service",
    description="Inventory management and order reservation microservice",
    version="1.0.0",
    lifespan=lifespan
)

# Prometheus metrics instrumentation
Instrumentator().instrument(app).expose(app)


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "inventory-reservation-service"
    }


@app.post("/inventory", response_model=schemas.InventoryResponse)
def create_inventory(
    request: schemas.InventoryCreate,
    db: Session = Depends(get_db)
):
    try:
        inventory = service.add_inventory(
            db,
            request.product_id,
            request.quantity
        )

        return {
            "product_id": inventory.product_id,
            "total_stock": inventory.total_stock,
            "reserved_stock": inventory.reserved_stock,
            "available_stock": (
                inventory.total_stock - inventory.reserved_stock
            )
        }

    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))


@app.get(
    "/inventory/{product_id}",
    response_model=schemas.InventoryResponse
)
def read_inventory(
    product_id: str,
    db: Session = Depends(get_db)
):
    inventory = service.get_inventory(db, product_id)

    if not inventory:
        raise HTTPException(
            status_code=404,
            detail="Product not found"
        )

    return {
        "product_id": inventory.product_id,
        "total_stock": inventory.total_stock,
        "reserved_stock": inventory.reserved_stock,
        "available_stock": (
            inventory.total_stock - inventory.reserved_stock
        )
    }


@app.post(
    "/reservations",
    response_model=schemas.ReservationResponse
)
def create_reservation(
    request: schemas.ReservationCreate,
    db: Session = Depends(get_db)
):
    try:
        return service.reserve_stock(
            db,
            request.order_id,
            request.product_id,
            request.quantity
        )

    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error))


@app.post(
    "/reservations/{reservation_id}/confirm",
    response_model=schemas.ReservationResponse
)
def confirm_reservation(
    reservation_id: int,
    db: Session = Depends(get_db)
):
    try:
        return service.confirm_reservation(
            db,
            reservation_id
        )

    except ValueError as error:
        raise HTTPException(status_code=404, detail=str(error))


@app.post(
    "/reservations/{reservation_id}/release",
    response_model=schemas.ReservationResponse
)
def release_reservation(
    reservation_id: int,
    db: Session = Depends(get_db)
):
    try:
        return service.release_reservation(
            db,
            reservation_id
        )

    except ValueError as error:
        raise HTTPException(status_code=404, detail=str(error))


@app.get(
    "/reservations/{reservation_id}",
    response_model=schemas.ReservationResponse
)
def read_reservation(
    reservation_id: int,
    db: Session = Depends(get_db)
):
    reservation = service.get_reservation(db, reservation_id)

    if not reservation:
        raise HTTPException(
            status_code=404,
            detail="Reservation not found"
        )

    return reservation
