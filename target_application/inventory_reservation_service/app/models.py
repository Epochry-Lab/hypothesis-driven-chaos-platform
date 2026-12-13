
from sqlalchemy import (
    Column,
    Integer,
    String,
    DateTime,
    ForeignKey,
    UniqueConstraint,
    func
)
from sqlalchemy.orm import relationship

from app.database import Base


class Inventory(Base):
    __tablename__ = "inventory"

    product_id = Column(String, primary_key=True, index=True)
    total_stock = Column(Integer, nullable=False, default=0)
    reserved_stock = Column(Integer, nullable=False, default=0)

    reservations = relationship(
        "Reservation",
        back_populates="inventory"
    )


class Reservation(Base):
    __tablename__ = "reservations"

    id = Column(Integer, primary_key=True, index=True)

    order_id = Column(String, nullable=False, index=True)
    product_id = Column(
        String,
        ForeignKey("inventory.product_id"),
        nullable=False
    )

    quantity = Column(Integer, nullable=False)
    status = Column(String, nullable=False, default="RESERVED")

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    inventory = relationship(
        "Inventory",
        back_populates="reservations"
    )

    __table_args__ = (
        UniqueConstraint(
            "order_id",
            "product_id",
            name="unique_order_product"
        ),
    )
