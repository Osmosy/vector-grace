# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи cart</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes>APP.CART.EMPTY APP.COUPON.APPLIED APP.COUPON.REJECTED APP.MEMBER.DISCOUNT APP.SHIPPING.COMPUTED APP.SUBTOTAL.COMPUTED APP.TOTAL.COMPUTED</log-codes>
# </module-contract>
from src.log import emit


def solve(data: dict) -> dict:
    items = data.get("items") or []
    coupon = data.get("coupon")
    member = bool(data.get("member"))

    if not items:
        emit("M-APP", "APP.CART.EMPTY", "c-1", level="INFO", req=["REQ-0004"],
             detail={})
        emit("M-APP", "APP.SHIPPING.COMPUTED", "c-1", level="INFO", req=["REQ-0004"],
             detail={"after_discount": 0, "shipping": 0})
        emit("M-APP", "APP.TOTAL.COMPUTED", "c-1", level="INFO", req=["REQ-0005"],
             detail={"subtotal": 0, "discount": 0, "shipping": 0, "total": 0})
        return {"subtotal": 0, "discount": 0, "shipping": 0, "total": 0}

    subtotal = 0
    for i in items:
        subtotal += int(i["price"]) * int(i["qty"])
    emit("M-APP", "APP.SUBTOTAL.COMPUTED", "c-1", level="INFO", req=["REQ-0001"],
         detail={"subtotal": subtotal, "positions": len(items)})

    discount = 0
    if coupon == "SALE10":
        discount = subtotal * 10 // 100
        emit("M-APP", "APP.COUPON.APPLIED", "c-1", level="INFO",
             req=["REQ-0002", "REQ-0003"],
             detail={"coupon": "SALE10", "percent": 10, "discount": discount,
                     "member": member, "member_discount": 0})
    else:
        emit("M-APP", "APP.COUPON.REJECTED", "c-1", level="INFO", req=["REQ-0002"],
             detail={"coupon": coupon, "discount": 0})
        if member:
            discount = subtotal * 5 // 100
            emit("M-APP", "APP.MEMBER.DISCOUNT", "c-1", level="INFO", req=["REQ-0003"],
                 detail={"member": True, "percent": 5, "discount": discount})

    after_discount = subtotal - discount
    shipping = 0 if after_discount >= 3000 else 300
    emit("M-APP", "APP.SHIPPING.COMPUTED", "c-1", level="INFO", req=["REQ-0004"],
         detail={"after_discount": after_discount, "shipping": shipping})

    total = subtotal - discount + shipping
    emit("M-APP", "APP.TOTAL.COMPUTED", "c-1", level="INFO", req=["REQ-0005"],
         detail={"subtotal": subtotal, "discount": discount,
                 "shipping": shipping, "total": total})
    return {"subtotal": subtotal, "discount": discount,
            "shipping": shipping, "total": total}
