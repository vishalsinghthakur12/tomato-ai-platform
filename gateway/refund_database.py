from sqlalchemy import (
    Column,
    Integer,
    String,
    Float,
    DateTime
)
from datetime import datetime, timezone

from gateway.database import Base, SessionLocal


class Order(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, index=True)

    order_number = Column(
        String(50),
        unique=True,
        nullable=False,
        index=True
    )

    customer_name = Column(String(100), nullable=False)

    product_name = Column(String(200), nullable=False)

    amount = Column(Float, nullable=False)

    payment_status = Column(String(30), nullable=False)

    delivery_status = Column(String(30), nullable=False)

    refund_status = Column(
        String(30),
        default="not_requested",
        nullable=False
    )

    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )


def seed_orders():
    db = SessionLocal()

    try:
        sample_orders = [
            {
                "order_number": "ORD1001",
                "customer_name": "Rahul",
                "product_name": "Laptop",
                "amount": 65000,
                "payment_status": "paid",
                "delivery_status": "delivered"
            },
            {
                "order_number": "ORD1002",
                "customer_name": "Amit",
                "product_name": "Mobile Phone",
                "amount": 25000,
                "payment_status": "paid",
                "delivery_status": "delivered"
            },
            {
                "order_number": "ORD1003",
                "customer_name": "Priya",
                "product_name": "Headphones",
                "amount": 3000,
                "payment_status": "paid",
                "delivery_status": "shipped"
            },
            {
                "order_number": "ORD1004",
                "customer_name": "Neha",
                "product_name": "Smart Watch",
                "amount": 8000,
                "payment_status": "paid",
                "delivery_status": "delivered"
            }
        ]

        for order_data in sample_orders:
            existing = db.query(Order).filter(
                Order.order_number == order_data["order_number"]
            ).first()

            if not existing:
                db.add(Order(**order_data))

        db.commit()

    finally:
        db.close()
        