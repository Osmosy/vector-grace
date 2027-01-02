from probe import emit


def prove_validate(args, result):
    pack = args.get("pack") or {}
    scenario = (pack.get("query") or {}).get("input")
    for v in result or []:
        emit("VALIDATE.VIOL", req=["REQ-0100", "REQ-0200", "REQ-0300"], detail={
            "scenario": scenario,
            "code": (v or {}).get("code"),
            "path": (v or {}).get("path"),
        })
    emit("VALIDATE.DONE", req=["REQ-0100"], detail={
        "scenario": scenario,
        "n": len(result or []),
    })


def _dump(model):
    if model is None:
        return None
    if hasattr(model, "model_dump"):
        return model.model_dump()
    if hasattr(model, "dict"):
        return model.dict()
    return dict(model)


def prove_to_objects(args, result):
    metrics = args.get("metrics") or []
    objs = result or []
    for m, obj in zip(metrics, objs):
        mouth = getattr(obj, "water_mouth", None)
        mouth_dump = _dump(mouth)
        src_mouth = m.water_mouth or {}
        emit("WATER.OBJ", req=["REQ-0400", "REQ-0500", "REQ-0600"], detail={
            "kind_in": getattr(m, "kind", None),
            "kind_out": getattr(obj, "kind", None),
            "flow_chosen_kept": getattr(obj, "flow_chosen", None) == getattr(m, "flow_chosen", None)
                and getattr(m, "flow_chosen", None) is not None,
            "flow_rule_kept": getattr(obj, "flow_rule", None) == getattr(m, "flow_rule", None)
                and getattr(m, "flow_rule", None) is not None,
            "flow_conf_kept": getattr(obj, "flow_confidence", None) == getattr(m, "flow_confidence", None)
                and getattr(m, "flow_confidence", None) is not None,
            "mouth_capped_kept": bool(mouth_dump) and mouth_dump.get("width_capped")
                == src_mouth.get("width_capped")
                and src_mouth.get("width_capped") is not None,
            "mouth_reason_kept": bool(mouth_dump) and mouth_dump.get("closure_reason")
                == src_mouth.get("closure_reason")
                and src_mouth.get("closure_reason") is not None,
        })


def prove_sector_share(args, result):
    frame = args.get("frame")
    mask = args.get("mask")
    detail = {"scenario": getattr(frame, "scenario", None), "shares": result}
    if result:
        vals = list(result.values())
        detail["all_in_01"] = all(0.0 <= v <= 1.0 for v in vals)
        detail["all_zero"] = all(v == 0.0 for v in vals)
        detail["zi"] = result.get("子")
        # вода лежит только в колонках с азимутами 353 и 3 (сектор 子 через ноль);
        # колонка с азимутом 10 принадлежит соседнему сектору и воды не содержит
        b = frame.bearing
        sel10 = (b >= 10.0) & (b < 25.0) & frame.valid
        detail["north10_in_zi"] = bool(sel10.any() and mask[sel10].any())
    emit("WATER.SHARE", req=["REQ-0700"], detail=detail)


def prove_water_mask(args, result):
    features = args.get("features") or []
    emit("WATER.MASK", req=["REQ-0800"], detail={
        "scenario": "line" if features else "empty",
        "n_features": len(features),
        "mask_sum": int(result.sum()),
        "shape": list(result.shape),
    })


PROVE = {
    "geosite.validate:validate": prove_validate,
    "geosite.water_pack:to_objects": prove_to_objects,
    "geosite.water_pack:sector_water_share": prove_sector_share,
    "geosite.water_pack:water_mask": prove_water_mask,
}
