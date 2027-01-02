<!-- model: deepseek-v4.1-flash finish: stop usage: {"prompt_tokens": 58900, "completion_tokens": 31644, "total_tokens": 90544, "prompt_tokens_details": {"cached_tokens": 46592}, "completion_tokens_details": {"reasoning_tokens": 19912}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.02097238, "allowance": 0.01258343, "tokens": {"input": 12308, "output": 31644, "reasoning": 19912, "cache_read": 46592, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Если в кольце есть признак моря OSM — береговая линия, полигон моря или приливная вода у берега — поле sea.present должно быть true.",
    "source": "docs/calc/sea.md, таблица «Признаки» и «Правила согласия», п. 1",
    "claims": [
      {
        "id": "C1",
        "text": "Береговая линия в 1.5 км даёт present=true, confidence=high и deprecated_sea_in_ring=true.",
        "expect": [
          {
            "match": {
              "event": "SEA.DETECT",
              "detail.scenario": "coastline_1500",
              "detail.present": {"eq": true},
              "detail.confidence": "high",
              "detail.deprecated": {"eq": true}
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Береговая линия в 5 км даёт present=true, confidence=medium и deprecated_sea_in_ring=false.",
        "expect": [
          {
            "match": {
              "event": "SEA.DETECT",
              "detail.scenario": "coastline_5000",
              "detail.present": {"eq": true},
              "detail.confidence": "medium",
              "detail.deprecated": {"eq": false}
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C3",
        "text": "Полигон моря в 600 м сам по себе является OSM-признаком: present=true, confidence=high.",
        "expect": [
          {
            "match": {
              "event": "SEA.DETECT",
              "detail.scenario": "polygon_only_bay",
              "detail.present": {"eq": true},
              "detail.confidence": "high"
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "Правила уверенности и устаревшего поля sea_in_ring: высокая при ближайшем признаке ≤2 км, иначе средняя; deprecated_sea_in_ring = present и nearest_m ≤ 2000; берег только в расширенном круге даёт medium.",
    "source": "docs/calc/sea.md, «Правила согласия» и «Поле в пакете»; sea.py, описание deprecated_sea_in_ring",
    "claims": [
      {
        "id": "C1",
        "text": "Только coastline_wide в 12 км даёт present=true, kind=ocean, confidence=medium, nearest_m=12000 и deprecated=false.",
        "expect": [
          {
            "match": {
              "event": "SEA.DETECT",
              "detail.scenario": "wide_only",
              "detail.present": {"eq": true},
              "detail.kind": "ocean",
              "detail.confidence": "medium",
              "detail.nearest_m": {"eq": 12000.0},
              "detail.deprecated": {"eq": false}
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "deprecated_sea_in_ring всегда равно (present=true и nearest_m ≤ 2000).",
        "expect": [
          {
            "match": {
              "event": "SEA.DETECT",
              "detail.deprecated_checked": {"eq": true},
              "detail.deprecated_ok": {"eq": true}
            },
            "min": 1
          },
          {
            "none": {
              "event": "SEA.DETECT",
              "detail.deprecated_checked": {"eq": true},
              "detail.deprecated_ok": {"eq": false}
            }
          }
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "Снимок: при отсутствии OSM-признаков моря и доле воды ≥30 % ответ должен быть present=null, confidence=low; при полученных входах и доле ниже порога — false/medium; без данных — null/low; при неполученных входах — null/low.",
    "source": "docs/calc/sea.md, «Правила согласия» пп. 3–4 и таблица «Живые проверки»; README, W2/E-041",
    "claims": [
      {
        "id": "C1",
        "text": "Без OSM-признаков моря и при доле воды ≥0.30 результат present=null, confidence=low и есть evidence satellite.",
        "expect": [
          {
            "match": {
              "event": "SEA.DETECT",
              "detail.sat_high_expected": {"eq": true},
              "detail.sat_high_ok": {"eq": true}
            },
            "min": 1
          },
          {
            "none": {
              "event": "SEA.DETECT",
              "detail.sat_high_expected": {"eq": true},
              "detail.sat_high_ok": {"eq": false}
            }
          }
        ]
      },
      {
        "id": "C2",
        "text": "При полученных входах, без OSM-признаков моря и при доле воды <0.30 результат present=false, confidence=medium.",
        "expect": [
          {
            "match": {
              "event": "SEA.DETECT",
              "detail.sat_low_expected": {"eq": true},
              "detail.sat_low_ok": {"eq": true}
            },
            "min": 1
          },
          {
            "none": {
              "event": "SEA.DETECT",
              "detail.sat_low_expected": {"eq": true},
              "detail.sat_low_ok": {"eq": false}
            }
          }
        ]
      },
      {
        "id": "C3",
        "text": "Без OSM-признаков, без снимка и без объектов воды результат present=null, confidence=low.",
        "expect": [
          {
            "match": {
              "event": "SEA.DETECT",
              "detail.nodata_expected": {"eq": true},
              "detail.nodata_ok": {"eq": true}
            },
            "min": 1
          },
          {
            "none": {
              "event": "SEA.DETECT",
              "detail.nodata_expected": {"eq": true},
              "detail.nodata_ok": {"eq": false}
            }
          }
        ]
      },
      {
        "id": "C4",
        "text": "Если входы правила моря не запрашивались (evidence_available=false), отсутствие признаков даёт present=null, confidence=low, а не false.",
        "expect": [
          {
            "match": {
              "event": "SEA.DETECT",
              "detail.unavailable_expected": {"eq": true},
              "detail.unavailable_ok": {"eq": true}
            },
            "min": 1
          },
          {
            "none": {
              "event": "SEA.DETECT",
              "detail.unavailable_expected": {"eq": true},
              "detail.unavailable_ok": {"eq": false}
            }
          }
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "Вид моря выбирается по старшинству harbour → lagoon → bay → estuary → ocean; слово Port в имени не делает воду гаванью; coast-only — ocean; kind_ru соответствует kind.",
    "source": "docs/calc/sea.md, раздел «Вид моря» и «Поле в пакете»",
    "claims": [
      {
        "id": "C1",
        "text": "При наличии гавани и залива вид моря — harbour.",
        "expect": [
          {
            "match": {
              "event": "SEA.DETECT",
              "detail.scenario": "priority_harbour_bay",
              "detail.kind": "harbour"
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "При наличии лагуны и залива вид моря — lagoon.",
        "expect": [
          {
            "match": {
              "event": "SEA.DETECT",
              "detail.scenario": "priority_lagoon_bay",
              "detail.kind": "lagoon"
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C3",
        "text": "Вода с тегом water=estuary классифицируется как estuary.",
        "expect": [
          {
            "match": {
              "event": "SEA.DETECT",
              "detail.scenario": "kind_estuary",
              "detail.kind": "estuary"
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C4",
        "text": "Port Jackson с тегом natural=bay остаётся заливом, а не гаванью.",
        "expect": [
          {
            "match": {
              "event": "SEA.DETECT",
              "detail.scenario": "port_name_bay",
              "detail.kind": "bay"
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C5",
        "text": "Если единственный признак — береговая линия, вид моря ocean.",
        "expect": [
          {
            "match": {
              "event": "SEA.DETECT",
              "detail.scenario": "coastline_1500",
              "detail.kind": "ocean"
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C6",
        "text": "kind_ru всегда соответствует kind.",
        "expect": [
          {
            "match": {
              "event": "SEA.DETECT",
              "detail.kind_ru_checked": {"eq": true},
              "detail.kind_ru_ok": {"eq": true}
            },
            "min": 1
          },
          {
            "none": {
              "event": "SEA.DETECT",
              "detail.kind_ru_checked": {"eq": true},
              "detail.kind_ru_ok": {"eq": false}
            }
          }
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "Приливная вода считается признаком моря только при береге в пределах 15 км, включая найденный в расширенном круге; без такого берега она не признак.",
    "source": "docs/calc/sea.md, таблица «Признаки», строка tidal; sea.py, комментарий к tidal",
    "claims": [
      {
        "id": "C1",
        "text": "Приливная вода при береге в 1 км даёт evidence tidal и present=true.",
        "expect": [
          {
            "match": {
              "event": "SEA.DETECT",
              "detail.scenario": "tidal_near_coast",
              "detail.present": {"eq": true},
              "detail.has_tidal_evidence": {"eq": true}
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Приливная вода считается признаком и тогда, когда берег найден только в расширенном круге на 12 км.",
        "expect": [
          {
            "match": {
              "event": "SEA.DETECT",
              "detail.scenario": "tidal_wide_coast",
              "detail.has_tidal_evidence": {"eq": true}
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C3",
        "text": "Приливная река без берега в 15 км не даёт evidence tidal и не делает present=true.",
        "expect": [
          {
            "match": {
              "event": "SEA.DETECT",
              "detail.scenario": "tidal_inland",
              "detail.present": {"eq": false},
              "detail.has_tidal_evidence": {"eq": false}
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "Отдельный ответ Overpass с признаками моря должен превращать water=lagoon и natural=bay в полигоны моря с расстоянием.",
    "source": "docs/calc/sea.md, таблица «Признаки», строка polygon; README, описание признаков моря",
    "claims": [
      {
        "id": "C1",
        "text": "natural=bay из ответа признаков сохраняется как bay, расстояние посчитано числом.",
        "expect": [
          {
            "match": {
              "event": "SEA.POLYGONS",
              "detail.probe_bay_kept": {"eq": true},
              "detail.probe_bay_distance_numeric": {"eq": true}
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "water=lagoon из ответа признаков сохраняется как полигон моря.",
        "expect": [
          {
            "match": {
              "event": "SEA.POLYGONS",
              "detail.probe_lagoon_kept": {"eq": true}
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0007": {
    "text": "Каждый признак моря пишется в evidence с числом и источником.",
    "source": "docs/calc/sea.md, начало раздела «Признаки»; пример поля sea.evidence",
    "claims": [
      {
        "id": "C1",
        "text": "У всех распознанных признаков в evidence есть source.",
        "expect": [
          {
            "match": {
              "event": "SEA.DETECT",
              "detail.recognized_evidence_count": {"gt": 0},
              "detail.evidence_sources_ok": {"eq": true}
            },
            "min": 1
          },
          {
            "none": {
              "event": "SEA.DETECT",
              "detail.recognized_evidence_count": {"gt": 0},
              "detail.evidence_sources_ok": {"eq": false}
            }
          }
        ]
      },
      {
        "id": "C2",
        "text": "У признака coastline в evidence есть числовое distance_m.",
        "expect": [
          {
            "match": {
              "event": "SEA.DETECT",
              "detail.scenario": "coastline_1500",
              "detail.coast_evidence_numeric": {"eq": true}
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C3",
        "text": "У признаков polygon в evidence есть числовое distance_m.",
        "expect": [
          {
            "match": {
              "event": "SEA.DETECT",
              "detail.scenario": "priority_harbour_bay",
              "detail.polygon_evidence_numeric": {"eq": true}
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C4",
        "text": "У признака satellite в evidence есть числовые share и threshold.",
        "expect": [
          {
            "match": {
              "event": "SEA.DETECT",
              "detail.has_satellite_evidence": {"eq": true},
              "detail.sat_evidence_numeric": {"eq": true}
            },
            "min": 1
          },
          {
            "none": {
              "event": "SEA.DETECT",
              "detail.has_satellite_evidence": {"eq": true},
              "detail.sat_evidence_numeric": {"eq": false}
            }
          }
        ]
      },
      {
        "id": "C5",
        "text": "У признака tidal в сценарии с приливной водой и берегом есть числовое расстояние.",
        "expect": [
          {
            "match": {
              "event": "SEA.DETECT",
              "detail.scenario": "tidal_near_coast",
              "detail.tidal_evidence_numeric": {"eq": true}
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0008": {
    "text": "Если входы правила моря не получены, пакет обязан записать present=null, confidence=low и предупреждение о неполученных признаках, а не false.",
    "source": "README, W2/E-041; docs/calc/sea.md, примечание про отсутствие данных; тест test_sea_unknown_without_evidence",
    "claims": [
      {
        "id": "C1",
        "text": "При предупреждении «признаки не получены» и отсутствии OSM-признаков sea.present=null и confidence=low.",
        "expect": [
          {
            "match": {
              "event": "CLI.WATER",
              "detail.missing_no_osm": {"eq": true},
              "detail.missing_result_ok": {"eq": true}
            },
            "min": 1
          },
          {
            "none": {
              "event": "CLI.WATER",
              "detail.missing_no_osm": {"eq": true},
              "detail.missing_result_ok": {"eq": false}
            }
          }
        ]
      }
    ]
  },
  "REQ-0009": {
    "text": "Если фасад не задан, ось по модели направлена спиной к главной возвышенности кольца 2–8 км, фасад противоположен; без измеримого рельефа ось null с причиной, а не север по умолчанию.",
    "source": "README, раздел «Что именно считается» и «Использование»; cli.py, docstring _model_facing и E-029",
    "claims": [
      {
        "id": "C1",
        "text": "При наличии числовых высот фасад равен (азимут самой высокой горы + 180°) по модулю 360.",
        "expect": [
          {
            "match": {
              "event": "CLI.MODEL_FACING",
              "detail.nonempty_input": {"eq": true},
              "detail.facing_matches": {"eq": true}
            },
            "min": 1
          },
          {
            "none": {
              "event": "CLI.MODEL_FACING",
              "detail.nonempty_input": {"eq": true},
              "detail.facing_matches": {"eq": false}
            }
          }
        ]
      },
      {
        "id": "C2",
        "text": "Причина оси по модели содержит имя выбранной горы.",
        "expect": [
          {
            "match": {
              "event": "CLI.MODEL_FACING",
              "detail.nonempty_input": {"eq": true},
              "detail.reason_has_mountain": {"eq": true}
            },
            "min": 1
          },
          {
            "none": {
              "event": "CLI.MODEL_FACING",
              "detail.nonempty_input": {"eq": true},
              "detail.reason_has_mountain": {"eq": false}
            }
          }
        ]
      },
      {
        "id": "C3",
        "text": "При пустом кольце 2–8 км результат None и непустая причина.",
        "expect": [
          {
            "match": {
              "event": "CLI.MODEL_FACING",
              "detail.empty_input": {"eq": true},
              "detail.none_for_empty": {"eq": true},
              "detail.reason_nonempty": {"eq": true}
            },
            "min": 1
          },
          {
            "none": {
              "event": "CLI.MODEL_FACING",
              "detail.empty_input": {"eq": true},
              "detail.none_for_empty": {"eq": false}
            }
          }
        ]
      }
    ]
  },
  "REQ-0010": {
    "text": "Файл Overpass читается как JSON или gzip; формат определяется по магии файла, а не по расширению.",
    "source": "cli.py, docstring _load_osm_file; README, примечание о сжатых фикстурах",
    "claims": [
      {
        "id": "C1",
        "text": "gzip-содержимое с расширением .dat читается и даёт elements.",
        "expect": [
          {
            "match": {
              "event": "CLI.OSM_FILE",
              "detail.filename": "probe_gzip_renamed.dat",
              "detail.elements_count": {"gte": 2}
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Обычный JSON-файл читается и даёт elements.",
        "expect": [
          {
            "match": {
              "event": "CLI.OSM_FILE",
              "detail.filename": "probe_plain.json",
              "detail.elements_count": {"gte": 2}
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0011": {
    "text": "При present=null из-за расхождения OSM и снимка формируется предупреждение sea_conflict; в остальных случаях предупреждения sea_conflict быть не должно.",
    "source": "docs/calc/sea.md, правило 3; sea.py, conflict_warning",
    "claims": [
      {
        "id": "C1",
        "text": "При present=null и наличии признака satellite возвращается строка, начинающаяся с sea_conflict.",
        "expect": [
          {
            "match": {
              "event": "SEA.WARNING",
              "detail.expected_conflict": {"eq": true},
              "detail.warning_ok": {"eq": true},
              "detail.actual_conflict": {"eq": true}
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Если present не null, conflict_warning возвращает None.",
        "expect": [
          {
            "none": {
              "event": "SEA.WARNING",
              "detail.warning_ok": {"eq": false}
            }
          },
          {
            "match": {
              "event": "SEA.WARNING",
              "detail.warning_ok": {"eq": true}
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

import math
import os

from probe import emit


_MOUNTAIN_AZ = {
    "子": 0.0, "癸": 15.0, "丑": 30.0, "艮": 45.0,
    "寅": 60.0, "甲": 75.0, "卯": 90.0, "乙": 105.0,
    "辰": 120.0, "巽": 135.0, "巳": 150.0, "丙": 165.0,
    "午": 180.0, "丁": 195.0, "未": 210.0, "坤": 225.0,
    "申": 240.0, "庚": 255.0, "酉": 270.0, "辛": 285.0,
    "戌": 300.0, "乾": 315.0, "亥": 330.0, "壬": 345.0,
}

_KIND_RU = {
    "ocean": "океан",
    "bay": "залив",
    "harbour": "гавань",
    "lagoon": "лагуна",
    "estuary": "устье",
}


def _num(value) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(float(value))
    )


def _arg(args, *names, index: int = 0):
    if isinstance(args, dict):
        for name in names:
            if name in args:
                return args[name]
        for key in (index, str(index)):
            if key in args:
                return args[key]
        values = list(args.values())
        if index < len(values):
            return values[index]
        return None
    if isinstance(args, (list, tuple)):
        if index < len(args):
            return args[index]
    return None


def _mapping_arg(args, *names, index: int = 0):
    value = _arg(args, *names, index=index)
    return value if isinstance(value, dict) else {}


def _list_arg(args, *names, index: int = 0):
    value = _arg(args, *names, index=index)
    return value if isinstance(value, list) else []


def _evidence_items(result) -> list[dict]:
    if not isinstance(result, dict):
        return []
    items = result.get("evidence")
    if not isinstance(items, list):
        return []
    return [item for item in items if isinstance(item, dict)]


def prove_sea_detect(args, result):
    try:
        if not isinstance(result, dict):
            return

        water = _list_arg(args, "water", index=0)
        sea_polygons = _list_arg(args, "sea_polygons", index=6)
        coast_m = _arg(args, "coast_m", index=2)
        coast_wide_m = _arg(args, "coast_wide_m", index=3)
        wc_share = _arg(args, "wc_share", index=4)
        gsw_share = _arg(args, "gsw_share", index=5)
        osm_water_share = _arg(args, "osm_water_share", index=7)

        if isinstance(args, dict):
            evidence_available = bool(args.get("evidence_available", True))
        else:
            evidence_available = True

        water_names = [
            str(item.get("name"))
            for item in water
            if isinstance(item, dict) and item.get("name") is not None
        ]
        polygon_names = [
            str(item.get("name"))
            for item in sea_polygons
            if isinstance(item, dict) and item.get("name") is not None
        ]
        all_names = water_names + polygon_names

        present = result.get("present")
        confidence = result.get("confidence")
        kind = result.get("kind")
        nearest_m = result.get("nearest_m")
        deprecated = result.get("deprecated_sea_in_ring")

        evidence = _evidence_items(result)
        evidence_kinds = {item.get("kind") for item in evidence}
        has_coast_evidence = "coastline" in evidence_kinds
        has_wide_evidence = "coastline_wide" in evidence_kinds
        has_polygon_evidence = "polygon" in evidence_kinds
        has_tidal_evidence = "tidal" in evidence_kinds
        has_satellite_evidence = "satellite" in evidence_kinds

        input_polygon_count = sum(
            1 for item in water if isinstance(item, dict) and item.get("kind") == "sea"
        ) + len(sea_polygons)
        tidal_items = [
            item for item in water
            if isinstance(item, dict) and item.get("tidal") is True
        ]

        coast_near_15 = _num(coast_m) and float(coast_m) <= 15000.0
        wide_near_15 = _num(coast_wide_m) and float(coast_wide_m) <= 15000.0
        tidal_near_zone = bool(coast_near_15 or wide_near_15)
        has_tidal_expected = bool(tidal_items) and tidal_near_zone

        coast_signal = _num(coast_m) or _num(coast_wide_m)
        osm_sea_input = (
            input_polygon_count > 0
            or bool(coast_signal)
            or has_tidal_expected
        )

        satellite_values = [
            float(value) for value in (wc_share, gsw_share) if _num(value)
        ]
        satellite_share = max(satellite_values) if satellite_values else None

        sat_high_expected = (
            satellite_share is not None
            and satellite_share >= 0.30
            and not osm_sea_input
        )
        sat_high_ok = (
            (not sat_high_expected)
            or (
                present is None
                and confidence == "low"
                and has_satellite_evidence
            )
        )

        sat_low_expected = (
            satellite_share is not None
            and satellite_share < 0.30
            and not osm_sea_input
            and evidence_available
        )
        sat_low_ok = (
            (not sat_low_expected)
            or (present is False and confidence == "medium")
        )

        nodata_expected = (
            satellite_share is None
            and not osm_sea_input
            and len(water) == 0
            and len(sea_polygons) == 0
        )
        nodata_ok = (
            (not nodata_expected)
            or (present is None and confidence == "low")
        )

        unavailable_expected = (
            (not evidence_available) and not osm_sea_input
        )
        unavailable_ok = (
            (not unavailable_expected)
            or (present is None and confidence == "low")
        )

        deprecated_expected = (
            present is True
            and _num(nearest_m)
            and float(nearest_m) <= 2000.0
        )
        deprecated_ok = bool(deprecated) == bool(deprecated_expected)

        expected_kind_ru = _KIND_RU.get(kind) if kind is not None else None
        kind_ru_ok = result.get("kind_ru") == expected_kind_ru

        predicate_evidence = []
        for item in evidence:
            item_kind = item.get("kind")
            if item_kind in {
                "coastline", "coastline_wide", "tidal", "satellite"
            } or (item_kind == "polygon" and "sea_kind" in item):
                predicate_evidence.append(item)

        evidence_sources_ok = all(
            isinstance(item.get("source"), str) and bool(item.get("source"))
            for item in predicate_evidence
        )

        coast_event = next(
            (item for item in predicate_evidence if item.get("kind") == "coastline"),
            None,
        )
        coast_evidence_numeric = bool(
            coast_event and _num(coast_event.get("distance_m"))
        )

        polygon_events = [
            item for item in predicate_evidence
            if item.get("kind") == "polygon" and "sea_kind" in item
        ]
        polygon_evidence_numeric = bool(polygon_events) and all(
            _num(item.get("distance_m")) for item in polygon_events
        )

        satellite_event = next(
            (item for item in predicate_evidence if item.get("kind") == "satellite"),
            None,
        )
        sat_evidence_numeric = bool(
            satellite_event
            and _num(satellite_event.get("share"))
            and _num(satellite_event.get("threshold"))
        )

        tidal_event = next(
            (item for item in predicate_evidence if item.get("kind") == "tidal"),
            None,
        )
        tidal_evidence_numeric = bool(
            tidal_event and _num(tidal_event.get("distance_m"))
        )

        if "Probe Only Bay" in all_names:
            scenario = "polygon_only_bay"
        elif "Probe Harbour" in all_names:
            scenario = "priority_harbour_bay"
        elif "Probe Lagoon Choice" in all_names:
            scenario = "priority_lagoon_bay"
        elif "Probe Estuary" in all_names:
            scenario = "kind_estuary"
        elif "Port Jackson Probe" in all_names:
            scenario = "port_name_bay"
        elif "Probe Tidal Near" in all_names:
            scenario = "tidal_near_coast"
        elif "Probe Tidal Wide" in all_names:
            scenario = "tidal_wide_coast"
        elif "Probe Tidal Inland" in all_names:
            scenario = "tidal_inland"
        elif (
            _num(coast_m)
            and float(coast_m) == 1500.0
            and len(water) == 0
            and len(sea_polygons) == 0
        ):
            scenario = "coastline_1500"
        elif (
            _num(coast_m)
            and float(coast_m) == 5000.0
            and len(water) == 0
            and len(sea_polygons) == 0
        ):
            scenario = "coastline_5000"
        elif (
            coast_m is None
            and _num(coast_wide_m)
            and float(coast_wide_m) == 12000.0
            and len(water) == 0
            and len(sea_polygons) == 0
        ):
            scenario = "wide_only"
        else:
            scenario = "other"

        polygon_rule_ok = (input_polygon_count == 0) or (present is True)

        tidal_rule_ok = (
            (not (has_tidal_expected and not has_tidal_evidence))
            and (not (bool(tidal_items) and not tidal_near_zone and has_tidal_evidence))
        )

        emit(
            "SEA.DETECT",
            req=[
                "REQ-0001", "REQ-0002", "REQ-0003", "REQ-0004",
                "REQ-0005", "REQ-0007",
            ],
            detail={
                "scenario": scenario,
                "present": present,
                "confidence": confidence,
                "kind": kind,
                "nearest_m": nearest_m,
                "deprecated": deprecated,
                "deprecated_checked": True,
                "deprecated_ok": deprecated_ok,
                "kind_ru_checked": True,
                "kind_ru_ok": kind_ru_ok,
                "has_coast_evidence": has_coast_evidence,
                "has_wide_evidence": has_wide_evidence,
                "has_polygon_evidence": has_polygon_evidence,
                "has_tidal_evidence": has_tidal_evidence,
                "has_satellite_evidence": has_satellite_evidence,
                "input_polygon_count": input_polygon_count,
                "polygon_rule_ok": polygon_rule_ok,
                "tidal_near_input": has_tidal_expected,
                "tidal_rule_ok": tidal_rule_ok,
                "sat_high_expected": sat_high_expected,
                "sat_high_ok": sat_high_ok,
                "sat_low_expected": sat_low_expected,
                "sat_low_ok": sat_low_ok,
                "nodata_expected": nodata_expected,
                "nodata_ok": nodata_ok,
                "unavailable_expected": unavailable_expected,
                "unavailable_ok": unavailable_ok,
                "recognized_evidence_count": len(predicate_evidence),
                "evidence_sources_ok": evidence_sources_ok,
                "coast_evidence_numeric": coast_evidence_numeric,
                "polygon_evidence_numeric": polygon_evidence_numeric,
                "sat_evidence_numeric": sat_evidence_numeric,
                "tidal_evidence_numeric": tidal_evidence_numeric,
            },
        )
    except Exception:
        return


def prove_sea_polygons(args, result):
    try:
        out = result if isinstance(result, list) else []
        items = [item for item in out if isinstance(item, dict)]

        def kept(name: str, kind: str | None = None) -> bool:
            for item in items:
                if item.get("name") != name:
                    continue
                if kind is None or item.get("kind") == kind:
                    return True
            return False

        bay_item = next(
            (item for item in items if item.get("name") == "Probe Bay"),
            None,
        )
        bay_distance = (
            _num(bay_item.get("distance_m")) if isinstance(bay_item, dict) else False
        )

        emit(
            "SEA.POLYGONS",
            req=["REQ-0006"],
            detail={
                "output_count": len(items),
                "probe_bay_kept": kept("Probe Bay", "bay"),
                "probe_bay_distance_numeric": bool(bay_distance),
                "probe_lagoon_kept": kept("Probe Lagoon", "lagoon"),
            },
        )
    except Exception:
        return


def prove_conflict_warning(args, result):
    try:
        sea_obj = _mapping_arg(args, "sea", index=0)
        if not sea_obj:
            return
        evidence = _evidence_items(sea_obj)
        has_satellite = any(item.get("kind") == "satellite" for item in evidence)
        present = sea_obj.get("present")
        expected_conflict = present is None and has_satellite
        actual_conflict = isinstance(result, str) and result.startswith("sea_conflict")
        warning_ok = actual_conflict if expected_conflict else (result is None)
        emit(
            "SEA.WARNING",
            req=["REQ-0011"],
            detail={
                "expected_conflict": expected_conflict,
                "actual_conflict": actual_conflict,
                "warning_ok": warning_ok,
            },
        )
    except Exception:
        return


def prove_model_facing(args, result):
    try:
        measured = _mapping_arg(args, "measured", index=0)
        sectors = measured.get("sectors") if isinstance(measured, dict) else None
        if not isinstance(sectors, list):
            sectors = []

        seen = []
        for sector in sectors:
            if not isinstance(sector, dict):
                continue
            rings = sector.get("rings")
            if not isinstance(rings, list) or len(rings) < 3:
                continue
            ring = rings[2]
            if not isinstance(ring, dict):
                continue
            value = ring.get("max_rel_elev_m")
            if _num(value):
                seen.append((sector.get("mountain"), float(value)))

        actual = result[0] if isinstance(result, (tuple, list)) and result else None
        reason = (
            result[1]
            if isinstance(result, (tuple, list)) and len(result) > 1
            else ""
        )
        reason_text = str(reason or "")

        empty_input = len(seen) == 0
        none_for_empty = empty_input and actual is None
        reason_nonempty = bool(reason_text.strip())

        best_mountain = None
        best_value = None
        for mountain, value in seen:
            if best_value is None or value > best_value:
                best_mountain = mountain
                best_value = value

        expected_facing = None
        facing_matches = None
        reason_has_mountain = None
        if not empty_input:
            best_name = str(best_mountain) if best_mountain is not None else ""
            az = _MOUNTAIN_AZ.get(best_name)
            if az is not None:
                expected_facing = (az + 180.0) % 360.0
                if _num(actual):
                    diff = abs(((float(actual) - expected_facing + 180.0) % 360.0) - 180.0)
                    facing_matches = diff < 1e-6
                else:
                    facing_matches = False
            reason_has_mountain = best_name in reason_text

        emit(
            "CLI.MODEL_FACING",
            req=["REQ-0009"],
            detail={
                "nonempty_input": not empty_input,
                "empty_input": empty_input,
                "facing": actual,
                "expected_facing": expected_facing,
                "facing_matches": facing_matches,
                "reason_has_mountain": reason_has_mountain,
                "none_for_empty": none_for_empty,
                "reason_nonempty": reason_nonempty,
            },
        )
    except Exception:
        return


def prove_load_osm(args, result):
    try:
        if not isinstance(result, dict):
            return
        path = _arg(args, "path", index=0)
        elements = result.get("elements")
        count = len(elements) if isinstance(elements, list) else 0
        emit(
            "CLI.OSM_FILE",
            req=["REQ-0010"],
            detail={
                "filename": os.path.basename(str(path)) if path is not None else "",
                "elements_count": count,
                "has_elements": isinstance(elements, list),
            },
        )
    except Exception:
        return


def prove_measure_water(args, result):
    try:
        if not isinstance(result, dict):
            return
        warnings = result.get("water_warnings")
        if not isinstance(warnings, list):
            warnings = []
        has_missing_warning = any(
            "признаки не получены" in str(line) for line in warnings
        )

        sea_obj = result.get("sea")
        if not isinstance(sea_obj, dict):
            sea_obj = {}
        present = sea_obj.get("present")
        confidence = sea_obj.get("confidence")

        evidence = _evidence_items(sea_obj)
        has_osm_sign = False
        for item in evidence:
            kind = item.get("kind")
            if kind in {
                "coastline", "coastline_wide", "tidal"
            } or (kind == "polygon" and "sea_kind" in item):
                has_osm_sign = True
                break

        missing_no_osm = has_missing_warning and not has_osm_sign
        missing_result_ok = (
            (not missing_no_osm)
            or (present is None and confidence == "low")
        )

        emit(
            "CLI.WATER",
            req=["REQ-0008"],
            detail={
                "has_missing_warning": has_missing_warning,
                "has_osm_sea_sign": has_osm_sign,
                "sea_present": present,
                "sea_confidence": confidence,
                "missing_no_osm": missing_no_osm,
                "missing_result_ok": missing_result_ok,
            },
        )
    except Exception:
        return


PROVE = {
    "geosite.sea:detect": prove_sea_detect,
    "geosite.sea:payload_polygons": prove_sea_polygons,
    "geosite.sea:conflict_warning": prove_conflict_warning,
    "geosite.cli:_model_facing": prove_model_facing,
    "geosite.cli:_load_osm_file": prove_load_osm,
    "geosite.cli:_measure_water": prove_measure_water,
}
>>>
<<<FILE test_scenario.py
from __future__ import annotations

import gzip
import json


def test_probe_sea_detect_cases():
    from geosite import sea

    sea.detect(water=[], coast_m=1500.0)
    sea.detect(water=[], coast_m=5000.0)
    sea.detect(water=[], coast_m=None, coast_wide_m=12000.0)

    only_bay = {
        "kind": "sea",
        "name": "Probe Only Bay",
        "nearest_m": 600.0,
        "area_m2": 1e7,
        "nearest_mountain": "庚",
        "tags": {"natural": "bay"},
    }
    sea.detect(water=[only_bay], coast_m=None)

    harbour = {
        "kind": "sea",
        "name": "Probe Harbour",
        "nearest_m": 500.0,
        "area_m2": 1e7,
        "nearest_mountain": "庚",
        "tags": {"water": "harbour"},
    }
    bay = {
        "kind": "sea",
        "name": "Probe Bay",
        "nearest_m": 550.0,
        "area_m2": 1e7,
        "nearest_mountain": "庚",
        "tags": {"natural": "bay"},
    }
    sea.detect(water=[harbour, bay], coast_m=1000.0)

    lagoon = {
        "kind": "sea",
        "name": "Probe Lagoon Choice",
        "nearest_m": 520.0,
        "area_m2": 1e7,
        "nearest_mountain": "庚",
        "tags": {"water": "lagoon"},
    }
    sea.detect(
        water=[
            lagoon,
            {
                "kind": "sea",
                "name": "Probe Bay Lagoon Choice",
                "nearest_m": 560.0,
                "area_m2": 1e7,
                "nearest_mountain": "庚",
                "tags": {"natural": "bay"},
            },
        ],
        coast_m=1000.0,
    )

    estuary = {
        "kind": "sea",
        "name": "Probe Estuary",
        "nearest_m": 500.0,
        "area_m2": 1e7,
        "nearest_mountain": "庚",
        "tags": {"water": "estuary"},
    }
    sea.detect(water=[estuary], coast_m=1000.0)

    port_jackson = {
        "kind": "sea",
        "name": "Port Jackson Probe",
        "nearest_m": 666.5,
        "area_m2": 1e7,
        "nearest_mountain": "庚",
        "tags": {"natural": "bay"},
    }
    sea.detect(water=[port_jackson], coast_m=1000.0)

    tidal_near = {
        "kind": "river",
        "name": "Probe Tidal Near",
        "nearest_m": 500.0,
        "tidal": True,
    }
    sea.detect(water=[tidal_near], coast_m=1000.0)

    tidal_wide = {
        "kind": "river",
        "name": "Probe Tidal Wide",
        "nearest_m": 500.0,
        "tidal": True,
    }
    sea.detect(water=[tidal_wide], coast_m=None, coast_wide_m=12000.0)

    tidal_inland = {
        "kind": "river",
        "name": "Probe Tidal Inland",
        "nearest_m": 500.0,
        "tidal": True,
    }
    sea.detect(water=[tidal_inland], coast_m=None, coast_wide_m=None)

    sea.detect(water=[], coast_m=None, gsw_share=0.62)
    sea.detect(water=[], coast_m=None, gsw_share=0.30)
    sea.detect(water=[], coast_m=None, gsw_share=0.29)

    sea.detect(
        water=[],
        coast_m=None,
        wc_share=0.398,
        osm_water_share=0.398,
    )

    no_data = sea.detect(water=[])
    sea.conflict_warning(no_data)

    sea.detect(
        water=[{"kind": "river", "name": "Probe River", "nearest_m": 300.0}],
        coast_m=None,
        evidence_available=False,
    )


def test_probe_sea_payload_polygons():
    from geosite import sea

    payload = {
        "elements": [
            {
                "type": "way",
                "id": 9001,
                "center": {"lat": 51.5150, "lon": -0.0984},
                "tags": {"natural": "bay", "name": "Probe Bay"},
            },
            {
                "type": "way",
                "id": 9002,
                "center": {"lat": 51.5145, "lon": -0.0984},
                "tags": {
                    "natural": "water",
                    "water": "lagoon",
                    "name": "Probe Lagoon",
                },
            },
        ]
    }
    sea.payload_polygons(payload, 51.5138, -0.0984, radius_km=8.0)


def test_probe_model_facing_empty():
    from geosite import cli

    measured = {
        "sectors": [
            {
                "mountain": "子",
                "rings": [
                    None,
                    None,
                    {"max_rel_elev_m": None, "void_share": 1.0},
                ],
            }
        ]
    }
    cli._model_facing(measured)


def test_probe_load_osm_formats(tmp_path):
    from geosite import cli

    gzip_path = tmp_path / "probe_gzip_renamed.dat"
    payload = {
        "elements": [
            {"type": "node", "id": 1},
            {"type": "node", "id": 2},
        ]
    }
    gzip_path.write_bytes(gzip.compress(json.dumps(payload).encode("utf-8")))
    cli._load_osm_file(str(gzip_path))

    plain_path = tmp_path / "probe_plain.json"
    plain_path.write_text(json.dumps(payload), encoding="utf-8")
    cli._load_osm_file(str(plain_path))
>>>
<<<FILE bugs.json
{
  "REQ-0001#C3": "Полигон natural=bay без второго подтверждения выбрасывается: sea.detect возвращает present=false вместо promised true. docs/calc/sea.md, правило 1 требует считать любой OSM-признак, включая polygon.",
  "REQ-0003#C1": "При доле снимка ≥0.30 и отсутствии OSM-признаков моря код может вернуть present=false, если OSM-доля пресной воды объясняет снимок (INLAND_EXPLAINS_RATIO=0.7). В docs/calc/sea.md правило 3 без такого исключения требует present=null.",
  "REQ-0004#C1": "KIND_PRIORITY в sea.py ставит bay раньше harbour, поэтому при одновременном наличии залива и гавани выбирается bay; документация задаёт старшинство harbour → lagoon → bay → estuary → ocean.",
  "REQ-0004#C2": "KIND_PRIORITY ставит bay раньше lagoon, поэтому при одновременном наличии залива и лагуны выбирается bay; документация ставит lagoon выше bay.",
  "REQ-0004#C3": "_polygon_kind не распознаёт тег water=estuary и возвращает None; такой полигон классифицируется как ocean, а вид estuary никогда не получается.",
  "REQ-0005#C2": "В sea.detect условие tidal использует только coast_m ≤ 15 км и игнорирует coast_wide_m. Если берег найден только в расширенном круге на 12 км, приливная вода не попадает в evidence.",
  "REQ-0006#C2": "payload_polygons отбрасывает water=lagoon без natural=bay, а запрос _query не запрашивает water=lagoon; полигон лагуны не попадает в признаки моря, хотя документация включает water=lagoon в polygon."
}
>>>
