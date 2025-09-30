import hmac, hashlib
from typing import Dict

# Ký request create
def sign_create_request(*, accessKey: str, secretKey: str, amount: str, orderId: str,
                        orderInfo: str, redirectUrl: str, ipnUrl: str,
                        partnerCode: str, requestId: str, requestType: str,
                        extraData: str = "") -> str:
    raw = (
        f"accessKey={accessKey}"
        f"&amount={amount}"
        f"&extraData={extraData}"
        f"&ipnUrl={ipnUrl}"
        f"&orderId={orderId}"
        f"&orderInfo={orderInfo}"
        f"&partnerCode={partnerCode}"
        f"&redirectUrl={redirectUrl}"
        f"&requestId={requestId}"
        f"&requestType={requestType}"
    )
    return hmac.new(secretKey.encode("utf-8"), raw.encode("utf-8"), hashlib.sha256).hexdigest()

# Verify chữ ký IPN
def verify_ipn_signature(*, secretKey: str, data: Dict) -> bool:
    accessKey   = data.get("accessKey", "")
    amount      = data.get("amount", "")
    extraData   = data.get("extraData", "")
    message     = data.get("message", "")
    orderId     = data.get("orderId", "")
    orderInfo   = data.get("orderInfo", "")
    orderType   = data.get("orderType", "")
    partnerCode = data.get("partnerCode", "")
    payType     = data.get("payType", "")
    requestId   = data.get("requestId", "")
    responseTime= data.get("responseTime", "")
    resultCode  = data.get("resultCode", "")
    transId     = data.get("transId", "")
    signature   = data.get("signature", "")

    raw = (
        f"accessKey={accessKey}"
        f"&amount={amount}"
        f"&extraData={extraData}"
        f"&message={message}"
        f"&orderId={orderId}"
        f"&orderInfo={orderInfo}"
        f"&orderType={orderType}"
        f"&partnerCode={partnerCode}"
        f"&payType={payType}"
        f"&requestId={requestId}"
        f"&responseTime={responseTime}"
        f"&resultCode={resultCode}"
        f"&transId={transId}"
    )
    expected = hmac.new(secretKey.encode("utf-8"), raw.encode("utf-8"), hashlib.sha256).hexdigest()
    return expected == str(signature)
