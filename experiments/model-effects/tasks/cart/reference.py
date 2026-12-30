def solve(data: dict) -> dict:
    subtotal = sum(i["price"] * i["qty"] for i in data["items"])
    percent = 10 if data.get("coupon") == "SALE10" else 5 if data.get("member") else 0
    discount = subtotal * percent // 100
    shipping = 0 if not data["items"] or subtotal - discount >= 3000 else 300
    return {"subtotal": subtotal, "discount": discount, "shipping": shipping, "total": subtotal - discount + shipping}
