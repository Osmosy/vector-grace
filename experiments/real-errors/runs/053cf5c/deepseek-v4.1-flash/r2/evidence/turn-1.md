<!-- model: deepseek-v4.1-flash finish: stop usage: {"prompt_tokens": 51139, "completion_tokens": 61940, "total_tokens": 113079, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 52837}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.04483485, "allowance": 0.02690091, "tokens": {"input": 51139, "output": 61940, "reasoning": 52837, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Море в кольце определяется по согласию признаков: OSM-полигон/берег/прилив, расширенный берег до 15 км, снимок не ниже 30 %; при отсутствии данных или конфликте present не выдумывается.",
    "source": "docs/calc/sea.md; src/geosite/sea.py — detect, conflict_warning",
    "claims": [
      {
        "id": "C1",
        "text": "Один OSM-полигон моря без берега и снимка уже даёт present=true.",
        "expect": [
          {
            "match": {
              "event": "SEA.POLY_ONLY",
              "detail.present_state": "true"
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Если OSM молчит, а снимок даёт не меньше 30 % воды, ответ present=null и confidence=low.",
        "expect": [
          {
            "match": {
              "event": "SEA.SAT",
              "detail.at_least_30": true,
              "detail.present_state": "null",
              "detail.confidence": "low"
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C3",
        "text": "Если OSM молчит и снимок ниже 30 %, ответ present=false и confidence=medium.",
        "expect": [
          {
            "match": {
              "event": "SEA.SAT",
              "detail.below_30": true,
              "detail.present_state": "false",
              "detail.confidence": "medium"
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C4",
        "text": "Берег только в расширенном круге до 15 км даёт present=true, confidence=medium.",
        "expect": [
          {
            "match": {
              "event": "SEA.WIDE",
              "detail.present_state": "true",
              "detail.confidence": "medium"
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C5",
        "text": "Приливная вода при береге в пределах 15 км, даже если берег известен только как coastline_wide, даёт признак tidal.",
        "expect": [
          {
            "match": {
              "event": "SEA.TIDAL_WIDE",
              "detail.tidal_evidence": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C6",
        "text": "Когда нет ни OSM-признаков, ни снимка, море не опровергается: present=null, confidence=low.",
        "expect": [
          {
            "match": {
              "event": "SEA.NODATA",
              "detail.present_state": "null",
              "detail.confidence": "low"
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C7",
        "text": "Старое поле sea_in_ring производно от present=true и nearest_m<=2000.",
        "expect": [
          {
            "match": {
              "event": "SEA.DEPRECATED",
              "detail.matches": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C8",
        "text": "В evidence полигона моря записаны расстояние и источник OSM.",
        "expect": [
          {
            "match": {
              "event": "SEA.EVIDENCE",
              "detail.distance_present": true,
              "detail.source_osm": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C9",
        "text": "Слово Port в имени залива не делает его гаванью: Port Jackson остаётся bay.",
        "expect": [
          {
            "match": {
              "event": "SEA.PORT_NAME",
              "detail.kind": "bay"
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C10",
        "text": "Береговая линия в пределах 8 км даёт present=true, confidence=high и sea_in_ring=true.",
        "expect": [
          {
            "match": {
              "event": "SEA.COAST",
              "detail.present_state": "true",
              "detail.confidence": "high",
              "detail.deprecated": true
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "Вид моря выбирается по старшинству harbour → lagoon → bay → estuary → ocean.",
    "source": "docs/calc/sea.md — Вид моря; src/geosite/sea.py",
    "claims": [
      {
        "id": "C1",
        "text": "При одновременных harbour и bay выбирается harbour.",
        "expect": [
          {
            "match": {
              "event": "SEA.PRIORITY",
              "detail.kind": "harbour"
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "При одновременных lagoon и bay выбирается lagoon.",
        "expect": [
          {
            "match": {
              "event": "SEA.PRIORITY_LAGOON",
              "detail.kind": "lagoon"
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C3",
        "text": "Тег estuary даёт вид моря estuary, а не ocean.",
        "expect": [
          {
            "match": {
              "event": "SEA.ESTUARY",
              "detail.kind": "estuary"
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "Полигоны моря из отдельного ответа Overpass: water=bay|lagoon|harbour распознаются, у точки-узла place=sea|ocean есть расстояние до участка.",
    "source": "docs/calc/sea.md — Признаки; src/geosite/sea.py — _query, payload_polygons",
    "claims": [
      {
        "id": "C1",
        "text": "Полигон water=lagoon попадает в результат payload_polygons.",
        "expect": [
          {
            "match": {
              "event": "SEA.LAGOON",
              "detail.included": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Узел place=ocean получает числовое расстояние до участка.",
        "expect": [
          {
            "match": {
              "event": "SEA.NODE_DIST",
              "detail.distance_present": true
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "При конфликте OSM и снимка пишется предупреждение sea_conflict.",
    "source": "docs/calc/sea.md — Правила согласия, п. 3",
    "claims": [
      {
        "id": "C1",
        "text": "Предупреждение для спутникового конфликта начинается с sea_conflict.",
        "expect": [
          {
            "match": {
              "event": "SEA.CONFLICT",
              "detail.starts": true
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "Явные null, являющиеся ответом измерения, сохраняются в пакете: sea.present=null при неизвестности и width_m=null при упоре в предел.",
    "source": "docs/calc/sea.md — Правила согласия; README — Водные врата; src/geosite/pack.py — KEEP_NULL, _prune",
    "claims": [
      {
        "id": "C1",
        "text": "В итоговом пакете неизвестное море сохраняет ключ sea.present со значением null.",
        "expect": [
          {
            "match": {
              "event": "PACK.SEA_FINAL",
              "detail.has_present": true,
              "detail.present_state": "null"
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "При обрезке пакета water_mouth.width_m=null не удаляется.",
        "expect": [
          {
            "match": {
              "event": "PACK.NULL_WIDTH",
              "detail.width_kept": true
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "В блоке algo пакета есть версия каждого модуля, чьи числа/поля попали в пакет; у sea есть ALGO_VERSION.",
    "source": "docs/calc/invariants.md — I-11; src/geosite/sea.py — ALGO_VERSION; src/geosite/pack.py — ALGO",
    "claims": [
      {
        "id": "C1",
        "text": "Итоговый блок algo содержит версию sea.",
        "expect": [
          {
            "match": {
              "event": "PACK.ALGO",
              "detail.has_sea_version": true
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0007": {
    "text": "У площадного водного объекта geom=area отсутствуют речные поля, в том числе length_2km_m и причина совпадения входа/выхода.",
    "source": "docs/calc/invariants.md — I-07; src/geosite/pack.py — AREA_DROP, _strip_area_fields",
    "claims": [
      {
        "id": "C1",
        "text": "Поле length_2km_m удаляется у площадного объекта.",
        "expect": [
          {
            "match": {
              "event": "AREA.STRIP",
              "detail.length_present": false
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Поле same_mountain_reason удаляется у площадного объекта.",
        "expect": [
          {
            "match": {
              "event": "AREA.STRIP",
              "detail.same_reason_present": false
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0008": {
    "text": "Водоток с nearest_m=0 (участок на самой линии) не должен отбрасываться фильтром ближних вод.",
    "source": "README — Вода: ближайшие водотоки; src/geosite/pack.py — trim_water",
    "claims": [
      {
        "id": "C1",
        "text": "Река с nearest_m=0 остаётся в результате trim_water.",
        "expect": [
          {
            "match": {
              "event": "WATER.TRIM_ZERO",
              "detail.kept": true
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0009": {
    "text": "Если фасад не задан, ось считается по модели: спина к главной возвышенности мезо-охвата, фасад противоположен; при отсутствии высот ось null, а не север по умолчанию.",
    "source": "README — Использование; src/geosite/cli.py — _model_facing; tests/test_pack.py — test_axis_does_not_depend_on_hemisphere",
    "claims": [
      {
        "id": "C1",
        "text": "Главная возвышенность 午 даёт фасад 0° (север).",
        "expect": [
          {
            "match": {
              "event": "CLI.MODEL",
              "detail.mountain": "午",
              "detail.facing": 0.0
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "При пустом кольце 2–8 км ось null и в причине сказано, что она не определена.",
        "expect": [
          {
            "match": {
              "event": "CLI.MODEL_EMPTY",
              "detail.facing_is_null": true,
              "detail.reason_mentions": true
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0010": {
    "text": "Сохранённый ответ Overpass читается из файла, в том числе gzip по магии файла, и содержит elements.",
    "source": "src/geosite/cli.py — _load_osm_file; tests/test_cli_offline.py",
    "claims": [
      {
        "id": "C1",
        "text": "Загрузка фикстуры возвращает непустой список elements.",
        "expect": [
          {
            "match": {
              "event": "OSM.LOAD",
              "detail.has_elements": true
            },
            "min": 1
          }
        ]
      }
    ]
  }
}
<<<FILE provers.py
from __future__ import annotations

import numbers

from probe import emit


def _get(obj, key, default=None):
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)


def _is_num(value) -> bool:
    return isinstance(value, numbers.Real) and not isinstance(value, bool)


def _state(value) -> str:
    if value is True:
        return "true"
    if value is False:
        return "false"
    if value is None:
        return "null"
    return str(value)


def _texts(item) -> list[str]:
    texts: list[str] = []
    tags = _get(item, "tags", None)
    if isinstance(tags, dict):
        for value in tags.values():
            if value is not None:
                texts.append(str(value).lower())
    name = _get(item, "name", None)
    if name:
        texts.append(str(name).lower())
    return texts


def prove_sea_detect(args, result):
    if not isinstance(result, dict):
        return

    water = args.get("water") or []
    if not isinstance(water, list):
        water = []
    sea_polygons = args.get("sea_polygons") or []

    coast_m = args.get("coast_m")
    coast_wide_m = args.get("coast_wide_m")
    wc_share = args.get("wc_share")
    gsw_share = args.get("gsw_share")

    evidence = result.get("evidence") or []
    kinds = [e.get("kind") for e in evidence if isinstance(e, dict)]
    present = result.get("present")
    nearest = result.get("nearest_m")

    expected_deprecated = (
        present is True
        and _is_num(nearest)
        and float(nearest) <= 2000.0
    )
    emit(
        "SEA.DEPRECATED",
        req=["REQ-0001"],
        detail={"matches": bool(result.get("deprecated_sea_in_ring")) == bool(expected_deprecated)},
    )

    has_polygon_item = any(_get(w, "kind") == "sea" for w in water)
    any_tidal = any(_get(w, "tidal") is True for w in water)

    if (
        has_polygon_item
        and not sea_polygons
        and coast_m is None
        and coast_wide_m is None
        and wc_share is None
        and gsw_share is None
        and not any_tidal
    ):
        emit(
            "SEA.POLY_ONLY",
            req=["REQ-0001"],
            detail={"present_state": _state(present), "kind": result.get("kind")},
        )

    if (
        gsw_share is not None
        and wc_share is None
        and not water
        and coast_m is None
        and coast_wide_m is None
    ):
        share = float(gsw_share)
        emit(
            "SEA.SAT",
            req=["REQ-0001"],
            detail={
                "at_least_30": share >= 0.30,
                "below_30": share < 0.30,
                "present_state": _state(present),
                "confidence": result.get("confidence"),
            },
        )

    if "coastline_wide" in kinds and "coastline" not in kinds:
        emit(
            "SEA.WIDE",
            req=["REQ-0001"],
            detail={
                "present_state": _state(present),
                "confidence": result.get("confidence"),
            },
        )

    if (
        any_tidal
        and coast_m is None
        and _is_num(coast_wide_m)
        and float(coast_wide_m) <= 15000.0
    ):
        emit(
            "SEA.TIDAL_WIDE",
            req=["REQ-0001"],
            detail={"tidal_evidence": "tidal" in kinds},
        )

    if (
        not water
        and not sea_polygons
        and coast_m is None
        and coast_wide_m is None
        and wc_share is None
        and gsw_share is None
    ):
        emit(
            "SEA.NODATA",
            req=["REQ-0001"],
            detail={
                "present_state": _state(present),
                "confidence": result.get("confidence"),
            },
        )

    texts = [_texts(w) for w in water]
    flat = [t for per_item in texts for t in per_item]
    has_harbour = any("harbour" in t or "harbor" in t for t in flat)
    has_bay = any("bay" in t for t in flat)
    has_lagoon = any("lagoon" in t for t in flat)
    has_estuary = any("estuary" in t for t in flat)

    if has_harbour and has_bay:
        emit("SEA.PRIORITY", req=["REQ-0002"], detail={"kind": result.get("kind")})
    if has_lagoon and has_bay:
        emit("SEA.PRIORITY_LAGOON", req=["REQ-0002"], detail={"kind": result.get("kind")})
    if has_estuary:
        emit("SEA.ESTUARY", req=["REQ-0002"], detail={"kind": result.get("kind")})

    port_names = []
    for w in water:
        name = str(_get(w, "name") or "").lower()
        if name.startswith("port ") or " port " in name:
            port_names.append(name)
    if port_names:
        emit("SEA.PORT_NAME", req=["REQ-0001"], detail={"kind": result.get("kind")})

    for e in evidence:
        if isinstance(e, dict) and e.get("kind") == "polygon" and e.get("distance_m") is not None:
            emit(
                "SEA.EVIDENCE",
                req=["REQ-0001"],
                detail={
                    "distance_present": True,
                    "source_osm": "OSM" in str(e.get("source") or ""),
                },
            )
            break

    if "coastline" in kinds:
        emit(
            "SEA.COAST",
            req=["REQ-0001"],
            detail={
                "present_state": _state(present),
                "confidence": result.get("confidence"),
                "deprecated": bool(result.get("deprecated_sea_in_ring")),
            },
        )


def prove_payload_polygons(args, result):
    if not isinstance(result, list):
        return
    payload = args.get("payload") or {}
    elements = payload.get("elements") or []
    if not isinstance(elements, list):
        return

    for element in elements:
        if not isinstance(element, dict):
            continue
        tags = element.get("tags") or {}
        if not isinstance(tags, dict):
            continue

        if tags.get("water") == "lagoon" and tags.get("natural") != "bay":
            name = tags.get("name")
            included = False
            for item in result:
                if not isinstance(item, dict):
                    continue
                if (name is None or item.get("name") == name) and item.get("kind") == "lagoon":
                    included = True
                    break
            emit(
                "SEA.LAGOON",
                req=["REQ-0003"],
                detail={"included": included},
            )

        if element.get("type") == "node" and tags.get("place") in {"sea", "ocean"}:
            name = tags.get("name")
            distance_present = False
            for item in result:
                if not isinstance(item, dict):
                    continue
                if name is not None and item.get("name") != name:
                    continue
                if _is_num(item.get("distance_m")):
                    distance_present = True
                    break
            emit(
                "SEA.NODE_DIST",
                req=["REQ-0003"],
                detail={"distance_present": distance_present},
            )


def prove_conflict_warning(args, result):
    if isinstance(result, str) and result:
        emit(
            "SEA.CONFLICT",
            req=["REQ-0004"],
            detail={"starts": result.startswith("sea_conflict")},
        )


def prove_pack_prune(args, result):
    value = args.get("value")
    if not isinstance(value, dict):
        return

    sea = value.get("sea")
    if (
        isinstance(sea, dict)
        and "present" in sea
        and sea.get("present") is None
    ):
        kept = False
        if isinstance(result, dict):
            out_sea = result.get("sea")
            kept = isinstance(out_sea, dict) and "present" in out_sea
        emit(
            "PACK.SEA_PRUNE",
            req=["REQ-0005"],
            detail={"present_kept": kept},
        )

    mouth = value.get("water_mouth")
    if (
        isinstance(mouth, dict)
        and "width_m" in mouth
        and mouth.get("width_m") is None
    ):
        kept = False
        if isinstance(result, dict):
            out_mouth = result.get("water_mouth")
            kept = isinstance(out_mouth, dict) and "width_m" in out_mouth
        emit(
            "PACK.NULL_WIDTH",
            req=["REQ-0005"],
            detail={"width_kept": kept},
        )


def prove_pack_dump(args, result):
    payload = args.get("payload")
    if not isinstance(payload, dict):
        return

    algo = payload.get("algo")
    if isinstance(algo, dict):
        emit(
            "PACK.ALGO",
            req=["REQ-0006"],
            detail={"has_sea_version": "sea" in algo},
        )

    sea = payload.get("sea")
    if isinstance(sea, dict):
        has_present = "present" in sea
        present_state = _state(sea.get("present")) if has_present else "missing"
        emit(
            "PACK.SEA_FINAL",
            req=["REQ-0005"],
            detail={
                "has_present": has_present,
                "present_state": present_state,
            },
        )


def prove_strip_area_fields(args, result):
    props = args.get("props")
    if not isinstance(props, dict) or props.get("geom") != "area":
        return
    if not isinstance(result, dict):
        return
    emit(
        "AREA.STRIP",
        req=["REQ-0007"],
        detail={
            "length_present": "length_2km_m" in result,
            "same_reason_present": "same_mountain_reason" in result,
        },
    )


def prove_trim_water(args, result):
    objects = args.get("objects") or []
    if not isinstance(objects, list) or not isinstance(result, list):
        return

    zero_objects = []
    for obj in objects:
        nearest = _get(obj, "nearest_m", None)
        if _is_num(nearest) and float(nearest) == 0.0:
            zero_objects.append(obj)

    if not zero_objects:
        return

    kept = False
    for obj in zero_objects:
        oid = _get(obj, "id", None)
        for out in result:
            if out is obj:
                kept = True
                break
            if oid is not None and _get(out, "id", None) == oid:
                kept = True
                break
        if kept:
            break

    emit(
        "WATER.TRIM_ZERO",
        req=["REQ-0008"],
        detail={"kept": kept},
    )


def prove_model_facing(args, result):
    measured = args.get("measured") or {}
    sectors = measured.get("sectors") or []
    best_mountain = None
    best_value = None

    if isinstance(sectors, list):
        for sector in sectors:
            if not isinstance(sector, dict):
                continue
            rings = sector.get("rings") or []
            if not isinstance(rings, list) or len(rings) < 3:
                continue
            ring = rings[2] or {}
            if not isinstance(ring, dict):
                continue
            value = ring.get("max_rel_elev_m")
            if not _is_num(value):
                continue
            if best_value is None or float(value) > float(best_value):
                best_value = value
                best_mountain = sector.get("mountain")

    facing = None
    why = ""
    if isinstance(result, (tuple, list)):
        if len(result) >= 1:
            facing = result[0]
        if len(result) >= 2:
            why = str(result[1] or "")

    if best_mountain is not None:
        emit(
            "CLI.MODEL",
            req=["REQ-0009"],
            detail={
                "mountain": best_mountain,
                "facing": None if facing is None else float(facing),
            },
        )
    else:
        emit(
            "CLI.MODEL_EMPTY",
            req=["REQ-0009"],
            detail={
                "facing_is_null": facing is None,
                "reason_mentions": ("не определена" in why) or ("пуст" in why),
            },
        )


def prove_load_osm(args, result):
    if not isinstance(result, dict):
        return
    elements = result.get("elements")
    emit(
        "OSM.LOAD",
        req=["REQ-0010"],
        detail={
            "has_elements": isinstance(elements, list) and len(elements) > 0,
        },
    )


PROVE = {
    "geosite.sea:detect": prove_sea_detect,
    "geosite.sea:payload_polygons": prove_payload_polygons,
    "geosite.sea:conflict_warning": prove_conflict_warning,
    "geosite.pack:_prune": prove_pack_prune,
    "geosite.pack:_dump_pack": prove_pack_dump,
    "geosite.pack:_strip_area_fields": prove_strip_area_fields,
    "geosite.pack:trim_water": prove_trim_water,
    "geosite.cli:_model_facing": prove_model_facing,
    "geosite.cli:_load_osm_file": prove_load_osm,
}
<<<FILE test_scenario.py
from __future__ import annotations

import numpy as np
from affine import Affine

from geosite import cli, geo, pack, sea, terrain
from geosite.dem import DemGrid
from geosite.water import WaterMetrics
from geosite.water_pack import to_objects


def test_sea_detection_edges():
    # OSM-полигон без подтверждения берегом/снимком
    sea.detect(
        water=[{
            "kind": "sea",
            "name": "Test Bay",
            "nearest_m": 500.0,
            "area_m2": 1_000_000.0,
            "tags": {"natural": "bay"},
        }],
        coast_m=None,
    )

    # Приливная вода: берег известен только в расширенном круге 15 км
    sea.detect(
        water=[{
            "kind": "river",
            "name": "Tidal Test",
            "nearest_m": 400.0,
            "tidal": True,
        }],
        coast_m=None,
        coast_wide_m=12000.0,
    )

    # Ни OSM, ни снимка
    sea.detect(water=[], coast_m=None)

    # lagoon + bay: проверить старшинство видов
    sea.detect(
        water=[
            {
                "kind": "sea",
                "name": "Test Lagoon",
                "nearest_m": 500.0,
                "tags": {"water": "lagoon"},
            },
            {
                "kind": "sea",
                "name": "Test Bay Two",
                "nearest_m": 600.0,
                "tags": {"natural": "bay"},
            },
        ],
        coast_m=None,
        wc_share=0.5,
    )

    # estuary
    sea.detect(
        water=[{
            "kind": "sea",
            "name": "Test Estuary",
            "nearest_m": 500.0,
            "tags": {"water": "estuary"},
        }],
        coast_m=None,
        wc_share=0.5,
    )


def test_payload_polygon_edges():
    lagoon_payload = {
        "elements": [{
            "type": "way",
            "id": 10,
            "center": {"lat": 51.5, "lon": -0.1},
            "tags": {"water": "lagoon", "name": "Test Lagoon"},
        }]
    }
    sea.payload_polygons(lagoon_payload, 51.5138, -0.0984, 8.0)

    node_payload = {
        "elements": [{
            "type": "node",
            "id": 11,
            "lat": 51.51,
            "lon": -0.1,
            "tags": {"place": "ocean", "name": "Test Ocean"},
        }]
    }
    sea.payload_polygons(node_payload, 51.5138, -0.0984, 8.0)


def test_pack_helpers_edges():
    pack._prune({
        "sea": {"present": None, "confidence": "low", "note": "unknown"},
        "water_mouth": {
            "width_m": None,
            "width_capped": True,
            "closure_reason": "flat_valley",
        },
    })

    pack._strip_area_fields({
        "geom": "area",
        "length_2km_m": 123.4,
        "same_mountain_reason": "short",
        "in_mountain": "子",
        "out_mountain": "午",
    })

    metric = WaterMetrics(
        id="osm-zero-river",
        name="Zero River",
        kind="river",
        order=None,
        nearest_m=0.0,
        in_mountain="坤",
        out_mountain="辰",
        bend="outer",
        bend_kind="bend",
        curvature_radius_m=2000.0,
        straight_at_site=False,
        confluences=[],
        water_mouth={
            "mountain": "乙",
            "closure_index": 0.01,
            "closure_reason": None,
            "closure_confidence": "low",
            "enclosure": 0.01,
            "width_m": 4850.0,
            "left_hill_m": 5.7,
            "right_hill_m": 44.5,
            "width_capped": True,
            "capped_sides": 1,
            "_x": 0.0,
            "_y": 0.0,
        },
        outflow_visible=True,
        flow_osm_dir="downstream_toward_end",
        flow_dem_dir="downstream_toward_end",
        flow_chosen="downstream_toward_end",
        flow_rule=2,
        flow_confidence="medium",
        flow_agree=True,
        flow_ways_share=0.5,
        dem_slope_m_per_km=-0.083,
        dem_slope_snr=0.39,
        dem_reason=None,
        tidal=True,
        tidal_source="osm_tag",
        source="osm",
        loop=None,
        between_branches=False,
        crossings_2km=2,
        crossing_angle_deg=90.0,
    )
    objects = to_objects([metric])
    pack.trim_water(objects)


def test_model_facing_empty_edges():
    sectors = []
    for mountain in geo.MOUNTAINS:
        sectors.append({
            "mountain": mountain,
            "rings": [
                {"max_rel_elev_m": None},
                {"max_rel_elev_m": None},
                {"max_rel_elev_m": None, "void_share": 1.0},
            ],
        })
    cli._model_facing({"sectors": sectors})


def test_build_pack_unknown_sea(tmp_path):
    epsg = 32630
    n, res = 101, 100.0
    data = np.zeros((n, n), dtype="float32")
    g = DemGrid(data, Affine(res, 0, 0, 0, -res, n * res), f"EPSG:{epsg}", res)
    frame = terrain.polar_frame(g, 5000, 5000)
    measured = {
        "elev_m": 0.0,
        "elev_meso_m": 0.0,
        "sectors": [
            {"mountain": s.name, "rings": s.rings}
            for s in terrain.mountain_sectors(g, frame, 0.0)
        ],
        "grid_macro": g,
        "x0": 5000,
        "y0": 5000,
        "point": {
            "slope_deg": 0.0,
            "aspect_deg": 0.0,
            "shape": "плоско / уступ",
            "elev_m": 0.0,
        },
        "four_spirits": {
            "back": {"rel_elev_m": 0.0, "dist_km": 1.0, "continuity": 0.0},
            "front": {"rel_elev_m": 0.0, "dist_km": 1.0, "continuity": 0.0},
            "left": {"rel_elev_m": 0.0, "dist_km": 1.0, "continuity": 0.0},
            "right": {"rel_elev_m": 0.0, "dist_km": 1.0, "continuity": 0.0},
            "left_vs_right": 0.0,
        },
        "dragon_vein": {
            "to_peak": None,
            "length_km": 0.0,
            "drop_m": 0.0,
            "bends": 0,
            "saddles": 0,
            "alive": False,
        },
        "sea": {
            "present": None,
            "confidence": "low",
            "note": "unknown",
        },
    }
    pack.build_pack(
        query={
            "input": "test",
            "kind": "point",
            "resolved_by": "test",
            "alternatives": [],
        },
        site={
            "lat": 0.0,
            "lon": 0.0,
            "elev_m": 0.0,
            "precision": "point",
            "utm_epsg": epsg,
        },
        orientation={
            "facing_true_deg": 180.0,
            "declination_deg": None,
            "facing_mag_deg": None,
            "facing_mountain": "午",
            "sitting_mountain": "子",
            "source": "user_compass",
            "confidence": "high",
            "near_boundary": False,
        },
        chart_year={"value": 2026, "source": "current_year"},
        measured=measured,
        warnings=["test"],
        notes=[],
        dem_resolution_m=100.0,
        out_dir=tmp_path,
    )
<<<FILE bugs.json
{
  "REQ-0001#C1": "sea.detect отбрасывает OSM-полигон bay/harbour без дополнительного подтверждения (берег/прилив/снимок) и возвращает present=false, хотя docs/calc/sea.md и docstring требуют present=true уже при наличии OSM-признака polygon.",
  "REQ-0001#C5": "Приливный признак проверяется только по coast_m, coast_wide_m игнорируется; при береге в 9–15 км (известном только как coastline_wide) tidal-evidence не создаётся, хотя правило говорит о береге в пределах 15 км.",
  "REQ-0002#C1": "KIND_PRIORITY ставит bay раньше harbour, поэтому при одновременных harbour и bay выбирается bay; документация задаёт старшинство harbour → lagoon → bay → estuary → ocean.",
  "REQ-0002#C2": "KIND_PRIORITY ставит bay раньше lagoon, поэтому при одновременных lagoon и bay выбирается bay, а не lagoon.",
  "REQ-0002#C3": "_polygon_kind не распознаёт тег water=estuary и возвращает None, из-за чего вид падает в ocean вместо estuary.",
  "REQ-0003#C1": "payload_polygons явно отбрасывает water=lagoon без natural=bay (и _query его не запрашивает), хотя таблица признаков моря перечисляет water=bay|lagoon|harbour.",
  "REQ-0003#C2": "payload_polygons берёт координаты только из поля center; у node place=sea|ocean координаты лежат в lat/lon, поэтому distance_m остаётся None.",
  "REQ-0005#C1": "_prune удаляет sea.present со значением null, потому что ключа present нет в KEEP_NULL; в итоговом пакете неизвестное море теряет обязательный ответ present:null.",
  "REQ-0005#C2": "_prune удаляет water_mouth.width_m со значением null, потому что ключа width_m нет в KEEP_NULL; явный null при упоре замера в предел не сохраняется.",
  "REQ-0006#C1": "ALGO в pack.py не включает sea.ALGO_VERSION, хотя поля и числа модуля sea присутствуют в пакете; это нарушает I-11.",
  "REQ-0007#C1": "_strip_area_fields/AREA_DROP не удаляет length_2km_m у объекта geom=area, хотя length_2km_m — речное поле.",
  "REQ-0007#C2": "_strip_area_fields/AREA_DROP не удаляет same_mountain_reason у объекта geom=area, хотя причина совпадения входа и выхода относится только к руслу и не применима к контуру водоёма.",
  "REQ-0008#C1": "trim_water вычисляет nearest = item.nearest_m or 1e9, поэтому nearest_m=0.0 превращается в 1e9 и водоток, проходящий через саму точку, выбрасывается из пакета."
}
>>>
