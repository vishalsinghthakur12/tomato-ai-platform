from fastapi import APIRouter, HTTPException

from gateway.refund_tools import lookup_order, request_refund

router = APIRouter(
    prefix="/api/refunds",
    tags=["Refund Demo"]
)


@router.get("/orders/{order_number}")
def get_order(order_number: str):
    result = lookup_order(order_number)

    if not result["success"]:
        raise HTTPException(
            status_code=404,
            detail=result["message"]
        )

    return result


@router.post("/orders/{order_number}/request")
def create_refund_request(
    order_number: str,
    confirmed: bool = False
):
    result = request_refund(
        order_number=order_number,
        confirmed=confirmed
    )

    if not result["success"]:
        status_code = (
            400 if result.get("requires_confirmation")
            else 409
        )

        raise HTTPException(
            status_code=status_code,
            detail=result
        )

    return result