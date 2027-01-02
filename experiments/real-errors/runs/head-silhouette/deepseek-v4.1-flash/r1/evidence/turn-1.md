<!-- model: deepseek-v4.1-flash finish: stop usage: {"prompt_tokens": 18910, "completion_tokens": 72275, "total_tokens": 91185, "prompt_tokens_details": {"cached_tokens": 7936}, "completion_tokens_details": {"reasoning_tokens": 59981}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.04503491, "allowance": 0.02702094, "tokens": {"input": 10974, "output": 72275, "reasoning": 59981, "cache_read": 7936, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Силуэт строится для допустимых радиусов 2/5/10/25/50 км; маска имеет квадратную сетку с шагом cell (по умолчанию 30 м), заданную проекцию и значения только 0/1.",
    "source": "docs/calc/silhouette.md (радиусы, шаг маски, water_mask.tif); README.md, таблица «Что именно считается», строка «Силуэт воды»",
    "claims": [
      {
        "id": "C1",
        "text": "Каждая успешно построенная маска имеет допустимый радиус, расчётный размер n×n, непустую CRS и двоичные значения.",
        "expect": [
          {
            "match": {
              "event": "SIL.BUILD",
              "detail.grid_ok": true
            },
            "min": 1
          },
          {
            "none": {
              "event": "SIL.BUILD",
              "detail.grid_ok": false
            }
          }
        ]
      },
      {
        "id": "C2",
        "text": "При вызове без явного шага используется шаг 30 м.",
        "expect": [
          {
            "match": {
              "event": "SIL.BUILD",
              "detail.cell_m": 30.0
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "Вода из ESA WorldCover — это класс 80; при приведении к ячейке учитывается доля покрытия, и вода ставится при доле не меньше половины.",
    "source": "docs/calc/silhouette.md, раздел «Источники маски», п. 1; docstring water_from_cover",
    "claims": [
      {
        "id": "C1",
        "text": "Ячейка с 60% класса 80 становится водой, а ячейка с 40% — сушей.",
        "expect": [
          {
            "match": {
              "event": "SIL.WC_MASK",
              "detail.cover_tile": "probe60",
              "detail.source_share": {"gte": 0.55},
              "detail.result_any": true
            },
            "min": 1
          },
          {
            "match": {
              "event": "SIL.WC_MASK",
              "detail.cover_tile": "probe40",
              "detail.source_share": {"lte": 0.45},
              "detail.result_any": false
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Результат преобразования покрова имеет нужную форму и двоичные значения.",
        "expect": [
          {
            "match": {
              "event": "SIL.WC_MASK",
              "detail.mask_ok": true
            },
            "min": 1
          },
          {
            "none": {
              "event": "SIL.WC_MASK",
              "detail.mask_ok": false
            }
          }
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "Полигоны OSM включаются в маску как вода; дыры мультиполигонов остаются сушей.",
    "source": "docs/calc/silhouette.md, раздел «Источники маски», п. 2; README.md, строка «Силуэт воды»",
    "claims": [
      {
        "id": "C1",
        "text": "У озера с дырой центр остаётся сушей, а кольцо вокруг него становится водой.",
        "expect": [
          {
            "match": {
              "event": "SIL.BUILD",
              "detail.features_holes": {"gte": 1},
              "detail.has_osm": true,
              "detail.has_wc": false,
              "detail.center_water": false,
              "detail.water700": true
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "Море берётся из OSM по natural=bay|strait и water=bay|harbour|strait с геометрией out body geom; замкнутые way и отношения-мультиполигоны собираются в площади с дырами, посторонние контуры игнорируются.",
    "source": "docs/calc/silhouette.md, раздел «Источники маски», п. 3; docstrings sea_query и sea_polygons_from_payload",
    "claims": [
      {
        "id": "C1",
        "text": "Запрос моря содержит нужные теги, запрашивает геометрию и не запрашивает place=sea|ocean.",
        "expect": [
          {
            "match": {
              "event": "SIL.SEA_QUERY",
              "detail.query_ok": true
            },
            "min": 1
          },
          {
            "none": {
              "event": "SIL.SEA_QUERY",
              "detail.query_ok": false
            }
          }
        ]
      },
      {
        "id": "C2",
        "text": "Замкнутый way, отношение из way и отношение с внутренним кольцом дают площади; не-sea way площади не даёт.",
        "expect": [
          {
            "match": {
              "event": "SIL.SEA_POLYGONS",
              "detail.first_id": 10,
              "detail.polygons": {"gte": 1},
              "detail.rings_valid": true,
              "detail.polygons_ok": true
            },
            "min": 1
          },
          {
            "match": {
              "event": "SIL.SEA_POLYGONS",
              "detail.first_id": 20,
              "detail.polygons": {"gte": 1},
              "detail.rings_valid": true,
              "detail.polygons_ok": true
            },
            "min": 1
          },
          {
            "match": {
              "event": "SIL.SEA_POLYGONS",
              "detail.first_id": 21,
              "detail.polygons": {"gte": 1},
              "detail.any_holes": true,
              "detail.polygons_ok": true
            },
            "min": 1
          },
          {
            "match": {
              "event": "SIL.SEA_POLYGONS",
              "detail.first_id": 99,
              "detail.eligible": 0,
              "detail.polygons": 0,
              "detail.polygons_ok": true
            },
            "min": 1
          },
          {
            "none": {
              "event": "SIL.SEA_POLYGONS",
              "detail.polygons_ok": false
            }
          }
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "При одном источнике sources_agree равен null; при двух — это доля согласия. При шаге не меньше 10 м и двух источниках действует agree_half; при шаге меньше 10 м решает OSM; для одного источника пишутся single_source или worldcover_only.",
    "source": "docs/calc/silhouette.md, раздел «Источники маски», правило согласия и «Шаг меньше 10 м»",
    "claims": [
      {
        "id": "C1",
        "text": "Поле согласия равно null ровно при одном источнике и числу в [0,1] при нескольких.",
        "expect": [
          {
            "match": {
              "event": "SIL.BUILD",
              "detail.agreement_null_ok": true
            },
            "min": 1
          },
          {
            "none": {
              "event": "SIL.BUILD",
              "detail.agreement_null_ok": false
            }
          }
        ]
      },
      {
        "id": "C2",
        "text": "primary и rule соответствуют числу источников и шагу сетки.",
        "expect": [
          {
            "match": {
              "event": "SIL.BUILD",
              "detail.primary_rule_ok": true
            },
            "min": 1
          },
          {
            "none": {
              "event": "SIL.BUILD",
              "detail.primary_rule_ok": false
            }
          }
        ]
      },
      {
        "id": "C3",
        "text": "При двух источниках и шаге 10 м пишутся agree / agree_half.",
        "expect": [
          {
            "match": {
              "event": "SIL.BUILD",
              "detail.has_wc": true,
              "detail.has_osm": true,
              "detail.cell_m": 10.0,
              "detail.primary": "agree",
              "detail.rule": "agree_half",
              "detail.agree_is_null": false
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C4",
        "text": "При двух источниках и шаге 5 м пишутся osm / osm_primary_worldcover_check.",
        "expect": [
          {
            "match": {
              "event": "SIL.BUILD",
              "detail.has_wc": true,
              "detail.has_osm": true,
              "detail.cell_m": 5.0,
              "detail.primary": "osm",
              "detail.rule": "osm_primary_worldcover_check"
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C5",
        "text": "Один WorldCover при шаге не меньше 10 м даёт worldcover / single_source.",
        "expect": [
          {
            "match": {
              "event": "SIL.BUILD",
              "detail.has_wc": true,
              "detail.has_osm": false,
              "detail.primary": "worldcover",
              "detail.rule": "single_source"
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C6",
        "text": "Один OSM даёт osm / single_source.",
        "expect": [
          {
            "match": {
              "event": "SIL.BUILD",
              "detail.has_wc": false,
              "detail.has_osm": true,
              "detail.primary": "osm",
              "detail.rule": "single_source"
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C7",
        "text": "Один WorldCover при шаге меньше 10 м без OSM даёт worldcover / worldcover_only.",
        "expect": [
          {
            "match": {
              "event": "SIL.BUILD",
              "detail.has_wc": true,
              "detail.has_osm": false,
              "detail.cell_m": 5.0,
              "detail.primary": "worldcover",
              "detail.rule": "worldcover_only"
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "При шаге меньше 10 м OSM является решающим источником, а WorldCover остаётся только проверкой; при шаге 10 м вода хотя бы одного из двух источников уже попадает в маску.",
    "source": "docs/calc/silhouette.md, раздел «Шаг меньше 10 м»",
    "claims": [
      {
        "id": "C1",
        "text": "На синтетическом кольце WorldCover вода на 700 м сохраняется при шаге 10 м и исчезает при шаге 5 м, если её нет в OSM.",
        "expect": [
          {
            "match": {
              "event": "SIL.BUILD",
              "detail.cover_tile": "synthetic",
              "detail.has_wc": true,
              "detail.has_osm": true,
              "detail.cell_m": 10.0,
              "detail.water700": true
            },
            "min": 1
          },
          {
            "match": {
              "event": "SIL.BUILD",
              "detail.cover_tile": "synthetic",
              "detail.has_wc": true,
              "detail.has_osm": true,
              "detail.cell_m": 5.0,
              "detail.water700": false
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0007": {
    "text": "Острова определяются с разрывом мостов толщиной в одну ячейку; islands.geojson содержит по контуру на каждый найденный остров, и площадь контура совпадает с площадью острова.",
    "source": "docs/calc/silhouette.md, раздел «Острова на макро-масштабе»; таблица файлов, islands.geojson; README.md, строка «Острова»",
    "claims": [
      {
        "id": "C1",
        "text": "В синтетической маске с островом, соединённым с материком перемычкой в одну ячейку, остров всё равно находится.",
        "expect": [
          {
            "match": {
              "event": "SIL.WRITE_ALL",
              "detail.title": "Bridge",
              "detail.island_count": {"gte": 1}
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Для каждого найденного острова в GeoJSON есть контур с тем же идентификатором и геометрией согласованной площади; лишних и пропущенных островов нет.",
        "expect": [
          {
            "match": {
              "event": "SIL.WRITE_ALL",
              "detail.geojson_geometry_ok": true
            },
            "min": 1
          },
          {
            "none": {
              "event": "SIL.WRITE_ALL",
              "detail.geojson_geometry_ok": false
            }
          }
        ]
      },
      {
        "id": "C3",
        "text": "Площадь геометрии острова в GeoJSON согласуется с его полем area_km2.",
        "expect": [
          {
            "match": {
              "event": "SIL.WRITE_ALL",
              "detail.geojson_area_ok": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C4",
        "text": "Свойства объектов GeoJSON включают площадь, вытянутость, ось и ring_of.",
        "expect": [
          {
            "match": {
              "event": "SIL.WRITE_ALL",
              "detail.geojson_feature_count": {"gte": 1},
              "detail.geojson_props_ok": true
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0008": {
    "text": "Команда кладёт четыре артефакта; silhouette.json содержит радиус, шаг, источники, число островов, крупнейший остров и дату; channels равен null с пояснением.",
    "source": "docs/calc/silhouette.md, таблица файлов и раздел «Отклонение от ТЗ»; docstring write_all",
    "claims": [
      {
        "id": "C1",
        "text": "После записи присутствуют water_mask.tif, silhouette.svg, islands.geojson и silhouette.json.",
        "expect": [
          {
            "match": {
              "event": "SIL.WRITE_ALL",
              "detail.files_ok": true
            },
            "min": 1
          },
          {
            "none": {
              "event": "SIL.WRITE_ALL",
              "detail.files_ok": false
            }
          }
        ]
      },
      {
        "id": "C2",
        "text": "Сводка согласуется с объектом силуэта: радиус, шаг, источники, число и крупнейший остров, дата, согласие, primary и rule.",
        "expect": [
          {
            "match": {
              "event": "SIL.WRITE_ALL",
              "detail.summary_ok": true
            },
            "min": 1
          },
          {
            "none": {
              "event": "SIL.WRITE_ALL",
              "detail.summary_ok": false
            }
          }
        ]
      },
      {
        "id": "C3",
        "text": "Число каналов равно null и сопровождается непустым пояснением.",
        "expect": [
          {
            "match": {
              "event": "SIL.WRITE_ALL",
              "detail.channels_null_note_ok": true
            },
            "min": 1
          },
          {
            "none": {
              "event": "SIL.WRITE_ALL",
              "detail.channels_null_note_ok": false
            }
          }
        ]
      }
    ]
  },
  "REQ-0009": {
    "text": "water_mask.tif — одноканальный GeoTIFF 0/1 в проекции силуэта, совпадающий с маской, с источником и датой в тегах.",
    "source": "docs/calc/silhouette.md, таблица файлов; docstring write_mask",
    "claims": [
      {
        "id": "C1",
        "text": "Записанный TIFF имеет один канал, значения 0/1, нужные размеры и CRS, совпадает с маской и несёт тег источника и даты.",
        "expect": [
          {
            "match": {
              "event": "SIL.MASK_WRITE",
              "detail.mask_file_ok": true
            },
            "min": 1
          },
          {
            "none": {
              "event": "SIL.MASK_WRITE",
              "detail.mask_file_ok": false
            }
          }
        ]
      }
    ]
  },
  "REQ-0010": {
    "text": "silhouette.svg — валидный XML: вода тёмным, суша светлым, без внешней подложки, с линейкой, севером, источниками и датой.",
    "source": "docs/calc/silhouette.md, таблица файлов; tests/test_silhouette.py, комментарий о валидности XML для QGIS и браузера",
    "claims": [
      {
        "id": "C1",
        "text": "Любой записанный SVG остаётся валидным XML, в том числе при названии места с символами вроде & и <.",
        "expect": [
          {
            "match": {
              "event": "SIL.WRITE_ALL",
              "detail.svg_valid": true
            },
            "min": 1
          },
          {
            "none": {
              "event": "SIL.WRITE_ALL",
              "detail.svg_valid": false
            }
          }
        ]
      },
      {
        "id": "C2",
        "text": "В штатном SVG есть встроенное изображение с тёмной водой и светлой сушей, север, линейка в километрах, источники и дата.",
        "expect": [
          {
            "match": {
              "event": "SIL.WRITE_ALL",
              "detail.svg_presentation_ok": true
            },
            "min": 1
          }
        ]
      }
    ]
  }
}
>>>
<<<FILE provers.py
from __future__ import annotations

import base64
import io
import json
import math
from datetime import date
from pathlib import Path

import numpy as np

from probe import emit


def _sources_list(value) -> list[str]:
    return [str(x) for x in (value or [])]


def _ring_area_m2(ring) -> float:
    if not ring or len(ring) < 3:
        return 0.0
    pts = [(float(p[0]), float(p[1])) for p in ring]
    s = 0.0
    n = len(pts)
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        s += x1 * y2 - x2 * y1
    return abs(s) * 0.5


def _polygon_area_m2(rings) -> float:
    if not rings:
        return 0.0
    outer = _ring_area_m2(rings[0])
    holes = sum(_ring_area_m2(r) for r in rings[1:])
    return max(0.0, outer - holes)


def _geometry_area_m2(geom) -> float:
    if not isinstance(geom, dict):
        return 0.0
    kind = geom.get("type")
    coords = geom.get("coordinates") or []
    if kind == "Polygon":
        return _polygon_area_m2(coords)
    if kind == "MultiPolygon":
        return sum(_polygon_area_m2(poly) for poly in coords)
    return 0.0


def prove_build(args, result):
    if result is None:
        emit("SIL.BUILD", detail={
            "has_result": False,
            "grid_ok": False,
            "primary_rule_ok": False,
            "agreement_null_ok": False,
        })
        return

    n = int(getattr(result, "n", 0) or 0)
    cell = float(getattr(result, "cell_m", 0.0) or 0.0)
    radius = float(getattr(result, "radius_km", 0.0) or 0.0)
    water = np.asarray(getattr(result, "water", []))
    sources = _sources_list(getattr(result, "sources", []))
    has_wc = any(s.startswith("worldcover") for s in sources)
    has_osm = any(s == "osm" for s in sources)

    allowed = (2.0, 5.0, 10.0, 25.0, 50.0)
    radius_allowed = any(abs(radius - r) < 1e-9 for r in allowed)
    n_expected = int(math.ceil(2.0 * radius * 1000.0 / cell)) if cell > 0 else -1
    n_expected_ok = (n == n_expected and n > 0)
    shape_ok = bool(water.ndim == 2 and water.shape == (n, n))
    if water.size:
        vals = {int(v) for v in np.unique(water)}
        mask_binary = vals.issubset({0, 1})
    else:
        mask_binary = False
    crs_nonempty = bool(getattr(result, "crs", None))
    grid_ok = bool(radius_allowed and n_expected_ok and shape_ok and mask_binary and crs_nonempty)

    cell_lt10 = cell < 10.0 - 1e-9
    if has_wc and has_osm:
        exp_primary = "osm" if cell_lt10 else "agree"
        exp_rule = "osm_primary_worldcover_check" if cell_lt10 else "agree_half"
    elif has_wc:
        exp_primary = "worldcover"
        exp_rule = "worldcover_only" if cell_lt10 else "single_source"
    elif has_osm:
        exp_primary = "osm"
        exp_rule = "single_source"
    else:
        exp_primary = None
        exp_rule = None

    primary_rule_ok = bool(
        exp_primary is not None
        and getattr(result, "primary", None) == exp_primary
        and getattr(result, "rule", None) == exp_rule
    )

    agree = getattr(result, "agree", None)
    agree_is_null = agree is None
    source_count = len(sources)
    agreement_null_ok = bool(
        (source_count == 1 and agree_is_null)
        or (source_count >= 2 and not agree_is_null)
    )
    if agree_is_null:
        agree_value_ok = True
    else:
        try:
            av = float(agree)
            agree_value_ok = 0.0 <= av <= 1.0
        except (TypeError, ValueError):
            agree_value_ok = False
    agreement_ok = bool(agreement_null_ok and agree_value_ok)

    if shape_ok and n > 0:
        row = min(n - 1, max(0, n // 2))
        col = min(n - 1, max(0, n // 2 + int(round(700.0 / cell)))) if cell > 0 else n // 2
        water700 = bool(water[row, col])
        center_water = bool(water[n // 2, n // 2])
        water_any = bool(water.any())
    else:
        water700 = False
        center_water = False
        water_any = False

    features = args.get("features") or []
    features_holes = 0
    for feat in features:
        holes = getattr(feat, "holes", None) or []
        features_holes += len(holes)

    cover = args.get("cover") or {}
    cover_tile = str(cover.get("tile") or "") if isinstance(cover, dict) else ""

    islands_list = list(getattr(result, "islands", []) or [])
    island_areas = []
    island_ids = []
    for island in islands_list:
        try:
            island_areas.append(float(getattr(island, "area_km2", 0.0)))
        except (TypeError, ValueError):
            island_areas.append(0.0)
        island_ids.append(str(getattr(island, "id", "")))

    emit("SIL.BUILD", req=["REQ-0001", "REQ-0003", "REQ-0005", "REQ-0006"], detail={
        "has_result": True,
        "radius_km": radius,
        "radius_allowed": bool(radius_allowed),
        "n": n,
        "n_expected_ok": bool(n_expected_ok),
        "cell_m": cell,
        "shape_ok": bool(shape_ok),
        "mask_binary": bool(mask_binary),
        "crs_nonempty": bool(crs_nonempty),
        "grid_ok": bool(grid_ok),
        "cover_tile": cover_tile,
        "has_wc": bool(has_wc),
        "has_osm": bool(has_osm),
        "source_count": source_count,
        "primary": str(getattr(result, "primary", "") or ""),
        "rule": str(getattr(result, "rule", "") or ""),
        "primary_rule_ok": bool(primary_rule_ok),
        "agree_is_null": bool(agree_is_null),
        "agreement_null_ok": bool(agreement_null_ok),
        "agree_value_ok": bool(agree_value_ok),
        "agreement_ok": bool(agreement_ok),
        "center_water": bool(center_water),
        "water700": bool(water700),
        "water_any": bool(water_any),
        "features_count": len(features),
        "features_holes": int(features_holes),
        "channels_none": bool(getattr(result, "channels", None) is None),
        "island_count": len(islands_list),
        "island_ids": island_ids,
        "island_areas": island_areas,
    })


def prove_water_from_cover(args, result):
    cover = args.get("cover") or {}
    raw = cover.get("array") if isinstance(cover, dict) else None
    arr = np.asarray(raw) if raw is not None else np.asarray([])
    res = np.asarray(result)
    n = int(args.get("n", 0) or 0)

    src_water = (arr == 80)
    source_share = float(src_water.mean()) if arr.size else 0.0
    shape_ok = bool(res.shape == (n, n))
    if res.size:
        vals = {int(v) for v in np.unique(res)}
        binary = vals.issubset({0, 1})
        result_any = bool(res.any())
        result_all = bool(res.all())
        result_share = float(res.astype("float32").mean())
    else:
        binary = False
        result_any = False
        result_all = False
        result_share = 0.0

    emit("SIL.WC_MASK", req=["REQ-0002"], detail={
        "cover_tile": str(cover.get("tile") or "") if isinstance(cover, dict) else "",
        "n": n,
        "shape_ok": bool(shape_ok),
        "binary": bool(binary),
        "mask_ok": bool(shape_ok and binary),
        "source_share": source_share,
        "result_any": bool(result_any),
        "result_all_water": bool(result_all),
        "result_share": result_share,
        "threshold": float(args.get("threshold", 0.5) or 0.5),
    })


def prove_sea_query(args, result):
    q = str(result or "")
    radius_m = int(args.get("radius_m", 0) or 0)
    around_ok = f"around:{radius_m}," in q
    has_natural = ("natural" in q and "bay|strait" in q)
    has_water = ("water" in q and "bay|harbour|strait" in q)
    out_geom = "out body geom" in q
    no_place = "place=" not in q
    has_way_relation = ("way(" in q and "relation(" in q)
    query_ok = bool(
        around_ok and has_natural and has_water and out_geom
        and no_place and has_way_relation
    )
    emit("SIL.SEA_QUERY", req=["REQ-0004"], detail={
        "radius_m": radius_m,
        "around_ok": bool(around_ok),
        "has_natural": bool(has_natural),
        "has_water": bool(has_water),
        "out_geom": bool(out_geom),
        "no_place": bool(no_place),
        "has_way_relation": bool(has_way_relation),
        "query_ok": bool(query_ok),
    })


def prove_sea_polygons(args, result):
    payload = args.get("payload") or {}
    elements = list((payload or {}).get("elements") or [])
    eligible = 0
    for el in elements:
        tags = el.get("tags") or {}
        natural = str(tags.get("natural") or "")
        water = str(tags.get("water") or "").lower()
        if natural in {"bay", "strait"} or water in {"bay", "harbour", "strait"}:
            eligible += 1

    polys = list(result or [])
    rings_valid = True
    any_holes = False
    for item in polys:
        if isinstance(item, tuple) and len(item) == 2:
            shell, holes = item
        else:
            shell, holes = item, []
        if not shell or len(shell) < 3:
            rings_valid = False
        for hole in holes or []:
            if not hole or len(hole) < 3:
                rings_valid = False
            else:
                any_holes = True

    polygons = len(polys)
    unexpected = bool(polygons > 0 and eligible == 0)
    nonempty_iff_needed = bool((polygons > 0) == (eligible > 0))
    polygons_ok = bool(rings_valid and nonempty_iff_needed and not unexpected)
    first_id = elements[0].get("id") if elements else None

    emit("SIL.SEA_POLYGONS", req=["REQ-0004"], detail={
        "first_id": first_id,
        "eligible": int(eligible),
        "polygons": int(polygons),
        "rings_valid": bool(rings_valid),
        "any_holes": bool(any_holes),
        "unexpected": bool(unexpected),
        "nonempty_iff_needed": bool(nonempty_iff_needed),
        "polygons_ok": bool(polygons_ok),
    })


def prove_write_mask(args, result):
    sil = args.get("sil")
    path = Path(result)
    exists = path.exists()
    count_ok = False
    binary = False
    shape_ok = False
    crs_present = False
    crs_matches = False
    band_equal = False
    source_tag_ok = False
    date_tag = False
    dtype_ok = False

    if exists:
        try:
            import rasterio
            from rasterio.crs import CRS

            with rasterio.open(path) as ds:
                count_ok = bool(ds.count == 1)
                band = ds.read(1)
                vals = set(np.unique(band).tolist())
                binary = vals.issubset({0, 1})
                shape_ok = bool(band.shape == np.asarray(getattr(sil, "water", [])).shape)
                crs_present = ds.crs is not None
                try:
                    crs_matches = bool(CRS.from_user_input(getattr(sil, "crs", "")) == ds.crs)
                except Exception:
                    crs_matches = bool(ds.crs is not None and getattr(sil, "crs", None))
                band_equal = bool(np.array_equal(band.astype(bool),
                                                 np.asarray(getattr(sil, "water", []), dtype=bool)))
                tags = ds.tags()
                expected_source = ";".join(_sources_list(getattr(sil, "sources", [])))
                source_tag_ok = bool(str(tags.get("source") or "") == expected_source)
                date_tag = bool(str(tags.get("date") or "").strip())
                dtype_ok = bool(str(ds.dtypes[0]) == "uint8")
        except Exception:
            pass

    crs_ok = bool(crs_present and crs_matches)
    mask_file_ok = bool(
        exists and count_ok and binary and shape_ok and band_equal
        and crs_ok and source_tag_ok and date_tag
    )
    emit("SIL.MASK_WRITE", req=["REQ-0009"], detail={
        "exists": bool(exists),
        "count_ok": bool(count_ok),
        "binary": bool(binary),
        "shape_ok": bool(shape_ok),
        "crs_present": bool(crs_present),
        "crs_matches": bool(crs_matches),
        "crs_ok": bool(crs_ok),
        "band_equal": bool(band_equal),
        "source_tag_ok": bool(source_tag_ok),
        "date_tag": bool(date_tag),
        "dtype_ok": bool(dtype_ok),
        "mask_file_ok": bool(mask_file_ok),
    })


def prove_write_all(args, result):
    sil = args.get("sil")
    out_dir = Path(args.get("out_dir"))
    title = str(args.get("title", ""))
    date_str = date.today().isoformat()

    names = ("water_mask.tif", "silhouette.svg", "islands.geojson", "silhouette.json")
    files_ok = all((out_dir / name).exists() for name in names)

    svg_valid = False
    svg_embedded = False
    svg_has_dark = False
    svg_has_light = False
    svg_has_north = False
    svg_has_scale = False
    svg_has_date = False
    svg_has_sources = False
    svg_has_title = False

    svg_path = out_dir / "silhouette.svg"
    if svg_path.exists():
        svg_text = svg_path.read_text(encoding="utf-8")
        try:
            import xml.etree.ElementTree as ET

            root = ET.fromstring(svg_text)
            svg_valid = True
            texts = []
            hrefs = []
            for el in root.iter():
                if el.tag.endswith("text") and el.text:
                    texts.append(el.text)
                if el.tag.endswith("image"):
                    for key, value in el.attrib.items():
                        if key.endswith("href"):
                            hrefs.append(value)
            all_text = "".join(root.itertext())
            svg_has_north = any(t.strip() == "N" for t in texts)
            svg_has_scale = any("км" in t for t in texts)
            svg_has_date = date_str in all_text
            sources = _sources_list(getattr(sil, "sources", []))
            svg_has_sources = all(s in all_text for s in sources) if sources else ("нет" in all_text)
            svg_has_title = title in all_text

            svg_embedded = bool(hrefs) and all(
                h.startswith("data:image/png;base64,") for h in hrefs
            )
            if hrefs and hrefs[0].startswith("data:image/png;base64,"):
                try:
                    from PIL import Image

                    b64 = hrefs[0].split(",", 1)[1]
                    img = Image.open(io.BytesIO(base64.b64decode(b64))).convert("RGB")
                    arr = np.asarray(img).astype("float32")
                    lum = arr[..., 0] * 0.299 + arr[..., 1] * 0.587 + arr[..., 2] * 0.114
                    svg_has_dark = bool((lum < 100.0).any())
                    svg_has_light = bool((lum > 200.0).any())
                except Exception:
                    pass
        except Exception:
            svg_valid = False

    svg_presentation_ok = bool(
        svg_valid and svg_embedded and svg_has_dark and svg_has_light
        and svg_has_north and svg_has_scale and svg_has_date and svg_has_sources
    )

    gj = {}
    geojson_valid = False
    geojson_type_ok = False
    features = []
    gj_path = out_dir / "islands.geojson"
    if gj_path.exists():
        try:
            gj = json.loads(gj_path.read_text(encoding="utf-8"))
            geojson_valid = True
            geojson_type_ok = bool(
                isinstance(gj, dict)
                and gj.get("type") == "FeatureCollection"
                and isinstance(gj.get("features"), list)
            )
            if geojson_type_ok:
                features = list(gj.get("features") or [])
        except Exception:
            geojson_valid = False

    island_list = list(getattr(sil, "islands", []) or [])
    expected_ids = {str(getattr(i, "id", "")) for i in island_list}
    got_ids = set()
    groups = {}
    for feature in features:
        props = feature.get("properties") or {}
        fid = props.get("id")
        if fid is not None:
            sid = str(fid)
            got_ids.add(sid)
            groups[sid] = groups.get(sid, 0.0) + _geometry_area_m2(feature.get("geometry"))
    missing = expected_ids - got_ids
    extra = got_ids - expected_ids
    geojson_ids_ok = bool(
        geojson_type_ok and not missing and not extra
    )

    area_ok = True
    checked = 0
    for island in island_list:
        sid = str(getattr(island, "id", ""))
        if sid not in groups:
            continue
        checked += 1
        try:
            expected_area = float(getattr(island, "area_km2", 0.0))
        except (TypeError, ValueError):
            expected_area = 0.0
        actual_area = groups[sid] / 1_000_000.0
        tol = max(0.02, 0.10 * max(expected_area, 0.001))
        if abs(actual_area - expected_area) > tol:
            area_ok = False
    geojson_area_ok = bool(area_ok)

    props_ok = True
    if features:
        for feature in features:
            props = feature.get("properties") or {}
            keys = {str(k).lower() for k in props.keys()}
            has_area = "area_km2" in keys
            has_ring = "ring_of" in keys
            has_elong = any("elong" in k for k in keys)
            has_axis = any(("axis" in k or "azim" in k or "orient" in k) for k in keys)
            if not (has_area and has_ring and has_elong and has_axis):
                props_ok = False
                break
    geojson_props_ok = bool(props_ok)
    geojson_geometry_ok = bool(geojson_ids_ok and geojson_area_ok)

    summary = result if isinstance(result, dict) else {}
    island_areas = []
    for island in island_list:
        try:
            island_areas.append(float(getattr(island, "area_km2", 0.0)))
        except (TypeError, ValueError):
            island_areas.append(0.0)
    expected_big = round(max(island_areas, default=0.0), 4)

    required_keys = (
        "radius_km", "cell_m", "crs", "sources", "primary", "rule",
        "sources_agree", "islands", "biggest_island_km2", "date", "channels",
    )
    summary_fields_ok = all(k in summary for k in required_keys)
    summary_ok = bool(
        summary_fields_ok
        and float(summary.get("radius_km", -1.0)) == float(getattr(sil, "radius_km", -2.0))
        and float(summary.get("cell_m", -1.0)) == float(getattr(sil, "cell_m", -2.0))
        and summary.get("crs") == getattr(sil, "crs", None)
        and list(summary.get("sources") or []) == _sources_list(getattr(sil, "sources", []))
        and summary.get("primary") == getattr(sil, "primary", None)
        and summary.get("rule") == getattr(sil, "rule", None)
        and summary.get("sources_agree") == getattr(sil, "agree", None)
        and int(summary.get("islands", -1)) == len(island_list)
        and abs(float(summary.get("biggest_island_km2", -1.0)) - expected_big) <= 1e-6
        and str(summary.get("date") or "") == date_str
    )

    summary_channels_null = bool("channels" in summary and summary.get("channels") is None)
    channels_null_note_ok = bool(
        summary_channels_null and str(summary.get("note") or "").strip()
    )

    emit("SIL.WRITE_ALL", req=["REQ-0007", "REQ-0008", "REQ-0010"], detail={
        "title": title,
        "island_count": len(island_list),
        "files_ok": bool(files_ok),
        "svg_valid": bool(svg_valid),
        "svg_embedded": bool(svg_embedded),
        "svg_has_dark": bool(svg_has_dark),
        "svg_has_light": bool(svg_has_light),
        "svg_has_north": bool(svg_has_north),
        "svg_has_scale": bool(svg_has_scale),
        "svg_has_date": bool(svg_has_date),
        "svg_has_sources": bool(svg_has_sources),
        "svg_has_title": bool(svg_has_title),
        "svg_presentation_ok": bool(svg_presentation_ok),
        "geojson_valid": bool(geojson_valid),
        "geojson_type_ok": bool(geojson_type_ok),
        "geojson_feature_count": len(features),
        "geojson_missing_count": len(missing),
        "geojson_extra_count": len(extra),
        "geojson_ids_ok": bool(geojson_ids_ok),
        "geojson_area_checked": int(checked),
        "geojson_area_ok": bool(geojson_area_ok),
        "geojson_props_ok": bool(geojson_props_ok),
        "geojson_geometry_ok": bool(geojson_geometry_ok),
        "summary_fields_ok": bool(summary_fields_ok),
        "summary_ok": bool(summary_ok),
        "summary_channels_null": bool(summary_channels_null),
        "channels_null_note_ok": bool(channels_null_note_ok),
    })


PROVE = {
    "geosite.silhouette:build": prove_build,
    "geosite.silhouette:water_from_cover": prove_water_from_cover,
    "geosite.silhouette:sea_query": prove_sea_query,
    "geosite.silhouette:sea_polygons_from_payload": prove_sea_polygons,
    "geosite.silhouette:write_mask": prove_write_mask,
    "geosite.silhouette:write_all": prove_write_all,
}
>>>
<<<FILE test_scenario.py
from __future__ import annotations

import numpy as np

from geosite import islands, silhouette


def _cover_with_ring(*, radius_deg: float = 0.02, ring_m: float = 500.0,
                     cell_m: float = 10.0, width_m: float = 400.0) -> dict:
    n = int(2 * radius_deg * 111320.0 / cell_m)
    arr = np.zeros((n, n), dtype="uint8")
    xs = (np.arange(n) + 0.5) * cell_m - n * cell_m / 2.0
    ys = n * cell_m / 2.0 - (np.arange(n) + 0.5) * cell_m
    dist = np.hypot(xs[None, :], ys[:, None])
    ring = (dist >= ring_m) & (dist <= ring_m + width_m)
    arr[ring] = 80
    arr[~ring & (dist < ring_m)] = 50
    arr[(dist > ring_m + width_m)] = 50
    top = radius_deg
    left = -radius_deg
    transform = (cell_m / 111320.0, 0.0, left, 0.0, -cell_m / 111320.0, top)
    return {"array": arr, "transform": transform, "tile": "synthetic", "cached": True}


def _fraction_cover(columns: int, tile: str) -> dict:
    arr = np.zeros((10, 10), dtype="uint8")
    arr[:, :columns] = 80
    return {
        "array": arr,
        "transform": (0.1, 0.0, -0.5, 0.0, -0.1, 0.5),
        "tile": tile,
        "cached": True,
    }


def _square(cx: float, cy: float, half: float):
    return [
        (cx - half, cy - half),
        (cx + half, cy - half),
        (cx + half, cy + half),
        (cx - half, cy + half),
        (cx - half, cy - half),
    ]


def _geometry(coords):
    return [{"lon": x, "lat": y} for x, y in coords]


def test_worldcover_fraction_probe():
    silhouette.water_from_cover(
        _fraction_cover(6, "probe60"),
        crs="EPSG:3857",
        n=1,
        cell_m=111319.49079327357,
        x0=0.0,
        y0=0.0,
        threshold=0.5,
    )
    silhouette.water_from_cover(
        _fraction_cover(4, "probe40"),
        crs="EPSG:3857",
        n=1,
        cell_m=111319.49079327357,
        x0=0.0,
        y0=0.0,
        threshold=0.5,
    )


def test_sea_query_probe():
    silhouette.sea_query(40.706, -74.009, 5000)


def test_sea_non_sea_way_probe():
    payload = {"elements": [{
        "type": "way",
        "id": 99,
        "tags": {"natural": "wood"},
        "geometry": _geometry(_square(0.0, 0.0, 0.004)),
    }]}
    silhouette.sea_polygons_from_payload(payload, lat=0.0, lon=0.0, radius_m=2000)


def test_sea_relation_with_hole_probe():
    a, b, c, d = (-0.004, -0.004), (0.004, -0.004), (0.004, 0.004), (-0.004, 0.004)
    e, f, g, h = (-0.0015, -0.0015), (0.0015, -0.0015), (0.0015, 0.0015), (-0.0015, 0.0015)
    payload = {"elements": [{
        "type": "relation",
        "id": 21,
        "tags": {"type": "multipolygon", "natural": "bay", "name": "Bay with island"},
        "members": [
            {"type": "way", "ref": 31, "role": "outer",
             "geometry": _geometry((a, b, c))},
            {"type": "way", "ref": 32, "role": "outer",
             "geometry": _geometry((c, d, a))},
            {"type": "way", "ref": 33, "role": "inner",
             "geometry": _geometry((e, f, g, h, e))},
        ],
    }]}
    silhouette.sea_polygons_from_payload(payload, lat=0.0, lon=0.0, radius_m=2000)


def test_worldcover_only_below_ten_probe():
    silhouette.build(
        0.0,
        0.0,
        2.0,
        cell_m=5.0,
        cover=_cover_with_ring(),
        offline=True,
    )


def test_svg_with_ampersand_probe(tmp_path):
    sem = silhouette.build(
        0.0,
        0.0,
        2.0,
        cell_m=30.0,
        cover=_cover_with_ring(),
        offline=True,
    )
    silhouette.write_all(sem, tmp_path / "amp", title="A & B")


def test_bridge_geojson_probe(tmp_path):
    n = 135
    cell = 30.0
    half = n * cell / 2.0
    xs = (np.arange(n) + 0.5) * cell - half
    ys = half - (np.arange(n) + 0.5) * cell
    x, y = np.meshgrid(xs, ys)
    dist = np.hypot(x, y)

    land = (dist <= 330.0) | (dist >= 1200.0)
    bridge = (np.abs(y) < 1e-6) & (x >= 0.0) & (x <= 1300.0)
    land = land | bridge
    water = ~land

    found = islands.islands_from_mask(
        water,
        n=n,
        cell_m=cell,
        x0=0.0,
        y0=0.0,
        crs="EPSG:3857",
        lat=0.0,
        lon=0.0,
        features=[],
        names=None,
    )
    sem = silhouette.Silhouette(
        lat=0.0,
        lon=0.0,
        radius_km=half / 1000.0,
        cell_m=cell,
        crs="EPSG:3857",
        n=n,
        x0=0.0,
        y0=0.0,
        water=water,
        sources=["synthetic"],
        agree=None,
        islands=found,
        channels=None,
        primary="osm",
        rule="single_source",
    )
    silhouette.write_all(sem, tmp_path / "bridge", title="Bridge")
>>>
<<<FILE bugs.json
{
  "REQ-0007#C2": "Геометрия островов в islands.geojson строится по компонентам исходной маски (_components(land)), а не по маске после разрыва мостов; одноклеточный мост склеивает остров с материком, поэтому ожидаемый идентификатор острова отсутствует в этой разметке (или берётся чужая компонента) и контур острова не соответствует найденному острову.",
  "REQ-0010#C1": "Название места и подпись вставляются в SVG как сырой текст f-строкой без XML-экранирования: при названии с '&' или '<' получается невалидный XML, который не откроют ни браузер, ни QGIS."
}
>>>
