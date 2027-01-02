"""Проберы: снимают факты с готовых ответов функций geosite для проверки требований.

Каждый пробер сверяет ответ с входом самостоятельно, не заглядывая в устройство кода.
"""

import numpy as np
from probe import emit


def prove_merge(args, result):
    feats = args.get("features") or []
    lines = result or []
    emit("MERGE.DONE", req=["REQ-0001"], detail={
        "n_in_names": len({f.name for f in feats}),
        "n_lines": len(lines),
        "has_multi": any(getattr(l, "ways", 1) > 1 for l in lines),
        "uids_unique": len({getattr(l, "uid", None) for l in lines}) == len(lines),
    })


def prove_measure(args, result):
    if result is None:
        return
    emit("WATER.MEASURED", req=["REQ-0002", "REQ-0003", "REQ-0004"], detail={
        "kind": result.kind,
        "is_culvert": result.kind == "culvert",
        "visible": result.visible,
        "hidden_share": result.hidden_share,
        "flow_rule": result.flow_rule,
        "flow_chosen": result.flow_chosen,
        "tidal": result.tidal,
        "tidal_source": result.tidal_source,
        "nearest_m": result.nearest_m,
    })


def prove_mouth(args, result):
    if result is None:
        return
    # служебные ключи не трогаем: результат функции не изменяем
    detail = {k: v for k, v in result.items() if k not in ("_x", "_y")}
    emit("MOUTH.DONE", req=["REQ-0006"], detail=detail)


def prove_loop(args, result):
    if result is None:
        emit("LOOP.DONE", req=["REQ-0005"], detail={"present": False})
        return
    detail = dict(result)
    detail["present"] = True
    detail["loop_criteria_ok"] = bool(detail.get("is_loop") == (
        (detail.get("ratio") or 0) >= 3.0
        and (detail.get("turn_deg") or 0) >= 180.0
        and (detail.get("area_k") or 0) >= 0.05))
    emit("LOOP.DONE", req=["REQ-0005"], detail=detail)


def prove_conf(args, result):
    feats = args.get("features") or []
    label_of = {}
    for f in feats:
        uid = getattr(f, "uid", None) or getattr(f, "key", None)
        if uid:
            label_of[uid] = getattr(f, "key", None) or uid
    pairs = 0
    same_river = 0
    max_per = 0
    for uid, items in (result or {}).items():
        max_per = max(max_per, len(items))
        for c in items:
            pairs += 1
            if label_of.get(uid) is not None and label_of[uid] == c.get("with"):
                same_river += 1
    emit("CONF.DONE", req=["REQ-0007"], detail={
        "n": pairs, "same_river_pairs": same_river, "max_per_uid": max_per})


def prove_clip(args, result):
    limit = float(args.get("limit_m"))
    errs = []
    for piece in result or []:
        d0 = float(np.hypot(piece[0][0], piece[0][1]))
        d1 = float(np.hypot(piece[-1][0], piece[-1][1]))
        if max(d0, d1) >= limit - 1.0:
            errs.append(max(abs(d0 - limit), abs(d1 - limit)))
    detail = {"n_pieces": len(result or [])}
    if errs:
        detail["boundary_err"] = round(max(errs), 3)
    emit("CLIP.DONE", req=["REQ-0008"], detail=detail)


def prove_one_entry(args, result):
    metrics = args.get("metrics") or []
    probe_in = [m for m in metrics if (m.name or "").startswith("PROBE")]
    kept = [m for m in (result or []) if (m.name or "").startswith("PROBE")]
    detail = {
        "n": len(result or []),
        "multi_piece": any(getattr(m, "pieces", 1) > 1 for m in (result or [])),
        "probe_had_near": any(m.nearest_m < 1000 for m in probe_in),
    }
    if kept:
        detail["probe_nearest"] = kept[0].nearest_m
    emit("ONEENTRY.DONE", req=["REQ-0009"], detail=detail)


def prove_validate(args, result):
    pack = args.get("pack") or {}
    codes = sorted({v["code"] for v in result})
    waters = pack.get("water") or []

    def same_mtn(w):
        return bool(w.get("in_mountain")) and w.get("in_mountain") == w.get("out_mountain")

    loop_bad_area = False
    mouth_missing_conf = False
    mouth_has_conf = False
    for w in waters:
        lp = w.get("loop") or {}
        if lp and (lp.get("ratio") or 0) >= 3.0 and (lp.get("turn_deg") or 0) >= 180.0 \
                and (lp.get("area_k") or 0) < 0.05:
            loop_bad_area = True
        m = w.get("water_mouth") or {}
        if m.get("closure_index") is not None:
            if "closure_confidence" in m:
                mouth_has_conf = True
            else:
                mouth_missing_conf = True
    emit("VALIDATE.DONE", req=["REQ-0010", "REQ-0011", "REQ-0012", "REQ-0013"], detail={
        "codes": codes,
        "i04": "I-04" in codes,
        "i05": "I-05" in codes,
        "i07": "I-07" in codes,
        "i10": "I-10" in codes,
        "i12": "I-12" in codes,
        "same_mtn_hidden": any(same_mtn(w) and (
            w.get("visible") is False or (w.get("hidden_share") or 0) >= 0.8) for w in waters),
        "same_mtn_partial_hidden": any(same_mtn(w) and w.get("visible") is not False
                                       and 0 < (w.get("hidden_share") or 0) < 0.8 for w in waters),
        "same_mtn_looped": any(same_mtn(w) and w.get("loop") for w in waters),
        "same_mtn_few_crossings": any(same_mtn(w) and (w.get("crossings_2km") or 0) < 2
                                      for w in waters),
        "same_mtn_far": any(same_mtn(w) and (w.get("nearest_m") or 0) >= 3000 for w in waters),
        "loop_bad_area": loop_bad_area,
        "mouth_missing_conf": mouth_missing_conf,
        "mouth_has_conf": mouth_has_conf,
    })


PROVE = {
    "geosite.water:merge_by_name": prove_merge,
    "geosite.water:measure_feature": prove_measure,
    "geosite.water:_water_mouth": prove_mouth,
    "geosite.water:_detect_loop": prove_loop,
    "geosite.water:find_confluences": prove_conf,
    "geosite.water:clip_near": prove_clip,
    "geosite.water:_one_entry_per_name": prove_one_entry,
    "geosite.validate:validate": prove_validate,
}
