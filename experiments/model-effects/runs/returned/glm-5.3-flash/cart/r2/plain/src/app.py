# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи cart</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes>APP.COUPON APP.DISCOUNT APP.LINE APP.MEMBER APP.REJECT APP.SHIPPING APP.SUBTOTAL APP.TOTAL</log-codes>
# </module-contract>
from src.log import emit


def solve(data: dict) -> dict:
    items = data.get("items") or []
    coupon = data.get("coupon")
    member = bool(data.get("member"))

    subtotal = 0
    for it in items:
        amount = int(it["price"]) * int(it["qty"])
        subtotal += amount
        emit("M-APP", "APP.LINE", "c1", level="INFO", req=["REQ-0001"],
             detail={"sku": it.get("sku"), "price": int(it["price"]),
                     "qty": int(it["qty"]), "amount": amount})

    emit("M-APP", "APP.SUBTOTAL", "c1", level="INFO", req=["REQ-0001"],
         detail={"value": subtotal})

    discount = 0
    if coupon == "SALE10":
        discount = subtotal * 10 // 100
        emit("M-APP", "APP.COUPON", "c3", level="INFO", req=["REQ-0002"],
             detail={"coupon": "SALE10", "percent": 10})
        emit("M-APP", "APP.DISCOUNT", "c3", level="INFO", req=["REQ-0002"],
             detail={"value": discount, "source": "coupon"})
    elif coupon is not None:
        emit("M-APP", "APP.REJECT", "c4", level="INFO", req=["REQ-0002"],
             detail={"coupon": coupon})
        emit("M-APP", "APP.DISCOUNT", "c4", level="INFO", req=["REQ-0002"],
             detail={"value": 0, "source": "coupon"})
    elif member and subtotal > 0:
        discount = subtotal * 5 // 100
        emit("M-APP", "APP.MEMBER", "c6", level="INFO", req=["REQ-0003"],
             detail={"percent": 5})
        emit("M-APP", "APP.DISCOUNT", "c6", level="INFO", req=["REQ-0003"],
             detail={"value": discount, "source": "member"})
    else:
        emit("M-APP", "APP.DISCOUNT", "c8", level="INFO", req=["REQ-0002", "REQ-0003"],
             detail={"value": 0, "source": "none"})

    after_discount = subtotal - discount
    if len(items) == 0:
        shipping = 0
        emit("M-APP", "APP.SHIPPING", "c11", level="INFO", req=["REQ-0004"],
             detail={"value": 0, "reason": "empty"})
    elif after_discount >= 3000:
        shipping = 0
        emit("M-APP", "APP.SHIPPING", "c10", level="INFO", req=["REQ-0004"],
             detail={"value": 0, "reason": "free"})
    else:
        shipping = 300
        emit("M-APP", "APP.SHIPPING", "c9", level="INFO", req=["REQ-0004"],
             detail={"value": 300, "reason": "standard"})

    total = subtotal - discount + shipping
    emit("M-APP", "APP.TOTAL", "c12", level="INFO", req=["REQ-0005"],
         detail={"value": total, "subtotal": subtotal,
                 "discount": discount, "shipping": shipping})

    return {"subtotal": subtotal, "discount": discount,
            "shipping": shipping, "total": total}
