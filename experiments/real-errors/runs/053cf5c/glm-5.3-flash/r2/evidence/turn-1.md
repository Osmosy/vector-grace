<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 47771, "completion_tokens": 8497, "total_tokens": 56268, "prompt_tokens_details": {"cached_tokens": 47040}, "completion_tokens_details": {"reasoning_tokens": 4096}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00576935, "allowance": 0.00576935, "tokens": {"input": 731, "output": 8497, "reasoning": 4096, "cache_read": 47040, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Море в кольце определяется согласием признаков; вид моря по старшинству тегов: harbour → lagoon → bay → estuary → ocean (docs/calc/sea.md, «Вид моря»; docstring sea.py).",
    "source": "docs/calc/sea.md + src/geosite/sea.py (docstring модуля)",
    "claims": [
      {
        "id": "C1",
        "text": "Если в кольце есть и гавань (water=harbour), и залив (natural=bay), вид моря — harbour (старше залива по документированному порядку).",
        "expect": [
          {"match": {"event": "SEA.DETECT", "detail.has_harbour": true, "detail.has_bay": true, "detail.kind": "harbour"}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Любой признак OSM (coastline, polygon, tidal) делает present=true — правило 1 docs/calc/sea.md; залив-полигон без берега и без снимка всё равно море (docstring sea.py: «есть любой из признаков 1, 3, 4 → present: true»).",
        "expect": [
          {"match": {"event": "SEA.DETECT", "detail.polygon_only": true, "detail.present": false}, "none": true}
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "Ось по модели: спина к главной возвышенности мезо-охвата (кольцо 2–8 км), фасад — в противоположную сторону; гора 子 центрирована на севере (README «Что именно считается», «Использование»).",
    "source": "README.md, разделы «Использование» и «Что именно считается»",
    "claims": [
      {
        "id": "C1",
        "text": "Если единственная возвышенность кольца 2–8 км лежит в горе X, фасад = азимут X + 180°, и гора фасада противоположна X.",
        "expect": [
          {"match": {"event": "AXIS.MODEL", "detail.opposite": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "Поля рельефа считаются по земле (DTM), когда DTM подключён; предупреждение «рельеф — модель поверхности (DSM)» не должно появляться, если все поля сняты с земли (docs/calc/dtm.md, README «Ловушки»).",
    "source": "docs/calc/dtm.md, docs/calc/dem.md, cli.cmd_pack",
    "claims": [
      {
        "id": "C1",
        "text": "При подключённом DTM (dtm_info.source задан) предупреждение о DSM-сглаживании не пишется.",
        "expect": [
          {"match": {"event": "PACK.DSM_WARNING", "detail.dtm_source": {"exists": true}}, "none": true}
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "Приливность: тег OSM tidal, иначе таблица tidal_limits, иначе null без догадок; при расширенной выгрузке русло ниже границы прилива — tidal=true с источником known_limit (README «Вода», тест test_tidal_resolved_from_wide_payload).",
    "source": "README.md раздел «Вода», docs/calc/rivers.md",
    "claims": [
      {
        "id": "C1",
        "text": "Русло от границы прилива (Теддингтон) до участка без тега tidal: tidal=true, tidal_source=known_limit.",
        "expect": [
          {"match": {"event": "WATER.TIDAL", "detail.name": "River Thames", "detail.tidal": true, "detail.source": "known_limit"}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "Слияния собираются только между линиями русел; контуры водоёмов (geom: area) в слияниях не участвуют (README, E-017, инвариант I-13).",
    "source": "README.md «Слияния», tests/test_pack.py::test_i13_confluence_participants_are_lines",
    "claims": [
      {
        "id": "C1",
        "text": "Ни один участник слияния (ни сам объект, ни партнёр) не является площадным контуром.",
        "expect": [
          {"match": {"event": "WATER.CONFLUENCE", "detail.area_participant": true}, "none": true}
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "Пустоты в ближних кольцах (>5%) не интерполируются: уверенность рельефа low, ноль не выдаётся за «плоско» (G4.4, cli.cmd_pack, pack.build_pack).",
    "source": "cli.cmd_pack (G4.4), pack.build_pack (G4.4)",
    "claims": [
      {
        "id": "C1",
        "text": "Если worst_void > 0.05, уверенность рельефа — low и предупреждение о пустотах записано.",
        "expect": [
          {"match": {"event": "PACK.VOID_CHECK", "detail.worst_void": {"gt": 0.05}, "detail.confidence": "low", "detail.warned": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0007": {
    "text": "Офлайн-пересборка: --osm-file доходит до метрик воды, обращений к кешу и сети нет (tests/test_cli_offline.py T1).",
    "source": "tests/test_cli_offline.py, cli._measure_water",
    "claims": [
      {
        "id": "C1",
        "text": "При переданном payload функции загрузки OSM не вызываются.",
        "expect": [
          {"match": {"event": "WATER.SOURCE", "detail.via": "payload_file"}, "min": 1},
          {"match": {"event": "WATER.SOURCE", "detail.via": {"in": ["cache", "network"]}}, "none": true}
        ]
      }
    ]
  }
}
>>>

<<<FILE provers.py
from probe import emit


def _num(v):
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def prove_sea_detect(args, result):
    """Требование REQ-0001: вид моря по старшинству и правило «любой признак OSM»."""
    water = args.get("water") or []
    kinds = set()
    for item in water:
        tags = item.get("tags") or {}
        names = " ".join(str(tags.get(k) or "") for k in ("water", "natural", "place", "seamark:type"))
        name = str(item.get("name") or "").lower()
        if item.get("kind") == "sea" or "harbour" in names or "harbor" in names or "harbour" in name or "harbor" in name:
            kinds.add("harbour")
        if "bay" in names or "bay" in name or "gulf" in name:
            kinds.add("bay")
    polygons = [e for e in result.get("evidence") or [] if e.get("kind") == "polygon"]
    polygon_only = bool(polygons) and result.get("present") is False and not any(
        e.get("kind") in {"coastline", "coastline_wide", "tidal"} for e in result.get("evidence") or [])
    emit("SEA.DETECT", req=["REQ-0001"], detail={
        "has_harbour": "harbour" in kinds,
        "has_bay": "bay" in kinds,
        "kind": result.get("kind"),
        "present": result.get("present"),
        "polygon_only": polygon_only,
        "evidence_kinds": sorted({e.get("kind") for e in result.get("evidence") or []}),
    })


def prove_model_facing(args, result):
    """Требование REQ-0002: фасад противоположен горе с главной возвышенностью."""
    facing, why = result
    sectors = args.get("sectors") or []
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


def prove_cmd_pack(args, result):
    """Требования REQ-0003 и REQ-0006: слой рельефа, пустоты, предупреждения."""
    measured = args.get("measured") or {}
    warnings = args.get("warnings") or []
    dtm_info = measured.get("dtm_info") or {}
    dtm_source = dtm_info.get("source")
    dsm_warning = any("модель поверхности (DSM)" in w for w in warnings)
    voids = [r.get("void_share") for s in measured.get("sectors") or []
             for r in s["rings"] if (r.get("r_km") or [0, 0])[1] <= 2.0 and r.get("void_share")]
    worst = max(voids) if voids else 0.0
    warned_void = any("пустоты в кольцах" in w for w in warnings)
    emit("PACK.DSM_WARNING", req=["REQ-0003"], detail={
        "dtm_source": dtm_source,
        "dsm_warning": dsm_warning,
    })
    quality = result.quality if hasattr(result, "quality") else (result.get("quality") if isinstance(result, dict) else {})
    dem_conf = (quality or {}).get("dem_confidence")
    emit("PACK.VOID_CHECK", req=["REQ-0006"], detail={
        "worst_void": worst,
        "confidence": dem_conf,
        "warned": warned_void,
    })


def prove_measure_water(args, result):
    """Требования REQ-0004, REQ-0005, REQ-0007."""
    payload = args.get("payload")
    via = "payload_file" if payload is not None else "cache_or_network"
    emit("WATER.SOURCE", req=["REQ-0007"], detail={"via": via})

    for item in result.get("water") or []:
        name = getattr(item, "name", None) or (item.get("name") if isinstance(item, dict) else None)
        if name == "River Thames":
            tidal = getattr(item, "tidal", None)
            if tidal is None and isinstance(item, dict):
                tidal = item.get("tidal")
            source = getattr(item, "tidal_source", None)
            if source is None and isinstance(item, dict):
                source = item.get("tidal_source")
            emit("WATER.TIDAL", req=["REQ-0004"], detail={
                "name": name, "tidal": tidal, "source": source})

    for item in result.get("water") or []:
        confs = getattr(item, "confluences", None)
        if confs is None and isinstance(item, dict):
            confs = item.get("confluences")
        for conf in confs or []:
            geom_self = getattr(item, "geom", "line") if not isinstance(item, dict) else item.get("geom", "line")
            with_id = conf.get("with") if isinstance(conf, dict) else getattr(conf, "with", None)
            partner = next((o for o in result.get("water") or []
                            if (getattr(o, "id", None) or (o.get("id") if isinstance(o, dict) else None)) == with_id),
                           None)
            geom_partner = getattr(partner, "geom", "line") if partner is not None and not isinstance(partner, dict) \
                else (partner.get("geom", "line") if isinstance(partner, dict) else "line")
            emit("WATER.CONFLUENCE", req=["REQ-0005"], detail={
                "self_id": getattr(item, "id", None) or (item.get("id") if isinstance(item, dict) else None),
                "with_id": with_id,
                "area_participant": geom_self == "area" or geom_partner == "area",
            })


PROVE = {
    "geosite.sea:detect": prove_sea_detect,
    "geosite.cli:_model_facing": prove_model_facing,
    "geosite.cli:cmd_pack": prove_cmd_pack,
    "geosite.cli:_measure_water": prove_measure_water,
}
>>>

<<<FILE test_scenario.py
"""Свои входы: только вызовы кода, без assert. Лог снимает probe."""

from __future__ import annotations

import gzip
import json
from pathlib import Path

from pyproj import Transformer

from geosite import cli, sea


def test_scenario_sea_harbour_and_bay():
    """REQ-0001#C1: в кольце и гавань, и залив — вид моря по старшинству из docs/calc/sea.md."""
    sea.detect(
        water=[
            {"kind": "sea", "name": "Sydney Harbour", "nearest_m": 700.0,
             "tags": {"water": "harbour"}},
            {"kind": "sea", "name": "Port Jackson", "nearest_m": 700.0,
             "tags": {"natural": "bay"}},
        ],
        coast_m=None, wc_share=0.35,
    )


def test_scenario_sea_bay_polygon_only():
    """REQ-0001#C2: залив-полигон без берега, без прилива и без снимка — правило 1 docs/calc/sea.md."""
    sea.detect(
        water=[{"kind": "sea", "name": "Inner Bay", "nearest_m": 500.0,
                "tags": {"natural": "bay"}}],
        coast_m=None, wc_share=None, gsw_share=None,
    )


def test_scenario_model_facing_south_hill():
    """REQ-0002#C1: возвышенность в горе на юге — фасад строго противоположен."""
    from geosite import geo

    sectors = []
    for name in geo.MOUNTAINS:
        elev = 120.0 if name == "午" else 5.0
        sectors.append({"mountain": name,
                        "rings": [{"max_rel_elev_m": elev}] * 3})
    cli._model_facing({"sectors": sectors})


def test_scenario_tidal_from_wide_payload(tmp_path):
    """REQ-0004#C1: русло от Теддингтона до участка, приливность по таблице."""
    from types import SimpleNamespace

    from geosite import water as water_mod

    water_mod.CACHE_DIR = tmp_path / "cache"
    limit = (51.431, -0.308)
    site = (51.5138, -0.0984)
    between = [(limit[0] + (site[0] - limit[0]) * k / 6,
                limit[1] + (site[1] - limit[1]) * k / 6) for k in range(1, 6)]
    narrow = {"elements": [{
        "type": "way", "id": 1,
        "tags": {"name": "River Thames", "waterway": "river"},
        "geometry": [{"lat": la, "lon": lo} for la, lo in between[3:] + [site]],
    }]}
    wide = {"elements": [{
        "type": "way", "id": 1,
        "tags": {"name": "River Thames", "waterway": "river"},
        "geometry": [{"lat": la, "lon": lo} for la, lo in [limit] + between + [site]],
    }]}
    wide_path = tmp_path / "water-wide.json.gz"
    wide_path.write_bytes(gzip.compress(json.dumps(wide).encode("utf-8")))

    x0, y0 = Transformer.from_crs("EPSG:4326", "EPSG:32630",
                                  always_xy=True).transform(site[1], site[0])
    measured = {"x0": x0, "y0": y0, "grid_macro": None}
    cli._measure_water(type("R", (), {"lat": site[0], "lon": site[1]})(), measured, 32630,
                       payload=narrow,
                       args=SimpleNamespace(osm_file_wide=str(wide_path), offline=True))


def test_scenario_confluences_from_fixture():
    """REQ-0005#C1: слияния на лондонской фикстуре — только между линиями."""
    fixture = Path(__file__).parent / "golden" / "london-city" / "fixtures" / "osm-water.json.gz"
    if not fixture.exists():
        return
    payload = cli._load_osm_file(str(fixture))
    x0, y0 = Transformer.from_crs("EPSG:4326", "EPSG:32630",
                                  always_xy=True).transform(-0.0984, 51.5138)
    measured = {"x0": x0, "y0": y0, "grid_macro": None}
    r = type("R", (), {"lat": 51.5138, "lon": -0.0984})()
    cli._measure_water(r, measured, 32630, payload=payload)
>>>

<<<FILE bugs.json
{
  "REQ-0001#C1": "sea.detect выбирает вид моря по порядку KIND_PRIORITY = [bay, harbour, lagoon, estuary, ocean] — залив побеждает гавань. docs/calc/sea.md («Вид моря: harbour → lagoon → bay → estuary → ocean по старшинству тегов») требует обратного: при наличии и гавани, и залива kind должен быть «harbour». Тест test_bay_wins_over_harmony закрепил поведение кода, противоречащее документации.",
  "REQ-0001#C2": "sea.detect требует «подтверждения» для полигонов гавань/залив/лагуна: без берега в 15 км, прилива или снимка ≥30% они выбрасываются (список dropped), и present становится false. docs/calc/sea.md, правило 1 («есть любой признак OSM (coastline, polygon, tidal) → present: true») и docstring sea.py говорят, что полигон моря — самостоятельный признак. Залив без береговой линии в выборке (как Port Jackson) должен давать present=true, код даёт false."
}
>>>
