from __future__ import annotations

import json
import math
from pathlib import Path

from probe import emit


def _num(value):
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return float(value)
    return None


def _approx(a, b, eps=1e-6):
    x = _num(a)
    return x is not None and abs(x - b) <= eps


def _to_dict(obj):
    if obj is None:
        return {}
    if isinstance(obj, dict):
        return obj
    if hasattr(obj, "model_dump"):
        try:
            value = obj.model_dump()
            if isinstance(value, dict):
                return value
        except Exception:
            pass
    if hasattr(obj, "dict"):
        try:
            value = obj.dict()
            if isinstance(value, dict):
                return value
        except Exception:
            pass
    try:
        value = vars(obj)
        if isinstance(value, dict):
            return value
    except Exception:
        pass
    return {}


def _get(obj, name, default=None):
    if obj is None:
        return default
    if isinstance(obj, dict):
        return obj.get(name, default)
    value = getattr(obj, name, None)
    if value is not None:
        return value
    return _to_dict(obj).get(name, default)


def _haversine_m(lat1, lon1, lat2, lon2):
    radius = 6371000.0
    p1 = math.radians(lat1)
    p2 = math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2.0) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2.0) ** 2
    return 2.0 * radius * math.asin(min(1.0, math.sqrt(a)))


def _sea_case(args):
    water = args.get("water") or []
    polys = args.get("sea_polygons") or []
    for item in list(water) + list(polys):
        if not isinstance(item, dict):
            continue
        name = str(item.get("name") or "")
        if name.startswith("PROBE_"):
            return name.split()[0][6:]

    coast = args.get("coast_m")
    wide = args.get("coast_wide_m")
    wc = args.get("wc_share")
    gsw = args.get("gsw_share")
    osm = args.get("osm_water_share")

    if _approx(coast, 1234.5):
        return "COAST_NEAR"
    if _approx(coast, 5432.1):
        return "COAST_FAR"
    if coast is None and _approx(wide, 12345.6):
        return "COAST_WIDE_ONLY"
    if _approx(gsw, 0.612):
        return "SAT_CONFLICT"
    if _approx(wc, 0.30):
        return "SAT_BOUNDARY"
    if _approx(wc, 0.297):
        return "SAT_BELOW"
    if _approx(wc, 0.398) and _approx(osm, 0.398):
        return "INLAND_OVERRIDE"
    if not water and not polys and coast is None and wide is None and wc is None and gsw is None:
        return "NO_DATA"
    return ""


def prove_sea_detect(args, result):
    water = args.get("water") or []
    polys = args.get("sea_polygons") or []
    case = _sea_case(args)
    present = result.get("present")
    evidence = result.get("evidence") or []
    kinds = {e.get("kind") for e in evidence if isinstance(e, dict)}
    note = result.get("note")
    note_text = str(note or "")
    detail = {
        "case": case,
        "present": present,
        "present_is_true": present is True,
        "present_is_false": present is False,
        "present_is_null": present is None,
        "kind": result.get("kind"),
        "confidence": result.get("confidence"),
        "nearest_m": result.get("nearest_m"),
        "deprecated": result.get("deprecated_sea_in_ring"),
        "has_coastline": "coastline" in kinds,
        "has_coastline_wide": "coastline_wide" in kinds,
        "has_polygon": "polygon" in kinds,
        "has_tidal": "tidal" in kinds,
        "has_satellite": "satellite" in kinds,
        "evidence_count": len(evidence),
        "not_looked_reason": ("не смотрели" in note_text or "не получены" in note_text),
    }
    emit("SEA.DETECT", req=["REQ-0001", "REQ-0002", "REQ-0003", "REQ-0004",
                            "REQ-0005", "REQ-0006", "REQ-0007", "REQ-0008",
                            "REQ-0011"], detail=detail)


def prove_conflict_warning(args, result):
    sea = args.get("sea") or {}
    sat_share = None
    for item in sea.get("evidence") or []:
        if isinstance(item, dict) and item.get("kind") == "satellite":
            sat_share = item.get("share")
            break
    text = result or ""
    emit("SEA.WARNING", req=["REQ-0005"], detail={
        "sat_share": sat_share,
        "has_conflict": isinstance(text, str) and text.startswith("sea_conflict"),
        "text_len": len(text) if isinstance(text, str) else 0,
    })


