from probe import emit


def _geom(item) -> str:
    """geom у метрики: 'area' у контура водоёма, 'line' у русла (по умолчанию — линия)."""
    value = getattr(item, "geom", None)
    if value is None and isinstance(item, dict):
        value = item.get("geom")
    return value or "line"


def _field(item, name):
    value = getattr(item, name, None)
    if value is None and isinstance(item, dict):
        value = item.get(name)
    return value


def prove_sea_detect(args, result):
    """Требование REQ-0001: вид моря по старшинству и правило «любой признак OSM»."""
    water = args.get("water") or []
    kinds = set()
    for item in water:
        tags = item.get("tags") or {}
        names = " ".join(str(tags.get(k) or "") for k in ("water", "natural", "place", "seamark:type"))
        name = str(item.get("name") or "").lower()
        if item.get("kind") == "sea" or "harbour" in names or "harbor" in names \
                or "harbour" in name or "harbor" in name:
            kinds.add("harbour")
        if "bay" in names or "bay" in name or "gulf" in name:
            kinds.add("bay")
    evidence = result.get("evidence") or []
    polygons = [e for e in evidence if e.get("kind") == "polygon"]
    polygon_only = bool(polygons) and not any(
        e.get("kind") in {"coastline", "coastline_wide", "tidal"} for e in evidence)
    emit("SEA.DETECT", req=["REQ-0001"], detail={
        "has_harbour": "harbour" in kinds,
        "has_bay": "bay" in kinds,
        "kind": result.get("kind"),
        "present": result.get("present"),
        "polygon_only": polygon_only,
        "evidence_kinds": sorted({e.get("kind") for e in evidence}),
    })


def prove_model_facing(args, result):
    """Требование REQ-0002: фасад противоположен горе с главной возвышенностью."""
    facing, why = result if isinstance(result, tuple) else (result, None)
    sectors = []
    if isinstance(args, dict):
        if isinstance(args.get("sectors"), list):
            sectors = args["sectors"]
        else:
            for value in args.values():
                if isinstance(value, dict) and isinstance(value.get("sectors"), list):
                    sectors = value["sectors"]
                    break
    seen = [s for s in sectors
            if isinstance((s["rings"][2] or {}).get("max_rel_elev_m"), (int, float))]
    opposite = False
    best = None
    if seen and facing is not None:
        best = max(seen, key=lambda s: s["rings"][2]["max_rel_elev_m"])
        from geosite import geo
        idx = geo.MOUNTAINS.index(best["mountain"])
        behind = geo.normalize_deg(idx * 15.0)
        expected = geo.normalize_deg(behind + 180.0)
        opposite = abs((facing - expected + 180.0) % 360.0 - 180.0) < 0.5
    emit("AXIS.MODEL", req=["REQ-0002"], detail={
        "facing": facing,
        "best_mountain": None if best is None else best["mountain"],
        "best_elev": None if best is None else best["rings"][2]["max_rel_elev_m"],
        "opposite": opposite,
        "why": why,
    })


def prove_build_pack(args, result):
    """Требования REQ-0003 и REQ-0006: слой рельефа и пустоты в ближних кольцах."""
    measured = args.get("measured") or {}
    dtm_info = measured.get("dtm_info") or {}
    dtm_source = dtm_info.get("source")
    quality = result.quality if hasattr(result, "quality") else {}
    dem_kind = getattr(quality, "dem_kind", None) if not isinstance(quality, dict) \
        else quality.get("dem_kind")
    dem_confidence = getattr(quality, "dem_confidence", None) if not isinstance(quality, dict) \
        else quality.get("dem_confidence")
    emit("PACK.LAYER", req=["REQ-0003"], detail={
        "dtm_source": dtm_source,
        "dem_kind": dem_kind,
    })
    voids = [r.get("void_share") for s in measured.get("sectors") or []
             for r in s["rings"] if (r.get("r_km") or [0, 0])[1] <= 2.0 and r.get("void_share")]
    worst = max(voids) if voids else 0.0
    warned = "void_warning" in measured
    emit("PACK.VOID_CHECK", req=["REQ-0006"], detail={
        "worst_void": worst,
        "confidence": dem_confidence,
        "warned": warned,
    })


def prove_measure_water(args, result):
    """Требования REQ-0004, REQ-0005, REQ-0007."""
    payload = args.get("payload")
    via = "payload_file" if payload is not None else "cache_or_network"
    emit("WATER.SOURCE", req=["REQ-0007"], detail={"via": via})

    for item in result.get("water") or []:
        if _field(item, "name") == "River Thames":
            emit("WATER.TIDAL", req=["REQ-0004"], detail={
                "name": "River Thames",
                "tidal": _field(item, "tidal"),
                "source": _field(item, "tidal_source"),
            })

    # Инвариант I-13 — про пакет: запись слияния живёт на линии русла, а у площадного
    # контура поля слияний отбрасываются при сборке пакета (AREA_DROP в pack.py, E-018).
    # Поэтому проверяем только записи слияний, которые дойдут до пакета: у линий.
    by_id = {}
    for item in result.get("water") or []:
        item_id = _field(item, "id")
        if item_id is not None:
            by_id[item_id] = item
    for item in result.get("water") or []:
        if _geom(item) != "line":
            continue  # у площадного контура слияний в пакете нет по смыслу (E-018)
        confs = _field(item, "confluences") or []
        for conf in confs:
            with_id = conf.get("with") if isinstance(conf, dict) else getattr(conf, "with", None)
            partner = by_id.get(with_id)
            area_participant = _geom(partner) == "area" if partner is not None else False
            emit("WATER.CONFLUENCE", req=["REQ-0005"], detail={
                "self_id": _field(item, "id"),
                "with_id": with_id,
                "area_participant": area_participant,
            })


PROVE = {
    "geosite.sea:detect": prove_sea_detect,
    "geosite.cli:_model_facing": prove_model_facing,
    "geosite.pack:build_pack": prove_build_pack,
    "geosite.cli:_measure_water": prove_measure_water,
}
