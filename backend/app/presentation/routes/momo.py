from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel
import uuid, httpx
from app.core.config import settings
from app.presentation.helpers.momo import sign_create_request, verify_ipn_signature

# /api/momo/create
router_momo = APIRouter(prefix="/momo", tags=["momo"])

class CreateMoMoInput(BaseModel):
    amount: int
    orderId: str | None = None
    orderInfo: str = "Payment with MoMo"
    extraData: str = ""

@router_momo.post("/create")
async def momo_create(payload: CreateMoMoInput):
    order_id = payload.orderId or str(uuid.uuid4())
    request_id = str(uuid.uuid4())
    body = {
        "partnerCode": settings.MOMO_PARTNER_CODE,
        "accessKey": settings.MOMO_ACCESS_KEY,
        "requestId": request_id,
        "amount": str(payload.amount),
        "orderId": order_id,
        "orderInfo": payload.orderInfo,
        "redirectUrl": settings.MOMO_REDIRECT_URL,
        "ipnUrl": settings.MOMO_IPN_URL,
        "extraData": payload.extraData or "",
        "requestType": "captureWallet",
        "lang": "vi",
    }
    body["signature"] = sign_create_request(
        accessKey=body["accessKey"],
        secretKey=settings.MOMO_SECRET_KEY,
        amount=body["amount"],
        orderId=body["orderId"],
        orderInfo=body["orderInfo"],
        redirectUrl=body["redirectUrl"],
        ipnUrl=body["ipnUrl"],
        partnerCode=body["partnerCode"],
        requestId=body["requestId"],
        requestType=body["requestType"],
        extraData=body["extraData"],
    )
    try:
        async with httpx.AsyncClient(timeout=20) as client:
            resp = await client.post(settings.MOMO_ENDPOINT, json=body)
            resp.raise_for_status()
            data = resp.json()
            return {
                "resultCode": data.get("resultCode"),
                "message": data.get("message"),
                "payUrl": data.get("payUrl"),
                "deeplink": data.get("deeplink"),
                "qrCodeUrl": data.get("qrCodeUrl"),
                "orderId": data.get("orderId"),
                "requestId": data.get("requestId"),
                "raw": data,
            }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# /api/payment/ipn  (khớp đúng .env Node)
router_payment = APIRouter(prefix="/payment", tags=["payment"])

@router_payment.post("/ipn")
async def momo_ipn(req: Request):
    body = await req.json()
    is_valid = verify_ipn_signature(secretKey=settings.MOMO_SECRET_KEY, data=body)
    # TODO: cập nhật DB trạng thái đơn hàng nếu cần
    return {"ok": True, "validSignature": is_valid}