def _payload_case(args):
    payload = args.get("payload") or {}
    elements = payload.get("elements") or []
    first = elements[0] if elements else {}
    tags = first.get("tags") or {} if isinstance(first, dict) else {}
    marker = str(tags.get("name") or (first.get("name") if isinstance(first, dict) else "") or "")
    if tags.get("water") == "lagoon":
        return "LAGOON", marker, first
    if tags.get("seamark:type") == "harbour":
        return "SEAMARK_HARBOUR", marker, first
    if isinstance(first, dict) and first.get("type") == "node" and tags.get("place") in {"sea", "ocean"}:
        return "SEA_NODE", marker, first
    return "OTHER", marker, first


def prove_payload_polygons(args, result):
    case, marker, first = _payload_case(args)
    items = result or []
    count = len(items)
    first_result = items[0] if items else {}
    distance = first_result.get("distance_m") if isinstance(first_result, dict) else None
    distance_ok = False
    if case == "SEA_NODE" and isinstance(first, dict):
        node_lat = _num(first.get("lat"))
        node_lon = _num(first.get("lon"))
        site_lat = _num(args.get("lat"))
        site_lon = _num(args.get("lon"))
        dist = _num(distance)
        if None not in (node_lat, node_lon, site_lat, site_lon, dist):
            expected = _haversine_m(site_lat, site_lon, node_lat, node_lon)
            distance_ok = abs(dist - expected) <= max(100.0, 0.08 * expected)
    emit("SEA.PAYLOAD", req=["REQ-0009", "REQ-0010"], detail={
        "case": case,
        "marker": marker,
        "count": count,
        "kind": first_result.get("kind") if isinstance(first_result, dict) else None,
        "distance_m": distance,
        "distance_ok": distance_ok,
    })


def prove_query(args, result):
    text = str(result or "").lower()
    emit("SEA.QUERY", req=["REQ-0009"], detail={
        "has_lagoon": "lagoon" in text,
        "has_bay": "bay" in text,
        "has_harbour": "harbour" in text,
    })


def prove_model_facing(args, result):
    measured = args.get("measured") or {}
    case = str(measured.get("probe_case") or "")
    facing = None
    reason = ""
    if isinstance(result, (tuple, list)) and len(result) >= 2:
        facing, reason = result[0], result[1]
    emit("FACING.MODEL", req=["REQ-0012"], detail={
        "case": case,
        "facing": facing,
        "is_none": facing is None,
        "has_reason": bool(reason),
    })


def _path_values(obj):
    values = []
    if isinstance(obj, dict):
        for key in ("out_dir", "out", "out_path", "target", "directory"):
            if key in obj:
                values.append(obj[key])
        values.extend(obj.values())
    else:
        for key in ("out_dir", "out", "out_path", "target", "directory"):
            values.append(_get(obj, key))
        try:
            if hasattr(obj, "__dict__"):
                values.extend(vars(obj).values())
        except Exception:
            pass
    paths = []
    for value in values:
        if isinstance(value, (str, Path)):
            paths.append(value)
    return paths


def _read_algo_from_path(value):
    try:
        path = Path(str(value))
    except Exception:
        return {}
    candidates = []
    try:
        if path.is_dir():
            candidates.append(path / "site_pack.json")
        elif path.name == "site_pack.json":
            candidates.append(path)
    except Exception:
        return {}
    for candidate in candidates:
        try:
            if not candidate.exists():
                continue
            data = json.loads(candidate.read_text(encoding="utf-8"))
        except Exception:
            continue
        algo = data.get("algo")
        if isinstance(algo, dict) and algo:
            return algo
    return {}


