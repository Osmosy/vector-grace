# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи cart</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes>APP.COUPON APP.MEMBER_DISCOUNT APP.RESULT APP.SHIPPING APP.SUBTOTAL APP.TOTAL</log-codes>
# </module-contract>
from src.log import emit


def solve(data: dict) -> dict:
    items = data.get("items") or []
    coupon = data.get("coupon")
    member = bool(data.get("member"))

    subtotal = sum(int(i["price"]) * int(i["qty"]) for i in items)
    emit("M-APP", "APP.SUBTOTAL", "c-1", level="INFO", req=["REQ-0001"],
         detail={"amount": subtotal, "empty": len(items) == 0})

    discount = 0
    if coupon == "SALE10":
        discount = int(subtotal * 10 / 100)
        emit("M-APP", "APP.COUPON", "c-4", level="INFO", req=["REQ-0002"],
             detail={"code": coupon, "discount": discount})
    else:
        emit("M-APP", "APP.COUPON", "c-6", level="INFO", req=["REQ-0002"],
             detail={"code": coupon, "discount": 0})

    if member and discount == 0:
        discount = int(subtotal * 5 / 100)
        emit("M-APP", "APP.MEMBER_DISCOUNT", "c-7", level="INFO", req=["REQ-0003"],
             detail={"discount": discount})
    else:
        emit("M-APP", "APP.MEMBER_DISCOUNT", "c-8", level="INFO", req=["REQ-0003"],
             detail={"discount": 0})

    after_discount = subtotal - discount
    if len(items) == 0:
        shipping = 0
        emit("M-APP", "APP.SHIPPING", "c-13", level="INFO", req=["REQ-0004"],
             detail={"cost": 0, "after_discount": after_discount, "empty": True})
    elif after_discount >= 3000:
        shipping = 0
        emit("M-APP", "APP.SHIPPING", "c-11", level="INFO", req=["REQ-0004"],
             detail={"cost": 0, "after_discount": after_discount, "empty": False})
    else:
        shipping = 300
        emit("M-APP", "APP.SHIPPING", "c-10", level="INFO", req=["REQ-0004"],
             detail={"cost": 300, "after_discount": after_discount, "empty": False})

    total = subtotal - discount + shipping
    emit("M-APP", "APP.TOTAL", "c-14", level="INFO", req=["REQ-0005"],
         detail={"subtotal": subtotal, "discount": discount,
                 "shipping": shipping, "total": total})

    result = {"subtotal": subtotal, "discount": discount,
              "shipping": shipping, "total": total}
    emit("M-APP", "APP.RESULT", "c-15", level="INFO", req=["REQ-0005"],
         detail=result)
    return result
