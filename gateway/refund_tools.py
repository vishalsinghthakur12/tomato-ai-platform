from gateway.database import SessionLocal
from gateway.refund_database import Order


def lookup_order(order_number: str) -> dict:
    """
    Find an order using its order number.
    """

    db = SessionLocal()

    try:
        order = db.query(Order).filter(
            Order.order_number == order_number
        ).first()

        if not order:
            return {
                "success": False,
                "message": "Order not found."
            }

        return {
            "success": True,
            "order": {
                "order_number": order.order_number,
                "customer_name": order.customer_name,
                "product_name": order.product_name,
                "amount": order.amount,
                "payment_status": order.payment_status,
                "delivery_status": order.delivery_status,
                "refund_status": order.refund_status
            }
        }

    finally:
        db.close()


def request_refund(order_number: str, confirmed: bool = False) -> dict:
    """
    Create a simulated refund request.
    This does not transfer money.
    """

    db = SessionLocal()

    try:
        order = db.query(Order).filter(
            Order.order_number == order_number
        ).with_for_update().first()

        if not order:
            return {
                "success": False,
                "message": "Order not found."
            }

        if not confirmed:
            return {
                "success": False,
                "requires_confirmation": True,
                "message": "Customer confirmation is required before requesting a refund."
            }

        if order.payment_status != "paid":
            return {
                "success": False,
                "message": "This order has not been paid."
            }

        if order.delivery_status != "delivered":
            return {
                "success": False,
                "message": "Only delivered orders can be refunded in this demo."
            }

        if order.refund_status != "not_requested":
            return {
                "success": False,
                "message": "A refund request already exists for this order.",
                "refund_status": order.refund_status
            }

        order.refund_status = "requested"
        db.commit()

        return {
            "success": True,
            "message": "Simulated refund request created successfully.",
            "order_number": order.order_number,
            "refund_amount": order.amount,
            "refund_status": order.refund_status,
            "note": "Demo only. No actual payment was refunded."
        }

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()