def _stack_algo_candidates():
    import inspect

    found = []
    seen = set()
    try:
        frames = inspect.stack()[2:16]
    except Exception:
        return found
    for frame_info in frames:
        try:
            values = list(frame_info.frame.f_locals.values())
        except Exception:
            continue
        for value in values:
            if not isinstance(value, (str, Path)):
                continue
            try:
                path = Path(str(value))
                candidate = None
                if path.is_dir() and (path / "site_pack.json").exists():
                    candidate = path / "site_pack.json"
                elif path.name == "site_pack.json" and path.exists():
                    candidate = path
                if candidate is None:
                    continue
                key = str(candidate)
                if key in seen:
                    continue
                seen.add(key)
                found.append((candidate.stat().st_mtime, candidate))
            except Exception:
                continue
    found.sort(key=lambda item: item[0], reverse=True)
    algos = []
    for _, candidate in found[:8]:
        try:
            data = json.loads(candidate.read_text(encoding="utf-8"))
        except Exception:
            continue
        algo = data.get("algo")
        if isinstance(algo, dict) and algo:
            algos.append(algo)
    return algos


def _extract_algo(result, args):
    candidates = []

    for value in _path_values(args):
        algo = _read_algo_from_path(value)
        if algo:
            candidates.append(algo)

    for value in _path_values(result):
        algo = _read_algo_from_path(value)
        if algo:
            candidates.append(algo)

    direct = _to_dict(_get(result, "algo"))
    if isinstance(direct, dict) and direct:
        candidates.append(direct)

    quality = _to_dict(_get(result, "quality"))
    quality_algo = _to_dict(_get(quality, "algo"))
    if isinstance(quality_algo, dict) and quality_algo:
        candidates.append(quality_algo)

    if not any("sea" in algo for algo in candidates):
        for algo in _stack_algo_candidates():
            if algo:
                candidates.append(algo)
                if "sea" in algo:
                    break

    for algo in candidates:
        if "sea" in algo:
            return algo
    if candidates:
        return candidates[0]
    return {}


def prove_build_pack(args, result):
    orient = _to_dict(_get(result, "orientation"))
    site = _to_dict(_get(result, "site"))
    quality = _to_dict(_get(result, "quality"))
    sea = _to_dict(_get(result, "sea"))
    algo = _extract_algo(result, args)

    warnings = quality.get("warnings") or []
    if not isinstance(warnings, (list, tuple)):
        warnings = []
    warning_text = " | ".join(str(w) for w in warnings)

    lat = _num(site.get("lat"))
    hemi = site.get("hemisphere")
    hemisphere_ok = None
    if lat is not None and hemi is not None:
        hemisphere_ok = (hemi == ("S" if lat < 0 else "N"))

    equat = site.get("equatorial")
    equatorial_ok = None
    if lat is not None and equat is not None:
        equatorial_ok = (bool(equat) == (abs(lat) <= 1.0))

    sea_checked = bool(sea) and ("present" in sea)
    site_sea_ok = None
    if sea_checked:
        nearest = _num(sea.get("nearest_m"))
        expected = bool(sea.get("present") is True and nearest is not None and nearest <= 2000.0)
        site_sea_ok = (site.get("sea_in_ring") is expected)

    declination = _num(orient.get("declination_deg"))
    facing_true = _num(orient.get("facing_true_deg"))
    facing_mag = _num(orient.get("facing_mag_deg"))
    magnetic_ok = None
    if None not in (declination, facing_true, facing_mag):
        diff = ((facing_true - declination - facing_mag + 180.0) % 360.0) - 180.0
        magnetic_ok = abs(diff) <= 0.5

    algo_has_sea = "sea" in algo
    algo_sea_matches = False
    try:
        from geosite import sea as sea_mod
        algo_sea_matches = (algo.get("sea") == sea_mod.ALGO_VERSION)
    except Exception:
        pass

    water_items = _get(result, "water") or []
    if isinstance(water_items, dict):
        water_items = list(water_items.values())
    try:
        water_items = list(water_items)
    except Exception:
        water_items = []

    flow_checked = 0
    flow_conf_ok = True
    mouth_checked = 0
    mouth_conf_ok = True
    for item in water_items:
        w = _to_dict(item)
        if w.get("flow_chosen") is not None:
            flow_checked += 1
            if not w.get("flow_confidence"):
                flow_conf_ok = False
        mouth = _to_dict(w.get("water_mouth")) if w.get("water_mouth") else {}
        if mouth and (mouth.get("closure_index") is not None or mouth.get("enclosure") is not None):
            mouth_checked += 1
            if not mouth.get("closure_confidence"):
                mouth_conf_ok = False

    emit("PACK.BUILT", req=["REQ-0013", "REQ-0014", "REQ-0015", "REQ-0016",
                            "REQ-0017", "REQ-0018"], detail={
        "orientation_source": orient.get("source"),
        "orientation_confidence": orient.get("confidence"),
        "facing_true": facing_true,
        "declination_deg": declination,
        "facing_mag": facing_mag,
        "magnetic_ok": magnetic_ok,
        "declination_year_exists": orient.get("declination_year") is not None,
        "hemisphere_ok": hemisphere_ok,
        "equatorial_ok": equatorial_ok,
        "site_sea_checked": sea_checked,
        "site_sea_ok": site_sea_ok,
        "has_no_dtm": "no_dtm" in warning_text,
        "algo_has_sea": algo_has_sea,
        "algo_sea_matches": algo_sea_matches,
        "algo_keys": sorted(algo.keys()) if isinstance(algo, dict) else [],
        "flow_checked": flow_checked,
        "flow_conf_ok": flow_conf_ok,
        "mouth_checked": mouth_checked,
        "mouth_conf_ok": mouth_conf_ok,
    })


