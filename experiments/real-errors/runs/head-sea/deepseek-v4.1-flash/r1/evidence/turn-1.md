<!-- model: deepseek-v4.1-flash finish: stop usage: {"prompt_tokens": 25494, "completion_tokens": 48721, "total_tokens": 74215, "prompt_tokens_details": {"cached_tokens": 7936}, "completion_tokens_details": {"reasoning_tokens": 41701}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.03189011, "allowance": 0.01913406, "tokens": {"input": 17558, "output": 48721, "reasoning": 41701, "cache_read": 7936, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Море в кольце определяется по совокупности признаков OSM: берег в кольце, берег в расширенном круге до 15 км, морской полигон или приливная вода при береге не дальше 15 км должны подтверждать наличие моря; сама по себе приливная вода без связи с берегом морем не является.",
    "source": "docs/calc/sea.md — разделы «Признаки», «Правила согласия» п. 1–2; geosite/sea.py — docstring модуля",
    "claims": [
      {
        "id": "C1",
        "text": "Береговая линия OSM в пределах кольца даёт present=true и признак coastline в evidence.",
        "expect": [
          {"match": {"detail.coastline_rule_ok": true}, "min": 1},
          {"none": {"detail.coastline_rule_ok": false}}
        ]
      },
      {
        "id": "C2",
        "text": "Береговая линия только в расширенном круге 8–15 км даёт present=true и признак coastline_wide в evidence.",
        "expect": [
          {"match": {"detail.coast_wide_rule_ok": true}, "min": 1},
          {"none": {"detail.coast_wide_rule_ok": false}}
        ]
      },
      {
        "id": "C3",
        "text": "Любой морской полигон OSM, например natural=bay, сам по себе даёт present=true и запись polygon в evidence, независимо от снимка и берега.",
        "expect": [
          {"match": {"detail.polygon_rule_ok": true}, "min": 1},
          {"none": {"detail.polygon_rule_ok": false}}
        ]
      },
      {
        "id": "C4",
        "text": "Приливная вода при береге в пределах 15 км даёт признак tidal в evidence и present=true.",
        "expect": [
          {"match": {"detail.tidal_rule_ok": true}, "min": 1},
          {"none": {"detail.tidal_rule_ok": false}}
        ]
      },
      {
        "id": "C5",
        "text": "Приливная вода без берега в пределах 15 км сама по себе не делает present=true.",
        "expect": [
          {"match": {"detail.tidal_far_ok": true}, "min": 1},
          {"none": {"detail.tidal_far_ok": false}}
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "Уверенность при наличии моря определяется близостью ближайшего признака: при nearest_m не больше 2000 м уверенность high, иначе medium; при неполном наборе входов действует отдельное правило неполноты.",
    "source": "docs/calc/sea.md — «Правила согласия» п. 1–2",
    "claims": [
      {
        "id": "C1",
        "text": "При present=true и полном наборе входов confidence равно high при nearest_m<=2000 и medium при большем расстоянии или отсутствии расстояния.",
        "expect": [
          {"match": {"detail.confidence_rule_ok": true}, "min": 1},
          {"none": {"detail.confidence_rule_ok": false}}
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "Вид моря выбирается по старшинству тегов harbour, lagoon, bay, estuary, ocean; слово Port в имени само по себе гаванью не считается.",
    "source": "docs/calc/sea.md — раздел «Правила согласия», абзац о sea.kind",
    "claims": [
      {
        "id": "C1",
        "text": "Если среди морских полигонов есть несколько видов, sea.kind получает старший по порядку harbour → lagoon → bay → estuary → ocean.",
        "expect": [
          {"match": {"detail.kind_priority_ok": true}, "min": 1},
          {"none": {"detail.kind_priority_ok": false}}
        ]
      },
      {
        "id": "C2",
        "text": "Полигон с именем, содержащим Port, но с тегом залива не классифицируется как harbour.",
        "expect": [
          {"match": {"detail.port_not_harbour_ok": true}, "min": 1},
          {"none": {"detail.port_not_harbour_ok": false}}
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "При отсутствии признаков моря в OSM снимок с долей воды не менее 30 % (если вода не объяснена внутренними водами OSM) даёт неопределённый ответ, а не отсутствие моря; при доле ниже порога море отсутствует; при отсутствии и OSM, и снимка ответ неопределённый.",
    "source": "docs/calc/sea.md — «Правила согласия» п. 3–4; описание sea.conflict_warning и поля sea.note",
    "claims": [
      {
        "id": "C1",
        "text": "Необъяснённый снимок с долей воды >=0.30 при молчании OSM даёт present=null, confidence=low и признак satellite в evidence.",
        "expect": [
          {"match": {"detail.satellite_conflict_rule_ok": true}, "min": 1},
          {"none": {"detail.satellite_conflict_rule_ok": false}}
        ]
      },
      {
        "id": "C2",
        "text": "Для конфликта OSM и снимка sea.conflict_warning возвращает строку, начинающуюся с sea_conflict.",
        "expect": [
          {"match": {"detail.warning_on_satellite_conflict_ok": true}, "min": 1},
          {"none": {"detail.warning_on_satellite_conflict_ok": false}}
        ]
      },
      {
        "id": "C3",
        "text": "При отсутствии признаков OSM и доле воды ниже 0.30 возвращается present=false, confidence=medium, kind=null.",
        "expect": [
          {"match": {"detail.below_threshold_rule_ok": true}, "min": 1},
          {"none": {"detail.below_threshold_rule_ok": false}}
        ]
      },
      {
        "id": "C4",
        "text": "Если нет ни признаков OSM, ни снимка, ответ не подменяется отсутствием моря: present=null и confidence=low.",
        "expect": [
          {"match": {"detail.no_data_rule_ok": true}, "min": 1},
          {"none": {"detail.no_data_rule_ok": false}}
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "Разбор отдельного ответа Overpass о морских полигонах распознаёт документированные виды моря, включая water=lagoon и place=sea, и измеряет расстояние до точки или центра объекта, чтобы отбрасывать только объекты вне радиуса.",
    "source": "docs/calc/sea.md — таблица признаков и поле nearest_m; geosite/sea.py — docstring payload_polygons",
    "claims": [
      {
        "id": "C1",
        "text": "Элемент с тегом water=lagoon (без natural=bay) в пределах радиуса попадает в результат с видом lagoon.",
        "expect": [
          {"match": {"detail.lagoon_payload_ok": true}, "min": 1},
          {"none": {"detail.lagoon_payload_ok": false}}
        ]
      },
      {
        "id": "C2",
        "text": "Узел OSM с place=sea|ocean получает конечное измеренное расстояние distance_m, а не null.",
        "expect": [
          {"match": {"detail.node_sea_distance_ok": true}, "min": 1},
          {"none": {"detail.node_sea_distance_ok": false}}
        ]
      },
      {
        "id": "C3",
        "text": "Элемент с тегом естественного залива в пределах радиуса сохраняется с видом bay.",
        "expect": [
          {"match": {"detail.bay_payload_ok": true}, "min": 1},
          {"none": {"detail.bay_payload_ok": false}}
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "Устаревшее производное поле deprecated_sea_in_ring истинно тогда и только тогда, когда море присутствует и ближайший признак не дальше 2000 м.",
    "source": "docs/calc/sea.md — абзац о старом поле sea_in_ring и пример поля в пакете",
    "claims": [
      {
        "id": "C1",
        "text": "deprecated_sea_in_ring равно true только при present=true и nearest_m<=2000.",
        "expect": [
          {"match": {"detail.deprecated_rule_ok": true}, "min": 1},
          {"none": {"detail.deprecated_rule_ok": false}}
        ]
      }
    ]
  },
  "REQ-0007": {
    "text": "Каждый признак в sea.evidence снабжается источником: OSM-признаки ссылаются на OSM, спутниковый признак — на WorldCover/GSW и содержит порог 0.30.",
    "source": "docs/calc/sea.md — «Каждый признак пишется в sea.evidence[] с числами и источником», пример поля sea",
    "claims": [
      {
        "id": "C1",
        "text": "Записи evidence видов coastline, coastline_wide, polygon и tidal имеют источник OSM, а запись satellite — источник WorldCover/GSW и порог 0.30.",
        "expect": [
          {"match": {"detail.evidence_source_ok": true}, "min": 1},
          {"none": {"detail.evidence_source_ok": false}}
        ]
      }
    ]
  }
}
>>>
<<<FILE provers.py
from __future__ import annotations

import math

from probe import emit


PRIORITY = ("harbour", "lagoon", "bay", "estuary", "ocean")
OSM_EVIDENCE_KINDS = {"coastline", "coastline_wide", "polygon", "tidal"}


def _num(value):
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        value = float(value)
        if math.isfinite(value):
            return value
    return None


def _merge(detail: dict, key: str, ok: bool) -> None:
    if key in detail:
        detail[key] = bool(detail[key]) and bool(ok)
    else:
        detail[key] = bool(ok)


def _tag_kind(tags) -> str | None:
    if not isinstance(tags, dict):
        return None
    text = " ".join(
        str(tags.get(key) or "").lower()
        for key in ("water", "natural", "place", "seamark:type")
    )
    if "harbour" in text or "harbor" in text:
        return "harbour"
    if "lagoon" in text:
        return "lagoon"
    if "bay" in text or "gulf" in text:
        return "bay"
    if "estuary" in text:
        return "estuary"
    if "sea" in text or "ocean" in text or "strait" in text:
        return "ocean"
    return None


def _neutral_name(name) -> bool:
    text = str(name or "").lower()
    for word in ("harbour", "harbor", "lagoon", "bay", "gulf",
                 "sea", "ocean", "strait", "port"):
        if word in text:
            return False
    return True


def _haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    radius = 6371000.0
    p1 = math.radians(lat1)
    p2 = math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = (math.sin(dp / 2.0) ** 2
         + math.cos(p1) * math.cos(p2) * math.sin(dl / 2.0) ** 2)
    return 2.0 * radius * math.asin(min(1.0, math.sqrt(a)))


def _arc_evidence(result: dict) -> list[dict]:
    raw = result.get("evidence") or []
    if not isinstance(raw, list):
        return []
    return [item for item in raw if isinstance(item, dict)]


def prove_detect(args, result):
    if not isinstance(result, dict):
        return

    a = args if isinstance(args, dict) else {}
    detail: dict = {}

    water = a.get("water") or []
    if not isinstance(water, (list, tuple)):
        water = []
    water = list(water)

    sea_polygons = a.get("sea_polygons") or []
    if not isinstance(sea_polygons, (list, tuple)):
        sea_polygons = []
    sea_polygons = list(sea_polygons)

    radius_km = _num(a.get("radius_km"))
    if radius_km is None:
        radius_km = 8.0
    near_m = radius_km * 1000.0

    coast_m = _num(a.get("coast_m"))
    coast_wide_m = _num(a.get("coast_wide_m"))
    wc_share = _num(a.get("wc_share"))
    gsw_share = _num(a.get("gsw_share"))
    osm_water_share = _num(a.get("osm_water_share"))

    share_values = [v for v in (wc_share, gsw_share) if v is not None]
    sat_share = max(share_values) if share_values else None

    evidence_available = a.get("evidence_available", True) is not False
    polygons_available = a.get("polygons_available", True) is not False

    evidence = _arc_evidence(result)
    evidence_kinds = {str(e.get("kind")) for e in evidence if e.get("kind") is not None}

    if coast_m is not None and coast_m <= near_m:
        ok = (result.get("present") is True
              and "coastline" in evidence_kinds)
        detail["coastline_rule_ok"] = bool(ok)

    if (coast_wide_m is not None
            and coast_wide_m <= 15000.0
            and (coast_m is None or coast_m > near_m)):
        ok = (result.get("present") is True
              and "coastline_wide" in evidence_kinds)
        detail["coast_wide_rule_ok"] = bool(ok)

    polygon_items: list[tuple[str, dict]] = []
    for item in water:
        if not isinstance(item, dict) or item.get("kind") != "sea":
            continue
        distance = _num(item.get("nearest_m"))
        if distance is None or distance <= near_m:
            polygon_items.append(("water", item))
    for item in sea_polygons:
        if not isinstance(item, dict):
            continue
        distance = _num(item.get("distance_m"))
        if distance is None or distance <= near_m:
            polygon_items.append(("explicit", item))

    if polygon_items and evidence_available:
        ok = (result.get("present") is True
              and "polygon" in evidence_kinds)
        detail["polygon_rule_ok"] = bool(ok)

    tidal_items: list[dict] = []
    for item in water:
        if not isinstance(item, dict) or item.get("tidal") is not True:
            continue
        if item.get("kind") == "sea":
            continue
        distance = _num(item.get("nearest_m"))
        if distance is None or distance <= near_m:
            tidal_items.append(item)

    near_coast = (
        (coast_m is not None and coast_m <= 15000.0)
        or (coast_wide_m is not None and coast_wide_m <= 15000.0)
    )

    if tidal_items:
        if near_coast:
            ok = (result.get("present") is True
                  and "tidal" in evidence_kinds)
            detail["tidal_rule_ok"] = bool(ok)
        elif (not polygon_items
              and (sat_share is None or sat_share < 0.30)):
            detail["tidal_far_ok"] = result.get("present") is not True

    raw_osm_evidence = (
        (coast_m is not None and coast_m <= 15000.0)
        or (coast_wide_m is not None and coast_wide_m <= 15000.0)
        or bool(polygon_items)
        or (bool(tidal_items) and near_coast)
    )

    explained_inland = (
        sat_share is not None
        and osm_water_share is not None
        and osm_water_share + 1e-9 >= sat_share * 0.7
    )

    if (evidence_available
            and not raw_osm_evidence
            and sat_share is not None
            and sat_share >= 0.30
            and not explained_inland):
        ok = (
            result.get("present") is None
            and result.get("confidence") == "low"
            and "satellite" in evidence_kinds
        )
        detail["satellite_conflict_rule_ok"] = bool(ok)

    if (evidence_available
            and not raw_osm_evidence
            and sat_share is not None
            and sat_share < 0.30):
        ok = (
            result.get("present") is False
            and result.get("confidence") == "medium"
            and result.get("kind") is None
        )
        detail["below_threshold_rule_ok"] = bool(ok)

    if (evidence_available
            and not raw_osm_evidence
            and sat_share is None
            and len(water) == 0
            and len(sea_polygons) == 0):
        ok = (
            result.get("present") is None
            and result.get("confidence") == "low"
        )
        detail["no_data_rule_ok"] = bool(ok)

    nearest_m = _num(result.get("nearest_m"))

    if result.get("present") is True and evidence_available:
        expected_confidence = (
            "high"
            if nearest_m is not None and nearest_m <= 2000.0
            else "medium"
        )
        detail["confidence_rule_ok"] = (
            result.get("confidence") == expected_confidence
        )

    if "deprecated_sea_in_ring" in result:
        expected_deprecated = bool(
            result.get("present") is True
            and nearest_m is not None
            and nearest_m <= 2000.0
        )
        detail["deprecated_rule_ok"] = (
            result.get("deprecated_sea_in_ring") == expected_deprecated
        )

    if (polygon_items
            and result.get("present") is True
            and evidence_available
            and polygons_available):
        all_clear = True
        kinds: list[str] = []
        for source, item in polygon_items:
            if not _neutral_name(item.get("name")):
                all_clear = False
                break
            if source == "explicit":
                kind = item.get("kind")
            else:
                kind = _tag_kind(item.get("tags"))
            if kind not in PRIORITY:
                all_clear = False
                break
            kinds.append(kind)
        if all_clear and kinds:
            present_kinds = set(kinds)
            expected_kind = next(k for k in PRIORITY if k in present_kinds)
            detail["kind_priority_ok"] = (
                result.get("kind") == expected_kind
            )

    has_port_bay = False
    for _, item in polygon_items:
        name = str(item.get("name") or "").lower()
        tags = item.get("tags") if isinstance(item.get("tags"), dict) else {}
        if ("port" in name
                and (tags.get("natural") == "bay"
                     or tags.get("water") == "bay")):
            has_port_bay = True
            break

    if has_port_bay and result.get("present") is True:
        detail["port_not_harbour_ok"] = (
            result.get("kind") != "harbour"
        )

    source_ok = True
    for item in evidence:
        kind = item.get("kind")
        source = str(item.get("source") or "")

        if kind == "polygon" and "count" in item and "source" not in item:
            continue

        if kind in OSM_EVIDENCE_KINDS and "OSM" not in source:
            source_ok = False

        if kind == "satellite":
            if "WorldCover" not in source and "GSW" not in source:
                source_ok = False
            threshold = _num(item.get("threshold"))
            if threshold is None or abs(threshold - 0.30) > 1e-9:
                source_ok = False

    detail["evidence_source_ok"] = bool(source_ok)

    emit(
        "SEA.DETECT",
        req=[
            "REQ-0001", "REQ-0002", "REQ-0003", "REQ-0004",
            "REQ-0006", "REQ-0007",
        ],
        detail=detail,
    )


def _find_output(items: list, name, kind: str | None = None):
    for item in items:
        if not isinstance(item, dict):
            continue
        if item.get("name") != name:
            continue
        if kind is not None and item.get("kind") != kind:
            continue
        return item
    return None


def prove_payload_polygons(args, result):
    if not isinstance(result, list):
        return

    a = args if isinstance(args, dict) else {}
    payload = a.get("payload")
    if not isinstance(payload, dict):
        return

    lat = _num(a.get("lat"))
    lon = _num(a.get("lon"))
    if lat is None or lon is None:
        return

    radius_km = _num(a.get("radius_km"))
    if radius_km is None:
        radius_km = 8.0
    radius_m = radius_km * 1000.0

    detail: dict = {}

    elements = payload.get("elements") or []
    if not isinstance(elements, list):
        elements = []

    for element in elements:
        if not isinstance(element, dict):
            continue

        tags = element.get("tags") if isinstance(element.get("tags"), dict) else {}
        if tags.get("leisure") in {"marina", "slipway"}:
            continue

        center = element.get("center") if isinstance(element.get("center"), dict) else {}
        el_lat = _num(center.get("lat"))
        el_lon = _num(center.get("lon"))
        if el_lat is None or el_lon is None:
            el_lat = _num(element.get("lat"))
            el_lon = _num(element.get("lon"))
        if el_lat is None or el_lon is None:
            continue

        distance_m = _haversine_m(lat, lon, el_lat, el_lon)
        if distance_m > radius_m + 1e-6:
            continue

        name = element.get("name")
        if name is None:
            name = tags.get("name")

        kind_from_tags = _tag_kind(tags)

        if (kind_from_tags == "bay"
                and _neutral_name(name)):
            found = _find_output(result, name, "bay")
            _merge(detail, "bay_payload_ok", found is not None)

        if (tags.get("water") == "lagoon"
                and tags.get("natural") != "bay"):
            found = _find_output(result, name, "lagoon")
            _merge(detail, "lagoon_payload_ok", found is not None)

        is_node = element.get("type") == "node"
        direct_coords = (
            _num(element.get("lat")) is not None
            and _num(element.get("lon")) is not None
        )
        if (is_node
                and direct_coords
                and tags.get("place") in {"sea", "ocean"}
                and kind_from_tags == "ocean"):
            found = _find_output(result, name, "ocean")
            found_distance = _num(found.get("distance_m")) if found else None
            tolerance = max(200.0, 0.02 * distance_m)
            ok = (
                found is not None
                and found_distance is not None
                and abs(found_distance - distance_m) <= tolerance
            )
            _merge(detail, "node_sea_distance_ok", ok)

    if detail:
        emit("SEA.PAYLOAD", req=["REQ-0005"], detail=detail)


def prove_conflict_warning(args, result):
    a = args if isinstance(args, dict) else {}
    sea_obj = a.get("sea")
    if not isinstance(sea_obj, dict):
        return

    detail: dict = {}
    evidence = sea_obj.get("evidence") or []
    if not isinstance(evidence, list):
        evidence = []
    has_satellite = any(
        isinstance(item, dict) and item.get("kind") == "satellite"
        for item in evidence
    )

    present = sea_obj.get("present")

    if present is None and has_satellite:
        detail["warning_on_satellite_conflict_ok"] = bool(
            isinstance(result, str) and result.startswith("sea_conflict")
        )
    elif present is not None:
        detail["warning_absent_when_decided_ok"] = result is None

    if detail:
        emit("SEA.CONFLICT", req=["REQ-0004"], detail=detail)


PROVE = {
    "geosite.sea:detect": prove_detect,
    "geosite.sea:payload_polygons": prove_payload_polygons,
    "geosite.sea:conflict_warning": prove_conflict_warning,
}
>>>
<<<FILE test_scenario.py
from __future__ import annotations


def test_scenario_standalone_bay_polygon():
    from geosite import sea

    sea.detect(
        water=[
            {
                "kind": "sea",
                "name": "Alpha",
                "nearest_m": 600.0,
                "tags": {"natural": "bay"},
            }
        ],
        coast_m=None,
        coast_wide_m=None,
        wc_share=None,
        gsw_share=None,
    )


def test_scenario_wide_coast_with_bay_polygon():
    from geosite import sea

    sea.detect(
        water=[
            {
                "kind": "sea",
                "name": "Alpha",
                "nearest_m": 600.0,
                "tags": {"natural": "bay"},
            }
        ],
        coast_m=None,
        coast_wide_m=12000.0,
        wc_share=None,
        gsw_share=None,
    )


def test_scenario_kind_precedence():
    from geosite import sea

    sea.detect(
        water=[
            {
                "kind": "sea",
                "name": "Alpha",
                "nearest_m": 700.0,
                "tags": {"water": "bay"},
            },
            {
                "kind": "sea",
                "name": "Beta",
                "nearest_m": 800.0,
                "tags": {"water": "harbour"},
            },
        ],
        coast_m=None,
        wc_share=0.60,
    )


def test_scenario_port_name_is_not_harbour():
    from geosite import sea

    sea.detect(
        water=[
            {
                "kind": "sea",
                "name": "Port Test",
                "nearest_m": 500.0,
                "tags": {"water": "bay"},
            }
        ],
        coast_m=None,
        wc_share=0.40,
    )


def test_scenario_no_data_sea():
    from geosite import sea

    sea.detect(
        water=[],
        coast_m=None,
        coast_wide_m=None,
        wc_share=None,
        gsw_share=None,
    )


def test_scenario_payload_lagoon_node_and_bay():
    from geosite import sea

    payload = {
        "elements": [
            {
                "type": "way",
                "id": 1,
                "center": {"lat": 0.001, "lon": 0.001},
                "tags": {"natural": "bay", "name": "Alpha"},
            },
            {
                "type": "way",
                "id": 2,
                "center": {"lat": 0.001, "lon": 0.002},
                "tags": {"water": "lagoon", "name": "Beta"},
            },
            {
                "type": "node",
                "id": 3,
                "lat": 0.002,
                "lon": 0.0,
                "tags": {"place": "sea", "name": "Gamma"},
            },
        ]
    }
    sea.payload_polygons(payload, 0.0, 0.0)
>>>
<<<FILE bugs.json
{
  "REQ-0001#C3": "Морской полигон OSM без дополнительного подтверждения (берег, прилив или снимок >=30 %) выбрасывается из evidence и не даёт present=true; кроме того, при подтверждении только широким берегом (coast_wide_m) он также отбрасывается, так как corroborated проверяет только coast_m.",
  "REQ-0003#C1": "Старшинство видов моря в KIND_PRIORITY начинается с bay перед harbour, поэтому при наличии залива и гавани возвращается bay, хотя документация задаёт порядок harbour → lagoon → bay → estuary → ocean.",
  "REQ-0005#C1": "payload_polygons отбрасывает элементы с water=lagoon (если нет natural=bay), хотя water=lagoon входит в документированный набор морских полигонов.",
  "REQ-0005#C2": "payload_polygons читает координаты только из center и игнорирует lat/lon узла OSM, поэтому для node с place=sea|ocean возвращает distance_m=null вместо измеренного расстояния."
}
>>>
