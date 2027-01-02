<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 43699, "completion_tokens": 13415, "total_tokens": 57114, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 4096}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.01326235, "allowance": 0.01326235, "tokens": {"input": 43699, "output": 13415, "reasoning": 4096, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Есть любой OSM-признак моря (береговая линия в кольце, полигон моря, приливная вода у берега) — sea.present = true; уверенность high, если ближайший признак не дальше 2 км, иначе medium.",
    "source": "docs/calc/sea.md, раздел «Правила согласия», п. 1; докстринг sea.py",
    "claims": [
      {
        "id": "C1",
        "text": "Береговая линия в круге 8 км даёт present: true с признаком coastline в evidence.",
        "expect": [
          {"match": {"event": "SEA.DETECT", "detail.case": "coastline_in_ring", "detail.checks.osm_implies_true": true, "detail.present": true, "detail.kinds_in": "coastline"}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Уверенность high, когда ближайший OSM-признак в пределах 2 км, и medium, когда дальше.",
        "expect": [
          {"match": {"event": "SEA.DETECT", "detail.case": "coastline_in_ring", "detail.confidence": "high"}, "min": 1},
          {"match": {"event": "SEA.DETECT", "detail.case": "coastline_far", "detail.confidence": "medium"}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "Полигон моря (natural=bay) при подтверждении вторым признаком (снимок ≥ 30 %) даёт present: true и вид залива.",
        "expect": [
          {"match": {"event": "SEA.DETECT", "detail.case": "bay_polygon_corroborated", "detail.present": true, "detail.kind": "bay"}, "min": 1}
        ]
      },
      {
        "id": "C4",
        "text": "Признак только coastline_wide (берег в 15 км, дальше 8 км) — present: true, confidence: medium.",
        "expect": [
          {"match": {"event": "SEA.DETECT", "detail.case": "wide_only", "detail.present": true, "detail.confidence": "medium"}, "min": 1}
        ]
      },
      {
        "id": "C5",
        "text": "Приливная вода считается признаком только когда берег есть в 15 км; приливная река без берега рядом морю не равна.",
        "expect": [
          {"match": {"event": "SEA.DETECT", "detail.case": "tidal_with_coast", "detail.checks.tidal_evidence_present": true}, "min": 1},
          {"match": {"event": "SEA.DETECT", "detail.case": "tidal_without_coast", "detail.checks.tidal_evidence_present": false}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "OSM молчит, а снимок показывает ≥ 30 % постоянной воды — sea.present = null, confidence: low, предупреждение sea_conflict; тихо писать false запрещено.",
    "source": "docs/calc/sea.md, «Правила согласия», п. 3",
    "claims": [
      {
        "id": "C1",
        "text": "Снимок ≥ 30 % без OSM-признаков — present: null, confidence: low.",
        "expect": [
          {"match": {"event": "SEA.DETECT", "detail.case": "satellite_conflict", "detail.present": null, "detail.confidence": "low"}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Для такого ответа conflict_warning возвращает строку, начинающуюся с sea_conflict.",
        "expect": [
          {"match": {"event": "SEA.CONFLICT_WARNING", "detail.is_conflict_case": true, "detail.starts_with_sea_conflict": true}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "Граница порога: 29 % воды — ещё present: false (правило 4), 30 % — уже null.",
        "expect": [
          {"match": {"event": "SEA.DETECT", "detail.case": "satellite_below_threshold", "detail.present": false}, "min": 1},
          {"match": {"event": "SEA.DETECT", "detail.case": "satellite_at_threshold", "detail.present": null}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "Ничего нет (ни OSM-признаков, ни снимка ≥ 30 %) и входы правила были — present: false, confidence: medium.",
    "source": "docs/calc/sea.md, «Правила согласия», п. 4",
    "claims": [
      {
        "id": "C1",
        "text": "Внутренний город (река, снимок 4 %) — present: false, kind: null, deprecated_sea_in_ring: false.",
        "expect": [
          {"match": {"event": "SEA.DETECT", "detail.case": "inland_city", "detail.present": false, "detail.kind": null, "detail.deprecated": false}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "Входы правила моря не получены (офлайн без файлов) — ответ «не смотрели»: present: null, confidence: low, а не «моря нет» (W2/E-041).",
    "source": "docs/calc/sea.md (W2/E-041); докстринг sea.detect",
    "claims": [
      {
        "id": "C1",
        "text": "Без берега, без снимка и без признаков при evidence_available=false — present: null, low, в note «не смотрели».",
        "expect": [
          {"match": {"event": "SEA.DETECT", "detail.case": "no_evidence_unavailable", "detail.present": null, "detail.confidence": "low", "detail.note_has_not_looked": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "deprecated_sea_in_ring остаётся производным: true тогда и только тогда, когда present: true и ближайший признак не дальше 2000 м.",
    "source": "docs/calc/sea.md, раздел «Поле в пакете» и правило устаревшего поля",
    "claims": [
      {
        "id": "C1",
        "text": "Берег 1.5 км — deprecated true; берег 12 км — deprecated false при present: true.",
        "expect": [
          {"match": {"event": "SEA.DETECT", "detail.case": "coastline_in_ring", "detail.deprecated": true}, "min": 1},
          {"match": {"event": "SEA.DETECT", "detail.case": "wide_only", "detail.deprecated": false}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Ни в одном вызове deprecated_sea_in_ring не расходится с правилом present is true и nearest ≤ 2000.",
        "expect": [
          {"none": {"event": "SEA.DETECT", "detail.checks.deprecated_rule_ok": false}}
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "Вид моря по старшинству тегов: harbour → lagoon → bay → estuary → ocean.",
    "source": "docs/calc/sea.md, «Правила согласия», абзац «Вид моря (sea.kind)»",
    "claims": [
      {
        "id": "C1",
        "text": "Когда в кольце есть и гавань, и залив, вид — harbor по старшинству из документации.",
        "expect": [
          {"match": {"event": "SEA.DETECT", "detail.case": "bay_and_harbour", "detail.kind": "harbour"}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "kind всегда совпадает со старшинством из документации на всех вызовах, где есть полигоны моря.",
        "expect": [
          {"none": {"event": "SEA.DETECT", "detail.checks.kind_priority_ok": false}}
        ]
      }
    ]
  },
  "REQ-0007": {
    "text": "Каждый признак пишется в sea.evidence с числами и источником; у polygon — имя, расстояние, площадь и строка source с OSM.",
    "source": "docs/calc/sea.md, таблица «Признаки» и «Каждый признак пишется в sea.evidence[] с числами и источником»",
    "claims": [
      {
        "id": "C1",
        "text": "У polygon-признака заполнены name, distance_m, area_m2 и source, содержащий OSM.",
        "expect": [
          {"match": {"event": "SEA.DETECT", "detail.case": "bay_polygon_corroborated", "detail.checks.polygon_evidence_complete": true}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "У satellite-признака заполнены share и threshold = 0.30.",
        "expect": [
          {"match": {"event": "SEA.DETECT", "detail.case": "satellite_conflict", "detail.checks.satellite_evidence_complete": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0008": {
    "text": "Гавань и лагуна без берега в 15 км — не море (портовый бассейн): такие площади отбрасываются, и отбрасывание видно в evidence (polygon_dropped).",
    "source": "docs/calc/sea.py, комментарий про Амстердам (13 гаваней Западного порта); docs/calc/sea.md — «Port» в имени гаванью не считается",
    "claims": [
      {
        "id": "C1",
        "text": "Гавань без второго признака не делает пакет приморским: present не true из-за одной гавани.",
        "expect": [
          {"match": {"event": "SEA.DETECT", "detail.case": "harbour_alone", "detail.present": false}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Отброшенные площади видны в evidence как polygon_dropped.",
        "expect": [
          {"match": {"event": "SEA.DETECT", "detail.case": "harbour_alone", "detail.checks.dropped_recorded": true}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "Слово «Port» в имени само по себе гаванью не считается: Port Jackson с natural=bay — залив.",
        "expect": [
          {"match": {"event": "SEA.POLYGONS", "detail.checks.port_not_harbour": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0009": {
    "text": "Признаки моря из отдельного запроса фильтруются: марины и причалы (leisure=marina|slipway) не море; лагуна без natural=bay не море; расстояние считается от центра и объекты дальше радиуса отбрасываются.",
    "source": "sea.py: payload_polygons, докстринг и комментарии (Сидней: 40 марин)",
    "claims": [
      {
        "id": "C1",
        "text": "Марина и одинокая лагуна не попадают в список полигонов моря, залив и place=sea — попадают.",
        "expect": [
          {"match": {"event": "SEA.POLYGONS", "detail.case": "mixed_tags", "detail.checks.marina_excluded": true, "detail.checks.lagoon_alone_excluded": true, "detail.checks.bay_included": true, "detail.checks.place_sea_included": true}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Полигоны дальше радиуса 8 км отброшены, у оставшихся расстояние заполнено и не превышает радиус.",
        "expect": [
          {"match": {"event": "SEA.POLYGONS", "detail.case": "mixed_tags", "detail.checks.radius_respected": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0010": {
    "text": "Ось по модели: спина к главной возвышенности мезо-охвата (кольцо 2–8 км), фасад — в противоположную сторону; пустые кольца (точка в воде, вне DEM) дают null с причиной, а не ноль и не «спину на север» (E-029).",
    "source": "README.md, раздел «Использование»; cli.py: докстринг _model_facing (E-029)",
    "claims": [
      {
        "id": "C1",
        "text": "Самый высокий сектор в кольце 2–8 км определяет спину: фасад = азимут горы + 180°.",
        "expect": [
          {"match": {"event": "CLI.MODEL_FACING", "detail.case": "hill_in_zi", "detail.checks.facing_matches_formula": true, "detail.facing": 180.0}, "min": 1},
          {"match": {"event": "CLI.MODEL_FACING", "detail.case": "hill_in_wu", "detail.checks.facing_matches_formula": true, "detail.facing": 0.0}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Все кольца 2–8 км пусты — фасад null и в причине упомянута пустота рельефа.",
        "expect": [
          {"match": {"event": "CLI.MODEL_FACING", "detail.case": "all_void", "detail.facing": null, "detail.why_mentions_empty": true}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "Ни на одном вызове фасад не расходится с формулой «гора максимума + 180°» и не равен нулю при пустых данных.",
        "expect": [
          {"none": {"event": "CLI.MODEL_FACING", "detail.checks.facing_matches_formula": false}},
          {"none": {"event": "CLI.MODEL_FACING", "detail.case": "all_void", "detail.facing": 0.0}}
        ]
      }
    ]
  },
  "REQ-0011": {
    "text": "Сохранённый ответ Overpass читается из файла: gzip определяется по магии файла, а не по расширению; файл без elements отвергается с сообщением, ожидался JSON ответа Overpass.",
    "source": "cli.py: докстринг _load_osm_file; README.md, раздел «Тесты» («файлы бывают сжатыми — gzip определяется по магии»)",
    "claims": [
      {
        "id": "C1",
        "text": "Gzip-файл с ответом Overpass читается, число elements совпадает с содержимым файла.",
        "expect": [
          {"match": {"event": "CLI.OSM_FILE", "detail.case": "gzip_overpass", "detail.checks.elements_count_ok": true}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "JSON без elements отвергнут (SystemExit), а не принят как пустой ответ.",
        "expect": [
          {"match": {"event": "CLI.OSM_FILE", "detail.case": "no_elements", "detail.rejected": true}, "min": 1}
        ]
      }
    ]
  }
}
>>>

<<<FILE provers.py
"""Проберы: пишут записи в лог после вызовов функций geosite.

Каждый пробер сверяет готовый ответ функции с её входом независимым путём
(своя арифметика по докам), результат сверки кладёт в detail.checks.
Код проекта не меняется: только чтение args и result.
"""

from __future__ import annotations

import math

from probe import emit

WIDE_KM = 15.0
NEAR_KM = 8.0
SATELLITE_MIN = 0.30
DEPRECATED_NEAR_M = 2000.0
# старшинство вида моря — из docs/calc/sea.md, а не из кода
DOC_KIND_PRIORITY = ["harbour", "lagoon", "bay", "estuary", "ocean"]
OSM_EVIDENCE_KINDS = {"coastline", "coastline_wide", "polygon", "tidal"}


def _num(value):
    return float(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else None


def _sat_share(args):
    candidates = [v for v in (args.get("wc_share"), args.get("gsw_share")) if v is not None]
    return max(candidates) if candidates else None


def _evidence_kinds(result):
    return [e.get("kind") for e in (result or {}).get("evidence") or []]


def _nearest(result):
    return result.get("nearest_m")


def prove_sea_detect(args, result):
    """Сверка sea.detect с правилами согласия из docs/calc/sea.md."""
    water = args.get("water") or []
    coast_m = args.get("coast_m")
    coast_wide_m = args.get("coast_wide_m")
    osm_water_share = args.get("osm_water_share")
    evidence_available = args.get("evidence_available", True)
    sat = _sat_share(args)

    kinds = _evidence_kinds(result)
    present = result.get("present")
    confidence = result.get("confidence")
    kind = result.get("kind")
    nearest = _nearest(result)
    note = result.get("note") or ""

    # независимый пересчёт: какие OSM-признаки должны были попасть в evidence
    osm_signs = []
    if coast_m is not None and coast_m <= NEAR_KM * 1000:
        osm_signs.append("coastline")
    if coast_wide_m is not None and coast_wide_m <= WIDE_KM * 1000 and (
            coast_m is None or coast_m > NEAR_KM * 1000):
        osm_signs.append("coastline_wide")
    sea_polys = [w for w in water if w.get("kind") == "sea"]
    tidal_items = [w for w in water if w.get("tidal") is True
                   and coast_m is not None and coast_m <= WIDE_KM * 1000
                   and (_num(w.get("nearest_m")) is None or _num(w.get("nearest_m")) <= NEAR_KM * 1000)]
    if sea_polys:
        osm_signs.append("polygon")
    if tidal_items:
        osm_signs.append("tidal")

    # случай (для меток в claims): по входу определяем, какой это сценарий из дока
    case = "other"
    if coast_m is not None and coast_m <= NEAR_KM * 1000 and not sea_polys and not tidal_items:
        case = "coastline_in_ring" if coast_m <= DEPRECATED_NEAR_M else "coastline_far"
    elif coast_wide_m is not None and coast_wide_m <= WIDE_KM * 1000 and (
            coast_m is None or coast_m > NEAR_KM * 1000) and not sea_polys and not tidal_items:
        case = "wide_only"
    elif len([p for p in sea_polys if (p.get("tags") or {}).get("natural") == "bay"]) >= 1 and sat is not None and sat >= SATELLITE_MIN:
        has_harbour = any("harbour" in str((p.get("tags") or {}).get("water") or "")
                          or "harbour" in str((p.get("tags") or {}).get("natural") or "")
                          for p in sea_polys)
        has_bay = any((p.get("tags") or {}).get("natural") == "bay" for p in sea_polys)
        case = "bay_and_harbour" if (has_harbour and has_bay) else "bay_polygon_corroborated"
    elif tidal_items and coast_m is not None and coast_m <= WIDE_KM * 1000:
        case = "tidal_with_coast"
    elif any(w.get("tidal") is True for w in water) and not tidal_items:
        case = "tidal_without_coast"
    elif sat is not None and sat >= SATELLITE_MIN and not osm_signs:
        if osm_water_share is not None and osm_water_share >= sat * 0.7:
            case = "satellite_explained_inland"
        else:
            case = "satellite_conflict"
    elif sat is not None and sat < SATELLITE_MIN and not osm_signs:
        case = "satellite_below_threshold" if sat > 0 else "inland_city"
    elif sat is not None and sat >= SATELLITE_MIN and osm_signs:
        case = "satellite_at_threshold" if not sea_polys and not tidal_items and coast_m is None else case
    if case == "other" and sat is not None and abs(sat - SATELLITE_MIN) < 1e-9 and not osm_signs:
        case = "satellite_at_threshold"
    if case == "other" and not osm_signs and sat is None and not water and not evidence_available:
        case = "no_evidence_unavailable"
    if case == "other" and not osm_signs and sat is None and not water and evidence_available:
        case = "inland_city"

    # --- проверки (независимый путь) ---
    checks = {}

    # п.1: любой OSM-признак -> present true
    if osm_signs:
        checks["osm_implies_true"] = (present is True)
    # уверенность: high при ближайшем признаке <= 2 км, иначе medium
    if osm_signs and nearest is not None:
        checks["confidence_by_distance"] = (confidence == ("high" if nearest <= DEPRECATED_NEAR_M else "medium"))
    # п.3: снимок >= 30 % без OSM -> null, low
    if case in ("satellite_conflict", "satellite_at_threshold"):
        checks["satellite_conflict_is_null_low"] = (present is None and confidence == "low")
    # исключение «внутренние воды» (в дока не описано — фиксируем как есть, см. bugs.json)
    if case == "satellite_explained_inland":
        checks["inland_explained_is_false"] = (present is False)
    # п.4: ничего нет -> false, medium
    if case == "inland_city":
        checks["inland_is_false_medium"] = (present is False and confidence == "medium"
                                            and kind is None and result.get("deprecated_sea_in_ring") is False)
    # W2: входы не получены -> null, low
    if case == "no_evidence_unavailable":
        checks["not_looked_is_null_low"] = (present is None and confidence == "low"
                                            and "не смотрели" in note or "не получены" in note)
        checks["note_has_not_looked"] = ("не смотрели" in note or "не получены" in note)
    # deprecated-правило
    expected_deprecated = (present is True and nearest is not None and nearest <= DEPRECATED_NEAR_M)
    checks["deprecated_rule_ok"] = (result.get("deprecated_sea_in_ring") is expected_deprecated)
    # прилив только у берега в 15 км
    checks["tidal_evidence_present"] = ("tidal" in kinds)
    if case == "tidal_without_coast":
        checks["tidal_evidence_present"] = ("tidal" not in kinds)
    # вид моря по старшинству из дока
    poly_kinds = set()
    for e in (result.get("evidence") or []):
        if e.get("kind") == "polygon":
            poly_kinds.add(e.get("sea_kind"))
    if poly_kinds:
        expected_kind = next((k for k in DOC_KIND_PRIORITY if k in poly_kinds), "ocean")
        checks["kind_priority_ok"] = (kind == expected_kind)
    else:
        checks["kind_priority_ok"] = True
    # полнота evidence: polygon
    poly_evidence = [e for e in (result.get("evidence") or []) if e.get("kind") == "polygon"]
    checks["polygon_evidence_complete"] = bool(poly_evidence) and all(
        e.get("name") is not None and e.get("distance_m") is not None
        and e.get("area_m2") is not None and "OSM" in str(e.get("source") or "")
        for e in poly_evidence)
    # полнота evidence: satellite
    sat_evidence = [e for e in (result.get("evidence") or []) if e.get("kind") == "satellite"]
    checks["satellite_evidence_complete"] = bool(sat_evidence) and all(
        e.get("share") is not None and e.get("threshold") == SATELLITE_MIN for e in sat_evidence)
    # отброшенные гавани/лагуны видны в evidence
    checks["dropped_recorded"] = any(e.get("kind") == "polygon_dropped"
                                     for e in (result.get("evidence") or []))

    emit("SEA.DETECT", req=["REQ-0001", "REQ-0002", "REQ-0003", "REQ-0004",
                            "REQ-0005", "REQ-0006", "REQ-0007"],
         detail={"case": case, "present": present, "confidence": confidence,
                 "kind": kind, "nearest_m": nearest, "note": note,
                 "kinds_in": ",".join(kinds) if kinds else "",
                 "checks": checks})


def prove_conflict_warning(args, result):
    sea_block = args.get("sea") or {}
    is_conflict = sea_block.get("present") is None and any(
        e.get("kind") == "satellite" for e in sea_block.get("evidence") or [])
    starts = isinstance(result, str) and result.startswith("sea_conflict")
    emit("SEA.CONFLICT_WARNING", req=["REQ-0002"],
         detail={"is_conflict_case": is_conflict,
                 "starts_with_sea_conflict": starts if is_conflict else None,
                 "warning": result if isinstance(result, str) else None})


def prove_payload_polygons(args, result):
    items = result or []
    radius_m = args.get("radius_km", 8.0) * 1000.0

    def tags(el):
        return el.get("tags") or {}

    marinas = [el for el in items if tags(el).get("leisure") in {"marina", "slipway"}]
    lagoons_alone = [el for el in items if tags(el).get("water") == "lagoon"
                     and tags(el).get("natural") != "bay"]
    bays = [el for el in items if tags(el).get("natural") == "bay"]
    place_sea = [el for el in items if "sea" in str(tags(el).get("place") or "")]
    # «Port» в имени — не гавань: Port Jackson остаётся bay
    port_jackson = [el for el in items if "port jackson" in str(el.get("name") or "").lower()]
    port_ok = all(el.get("kind") != "harbour" for el in port_jackson) if port_jackson else True
    distances = [el.get("distance_m") for el in items if el.get("distance_m") is not None]
    emit("SEA.POLYGONS", req=["REQ-0008", "REQ-0009"],
         detail={"case": "mixed_tags",
                 "n_out": len(items),
                 "checks": {
                     "marina_excluded": not marinas,
                     "lagoon_alone_excluded": not lagoons_alone,
                     "bay_included": bool(bays),
                     "place_sea_included": bool(place_sea),
                     "port_not_harbour": port_ok,
                     "radius_respected": all(d <= radius_m + 1.0 for d in distances),
                 }})


def prove_model_facing(args, result):
    """Ось по модели: спина к максимуму кольца 2–8 км, фасад = гора + 180°; пусто -> null."""
    measured = args.get("measured") or {}
    sectors = measured.get("sectors") or []
    facing, why = result if isinstance(result, tuple) else (result, "")

    # независимый пересчёт максимума
    best_idx = None
    best_val = None
    for i, s in enumerate(sectors):
        rings = s.get("rings") or []
        ring = rings[2] if len(rings) > 2 else None
        val = (ring or {}).get("max_rel_elev_m")
        if isinstance(val, (int, float)):
            if best_val is None or val > best_val:
                best_val, best_idx = val, i
    if best_idx is None:
        expected = None
        why_ok = ("пуст" in why) or ("не измерен" in why)
    else:
        expected = (best_idx * 15.0 + 180.0) % 360.0
        why_ok = True
    checks = {"facing_matches_formula": (facing == expected) if expected is not None
              else (facing is None),
              "why_mentions_empty": why_ok if expected is None else None}
    case = "all_void" if best_idx is None else ("hill_in_zi" if best_idx == 0 else "hill_in_wu")
    emit("CLI.MODEL_FACING", req=["REQ-0010"],
         detail={"case": case, "facing": facing, "why": why, "checks": checks})


def prove_load_osm_file(args, result):
    """Чтение ответа Overpass: elements читаются, gzip по магии."""
    import json as _json
    path = args.get("path")
    case = "gzip_overpass" if str(path).endswith(".gz") else "plain_overpass"
    n = None
    ok = False
    if isinstance(result, dict):
        elements = result.get("elements")
        if isinstance(elements, list):
            n = len(elements)
            ok = True
    emit("CLI.OSM_FILE", req=["REQ-0011"],
         detail={"case": case, "n_elements": n, "rejected": not ok,
                 "checks": {"elements_count_ok": ok}})


PROVE = {
    "geosite.sea:detect": prove_sea_detect,
    "geosite.sea:conflict_warning": prove_conflict_warning,
    "geosite.sea:payload_polygons": prove_payload_polygons,
    "geosite.cli:_model_facing": prove_model_facing,
    "geosite.cli:_load_osm_file": prove_load_osm_file,
}
>>>

<<<FILE test_scenario.py
"""Свои входы для проберов: только вызовы кода, без assert.

Все входы синтетические, сеть не нужна. Проберы из provers.py пишут записи,
а условия над записями проверяет claims.json.
"""

from __future__ import annotations

import gzip
import json
from pathlib import Path

from geosite import sea
from geosite.cli import _load_osm_file, _model_facing


def _poly(name, distance, *, tags=None, area=1e7):
    return {"kind": "sea", "name": name, "nearest_m": distance, "area_m2": area,
            "nearest_mountain": "庚", "tags": tags or {"natural": "water", "water": "bay"}}


def test_req1_coastline_in_ring():
    sea.detect(water=[], coast_m=1500.0)


def test_req1_coastline_far():
    sea.detect(water=[], coast_m=5000.0)


def test_req1_bay_polygon_corroborated():
    sea.detect(water=[_poly("Port Jackson", 666.5, tags={"natural": "bay"})],
               coast_m=None, wc_share=0.35)


def test_req1_wide_only():
    sea.detect(water=[], coast_m=None, coast_wide_m=12000.0)


def test_req1_tidal_with_coast():
    sea.detect(water=[{"kind": "river", "name": "Темза", "nearest_m": 400.0, "tidal": True}],
               coast_m=9000.0)


def test_req1_tidal_without_coast():
    sea.detect(water=[{"kind": "river", "name": "Темза", "nearest_m": 400.0, "tidal": True}],
               coast_m=None)


def test_req1_bay_and_harbour():
    sea.detect(water=[_poly("Sydney Harbour", 700, tags={"water": "harbour"}),
                      _poly("Port Jackson", 700, tags={"natural": "bay"})],
               coast_m=None, wc_share=0.35)


def test_req2_satellite_conflict():
    got = sea.detect(water=[], coast_m=None, gsw_share=0.62)
    sea.conflict_warning(got)


def test_req2_satellite_thresholds():
    sea.detect(water=[], coast_m=None, gsw_share=0.29)
    sea.detect(water=[], coast_m=None, gsw_share=0.30)


def test_req3_inland_city():
    sea.detect(water=[{"kind": "river", "name": "Нил", "nearest_m": 300.0}],
               coast_m=None, wc_share=0.04, gsw_share=0.03)


def test_req4_no_evidence_unavailable():
    sea.detect(water=[], coast_m=None, coast_wide_m=None, wc_share=None, gsw_share=None,
               sea_polygons=None, evidence_available=False)


def test_req7_evidence_completeness():
    sea.detect(water=[_poly("Sydney Harbour", 666.5)], coast_m=None, wc_share=0.9)


def test_req8_harbour_alone():
    sea.detect(water=[_poly("Westpoort Harbour", 800, tags={"water": "harbour"})],
               coast_m=None)


def test_req9_payload_polygons_mixed(tmp_path=None):
    payload = {"elements": [
        {"type": "way", "id": 1, "tags": {"natural": "bay", "name": "Port Jackson"},
         "center": {"lat": -33.85, "lon": 151.21}},
        {"type": "way", "id": 2, "tags": {"leisure": "marina", "name": "Marina"},
         "center": {"lat": -33.85, "lon": 151.22}},
        {"type": "way", "id": 3, "tags": {"water": "lagoon", "name": "Pond"},
         "center": {"lat": -33.86, "lon": 151.20}},
        {"type": "node", "id": 4, "tags": {"place": "sea", "name": "Tasman Sea"},
         "lat": -33.9, "lon": 151.3},
        {"type": "way", "id": 5, "tags": {"natural": "bay", "name": "Far Bay"},
         "center": {"lat": -34.4, "lon": 151.9}},
    ]}
    sea.payload_polygons(payload, -33.8688, 151.2093, radius_km=8.0)


def test_req10_model_facing_hill_in_zi():
    sectors = [{"mountain": name, "rings": [{"max_rel_elev_m": 120.0 if name == "子" else 5.0}] * 3}
               for name in _mountains()]
    _model_facing({"sectors": sectors})


def test_req10_model_facing_hill_in_wu():
    sectors = [{"mountain": name, "rings": [{"max_rel_elev_m": 120.0 if name == "午" else 5.0}] * 3}
               for name in _mountains()]
    _model_facing({"sectors": sectors})


def test_req10_model_facing_all_void():
    sectors = [{"mountain": name, "rings": [{"max_rel_elev_m": None, "void_share": 1.0}] * 3}
               for name in _mountains()]
    _model_facing({"sectors": sectors})


def test_req11_load_gzip_overpass(tmp_path):
    data = {"elements": [{"type": "node", "id": 1}, {"type": "node", "id": 2},
                         {"type": "way", "id": 3}]}
    path = tmp_path / "osm-water.json.gz"
    path.write_bytes(gzip.compress(json.dumps(data).encode("utf-8")))
    _load_osm_file(str(path))


def test_req11_load_rejects_no_elements(tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text('{"nope": 1}', encoding="utf-8")
    try:
        _load_osm_file(str(bad))
    except SystemExit:
        pass  # отклонение фиксирует пробер: вызов состоялся, результат — отказ


def _mountains():
    # 24 горы в порядке кода: 子 на севере, дальше по 15°
    return ["子", "癸", "丑", "艮", "寅", "甲", "卯", "乙", "辰", "巽", "巳", "丙",
            "午", "丁", "未", "坤", "申", "庚", "酉", "辛", "戌", "乾", "亥", "壬"]
>>>

<<<FILE bugs.json
{
  "REQ-0001#C3": "docs/calc/sea.md, п.1 правил согласия: «Есть любой признак OSM (coastline, polygon, tidal) → present: true» — полигон моря (natural=bay) назван признаком сам по себе. Код (sea.detect, блок corroborated) требует второго признака: без берега в 15 км, прилива или снимка ≥ 30 % залив и гавань отбрасываются, и при единственном polygone natural=bay ответ — present: false (confidence medium), а не true. Комментарий в коде («ТЗ требует подтверждения вторым признаком») противоречит документации; тест test_bay_polygon_without_coastline_is_sea проходит только потому, что в нём подложен снимок 0.35.",
  "REQ-0006#C1": "docs/calc/sea.md: «Вид моря (sea.kind): harbour → lagoon → bay → estuary → ocean по старшинству тегов» — гавань старше залива. В коде KIND_PRIORITY = [\"bay\", \"harbour\", \"lagoon\", \"estuary\", \"ocean\"]: bay выигрывает у harbour, и при наличии в кольце и залива, и гавани (Сидней) вид будет bay, а не harbour, как обещано в документации. Тест test_bay_wins_over_harbour закрепил поведение кода, а не правило из дока.",
  "REQ-0002#C1": "docs/calc/sea.md, п.3 правил согласия — безусловный: «OSM молчит, а снимок показывает ≥ 30 % постоянной воды → present: null, confidence: low, предупреждение sea_conflict». Код добавляет недокументированное исключение: если osm_water_share ≥ 0.7 × доля снимка (INLAND_EXPLAINS_RATIO), ответ — present: false, confidence medium, без sea_conflict (случай «Ханжоу/Чунцин»). Правило осмысленно, но в документации его нет: читатель дока получит для такого входа не тот ответ, который выдаёт код.",
  "REQ-0001#C5": "docs/calc/sea.md, таблица признаков: «tidal — приливная вода (tidal=yes), только если берег в 15 км». Берег в 15 км — это и признак coastline_wide (расширенный круг до 15 км, введён тем же E-038). Код в sea.detect проверяет только coast_m (восьмикилометровый запрос) и игнорирует coast_wide_m: у места вроде Сингапура (берег в 9 км, виден только широким запросом) приливная вода из кольца не станет признаком моря, хотя берег формально есть в 15 км."
}
>>>