def prove_terrain_measure(args, result):
    lat = _num(args.get("lat"))
    lon = _num(args.get("lon"))
    dem_path = args.get("dem_path")
    exists = False
    if dem_path:
        try:
            exists = Path(str(dem_path)).exists()
        except Exception:
            exists = False
    water_probe_coord = (
        lat is not None and lon is not None
        and abs(lat - (-33.8638)) <= 0.002
        and abs(lon - 151.2083) <= 0.002
    )
    emit("TERRAIN.MEASURE", req=["REQ-0019"], detail={
        "lat": lat,
        "lon": lon,
        "dem_path_exists": exists,
        "water_probe_coord": water_probe_coord,
    })


def prove_to_objects(args, result):
    try:
        items = list(result or [])
    except Exception:
        items = []
    flow_checked = 0
    flow_conf_ok = True
    mouth_checked = 0
    mouth_conf_ok = True
    for item in items:
        w = _to_dict(item)
        if w.get("flow_chosen") is not None:
            flow_checked += 1
            if not w.get("flow_confidence"):
                flow_conf_ok = False
        mouth = _to_dict(w.get("water_mouth")) if w.get("water_mouth") else {}
        if mouth and (mouth.get("closure_index") is not None or mouth.get("enclosure") is not None):
            mouth_checked += 1
            if not mouth.get("closure_confidence"):
                mouth_conf_ok = False
    emit("WATER.OBJECTS", req=["REQ-0017"], detail={
        "count": len(items),
        "flow_checked": flow_checked,
        "flow_conf_ok": flow_conf_ok,
        "mouth_checked": mouth_checked,
        "mouth_conf_ok": mouth_conf_ok,
    })


def prove_validate_file(args, result):
    path = None
    if isinstance(args, dict):
        for key in ("path", "pack", "pack_path"):
            if key in args:
                path = args[key]
                break
        if path is None and args:
            path = next(iter(args.values()), None)
    name = Path(str(path)).name if path is not None else ""
    violations = result or []
    if isinstance(violations, dict):
        violations = violations.get("violations") or []
    codes = []
    for v in violations:
        if isinstance(v, dict):
            codes.append(str(v.get("code") or ""))
        else:
            codes.append(str(v))
    emit("VALIDATE.FILE", req=["REQ-0017", "REQ-0018"], detail={
        "file_name": name,
        "violation_count": len(codes),
        "has_i10": any(c == "I-10" or c.startswith("I-10") for c in codes),
        "has_i11": any(c == "I-11" or c.startswith("I-11") for c in codes),
    })


PROVE = {
    "geosite.sea:detect": prove_sea_detect,
    "geosite.sea:conflict_warning": prove_conflict_warning,
    "geosite.sea:payload_polygons": prove_payload_polygons,
    "geosite.sea:_query": prove_query,
    "geosite.cli:_model_facing": prove_model_facing,
    "geosite.pack:build_pack": prove_build_pack,
    "geosite.terrain:measure_site": prove_terrain_measure,
    "geosite.water_pack:to_objects": prove_to_objects,
    "geosite.validate:validate_file": prove_validate_file,
}
