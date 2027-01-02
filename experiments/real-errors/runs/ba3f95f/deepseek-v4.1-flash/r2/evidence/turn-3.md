<!-- model: deepseek-v4.1-flash finish: stop usage: {"prompt_tokens": 73940, "completion_tokens": 33407, "total_tokens": 107347, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 60160, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 19317, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.02229168, "allowance": 0.01337501, "tokens": {"input": 13780, "output": 33407, "reasoning": 19317, "cache_read": 60160, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Береговая линия OSM natural=coastline в круге 8 км означает море в кольце; уверенность high при ближайшем признаке не дальше 2 км и medium иначе; устаревшее sea_in_ring истинно только при present=true и nearest_m ≤ 2000.",
    "source": "docs/calc/sea.md — признаки coastline, правила согласия 1 и 4, поле deprecated_sea_in_ring",
    "claims": [
      {
        "id": "C1",
        "text": "Берег в 1234.5 м: море есть, вид океан, уверенность high, coastline в evidence, deprecated_sea_in_ring=true.",
        "expect": [
          {
            "match": {
              "event": "SEA.DETECT",
              "detail.case": "COAST_NEAR",
              "detail.present_is_true": true,
              "detail.kind": "ocean",
              "detail.confidence": "high",
              "detail.deprecated": true,
              "detail.has_coastline": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Берег в 5432.1 м: море есть, уверенность medium, deprecated_sea_in_ring=false.",
        "expect": [
          {
            "match": {
              "event": "SEA.DETECT",
              "detail.case": "COAST_FAR",
              "detail.present_is_true": true,
              "detail.kind": "ocean",
              "detail.confidence": "medium",
              "detail.deprecated": false,
              "detail.has_coastline": true
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "Если береговая линия есть только в расширенном круге 8–15 км, море в кольце присутствует с уверенностью medium, в evidence записан coastline_wide, а deprecated_sea_in_ring не становится истинным.",
    "source": "docs/calc/sea.md — признак coastline_wide, правило 2, пример Сингапура",
    "claims": [
      {
        "id": "C1",
        "text": "Берег в 12345.6 м при отсутствии берега в 8 км даёт present=true, confidence=medium, evidence coastline_wide.",
        "expect": [
          {
            "match": {
              "event": "SEA.DETECT",
              "detail.case": "COAST_WIDE_ONLY",
              "detail.present_is_true": true,
              "detail.kind": "ocean",
              "detail.confidence": "medium",
              "detail.has_coastline_wide": true,
              "detail.deprecated": false
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "Любая площадь воды с признаком моря в круге 8 км (например natural=bay) сама является OSM-признаком моря: present=true, площадь сохраняется в evidence как polygon, вид определяется по тегам, уверенность high при расстоянии не дальше 2 км.",
    "source": "docs/calc/sea.md — таблица признак polygon и правило согласия 1",
    "claims": [
      {
        "id": "C1",
        "text": "Один залив natural=bay в 666.5 м без берега, прилива и снимка всё равно даёт море, вид bay, confidence=high и polygon в evidence.",
        "expect": [
          {
            "match": {
              "event": "SEA.DETECT",
              "detail.case": "BAY_ONLY",
              "detail.present_is_true": true,
              "detail.kind": "bay",
              "detail.confidence": "high",
              "detail.has_polygon": true
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "Вид моря sea.kind выбирается по старшинству тегов: harbour → lagoon → bay → estuary → ocean.",
    "source": "docs/calc/sea.md — раздел «Вид моря (sea.kind)»",
    "claims": [
      {
        "id": "C1",
        "text": "При одновременных гавани и залива вид должен быть harbour, даже если залив ближе.",
        "expect": [
          {
            "match": {
              "event": "SEA.DETECT",
              "detail.case": "HARBOUR",
              "detail.present_is_true": true,
              "detail.kind": "harbour"
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "При одновременных лагуны и залива вид должен быть lagoon.",
        "expect": [
          {
            "match": {
              "event": "SEA.DETECT",
              "detail.case": "LAGOON",
              "detail.present_is_true": true,
              "detail.kind": "lagoon"
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "Если OSM-признаков моря нет, а спутниковый снимок даёт не меньше 30 % воды (WorldCover или GSW), море записывается как неопределённое present=null с уверенностью low и предупреждением sea_conflict; порог 30 % включителен.",
    "source": "docs/calc/sea.md — признак satellite, правило согласия 3, порог 30 %",
    "claims": [
      {
        "id": "C1",
        "text": "Снимок GSW 61.2 % без OSM-признаков даёт present=null, confidence=low и satellite в evidence.",
        "expect": [
          {
            "match": {
              "event": "SEA.DETECT",
              "detail.case": "SAT_CONFLICT",
              "detail.present_is_null": true,
              "detail.confidence": "low",
              "detail.has_satellite": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Ровно 30 % воды по WorldCover — уже конфликт, а не отсутствие моря.",
        "expect": [
          {
            "match": {
              "event": "SEA.DETECT",
              "detail.case": "SAT_BOUNDARY",
              "detail.present_is_null": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C3",
        "text": "Для конфликта со спутниковым признаком формируется предупреждение, начинающееся с sea_conflict.",
        "expect": [
          {
            "match": {
              "event": "SEA.WARNING",
              "detail.has_conflict": true,
              "detail.sat_share": {"gte": 0.6}
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "Если OSM молчит и снимок ниже порога, море отсутствует present=false с уверенностью medium; при полном отсутствии и OSM, и снимка ответ неопределён present=null; если входы правила моря не запрашивались, нельзя выдавать это за «моря нет».",
    "source": "docs/calc/sea.md — правило 4, строка Арктики в живых проверках; описание W2 «не смотрели» ≠ «моря нет»",
    "claims": [
      {
        "id": "C1",
        "text": "Снимок 29.7 % и река без морских признаков дают present=false, confidence=medium.",
        "expect": [
          {
            "match": {
              "event": "SEA.DETECT",
              "detail.case": "SAT_BELOW",
              "detail.present_is_false": true,
              "detail.confidence": "medium",
              "detail.has_satellite": false
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Нет ни OSM-признаков, ни снимка — present=null, confidence=low.",
        "expect": [
          {
            "match": {
              "event": "SEA.DETECT",
              "detail.case": "NO_DATA",
              "detail.present_is_null": true,
              "detail.confidence": "low"
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C3",
        "text": "При evidence_available=false и отсутствии морских признаков результат null, а причина говорит, что признаки не получены или не смотрели.",
        "expect": [
          {
            "match": {
              "event": "SEA.DETECT",
              "detail.case": "NOT_LOOKED",
              "detail.present_is_null": true,
              "detail.confidence": "low",
              "detail.not_looked_reason": true
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0007": {
    "text": "Правило конфликта со спутником не имеет исключения по внутренним водам OSM: если признаков моря в OSM нет, а снимок показывает не меньше 30 % воды, результат обязан быть present=null с уверенностью low.",
    "source": "docs/calc/sea.md — правило согласия 3 без оговорки о внутренних водах",
    "claims": [
      {
        "id": "C1",
        "text": "Снимок 39.8 % при OSM-доле внутренней воды 39.8 % и отсутствии морских признаков всё равно даёт present=null, confidence=low.",
        "expect": [
          {
            "match": {
              "event": "SEA.DETECT",
              "detail.case": "INLAND_OVERRIDE",
              "detail.present_is_null": true,
              "detail.confidence": "low"
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0008": {
    "text": "Приливная вода tidal=yes считается признаком моря только при береге в пределах 15 км; при этом берег может быть найден именно в расширенном круге coastline_wide. Без берега в 15 км приливная вода морем не становится.",
    "source": "docs/calc/sea.md — таблица признак tidal и правило согласия 1",
    "claims": [
      {
        "id": "C1",
        "text": "Приливная река в 400 м и берег coastline_wide в 12 км дают море и tidal в evidence.",
        "expect": [
          {
            "match": {
              "event": "SEA.DETECT",
              "detail.case": "TIDAL_WIDE",
              "detail.present_is_true": true,
              "detail.has_tidal": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Та же приливная река без берега в 15 км не даёт моря и tidal-признака.",
        "expect": [
          {
            "match": {
              "event": "SEA.DETECT",
              "detail.case": "TIDAL_FAR",
              "detail.present_is_false": true,
              "detail.has_tidal": false
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0009": {
    "text": "В набор площадей-признаков моря входят water=lagoon и seamark:*; запрос Overpass должен запрашивать такие объекты, а разбор ответа — сохранять их как sea.polygon с соответствующим видом.",
    "source": "docs/calc/sea.md — таблица признак polygon: natural=bay, water=bay|lagoon|harbour, place=sea|ocean, seamark:*",
    "claims": [
      {
        "id": "C1",
        "text": "Площадь water=lagoon внутри 8 км сохраняется в payload_polygons с видом lagoon.",
        "expect": [
          {
            "match": {
              "event": "SEA.PAYLOAD",
              "detail.marker": "PROBE_LAGOON",
              "detail.count": {"gte": 1},
              "detail.kind": "lagoon"
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Запрос признаков моря содержит условие для water=lagoon.",
        "expect": [
          {
            "match": {
              "event": "SEA.QUERY",
              "detail.has_lagoon": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C3",
        "text": "Площадь seamark:type=harbour внутри 8 км сохраняется с видом harbour.",
        "expect": [
          {
            "match": {
              "event": "SEA.PAYLOAD",
              "detail.marker": "PROBE_SEAMARK_HARBOUR",
              "detail.count": {"gte": 1},
              "detail.kind": "harbour"
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0010": {
    "text": "Объект place=sea|ocean, пришедший из Overpass как node, тоже имеет измеренное расстояние до участка в sea.evidence/nearest_m.",
    "source": "docs/calc/sea.md — polygon включает place=sea|ocean, evidence пишется с числами; запрос sea._query получает node place=sea|ocean",
    "claims": [
      {
        "id": "C1",
        "text": "Узел place=sea примерно в 1.1 км от участка получает численное расстояние, а не null.",
        "expect": [
          {
            "match": {
              "event": "SEA.PAYLOAD",
              "detail.marker": "PROBE_SEA_NODE",
              "detail.count": {"gte": 1},
              "detail.distance_ok": true
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0011": {
    "text": "Слово «Port» в имени водоёма не считается признаком гавани: Port Jackson / Port Phillip остаются заливами, вид берётся из тегов.",
    "source": "docs/calc/sea.md — раздел «Вид моря»: слово Port в имени гаванью не считается",
    "claims": [
      {
        "id": "C1",
        "text": "Площадь natural=bay с именем, содержащим Port, классифицируется как bay.",
        "expect": [
          {
            "match": {
              "event": "SEA.DETECT",
              "detail.case": "PORT_NAME",
              "detail.present_is_true": true,
              "detail.kind": "bay"
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0012": {
    "text": "Если азимут фасада не задан, ось по модели строится спиной к главной возвышенности мезо-охвата (кольцо 2–8 км), фасад направляется противоположно; если рельеф измерить нельзя, ось остаётся null с причиной, а не подменяется севером по умолчанию.",
    "source": "README.md — раздел «Использование» и описание _model_facing; E-029",
    "claims": [
      {
        "id": "C1",
        "text": "Холм на севере даёт фасад 180°, холм на юге — фасад 0°.",
        "expect": [
          {
            "match": {
              "event": "FACING.MODEL",
              "detail.case": "NORTH_HILL",
              "detail.facing": 180.0
            },
            "min": 1
          },
          {
            "match": {
              "event": "FACING.MODEL",
              "detail.case": "SOUTH_HILL",
              "detail.facing": 0.0
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Возвышенность выбирается по кольцу 2–8 км, даже если в других кольцах есть более высокие пики.",
        "expect": [
          {
            "match": {
              "event": "FACING.MODEL",
              "detail.case": "MESO",
              "detail.facing": 0.0
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C3",
        "text": "Пустой рельеф мезо-охвата даёт facing=null и непустую причину.",
        "expect": [
          {
            "match": {
              "event": "FACING.MODEL",
              "detail.case": "VOID",
              "detail.is_none": true,
              "detail.has_reason": true
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0013": {
    "text": "В пакете ориентация с заданным пользователем фасадом имеет source=user_compass и confidence=high; ось по модели — source=model и confidence=low; компасный азимут равен истинному минус склонение; год склонения записан.",
    "source": "README.md — «Если фасад не задан… source: model, confidence: low» и «Ориентация, склонение, ветер»",
    "claims": [
      {
        "id": "C1",
        "text": "Пакет с явно заданным фасадом 180° имеет source=user_compass, confidence=high, facing_true_deg=180.",
        "expect": [
          {
            "match": {
              "event": "PACK.BUILT",
              "detail.orientation_source": "user_compass",
              "detail.orientation_confidence": "high",
              "detail.facing_true": 180.0
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Пакет без заданного фасада, где ось получена по модели, имеет source=model, confidence=low.",
        "expect": [
          {
            "match": {
              "event": "PACK.BUILT",
              "detail.orientation_source": "model",
              "detail.orientation_confidence": "low"
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C3",
        "text": "facing_mag_deg согласуется с facing_true_deg − declination_deg.",
        "expect": [
          {
            "match": {
              "event": "PACK.BUILT",
              "detail.magnetic_ok": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C4",
        "text": "В пакете записан год, на который посчитано склонение.",
        "expect": [
          {
            "match": {
              "event": "PACK.BUILT",
              "detail.declination_year_exists": true
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0014": {
    "text": "Полушарие и признак «около экватора» в site — факты широты: hemisphere=S при lat<0 и N иначе, equatorial=true при |lat|≤1°.",
    "source": "src/geosite/cli.py — смысл полей site.hemisphere и site.equatorial; README H1",
    "claims": [
      {
        "id": "C1",
        "text": "hemisphere в каждом собранном пакете совпадает с широтой.",
        "expect": [
          {
            "match": {
              "event": "PACK.BUILT",
              "detail.hemisphere_ok": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "equatorial в каждом собранном пакете совпадает с условием |lat|≤1°.",
        "expect": [
          {
            "match": {
              "event": "PACK.BUILT",
              "detail.equatorial_ok": true
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0015": {
    "text": "Поле site.sea_in_ring остаётся производным от sea.present и sea.nearest_m: оно истинно только при present=true и nearest_m ≤ 2000.",
    "source": "docs/calc/sea.md — «Старое поле sea_in_ring осталось производным (present and nearest_m <= 2000)»",
    "claims": [
      {
        "id": "C1",
        "text": "В собранных пакетах site.sea_in_ring равен sea.present=true и sea.nearest_m≤2000.",
        "expect": [
          {
            "match": {
              "event": "PACK.BUILT",
              "detail.site_sea_checked": true,
              "detail.site_sea_ok": true
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0016": {
    "text": "Если DTM не подключён, сборка пакета явно предупреждает об этом кодом no_dtm, а не молчит.",
    "source": "README.md — «без DTM — DSM с no_dtm и понижением уверенности»; cli.py cmd_pack",
    "claims": [
      {
        "id": "C1",
        "text": "В warnings собранного без DTM пакета присутствует предупреждение с no_dtm.",
        "expect": [
          {
            "match": {
              "event": "PACK.BUILT",
              "detail.has_no_dtm": true
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0017": {
    "text": "Поля с эвристикой обязаны нести парную уверенность: flow_chosen — flow_confidence, water_mouth.closure_index/enclosure — closure_confidence; validate обязан помечать нарушение I-10.",
    "source": "docs/calc/invariants.md — I-10 и таблица CONFIDENCE_PAIRS",
    "claims": [
      {
        "id": "C1",
        "text": "У объектов воды с заполненным flow_chosen присутствует flow_confidence; хотя бы один такой объект проверен.",
        "expect": [
          {
            "match": {
              "event": "WATER.OBJECTS",
              "detail.flow_checked": {"gte": 1},
              "detail.flow_conf_ok": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "У water_mouth с closure_index или enclosure присутствует closure_confidence; хотя бы один такой объект проверен.",
        "expect": [
          {
            "match": {
              "event": "WATER.OBJECTS",
              "detail.mouth_checked": {"gte": 1},
              "detail.mouth_conf_ok": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C3",
        "text": "Пакет с удалённой парной уверенностью получает нарушение I-10 при validate.",
        "expect": [
          {
            "match": {
              "event": "VALIDATE.FILE",
              "detail.file_name": "probe_bad_i10.json",
              "detail.has_i10": true
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0018": {
    "text": "У каждого модуля с версией алгоритма, чьи числа есть в пакете, версия записана в algo и сверяется с версией кода; расхождение даёт нарушение I-11.",
    "source": "docs/calc/invariants.md — I-11",
    "claims": [
      {
        "id": "C1",
        "text": "В собранном пакете есть версия sea и она совпадает с sea.ALGO_VERSION.",
        "expect": [
          {
            "match": {
              "event": "PACK.BUILT",
              "detail.algo_has_sea": true,
              "detail.algo_sea_matches": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Пакет с подменённой версией algo получает нарушение I-11 при validate.",
        "expect": [
          {
            "match": {
              "event": "VALIDATE.FILE",
              "detail.file_name": "probe_bad_i11.json",
              "detail.has_i11": true
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0019": {
    "text": "Флаг --dem-file у команды geosite water означает готовый вырез DEM вместо загрузки тайлов: готовый DEM должен передаваться в расчёт рельефа.",
    "source": "src/geosite/cli.py — описание общего флага --dem-file: «готовый вырез DEM (GeoTIFF) вместо загрузки тайлов»; README — офлайн-сборка из фикстур",
    "claims": [
      {
        "id": "C1",
        "text": "При вызове geosite water с --dem-file расчёт рельефа получает непустой dem_path для координаты вызова.",
        "expect": [
          {
            "match": {
              "event": "TERRAIN.MEASURE",
              "detail.water_probe_coord": true,
              "detail.dem_path_exists": true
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
>>>
<<<FILE test_scenario.py
from __future__ import annotations

import importlib
import json
import os
from pathlib import Path

import geosite


def _project_root():
    p = Path(geosite.__file__).resolve()
    for parent in p.parents:
        if (parent / "tests" / "golden").exists():
            return parent
    return Path.cwd()


def _poly(name, distance, tags):
    return {
        "kind": "sea",
        "name": name,
        "nearest_m": distance,
        "area_m2": 1e7,
        "nearest_mountain": "庚",
        "tags": tags,
    }


def _sectors(overrides=None, void=False):
    from geosite import geo

    overrides = overrides or {}
    out = []
    for name in geo.MOUNTAINS:
        rings = []
        for idx in range(4):
            ring = {"max_rel_elev_m": 5.0, "void_share": 0.0}
            if void and idx == 2:
                ring = {"max_rel_elev_m": None, "void_share": 1.0}
            elif (name, idx) in overrides:
                ring["max_rel_elev_m"] = overrides[(name, idx)]
            rings.append(ring)
        out.append({"mountain": name, "rings": rings})
    return out


def test_probe_sea_detection_cases():
    from geosite import sea

    sea.detect(water=[], coast_m=1234.5)
    sea.detect(water=[], coast_m=5432.1)
    sea.detect(water=[], coast_m=None, coast_wide_m=12345.6)

    sea.detect(water=[_poly("PROBE_BAY_ONLY", 666.5, {"natural": "bay"})], coast_m=None)

    sea.detect(
        water=[
            _poly("PROBE_HARBOUR", 700.0, {"water": "harbour"}),
            _poly("PROBE_BAY_PRIORITY", 650.0, {"natural": "bay"}),
        ],
        coast_m=None,
        wc_share=0.35,
    )
    sea.detect(
        water=[
            _poly("PROBE_LAGOON", 700.0, {"water": "lagoon"}),
            _poly("PROBE_BAY_LAGOON", 650.0, {"natural": "bay"}),
        ],
        coast_m=None,
        wc_share=0.35,
    )

    conflict = sea.detect(water=[], coast_m=None, gsw_share=0.612)
    sea.conflict_warning(conflict)
    sea.detect(water=[], coast_m=None, wc_share=0.30)
    sea.detect(
        water=[{"kind": "river", "name": "Нил", "nearest_m": 300.0}],
        coast_m=None,
        wc_share=0.297,
        gsw_share=0.02,
    )
    sea.detect(water=[], coast_m=None, coast_wide_m=None,
               wc_share=0.398, osm_water_share=0.398)
    sea.detect(water=[], coast_m=None)

    sea.detect(
        water=[{"kind": "river", "name": "PROBE_TIDAL_WIDE",
                "nearest_m": 400.0, "tidal": True}],
        coast_m=None,
        coast_wide_m=12000.0,
    )
    sea.detect(
        water=[{"kind": "river", "name": "PROBE_TIDAL_FAR",
                "nearest_m": 400.0, "tidal": True}],
        coast_m=None,
    )

    sea.detect(
        water=[_poly("PROBE_PORT_NAME Port", 666.0, {"natural": "bay"})],
        coast_m=None,
        wc_share=0.35,
    )
    sea.detect(
        water=[{"kind": "river", "name": "PROBE_NOT_LOOKED", "nearest_m": 300.0}],
        coast_m=None,
        evidence_available=False,
    )


def test_probe_sea_payload_cases():
    from geosite import sea

    lagoon = {
        "elements": [{
            "type": "way",
            "id": 1,
            "center": {"lat": 0.01, "lon": 0.0},
            "tags": {"water": "lagoon", "name": "PROBE_LAGOON"},
        }]
    }
    sea.payload_polygons(lagoon, 0.0, 0.0, radius_km=8.0)

    seamark = {
        "elements": [{
            "type": "way",
            "id": 2,
            "center": {"lat": 0.01, "lon": 0.0},
            "tags": {"seamark:type": "harbour", "name": "PROBE_SEAMARK_HARBOUR"},
        }]
    }
    sea.payload_polygons(seamark, 0.0, 0.0, radius_km=8.0)

    node_sea = {
        "elements": [{
            "type": "node",
            "id": 3,
            "lat": 0.01,
            "lon": 0.0,
            "tags": {"place": "sea", "name": "PROBE_SEA_NODE"},
        }]
    }
    sea.payload_polygons(node_sea, 0.0, 0.0, radius_km=8.0)

    sea._query(0.0, 0.0, 8000)


def test_probe_model_facing_cases():
    from geosite import cli

    m = {"probe_case": "SOUTH_HILL", "sectors": _sectors({("午", 2): 777.0})}
    cli._model_facing(m)

    m = {"probe_case": "NORTH_HILL", "sectors": _sectors({("子", 2): 777.0})}
    cli._model_facing(m)

    m = {
        "probe_case": "MESO",
        "sectors": _sectors({
            ("子", 0): 999.0,
            ("子", 1): 888.0,
            ("午", 2): 333.0,
            ("子", 3): 666.0,
        }),
    }
    cli._model_facing(m)

    m = {"probe_case": "VOID", "sectors": _sectors(void=True)}
    cli._model_facing(m)


def test_probe_pack_cli(tmp_path):
    from geosite import cli

    fx = _project_root() / "tests" / "golden" / "sydney" / "fixtures"
    if not (fx / "dem.tif").exists() or not (fx / "osm-water.json.gz").exists():
        return

    out = tmp_path / "pack-user"
    args = [
        "pack", "-33.8688, 151.2093",
        "--facing", "180",
        "--year", "2018",
        "--offline",
        "--osm-file", str(fx / "osm-water.json.gz"),
        "--dem-file", str(fx / "dem.tif"),
        "--out", str(out),
    ]
    if (fx / "worldcover.tif").exists():
        args += ["--worldcover-file", str(fx / "worldcover.tif")]
    for flag, fname in (
        ("--coast-file", "coast.json.gz"),
        ("--coast-wide-file", "coast-wide.json.gz"),
        ("--sea-file", "sea.json.gz"),
        ("--osm-file-wide", "osm-water-wide.json.gz"),
    ):
        if (fx / fname).exists():
            args += [flag, str(fx / fname)]

    old = os.environ.get("GEOSITE_DECLINATION_YEAR")
    os.environ["GEOSITE_DECLINATION_YEAR"] = "2026.5"
    try:
        try:
            cli.main(args)
        except Exception:
            pass
    finally:
        if old is None:
            os.environ.pop("GEOSITE_DECLINATION_YEAR", None)
        else:
            os.environ["GEOSITE_DECLINATION_YEAR"] = old


def test_probe_water_demfile(tmp_path):
    from geosite import cli

    fx = _project_root() / "tests" / "golden" / "sydney" / "fixtures"
    dem = fx / "dem.tif"
    if not dem.exists():
        return

    empty = tmp_path / "empty-overpass.json"
    empty.write_text('{"elements": []}', encoding="utf-8")
    args = [
        "water", "-33.8638, 151.2083",
        "--offline",
        "--dem-file", str(dem),
        "--osm-file", str(empty),
    ]
    try:
        cli.main(args)
    except Exception:
        pass


def test_probe_validate_conflicts(tmp_path):
    root = _project_root()
    src = root / "examples" / "london-city" / "site_pack.json"
    if not src.exists():
        return
    try:
        validate = importlib.import_module("geosite.validate")
    except Exception:
        return

    data = json.loads(src.read_text(encoding="utf-8"))
    algo = data.get("algo")
    if isinstance(algo, dict) and algo:
        key = sorted(algo)[0]
        algo[key] = "999.999.999-probe"
        p = tmp_path / "probe_bad_i11.json"
        p.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        try:
            validate.validate_file(str(p))
        except Exception:
            pass

    data = json.loads(src.read_text(encoding="utf-8"))
    changed = False
    for w in data.get("water") or []:
        if isinstance(w, dict) and w.get("flow_chosen") is not None:
            w.pop("flow_confidence", None)
            changed = True
            break
    if not changed:
        for w in data.get("water") or []:
            mouth = w.get("water_mouth") if isinstance(w, dict) else None
            if isinstance(mouth, dict) and (
                mouth.get("closure_index") is not None or mouth.get("enclosure") is not None
            ):
                mouth.pop("closure_confidence", None)
                changed = True
                break
    if changed:
        p = tmp_path / "probe_bad_i10.json"
        p.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        try:
            validate.validate_file(str(p))
        except Exception:
            pass
>>>
<<<FILE bugs.json
{
  "REQ-0003#C1": "sea.detect отбрасывает площади bay/harbour/lagoon, если нет дополнительного подтверждения (берег, прилив или снимок ≥30 %). Документ docs/calc/sea.md требует считать любой OSM-признак polygon самостоятельным признаком моря и давать present=true; в этом сценарии код даёт present=false и удаляет polygon из evidence.",
  "REQ-0004#C1": "KIND_PRIORITY начинается с bay, поэтому при одновременных harbour и bay выбирается bay. docs/calc/sea.md задаёт старшинство harbour → lagoon → bay → estuary → ocean, то есть должен выбираться harbour.",
  "REQ-0004#C2": "KIND_PRIORITY ставит bay выше lagoon; по docs/calc/sea.md лагуна старше залива, должен выбираться lagoon.",
  "REQ-0007#C1": "В sea.detect есть дополнительная ветка INLAND_EXPLAINS_RATIO: при OSM-доле внутренней воды ≥70 % от спутниковой она возвращает present=false. docs/calc/sea.md, правило 3, не содержит этого исключения: при отсутствии морских OSM-признаков и снимке ≥30 % результат обязан быть present=null, confidence=low.",
  "REQ-0008#C1": "Признак tidal проверяет только coast_m ≤ 15 км и игнорирует coast_wide_m. Если берег найден только в расширенном круге (coast_m=None, coast_wide_m=12000), приливная вода не считается признаком моря, хотя docs/calc/sea.md разрешает берег в пределах 15 км.",
  "REQ-0009#C1": "sea.payload_polygons явно отфильтровывает water=lagoon (если нет natural=bay), хотя таблица docs/calc/sea.md включает water=lagoon в площади-признаки моря.",
  "REQ-0009#C2": "sea._query запрашивает water только по шаблону ^(bay|harbour|strait)$, без lagoon. Поэтому sea.fetch_payload не получает water=lagoon, хотя docs/calc/sea.md включает эту разметку в признак polygon.",
  "REQ-0009#C3": "sea.payload_polygons отбрасывает объект с одним seamark:type=harbour, если у него нет natural=bay, water=... или place=sea/ocean. docs/calc/sea.md перечисляет seamark:* как самостоятельный признак площади моря.",
  "REQ-0010#C1": "sea.payload_polygons вычисляет расстояние только по полю center. У Overpass-узла place=sea|ocean координаты лежат в lat/lon, поэтому расстояние остаётся None, хотя docs/calc/sea.md требует evidence с числами, а _query сам запрашивает такие узлы.",
  "REQ-0019#C1": "cmd_water/common принимает --dem-file, но cmd_water не передаёт args.dem_file как dem_path в terrain.measure_site (в отличие от _measure/cmd_terrain). При офлайн-вызове geosite water --dem-file расчёт рельефа не получает готовый DEM и пытается идти другим путём загрузки DEM."
}
>>>
