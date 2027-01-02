from probe import emit


def _codes(result):
    return {v.get("code") for v in (result or [])}


def _is_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def prove_validate(args, result):
    codes = _codes(result)
    for c in sorted(x for x in codes if x):
        emit("VALIDATE.CODE", req=["REQ-0009"], detail={"code": c})
    emit("VALIDATE.RESULT", req=["REQ-0009"], detail={"n": len(result or [])})

    pack = args.get("pack") or {}
    if not isinstance(pack, dict):
        return
    waters = pack.get("water") or []
    for w in waters:
        if not isinstance(w, dict):
            continue
        mouth = w.get("water_mouth") or {}
        if isinstance(mouth, dict):
            capped_sides = mouth.get("capped_sides")
            closure = mouth.get("closure_index")
            # REQ-0001#C1: правило п.6 привязано к capped_sides == 2, не к флагу width_capped
            if _is_num(capped_sides) and capped_sides >= 2 and closure is not None \
                    and mouth.get("width_capped") is not True:
                emit("VALIDATE.I04GAP", req=["REQ-0001"],
                     detail={"flagged": "I-04" in codes})
            # REQ-0003#C1: формула даёт строго < 1
            if _is_num(closure) and closure >= 1.0:
                emit("VALIDATE.CLOSURE1", req=["REQ-0003"],
                     detail={"flagged": "I-03" in codes})
        loop = w.get("loop") or {}
        if isinstance(loop, dict):
            ratio = loop.get("ratio")
            # REQ-0002#C1: петля требует и ratio >= 3, и site_inside
            if _is_num(ratio) and ratio >= 3.0 and loop.get("site_inside") is False:
                emit("VALIDATE.I05GAP", req=["REQ-0002"],
                     detail={"flagged": "I-05" in codes})


MISSING = object()


def prove_to_objects(args, result):
    metrics = args.get("metrics") or []
    objs = result or []
    for m, wo in zip(metrics, objs):
        # REQ-0004: поля направления течения
        for f in ("flow_chosen", "flow_rule", "flow_confidence"):
            iv = getattr(m, f, None)
            if iv is not None:
                ov = getattr(wo, f, MISSING)
                lost = ov is MISSING or ov is None or ov != iv
                d = {"field": f, "lost": bool(lost)}
                if not lost:
                    d["kept"] = True
                emit("WATER.FLOW", req=["REQ-0004"], detail=d)
        # REQ-0005: полные данные врат
        im = getattr(m, "water_mouth", None) or {}
        om = getattr(wo, "water_mouth", None)
        if isinstance(im, dict) and im:
            lost = []
            for f in ("width_capped", "capped_sides", "closure_reason", "closure_confidence"):
                if im.get(f) is None:
                    continue
                ov = getattr(om, f, MISSING) if om is not None else MISSING
                if ov is MISSING or ov is None or ov != im.get(f):
                    lost.append(f)
            d = {"lost": lost, "lost_any": bool(lost)}
            if not lost:
                d["kept"] = True
            emit("WATER.MOUTH", req=["REQ-0005"], detail=d)
        # REQ-0006: kind не подменяется
        ik = getattr(m, "kind", None)
        ok = getattr(wo, "kind", MISSING)
        if ok is MISSING:
            changed = ik is not None
            out = None
        else:
            changed = ok != ik
            out = ok
        emit("WATER.KIND", req=["REQ-0006"],
             detail={"in": ik, "out": out, "changed": bool(changed)})


def prove_water_mask(args, result):
    feats = args.get("features") or []
    mask = result
    emit("WATER.MASK", req=["REQ-0007"],
         detail={"empty": len(feats) == 0, "n_features": len(feats),
                 "any_water": bool(mask.any())})


def prove_sector_share(args, result):
    import numpy as np
    from geosite import geo

    mask = args.get("mask")
    frame = args.get("frame")
    ring_km = args.get("ring_km") or (0, 0)
    r0, r1 = ring_km[0] * 1000.0, ring_km[1] * 1000.0
    ring = (frame.dist >= r0) & (frame.dist < r1) & frame.valid
    for idx, name in enumerate(geo.MOUNTAINS):
        center = idx * 15.0
        lo, hi = (center - 7.5) % 360.0, (center + 7.5) % 360.0
        if lo <= hi:
            sector = (frame.bearing >= lo) & (frame.bearing < hi)
        else:
            sector = (frame.bearing >= lo) | (frame.bearing < hi)
        sel = ring & sector
        total = int(sel.sum())
        expected = float(mask[sel].mean()) if total else 0.0
        # результат публикуется с округлением до 3 знаков — сверяем с учётом этого
        expected_published = round(expected, 3)
        got = result.get(name)
        got_f = None if got is None else float(got)
        emit("WATER.SHARE", req=["REQ-0008"],
             detail={"mountain": name, "got": got_f, "expected": expected_published,
                     "match": got_f is not None and abs(got_f - expected_published) < 1e-9,
                     "in_range": got_f is not None and 0.0 <= got_f <= 1.0,
                     "water_hit": got_f is not None and got_f > 0.0,
                     "pixels": total})


PROVE = {
    "geosite.validate:validate": prove_validate,
    "geosite.water_pack:to_objects": prove_to_objects,
    "geosite.water_pack:water_mask": prove_water_mask,
    "geosite.water_pack:sector_water_share": prove_sector_share,
}
