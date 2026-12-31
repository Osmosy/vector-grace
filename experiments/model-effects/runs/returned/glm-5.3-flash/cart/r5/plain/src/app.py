# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи cart</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes>APP.COUPON_REJECTED APP.DISCOUNT APP.SHIPPING APP.SUBTOTAL APP.TOTAL</log-codes>
# </module-contract>
import math

from src.log import emit

MID = "M-APP"


def solve(data: dict) -> dict:
    items = data.get("items") or []
    coupon = data.get("coupon")
    member = bool(data.get("member"))
    case = data.get("case") or data.get("name") or "case"

    subtotal = 0
    for it in items:
        subtotal += int(it.get("price", 0)) * int(it.get("qty", 0))
    emit(MID, "APP.SUBTOTAL", "c-1", level="INFO", req=["REQ-0001"],
         detail={"subtotal": subtotal, "items_count": len(items), "case": case})

    discount = 0
    if coupon == "SALE10":
        discount = math.floor(subtotal * 10 / 100)
        emit(MID, "APP.DISCOUNT", "c-1", level="INFO", req=["REQ-0002"],
             detail={"source": "coupon", "coupon": "SALE10", "discount": discount, "case": case})
    elif coupon is not None:
        emit(MID, "APP.COUPON_REJECTED", "c-1", level="INFO", req=["REQ-0002"],
             detail={"coupon": coupon, "case": case})
    elif member:
        discount = math.floor(subtotal * 5 / 100)
        emit(MID, "APP.DISCOUNT", "c-1", level="INFO", req=["REQ-0003"],
             detail={"source": "member", "discount": discount, "case": case})

    if not items:
        shipping = 0
        emit(MID, "APP.SHIPPING", "c-1", level="INFO", req=["REQ-0004"],
             detail={"shipping": 0, "empty": True, "free": False, "case": case})
    elif subtotal - discount >= 3000:
        shipping = 0
        emit(MID, "APP.SHIPPING", "c-1", level="INFO", req=["REQ-0004"],
             detail={"shipping": 0, "empty": False, "free": True, "case": case})
    else:
        shipping = 300
        emit(MID, "APP.SHIPPING", "c-1", level="INFO", req=["REQ-0004"],
             detail={"shipping": 300, "empty": False, "free": False, "case": case})

    total = subtotal - discount + shipping
    emit(MID, "APP.TOTAL", "c-1", level="INFO", req=["REQ-0005"],
         detail={"subtotal": subtotal, "discount": discount,
                 "shipping": shipping, "total": total, "case": case})

    return {"subtotal": subtotal, "discount": discount,
            "shipping": shipping, "total": total}
