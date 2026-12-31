# <module-contract id="M-APP" version="1.0.0" role="runtime">
#   <purpose>Решение задачи cart</purpose>
#   <depends>M-LOG</depends>
#   <export>solve</export>
#   <req>REQ-0001 REQ-0002 REQ-0003 REQ-0004 REQ-0005</req>
#   <log-codes>APP.CART.TOTAL APP.COUPON.APPLY APP.COUPON.REJECT APP.DISCOUNT.SOURCE APP.ITEM.SUM APP.MEMBER.DISCOUNT APP.SHIPPING.CALC APP.SUBTOTAL.CALC</log-codes>
# </module-contract>
from src.log import emit


def compute(data):
    items = data.get("items") or []
    subtotal = 0
    for it in items:
        subtotal += it["price"] * it["qty"]

    coupon = data.get("coupon")
    coupon_valid = coupon == "SALE10"
    if coupon_valid:
        discount = subtotal * 10 // 100
    elif data.get("member"):
        discount = subtotal * 5 // 100
    else:
        discount = 0

    base = subtotal - discount
    empty = len(items) == 0
    if empty:
        shipping = 0
    elif base >= 3000:
        shipping = 0
    else:
        shipping = 300

    total = subtotal - discount + shipping
    return {
        "subtotal": subtotal,
        "discount": discount,
        "shipping": shipping,
        "total": total,
    }


def prove(data, result):
    items = data.get("items") or []
    subtotal = 0
    for it in items:
        line = it["price"] * it["qty"]
        subtotal += line
        emit("M-APP", "APP.ITEM.SUM", "c-1", level="INFO", req=["REQ-0001"],
             detail={"sku": it["sku"], "line": line})

    emit("M-APP", "APP.SUBTOTAL.CALC", "c-1", level="INFO", req=["REQ-0001"],
         detail={"subtotal": subtotal})
    assert result["subtotal"] == subtotal

    coupon = data.get("coupon")
    coupon_valid = coupon == "SALE10"
    if coupon_valid:
        expected = subtotal * 10 // 100
        emit("M-APP", "APP.COUPON.APPLY", "c-1", level="INFO", req=["REQ-0002"],
             detail={"coupon": coupon, "discount": result["discount"]})
        assert result["discount"] == expected
    else:
        emit("M-APP", "APP.COUPON.REJECT", "c-1", level="INFO", req=["REQ-0002"],
             detail={"coupon": coupon, "discount": 0})
        assert result["discount"] == 0 or data.get("member")

    member = data.get("member")
    if member:
        if coupon_valid:
            emit("M-APP", "APP.MEMBER.DISCOUNT", "c-1", level="INFO", req=["REQ-0003"],
                 detail={"active": False, "coupon": coupon, "discount": 0})
        else:
            expected = subtotal * 5 // 100
            emit("M-APP", "APP.MEMBER.DISCOUNT", "c-1", level="INFO", req=["REQ-0003"],
                 detail={"active": True, "coupon": coupon, "discount": result["discount"]})
            assert result["discount"] == expected

    if coupon_valid:
        emit("M-APP", "APP.DISCOUNT.SOURCE", "c-1", level="INFO", req=["REQ-0003"],
             detail={"source": "coupon"})
    elif member:
        emit("M-APP", "APP.DISCOUNT.SOURCE", "c-1", level="INFO", req=["REQ-0003"],
             detail={"source": "member"})
    else:
        emit("M-APP", "APP.DISCOUNT.SOURCE", "c-1", level="INFO", req=["REQ-0003"],
             detail={"source": "none"})

    base = result["subtotal"] - result["discount"]
    empty = len(items) == 0
    if empty:
        expected_shipping = 0
    elif base >= 3000:
        expected_shipping = 0
    else:
        expected_shipping = 300
    emit("M-APP", "APP.SHIPPING.CALC", "c-1", level="INFO", req=["REQ-0004"],
         detail={"base": base, "shipping": result["shipping"], "empty": empty})
    assert result["shipping"] == expected_shipping

    emit("M-APP", "APP.CART.TOTAL", "c-1", level="INFO",
         req=["REQ-0005"],
         detail={"subtotal": result["subtotal"], "discount": result["discount"],
                 "shipping": result["shipping"], "total": result["total"]})
    assert result["total"] == result["subtotal"] - result["discount"] + result["shipping"]


def solve(data):
    result = compute(data)
    prove(data, result)
    return result
