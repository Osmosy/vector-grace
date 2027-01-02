<!-- model: deepseek-v4.1-flash finish: stop usage: {"prompt_tokens": 41986, "completion_tokens": 69309, "total_tokens": 111295, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 52510}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0478833, "allowance": 0.02872998, "tokens": {"input": 41986, "output": 69309, "reasoning": 52510, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "HGT читается как int16 big-endian, а значение -32768 (нет данных) превращается в NaN, а не в высоту.",
    "source": "docs/calc/dem.md; описание read_hgt и test_read_hgt_decodes_and_marks_nodata",
    "claims": [
      {
        "id": "C1",
        "text": "После чтения HGT с отметкой -32768 в результате присутствует NaN.",
        "expect": [
          {
            "match": {
              "event": "DEM.READ_HGT",
              "detail.has_nan": true
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "Если основной источник Copernicus недоступен, load_dem берёт SRTM и явно сообщает источник srtm.",
    "source": "README.md, раздел «Ловушки»; docs/calc/dem.md; docstring load_dem",
    "claims": [
      {
        "id": "C1",
        "text": "При падении Copernicus возвращённый рельеф имеет source=srtm и подпись SRTM.",
        "expect": [
          {
            "match": {
              "event": "DEM.LOAD_DEM",
              "detail.source": "srtm",
              "detail.label_has_srtm": true
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "Выборка тайлов DEM по bbox включает все целочисленные градусные тайлы, покрывающие диапазон.",
    "source": "src/geosite/dem.py: tiles_for_bbox; docs/calc/dem.md",
    "claims": [
      {
        "id": "C1",
        "text": "Для bbox 51.2…52.8, -0.2…0.2 выбираются два значения широты и два значения долготы.",
        "expect": [
          {
            "match": {
              "event": "DEM.TILES",
              "detail.probe_case": true,
              "detail.lat_count": 2,
              "detail.lon_count": 2
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "SRTM-тайлы 1×1° собираются в единую мозаику без сдвига соседнего тайла: их общая граница должна совпадать, а не дублироваться лишним столбцом/строкой.",
    "source": "docs/calc/dem.md, раздел про SRTM; src/geosite/dem.py: _load_srtm — «все тайлы одного размера и одной сетки 1°»",
    "claims": [
      {
        "id": "C1",
        "text": "В синтетической мозаике из двух соседних тайлов восточная часть выборки, заходящая за границу 1°, получает значения восточного тайла.",
        "expect": [
          {
            "match": {
              "event": "DEM.SRTM_MOSAIC",
              "detail.probe_case": true,
              "detail.max_gt500": true
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "Выборка высоты из DemGrid вне покрытия сетки должна давать NaN: вне сетки нет данных.",
    "source": "docs/calc/dem.md: DemGrid.point_value — выборка из сетки; src/geosite/dem.py: data — NaN где нет данных",
    "claims": [
      {
        "id": "C1",
        "text": "Точка чуть севернее/западнее верхнего левого угла сетки читается как NaN, а не как ячейка [0,0].",
        "expect": [
          {
            "match": {
              "event": "DEM.SMOOTH",
              "detail.probe_marker": true,
              "detail.outside_is_nan": true
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "trim_water сохраняет воду, находящуюся в пределах порога, включая воду на расстоянии 0 м от участка.",
    "source": "src/geosite/pack.py: trim_water и константы RIVER_KEEP_M/OTHER_KEEP_M/WATERBODY_KEEP_M",
    "claims": [
      {
        "id": "C1",
        "text": "Видимый водоток с nearest_m = 0.0 остаётся в отфильтрованном пакете.",
        "expect": [
          {
            "match": {
              "event": "PACK.TRIM_WATER",
              "detail.zero_case": true,
              "detail.zero_kept": true
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0007": {
    "text": "_prune выбрасывает пустые поля и необязательные null, но сохраняет явные null для полей из KEEP_NULL, а также 0 и false.",
    "source": "src/geosite/pack.py: docstring _prune и KEEP_NULL",
    "claims": [
      {
        "id": "C1",
        "text": "flow_dem_dir/confidence/water_share сохраняются как null, foo и пустые контейнеры удаляются, ноль и false сохраняются.",
        "expect": [
          {
            "match": {
              "event": "PACK.PRUNE",
              "detail.flow_dem_dir_null": true,
              "detail.confidence_null": true,
              "detail.nested_water_share_null": true,
              "detail.foo_dropped": true,
              "detail.empty_list_dropped": true,
              "detail.empty_dict_dropped": true,
              "detail.nested_drop_dropped": true,
              "detail.zero_kept": true,
              "detail.false_kept": true
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0008": {
    "text": "У площадного водного объекта удаляются речные поля (вход/выход, слияния, врата и т. п.), но сохраняются его собственные поля.",
    "source": "src/geosite/pack.py: AREA_DROP и _strip_area_fields; README E-018",
    "claims": [
      {
        "id": "C1",
        "text": "Для geom=area исчезают in_mountain, confluences и water_mouth, а nearest_m и name остаются.",
        "expect": [
          {
            "match": {
              "event": "PACK.STRIP_AREA",
              "detail.is_area": true,
              "detail.dropped_in_mountain": true,
              "detail.dropped_confluences": true,
              "detail.dropped_mouth": true,
              "detail.kept_nearest": true,
              "detail.kept_name": true
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0009": {
    "text": "_dump_pack оставляет валидный JSON, размещает воду по одному объекту на строку и не оставляет служебный placeholder.",
    "source": "src/geosite/pack.py: docstring _dump_pack",
    "claims": [
      {
        "id": "C1",
        "text": "Синтетический пакет с двумя объектами воды разбирается как JSON, содержит два объекта и не содержит placeholder.",
        "expect": [
          {
            "match": {
              "event": "PACK.DUMP",
              "detail.valid_json": true,
              "detail.water_len": 2,
              "detail.no_placeholder": true
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0010": {
    "text": "Атрибуция WorldCover добавляется только когда слой покрова действительно считан; базовая атрибуция OSM/Copernicus присутствует всегда.",
    "source": "src/geosite/pack.py: _attribution; README «Атрибуция»",
    "claims": [
      {
        "id": "C1",
        "text": "Без слоя покрова есть OSM/Copernicus и нет WorldCover.",
        "expect": [
          {
            "match": {
              "event": "PACK.ATTRIBUTION",
              "detail.cover_present": false,
              "detail.has_osm": true,
              "detail.has_copernicus": true,
              "detail.has_wc": false
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Со слоем покрова добавляется строка WorldCover.",
        "expect": [
          {
            "match": {
              "event": "PACK.ATTRIBUTION",
              "detail.cover_present": true,
              "detail.has_wc": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C3",
        "text": "Без слоя покрова строка WorldCover не появляется.",
        "expect": [
          {
            "none": {
              "event": "PACK.ATTRIBUTION",
              "detail.cover_present": false,
              "detail.has_wc": true
            }
          }
        ]
      }
    ]
  },
  "REQ-0011": {
    "text": "build_pack записывает site_pack.json схемы site_pack/2, 24 сектора и схемы розы/горизонта в figures.",
    "source": "README.md «Что делает»; src/geosite/pack.py: build_pack; test_pack_roundtrip",
    "claims": [
      {
        "id": "C1",
        "text": "После сборки существуют site_pack.json, rose24.svg, horizon.svg; в результате 24 сектора и схема site_pack/2.",
        "expect": [
          {
            "match": {
              "event": "PACK.BUILD",
              "detail.schema": "site_pack/2",
              "detail.sectors": 24,
              "detail.site_pack_exists": true,
              "detail.rose_exists": true,
              "detail.horizon_exists": true
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0012": {
    "text": "I-07 проверяет видимое русло ближе 3 км, но не считает скрытой воду с hidden_share меньше 0.8: порог исключения — visible=false или hidden_share ≥ 0.8.",
    "source": "docs/calc/invariants.md, I-07; README «Скрытая вода»",
    "claims": [
      {
        "id": "C1",
        "text": "Видимая река с hidden_share=0.1, длиной 800 м и углом 90°, у которой вход и выход в одной горе, даёт нарушение I-07.",
        "expect": [
          {
            "match": {
              "event": "VALIDATE.RUN",
              "detail.case": "probe_i07_hidden_low",
              "detail.has_I07": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Скрытая река с hidden_share=0.9 и visible=false не даёт I-07.",
        "expect": [
          {
            "match": {
              "event": "VALIDATE.RUN",
              "detail.case": "probe_i07_hidden_high",
              "detail.has_I07": false
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0013": {
    "text": "Для старых пакетов без length_2km_m I-07 проверяется по прежнему признаку crossings_2km ≥ 2, без дополнительного требования crossing_angle_deg.",
    "source": "docs/calc/invariants.md, I-07a",
    "claims": [
      {
        "id": "C1",
        "text": "Пакет без length_2km_m и без crossing_angle_deg, но с crossings_2km=2 и одинаковыми горами входа/выхода, даёт I-07.",
        "expect": [
          {
            "match": {
              "event": "VALIDATE.RUN",
              "detail.case": "probe_i07_old_no_angle",
              "detail.has_I07": true
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0014": {
    "text": "Петля (I-05) допустима только при ratio ≥ 3 одновременно с поворотом русла ≥ 180° и площадью кольца ≥ 0.05·gap²; иначе это не петля и должно фиксироваться нарушением I-05.",
    "source": "README.md, таблица «Вода»; docs/calc/invariants.md, I-05",
    "claims": [
      {
        "id": "C1",
        "text": "Запись loop с ratio=4, turn_deg=90 и area_k=1.0 невалидна и даёт I-05.",
        "expect": [
          {
            "match": {
              "event": "VALIDATE.RUN",
              "detail.case": "probe_i05_bad_turn",
              "detail.has_I05": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Запись loop с ratio=4, turn_deg=270 и area_k=0.01 невалидна и даёт I-05.",
        "expect": [
          {
            "match": {
              "event": "VALIDATE.RUN",
              "detail.case": "probe_i05_bad_area",
              "detail.has_I05": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C3",
        "text": "Корректная петля с ratio=4, turn_deg=270, area_k=1.0 не даёт I-05.",
        "expect": [
          {
            "match": {
              "event": "VALIDATE.RUN",
              "detail.case": "probe_i05_good",
              "detail.has_I05": false
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0015": {
    "text": "I-11 требует, чтобы у каждого модуля, чьи числа присутствуют в пакете, была записана его версия; при наличии версии она должна совпадать с версией кода.",
    "source": "docs/calc/invariants.md, I-11",
    "claims": [
      {
        "id": "C1",
        "text": "Пакет с блоком land_cover, но без algo.landcover даёт I-11.",
        "expect": [
          {
            "match": {
              "event": "VALIDATE.RUN",
              "detail.case": "probe_i11_landcover_missing",
              "detail.has_I11": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Несовпадающая версия water в algo даёт I-11.",
        "expect": [
          {
            "match": {
              "event": "VALIDATE.RUN",
              "detail.case": "probe_i11_mismatch",
              "detail.has_I11": true
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0016": {
    "text": "Поля с эвристикой обязаны иметь парную уверенность; в частности water_mouth.closure_index требует closure_confidence.",
    "source": "docs/calc/invariants.md, I-10; validate.py CONFIDENCE_PAIRS",
    "claims": [
      {
        "id": "C1",
        "text": "water_mouth с closure_index без closure_confidence даёт I-10.",
        "expect": [
          {
            "match": {
              "event": "VALIDATE.RUN",
              "detail.case": "probe_i10_missing_confidence",
              "detail.has_I10": true
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0017": {
    "text": "I-07b объяснимое совпадение горы входа и выхода пишется предупреждением с причиной, кроме случая «вне круга выборки».",
    "source": "docs/calc/invariants.md, I-07b",
    "claims": [
      {
        "id": "C1",
        "text": "Причина «короткий кусок» у ближнего русла превращается в предупреждение.",
        "expect": [
          {
            "match": {
              "event": "VALIDATE.WARNINGS",
              "detail.case": "probe_warn_short",
              "detail.has_short": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Причина «вне круга выборки» не превращается в предупреждение.",
        "expect": [
          {
            "match": {
              "event": "VALIDATE.WARNINGS",
              "detail.case": "probe_warn_outside",
              "detail.count": 0
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0018": {
    "text": "Правило выбора доли воды выбирает OSM при приливной отмели и выбирает снимок, когда OSM слеп (axis_line).",
    "source": "README.md, таблица «Вода», строка «Калибровка»; tests/test_calibrate.py",
    "claims": [
      {
        "id": "C1",
        "text": "При причине axis_line выбирается значение снимка 0.35.",
        "expect": [
          {
            "match": {
              "event": "CALIBRATE.CHOOSE",
              "detail.reason": "axis_line",
              "detail.chosen": {
                "gte": 0.349,
                "lte": 0.351
              }
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "При причине tidal_flat выбирается OSM-значение 0.49.",
        "expect": [
          {
            "match": {
              "event": "CALIBRATE.CHOOSE",
              "detail.reason": "tidal_flat",
              "detail.chosen": {
                "gte": 0.489,
                "lte": 0.491
              }
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0019": {
    "text": "Секторный расчёт гор возвращает все 24 горы по 15°.",
    "source": "README.md «Что именно считается»; tests/test_terrain.py",
    "claims": [
      {
        "id": "C1",
        "text": "mountain_sectors возвращает 24 сектора.",
        "expect": [
          {
            "match": {
              "event": "TERRAIN.MOUNTAINS",
              "detail.n_sectors": 24
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0020": {
    "text": "Уклон и экспозиция считаются по градиенту высот: плоскость, падающая к югу, имеет южную экспозицию 180°.",
    "source": "README.md «Точка»; tests/test_terrain.py: test_slope_and_aspect_on_plane_falling_south",
    "claims": [
      {
        "id": "C1",
        "text": "На тестовой плоскости уклон около 11.3°, экспозиция около 180°.",
        "expect": [
          {
            "match": {
              "event": "TERRAIN.GRADIENT",
              "detail.slope_center": {
                "gte": 10.0,
                "lte": 12.5
              },
              "detail.aspect_center": {
                "gte": 178.0,
                "lte": 182.0
              }
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0021": {
    "text": "Четыре духа считаются от оси участка, а не от сторон света; левый (дракон) и правый (тигр) меняются местами при повороте фасада, и разница дракон−тигр отражает рельеф.",
    "source": "README.md «Четыре духа»; tests/test_terrain.py: test_four_spirits_follow_axis_not_cardinal",
    "claims": [
      {
        "id": "C1",
        "text": "Результат содержит осевые стороны back/front/left/right.",
        "expect": [
          {
            "match": {
              "event": "TERRAIN.SPIRITS",
              "detail.has_axis_keys": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "При фасаде на юг восточный холм оказывается слева: left_rel > 50, left_vs_right > 40.",
        "expect": [
          {
            "match": {
              "event": "TERRAIN.SPIRITS",
              "detail.left_rel": {
                "gt": 50
              },
              "detail.left_vs_right": {
                "gt": 40
              }
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0022": {
    "text": "Драконья жила поднимается по градиенту к локальному максимуму, даёт перепад и длину; на плоской равнине не уходит далеко и не даёт подъёма.",
    "source": "README.md «Драконья жила»; tests/test_terrain.py",
    "claims": [
      {
        "id": "C1",
        "text": "На конусе перепад жилы больше 50 м.",
        "expect": [
          {
            "match": {
              "event": "TERRAIN.VEIN",
              "detail.drop_m": {
                "gt": 50
              }
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "На плоской равнине перепад ≈0 и длина не больше 2 км.",
        "expect": [
          {
            "match": {
              "event": "TERRAIN.VEIN",
              "detail.drop_m": {
                "lte": 0.001
              },
              "detail.length_km": {
                "lte": 2.0
              }
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0023": {
    "text": "Описание точки содержит уклон и форму из допустимого набора гребень/низина/склон/уступ.",
    "source": "README.md «Точка»; tests/test_terrain.py: test_point_description_shapes",
    "claims": [
      {
        "id": "C1",
        "text": "В результате point_description есть slope_deg и shape из допустимого множества.",
        "expect": [
          {
            "match": {
              "event": "TERRAIN.POINT",
              "detail.slope_present": true,
              "detail.shape": {
                "in": [
                  "склон",
                  "гребень",
                  "низина",
                  "плоско / уступ"
                ]
              }
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0024": {
    "text": "Скрытая вода распознаётся по тегам tunnel=culvert, covered=yes, location=underground, а обычная река скрытой не считается.",
    "source": "README.md, строка «Скрытая вода»; tests/test_water.py: test_hidden_water_detection",
    "claims": [
      {
        "id": "C1",
        "text": "Встречаются результаты is_hidden=true для скрытых тегов и false для обычной реки.",
        "expect": [
          {
            "match": {
              "event": "WATER.HIDDEN",
              "detail.result": true
            },
            "min": 1
          },
          {
            "match": {
              "event": "WATER.HIDDEN",
              "detail.result": false
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0025": {
    "text": "Труба — свойство всей линии: hidden_share ≥ 0.8 делает водоток culvert/невидимым, малая доля скрытого оставляет его видимой рекой; труба всегда получает правило течения 0, приливная река — правило 2.",
    "source": "README.md «Скрытая вода» и «Направление течения»; tests/test_water.py",
    "claims": [
      {
        "id": "C1",
        "text": "Линия с hidden_share≈0.1 остаётся kind=river и visible=true.",
        "expect": [
          {
            "match": {
              "event": "WATER.MEASURE",
              "detail.partly_case": true,
              "detail.kind": "river",
              "detail.visible_true": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Линия с hidden_share≥0.9 становится kind=culvert и visible=false.",
        "expect": [
          {
            "match": {
              "event": "WATER.MEASURE",
              "detail.buried_case": true,
              "detail.kind": "culvert",
              "detail.visible_false": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C3",
        "text": "Для culvert правило течения равно 0.",
        "expect": [
          {
            "match": {
              "event": "WATER.MEASURE",
              "detail.kind": "culvert",
              "detail.flow_rule": 0
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C4",
        "text": "Для приливной реки правило течения равно 2.",
        "expect": [
          {
            "match": {
              "event": "WATER.MEASURE",
              "detail.tidal": true,
              "detail.flow_rule": 2
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0026": {
    "text": "Склейка рек соединяет непрерывные куски и алиасы имён, не соединяет далёкие/разные реки, а русла вокруг острова оставляет отдельными линиями.",
    "source": "README.md раздел «Вода»; tests/test_water.py",
    "claims": [
      {
        "id": "C1",
        "text": "Из двух непрерывных кусков получается одна линия.",
        "expect": [
          {
            "match": {
              "event": "WATER.MERGE",
              "detail.n_in": 2,
              "detail.n_out": 1
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Два далёких или разноимённых куска остаются двумя линиями.",
        "expect": [
          {
            "match": {
              "event": "WATER.MERGE",
              "detail.n_in": 2,
              "detail.n_out": 2
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C3",
        "text": "Четыре куска вокруг острова дают две линии — главное русло и второе русло.",
        "expect": [
          {
            "match": {
              "event": "WATER.MERGE",
              "detail.n_in": 4,
              "detail.n_out": 2
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0027": {
    "text": "Петля определяется только при ratio ≥ 3, повороте ≥ 180° и площади кольца ≥ 0.05·gap²; на прямой петли нет, а положение участка различает inside/outside.",
    "source": "README.md, строка «Петля или изгиб»; tests/test_water.py",
    "claims": [
      {
        "id": "C1",
        "text": "Обнаруженная петля удовлетворяет всем трём критериям.",
        "expect": [
          {
            "match": {
              "event": "WATER.LOOP",
              "detail.is_loop": true,
              "detail.ratio": {
                "gte": 3.0
              },
              "detail.turn_deg": {
                "gte": 180.0
              },
              "detail.area_k": {
                "gte": 0.05
              }
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "На прямой линии _detect_loop возвращает None.",
        "expect": [
          {
            "match": {
              "event": "WATER.LOOP",
              "detail.has_result": false
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C3",
        "text": "Положение участка относительно петли бывает inside и outside*.",
        "expect": [
          {
            "match": {
              "event": "WATER.LOOP",
              "detail.inside_position": true
            },
            "min": 1
          },
          {
            "match": {
              "event": "WATER.LOOP",
              "detail.outside_position": true
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0028": {
    "text": "Слияния находятся для разных водотоков, различают canal_junction и ограничиваются не более чем пятью слияниями на линию.",
    "source": "README.md, таблица «Вода», строка «Слияния»; tests/test_water.py",
    "claims": [
      {
        "id": "C1",
        "text": "Встречаются результаты с найденными слияниями.",
        "expect": [
          {
            "match": {
              "event": "WATER.CONFLUENCE",
              "detail.total": {
                "gt": 0
              }
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Слияние реки с каналом получает тип canal_junction.",
        "expect": [
          {
            "match": {
              "event": "WATER.CONFLUENCE",
              "detail.has_canal_junction": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C3",
        "text": "Ни у одной линии число слияний не превышает пяти.",
        "expect": [
          {
            "none": {
              "event": "WATER.CONFLUENCE",
              "detail.max_per": {
                "gt": 5
              }
            }
          }
        ]
      }
    ]
  },
  "REQ-0029": {
    "text": "Положение участка между ветвями и обрезка русла окном сохраняют исходные границы выборки и определяются по геометрии.",
    "source": "README.md, строки про излучину/русло; tests/test_water.py",
    "claims": [
      {
        "id": "C1",
        "text": "site_between_branches возвращает true и false на соответствующих конфигурациях.",
        "expect": [
          {
            "match": {
              "event": "WATER.BRANCHES",
              "detail.between": true
            },
            "min": 1
          },
          {
            "match": {
              "event": "WATER.BRANCHES",
              "detail.between": false
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "clip_runs_near для линии через окно возвращает диапазон индексов (0,2).",
        "expect": [
          {
            "match": {
              "event": "WATER.CLIP",
              "detail.n_runs": 1,
              "detail.first_start": 0,
              "detail.first_end": 2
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


def _arg(args, name, pos=None, default=None):
    if isinstance(args, dict):
        if name in args:
            return args[name]
        if pos is not None:
            if pos in args:
                return args[pos]
            if str(pos) in args:
                return args[str(pos)]
    return default


def _field(obj, name, default=None):
    if isinstance(obj, dict):
        return obj.get(name, default)
    return getattr(obj, name, default)


def _seq_from_args(args):
    if isinstance(args, dict):
        for value in args.values():
            if isinstance(value, (list, tuple)):
                return value
    return []


def _line_from_args(args):
    if isinstance(args, dict):
        for value in args.values():
            if isinstance(value, dict) and "hidden_share" in value:
                return value
            if hasattr(value, "hidden_share"):
                return value
    return None


def _float_or_none(value):
    try:
        if value is None:
            return None
        value = float(value)
        if math.isnan(value):
            return None
        return value
    except Exception:
        return None


def prove_read_hgt(args, result):
    try:
        import numpy as np

        arr, transform = result
        nan_count = int(np.isnan(arr).sum())
        emit("DEM.READ_HGT", req=["REQ-0001"], detail={
            "has_nan": nan_count > 0,
            "nan_count": nan_count,
            "shape0": int(arr.shape[0]),
            "transform_f": float(transform.f),
        })
    except Exception as exc:
        emit("DEM.READ_HGT", req=["REQ-0001"], detail={"probe_error": str(exc)})


def prove_load_dem(args, result):
    try:
        source = getattr(result, "source", None)
        label = str(getattr(result, "label", "") or "")
        emit("DEM.LOAD_DEM", req=["REQ-0002"], detail={
            "source": source,
            "label_has_srtm": "srtm" in label.lower(),
        })
    except Exception as exc:
        emit("DEM.LOAD_DEM", req=["REQ-0002"], detail={"probe_error": str(exc)})


def prove_tiles_for_bbox(args, result):
    try:
        lat_min = _arg(args, "lat_min", 0)
        lat_max = _arg(args, "lat_max", 1)
        lon_min = _arg(args, "lon_min", 2)
        lon_max = _arg(args, "lon_max", 3)
        lats = sorted({int(x[0]) for x in result})
        lons = sorted({int(x[1]) for x in result})
        probe_case = (
            lat_min is not None and lat_max is not None
            and lon_min is not None and lon_max is not None
            and abs(float(lat_min) - 51.2) < 1e-9
            and abs(float(lat_max) - 52.8) < 1e-9
            and abs(float(lon_min) - (-0.2)) < 1e-9
            and abs(float(lon_max) - 0.2) < 1e-9
        )
        emit("DEM.TILES", req=["REQ-0003"], detail={
            "probe_case": probe_case,
            "lat_count": len(lats),
            "lon_count": len(lons),
            "n_tiles": len(result),
        })
    except Exception as exc:
        emit("DEM.TILES", req=["REQ-0003"], detail={"probe_error": str(exc)})


def prove_smooth(args, result):
    try:
        window = _float_or_none(_arg(args, "window_m", 1))
        grid = result
        transform = grid.transform
        step = float(grid.resolution_m)
        point = grid.point_value(
            float(transform.c) - 0.2 * step,
            float(transform.f) + 0.2 * step,
        )
        outside_is_nan = bool(math.isnan(float(point)))
        emit("DEM.SMOOTH", req=["REQ-0005"], detail={
            "probe_marker": window is not None and abs(window - 311.0) < 1e-9,
            "outside_is_nan": outside_is_nan,
            "window_m": window,
        })
    except Exception as exc:
        emit("DEM.SMOOTH", req=["REQ-0005"], detail={"probe_error": str(exc)})


def prove_load_srtm(args, result):
    try:
        import numpy as np

        lat = _float_or_none(_arg(args, "lat", 0))
        lon = _float_or_none(_arg(args, "lon", 1))
        radius = _float_or_none(_arg(args, "radius_km", 2))
        data = result.data
        finite = data[np.isfinite(data)]
        max_value = float(finite.max()) if finite.size else None
        emit("DEM.SRTM_MOSAIC", req=["REQ-0004"], detail={
            "probe_case": (
                lat is not None and lon is not None and radius is not None
                and abs(lat - 0.5) < 1e-9
                and abs(lon - 0.95) < 1e-9
                and abs(radius - 22.0) < 1e-9
            ),
            "max_gt500": max_value is not None and max_value > 500.0,
            "max_value": max_value,
        })
    except Exception as exc:
        emit("DEM.SRTM_MOSAIC", req=["REQ-0004"], detail={"probe_error": str(exc)})


def prove_trim_water(args, result):
    try:
        objects = _arg(args, "objects", 0, []) or []
        kept = list(result or [])
        zero_present = any(
            _float_or_none(_field(item, "nearest_m")) == 0.0
            for item in objects
        )
        zero_kept = any(
            _float_or_none(_field(item, "nearest_m")) == 0.0
            for item in kept
        )
        emit("PACK.TRIM_WATER", req=["REQ-0006"], detail={
            "zero_case": zero_present,
            "zero_kept": zero_kept,
            "n_in": len(objects),
            "n_out": len(kept),
        })
    except Exception as exc:
        emit("PACK.TRIM_WATER", req=["REQ-0006"], detail={"probe_error": str(exc)})


def prove_prune(args, result):
    try:
        value = _arg(args, "value", 0)
        if not isinstance(value, dict) or "probe_marker" not in value:
            return
        res = result if isinstance(result, dict) else {}
        nested = res.get("nested") if isinstance(res.get("nested"), dict) else {}
        emit("PACK.PRUNE", req=["REQ-0007"], detail={
            "flow_dem_dir_null": ("flow_dem_dir" in res and res.get("flow_dem_dir") is None),
            "confidence_null": ("confidence" in res and res.get("confidence") is None),
            "nested_water_share_null": ("water_share" in nested and nested.get("water_share") is None),
            "foo_dropped": "foo" not in res,
            "empty_list_dropped": "empty_list" not in res,
            "empty_dict_dropped": "empty_dict" not in res,
            "nested_drop_dropped": "drop" not in nested,
            "zero_kept": res.get("zero") == 0,
            "false_kept": res.get("false_value") is False,
        })
    except Exception as exc:
        emit("PACK.PRUNE", req=["REQ-0007"], detail={"probe_error": str(exc)})


def prove_strip_area(args, result):
    try:
        props = _arg(args, "props", 0)
        if not isinstance(props, dict) or "probe_marker" not in props:
            return
        res = result if isinstance(result, dict) else {}
        emit("PACK.STRIP_AREA", req=["REQ-0008"], detail={
            "is_area": props.get("geom") == "area",
            "dropped_in_mountain": "in_mountain" not in res,
            "dropped_confluences": "confluences" not in res,
            "dropped_mouth": "water_mouth" not in res,
            "kept_nearest": "nearest_m" in res,
            "kept_name": "name" in res,
        })
    except Exception as exc:
        emit("PACK.STRIP_AREA", req=["REQ-0008"], detail={"probe_error": str(exc)})


def prove_dump_pack(args, result):
    try:
        payload = _arg(args, "payload", 0)
        if not isinstance(payload, dict) or "probe_marker" not in payload:
            return
        text = str(result)
        parsed = None
        valid = False
        try:
            parsed = json.loads(text)
            valid = True
        except Exception:
            valid = False
        water = parsed.get("water") if isinstance(parsed, dict) else None
        emit("PACK.DUMP", req=["REQ-0009"], detail={
            "valid_json": valid,
            "water_len": len(water) if isinstance(water, list) else None,
            "no_placeholder": "__WATER_PLACEHOLDER__" not in text,
        })
    except Exception as exc:
        emit("PACK.DUMP", req=["REQ-0009"], detail={"probe_error": str(exc)})


def prove_attribution(args, result):
    try:
        cover = _arg(args, "cover", 0)
        lines = [str(x) for x in (result or [])]
        text = " | ".join(lines)
        emit("PACK.ATTRIBUTION", req=["REQ-0010"], detail={
            "cover_present": bool(cover),
            "has_osm": "OpenStreetMap" in text,
            "has_copernicus": "Copernicus" in text,
            "has_wc": "WorldCover" in text,
        })
    except Exception as exc:
        emit("PACK.ATTRIBUTION", req=["REQ-0010"], detail={"probe_error": str(exc)})


def prove_build_pack(args, result):
    try:
        out_dir_value = _arg(args, "out_dir", None)
        out_dir = Path(out_dir_value) if out_dir_value is not None else None
        schema = getattr(result, "schema_id", None) or getattr(result, "schema", None)
        sectors = getattr(result, "sectors", []) or []
        emit("PACK.BUILD", req=["REQ-0011"], detail={
            "schema": schema,
            "sectors": len(sectors),
            "site_pack_exists": bool(out_dir and (out_dir / "site_pack.json").exists()),
            "rose_exists": bool(out_dir and (out_dir / "figures" / "rose24.svg").exists()),
            "horizon_exists": bool(out_dir and (out_dir / "figures" / "horizon.svg").exists()),
        })
    except Exception as exc:
        emit("PACK.BUILD", req=["REQ-0011"], detail={"probe_error": str(exc)})


def prove_validate(args, result):
    try:
        pack = _arg(args, "pack", 0, {}) or {}
        query = pack.get("query") if isinstance(pack, dict) else None
        case = query.get("input") if isinstance(query, dict) else None
        codes = set()
        for item in (result or []):
            if isinstance(item, dict) and item.get("code"):
                codes.add(item["code"])
        emit("VALIDATE.RUN", req=[
            "REQ-0012", "REQ-0013", "REQ-0014", "REQ-0015", "REQ-0016"
        ], detail={
            "case": case,
            "has_I05": "I-05" in codes,
            "has_I07": "I-07" in codes,
            "has_I10": "I-10" in codes,
            "has_I11": "I-11" in codes,
            "has_I14": "I-14" in codes,
            "has_I15": "I-15" in codes,
        })
    except Exception as exc:
        emit("VALIDATE.RUN", req=["REQ-0012"], detail={"probe_error": str(exc)})


def prove_validate_warnings(args, result):
    try:
        pack = _arg(args, "pack", 0, {}) or {}
        query = pack.get("query") if isinstance(pack, dict) else None
        case = query.get("input") if isinstance(query, dict) else None
        items = [str(x) for x in (result or [])]
        joined = " | ".join(items)
        emit("VALIDATE.WARNINGS", req=["REQ-0017"], detail={
            "case": case,
            "count": len(items),
            "has_short": "короткий кусок" in joined,
        })
    except Exception as exc:
        emit("VALIDATE.WARNINGS", req=["REQ-0017"], detail={"probe_error": str(exc)})


def prove_calibrate_choose(args, result):
    try:
        reason = None
        if isinstance(args, dict):
            for key, value in args.items():
                if key == "reason" and isinstance(value, str):
                    reason = value
                    break
            if reason is None:
                for value in args.values():
                    if isinstance(value, str):
                        reason = value
                        break
        emit("CALIBRATE.CHOOSE", req=["REQ-0018"], detail={
            "reason": reason,
            "chosen": _float_or_none(result),
        })
    except Exception as exc:
        emit("CALIBRATE.CHOOSE", req=["REQ-0018"], detail={"probe_error": str(exc)})


def prove_calibrate_reason(args, result):
    try:
        emit("CALIBRATE.REASON", req=["REQ-0018"], detail={"reason": result})
    except Exception as exc:
        emit("CALIBRATE.REASON", req=["REQ-0018"], detail={"probe_error": str(exc)})


def prove_mountain_sectors(args, result):
    try:
        sectors = list(result or [])
        emit("TERRAIN.MOUNTAINS", req=["REQ-0019"], detail={
            "n_sectors": len(sectors),
        })
    except Exception as exc:
        emit("TERRAIN.MOUNTAINS", req=["REQ-0019"], detail={"probe_error": str(exc)})


def prove_terrain_gradient(args, result):
    try:
        slope, aspect = result
        h, w = slope.shape
        r, c = h // 2, w // 2
        emit("TERRAIN.GRADIENT", req=["REQ-0020"], detail={
            "slope_center": _float_or_none(slope[r, c]),
            "aspect_center": _float_or_none(aspect[r, c]),
        })
    except Exception as exc:
        emit("TERRAIN.GRADIENT", req=["REQ-0020"], detail={"probe_error": str(exc)})


def prove_four_spirits(args, result):
    try:
        res = result if isinstance(result, dict) else {}
        left = res.get("left") if isinstance(res.get("left"), dict) else {}
        has_axis_keys = all(k in res for k in ("back", "front", "left", "right"))
        emit("TERRAIN.SPIRITS", req=["REQ-0021"], detail={
            "has_axis_keys": has_axis_keys,
            "left_rel": _float_or_none(left.get("rel_elev_m")),
            "left_vs_right": _float_or_none(res.get("left_vs_right")),
        })
    except Exception as exc:
        emit("TERRAIN.SPIRITS", req=["REQ-0021"], detail={"probe_error": str(exc)})


def prove_dragon_vein(args, result):
    try:
        emit("TERRAIN.VEIN", req=["REQ-0022"], detail={
            "length_km": _float_or_none(_field(result, "length_km")),
            "drop_m": _float_or_none(_field(result, "drop_m")),
            "bends": _field(result, "bends"),
            "saddles": _field(result, "saddles"),
        })
    except Exception as exc:
        emit("TERRAIN.VEIN", req=["REQ-0022"], detail={"probe_error": str(exc)})


def prove_point_description(args, result):
    try:
        res = result if isinstance(result, dict) else {}
        emit("TERRAIN.POINT", req=["REQ-0023"], detail={
            "shape": res.get("shape"),
            "slope_present": res.get("slope_deg") is not None,
        })
    except Exception as exc:
        emit("TERRAIN.POINT", req=["REQ-0023"], detail={"probe_error": str(exc)})


def prove_water_hidden(args, result):
    try:
        emit("WATER.HIDDEN", req=["REQ-0024"], detail={"result": bool(result)})
    except Exception as exc:
        emit("WATER.HIDDEN", req=["REQ-0024"], detail={"probe_error": str(exc)})


def prove_merge_by_name(args, result):
    try:
        seq = _seq_from_args(args)
        merged = list(result or [])
        emit("WATER.MERGE", req=["REQ-0026"], detail={
            "n_in": len(seq),
            "n_out": len(merged),
            "max_ways": max([int(getattr(x, "ways", 0) or 0) for x in merged], default=0),
        })
    except Exception as exc:
        emit("WATER.MERGE", req=["REQ-0026"], detail={"probe_error": str(exc)})


def prove_measure_feature(args, result):
    try:
        line = _line_from_args(args)
        hs = _float_or_none(_field(line, "hidden_share")) if line is not None else None
        kind = _field(result, "kind")
        visible = _field(result, "visible")
        flow_rule = _field(result, "flow_rule")
        tidal = bool(_field(result, "tidal"))
        emit("WATER.MEASURE", req=["REQ-0025"], detail={
            "kind": kind,
            "visible_true": visible is True,
            "visible_false": visible is False,
            "flow_rule": int(flow_rule) if isinstance(flow_rule, (int,)) else flow_rule,
            "tidal": tidal,
            "partly_case": hs is not None and abs(hs - 0.1) < 0.02,
            "buried_case": hs is not None and hs >= 0.9,
            "hidden_share": hs,
        })
    except Exception as exc:
        emit("WATER.MEASURE", req=["REQ-0025"], detail={"probe_error": str(exc)})


def prove_detect_loop(args, result):
    try:
        if result is None:
            emit("WATER.LOOP", req=["REQ-0027"], detail={
                "has_result": False,
                "is_loop": False,
                "inside_position": False,
                "outside_position": False,
            })
            return
        res = result if isinstance(result, dict) else {}
        pos = res.get("site_position")
        emit("WATER.LOOP", req=["REQ-0027"], detail={
            "has_result": True,
            "is_loop": bool(res.get("is_loop")),
            "ratio": _float_or_none(res.get("ratio")),
            "turn_deg": _float_or_none(res.get("turn_deg")),
            "area_k": _float_or_none(res.get("area_k")),
            "site_position": pos,
            "inside_position": pos == "inside",
            "outside_position": isinstance(pos, str) and pos.startswith("outside"),
        })
    except Exception as exc:
        emit("WATER.LOOP", req=["REQ-0027"], detail={"probe_error": str(exc)})


def prove_find_confluences(args, result):
    try:
        mapping = result if isinstance(result, dict) else {}
        lengths = [len(v) for v in mapping.values() if isinstance(v, (list, tuple))]
        kinds = []
        for items in mapping.values():
            for item in (items or []):
                if isinstance(item, dict) and item.get("kind") is not None:
                    kinds.append(item.get("kind"))
        emit("WATER.CONFLUENCE", req=["REQ-0028"], detail={
            "total": sum(lengths),
            "max_per": max(lengths, default=0),
            "has_canal_junction": "canal_junction" in kinds,
        })
    except Exception as exc:
        emit("WATER.CONFLUENCE", req=["REQ-0028"], detail={"probe_error": str(exc)})


def prove_site_between_branches(args, result):
    try:
        res = result if isinstance(result, dict) else {}
        emit("WATER.BRANCHES", req=["REQ-0029"], detail={
            "between": bool(res.get("between_branches")),
        })
    except Exception as exc:
        emit("WATER.BRANCHES", req=["REQ-0029"], detail={"probe_error": str(exc)})


def prove_clip_runs_near(args, result):
    try:
        runs = list(result or [])
        first = runs[0] if runs else None
        emit("WATER.CLIP", req=["REQ-0029"], detail={
            "n_runs": len(runs),
            "first_start": first[0] if first is not None and len(first) > 0 else None,
            "first_end": first[1] if first is not None and len(first) > 1 else None,
        })
    except Exception as exc:
        emit("WATER.CLIP", req=["REQ-0029"], detail={"probe_error": str(exc)})


PROVE = {
    "geosite.dem:read_hgt": prove_read_hgt,
    "geosite.dem:load_dem": prove_load_dem,
    "geosite.dem:tiles_for_bbox": prove_tiles_for_bbox,
    "geosite.dem:smooth": prove_smooth,
    "geosite.dem:_load_srtm": prove_load_srtm,
    "geosite.pack:trim_water": prove_trim_water,
    "geosite.pack:_prune": prove_prune,
    "geosite.pack:_strip_area_fields": prove_strip_area,
    "geosite.pack:_dump_pack": prove_dump_pack,
    "geosite.pack:_attribution": prove_attribution,
    "geosite.pack:build_pack": prove_build_pack,
    "geosite.validate:validate": prove_validate,
    "geosite.validate:warnings": prove_validate_warnings,
    "geosite.calibrate:choose": prove_calibrate_choose,
    "geosite.calibrate:reason_for": prove_calibrate_reason,
    "geosite.terrain:mountain_sectors": prove_mountain_sectors,
    "geosite.terrain:gradient": prove_terrain_gradient,
    "geosite.terrain:four_spirits": prove_four_spirits,
    "geosite.terrain:dragon_vein": prove_dragon_vein,
    "geosite.terrain:point_description": prove_point_description,
    "geosite.water:is_hidden": prove_water_hidden,
    "geosite.water:merge_by_name": prove_merge_by_name,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:_detect_loop": prove_detect_loop,
    "geosite.water:find_confluences": prove_find_confluences,
    "geosite.water:site_between_branches": prove_site_between_branches,
    "geosite.water:clip_runs_near": prove_clip_runs_near,
}
>>>
<<<FILE test_scenario.py
from __future__ import annotations

import gzip
from pathlib import Path

import numpy as np
from affine import Affine
from rasterio.warp import Resampling

from geosite import dem
from geosite import pack as pack_mod
from geosite import validate as validate_mod
from geosite.dem import DemGrid
from geosite.water import WaterMetrics
from geosite.water_pack import to_objects


def _base_pack(case: str) -> dict:
    return {
        "schema": "site_pack/2",
        "query": {"input": case, "kind": "point", "resolved_by": "probe"},
        "site": {"lat": 0.0, "lon": 0.0, "elev_m": 30.0, "precision": "point", "utm_epsg": 32630},
        "orientation": {
            "facing_true_deg": 180.0,
            "facing_mountain": "午",
            "sitting_mountain": "子",
            "source": "model",
            "confidence": "low",
            "near_boundary": False,
        },
        "chart_year": {"value": 2026, "source": "current_year"},
        "sectors": [{
            "mountain": "子",
            "from_deg": 352.5,
            "to_deg": 7.5,
            "rings": [{
                "r_km": [2.0, 8.0],
                "max_rel_elev_m": 10.0,
                "mean_rel_elev_m": 2.0,
                "horizon_deg": 0.5,
                "hill_share": 0.2,
                "water_share": None,
                "peaks": [],
            }],
        }],
        "four_spirits": {
            "back": {"rel_elev_m": 5.0, "dist_km": 2.0, "continuity": 0.5},
            "front": {"rel_elev_m": 0.0, "dist_km": 1.0, "continuity": 0.2},
            "left": {"rel_elev_m": 3.0, "dist_km": 1.5, "continuity": 0.4},
            "right": {"rel_elev_m": 2.0, "dist_km": 1.2, "continuity": 0.3},
            "left_vs_right": 1.0,
        },
        "water": [{
            "id": "osm-A-river",
            "name": "A",
            "kind": "river",
            "geom": "line",
            "nearest_m": 500.0,
            "in_mountain": "坤",
            "out_mountain": "辰",
            "visible": True,
            "bend": "outer",
            "crossings_2km": 2,
            "crossing_angle_deg": 90.0,
            "length_2km_m": 800.0,
            "loop": None,
            "confluences": [],
            "flow_chosen": "downstream_toward_end",
            "flow_rule": 1,
            "flow_confidence": "high",
            "water_mouth": None,
        }],
        "quality": {"dem": "test", "warnings": [], "notes": []},
        "algo": dict(validate_mod.CODE_VERSIONS),
        "attribution": [],
    }


def _water_metric(nearest_m: float):
    return WaterMetrics(
        id="osm-probe-river",
        name="Probe",
        kind="river",
        order=None,
        nearest_m=nearest_m,
        in_mountain="坤",
        out_mountain="辰",
        bend="outer",
        bend_kind="bend",
        curvature_radius_m=2000.0,
        straight_at_site=False,
        confluences=[],
        water_mouth=None,
        outflow_visible=True,
        flow_osm_dir="downstream_toward_end",
        flow_dem_dir="downstream_toward_end",
        flow_chosen="downstream_toward_end",
        flow_rule=1,
        flow_confidence="medium",
        flow_agree=True,
        flow_ways_share=0.5,
        dem_slope_m_per_km=-0.083,
        dem_slope_snr=0.39,
        dem_reason=None,
        tidal=False,
        tidal_source=None,
        source="osm",
        loop=None,
        between_branches=False,
        crossings_2km=2,
        crossing_angle_deg=90.0,
    )


def test_probe_validate_cases():
    p = _base_pack("probe_i07_hidden_low")
    w = p["water"][0]
    w.update({
        "out_mountain": w["in_mountain"],
        "visible": True,
        "hidden_share": 0.1,
        "length_2km_m": 800.0,
        "crossing_angle_deg": 90.0,
    })
    validate_mod.validate(p)

    p = _base_pack("probe_i07_hidden_high")
    w = p["water"][0]
    w.update({
        "out_mountain": w["in_mountain"],
        "visible": False,
        "hidden_share": 0.9,
        "length_2km_m": 800.0,
        "crossing_angle_deg": 90.0,
    })
    validate_mod.validate(p)

    p = _base_pack("probe_i07_old_no_angle")
    w = p["water"][0]
    w.update({
        "out_mountain": w["in_mountain"],
        "visible": True,
        "crossings_2km": 2,
    })
    w.pop("length_2km_m", None)
    w.pop("crossing_angle_deg", None)
    validate_mod.validate(p)

    p = _base_pack("probe_i07_standard")
    w = p["water"][0]
    w.update({
        "out_mountain": w["in_mountain"],
        "visible": True,
        "length_2km_m": 800.0,
        "crossing_angle_deg": 90.0,
    })
    validate_mod.validate(p)

    p = _base_pack("probe_i05_bad_turn")
    p["water"][0]["loop"] = {
        "gap_m": 1000.0,
        "along_m": 4000.0,
        "ratio": 4.0,
        "turn_deg": 90.0,
        "area_k": 1.0,
        "is_loop": True,
    }
    validate_mod.validate(p)

    p = _base_pack("probe_i05_bad_area")
    p["water"][0]["loop"] = {
        "gap_m": 1000.0,
        "along_m": 4000.0,
        "ratio": 4.0,
        "turn_deg": 270.0,
        "area_k": 0.01,
        "is_loop": True,
    }
    validate_mod.validate(p)

    p = _base_pack("probe_i05_good")
    p["water"][0]["loop"] = {
        "gap_m": 1000.0,
        "along_m": 4000.0,
        "ratio": 4.0,
        "turn_deg": 270.0,
        "area_k": 1.0,
        "is_loop": True,
    }
    validate_mod.validate(p)

    p = _base_pack("probe_i11_landcover_missing")
    p["land_cover"] = {
        "water": 0.10,
        "water_wc": 0.10,
        "built": 0.50,
        "tree": 0.20,
        "open": 0.20,
    }
    p["algo"].pop("landcover", None)
    validate_mod.validate(p)

    p = _base_pack("probe_i11_mismatch")
    p["algo"]["water"] = "0.0.0"
    validate_mod.validate(p)

    p = _base_pack("probe_i10_missing_confidence")
    p["water"][0]["water_mouth"] = {
        "mountain": "乙",
        "closure_index": 0.01,
        "width_m": 100.0,
    }
    validate_mod.validate(p)


def test_probe_validate_warnings_cases():
    p = _base_pack("probe_warn_short")
    w = p["water"][0]
    w.update({
        "out_mountain": w["in_mountain"],
        "length_2km_m": 120.0,
        "crossing_angle_deg": 90.0,
        "same_mountain_reason": "короткий кусок",
    })
    validate_mod.warnings(p)

    p = _base_pack("probe_warn_outside")
    w = p["water"][0]
    w.update({
        "out_mountain": w["in_mountain"],
        "length_2km_m": 0.0,
        "same_mountain_reason": "вне круга выборки",
    })
    validate_mod.warnings(p)


def test_probe_pack_helpers():
    pack_mod._prune({
        "probe_marker": 1,
        "flow_dem_dir": None,
        "confidence": None,
        "foo": None,
        "empty_list": [],
        "empty_dict": {},
        "zero": 0,
        "false_value": False,
        "nested": {
            "water_share": None,
            "drop": None,
        },
    })

    pack_mod._strip_area_fields({
        "probe_marker": 1,
        "geom": "area",
        "name": "Basin",
        "nearest_m": 123.0,
        "in_mountain": "子",
        "confluences": [{"with": "x"}],
        "water_mouth": {"closure_index": 0.1},
    })

    pack_mod._dump_pack({
        "probe_marker": 1,
        "water": [{"id": "a", "x": 1}, {"id": "b", "x": 2}],
    })

    pack_mod._attribution(None)
    pack_mod._attribution({"tile": "probe"})

    pack_mod.trim_water(to_objects([_water_metric(0.0)]))


def test_probe_dem_helpers(tmp_path, monkeypatch):
    dem.tiles_for_bbox(51.2, 52.8, -0.2, 0.2)

    grid = DemGrid(
        np.full((20, 20), 100.0, dtype="float32"),
        Affine(100.0, 0.0, 0.0, 0.0, -100.0, 2000.0),
        "EPSG:32630",
        100.0,
    )
    dem.smooth(grid, 311.0)

    tile0 = tmp_path / "N00E000.hgt.gz"
    tile1 = tmp_path / "N00E001.hgt.gz"
    with gzip.open(tile0, "wb") as fh:
        fh.write(np.zeros((4, 4), dtype=">i2").tobytes())
    with gzip.open(tile1, "wb") as fh:
        fh.write(np.full((4, 4), 1000, dtype=">i2").tobytes())

    paths = {(0, 0): tile0, (0, 1): tile1}

    def fake_ensure_srtm_tile(lat_floor, lon_floor, **kwargs):
        return paths[(int(lat_floor), int(lon_floor))]

    monkeypatch.setattr(dem, "ensure_srtm_tile", fake_ensure_srtm_tile)
    dem._load_srtm(
        0.5,
        0.95,
        22.0,
        epsg=32631,
        resolution_m=1000.0,
        resampling=Resampling.nearest,
    )
>>>
<<<FILE bugs.json
{
  "REQ-0004#C1": "В _load_srtm мозаика SRTM склеивает тайлы без учёта общей граничной строки/столбца: каждый следующий тайл ставится со сдвигом на один пиксель (1″). Из-за этого восточный тайл начинается позже реальной границы 1°, и часть выборки получает NaN/данные не того тайла.",
  "REQ-0005#C1": "DemGrid.point_value делает int(row) и int(col) до проверки границ. Для координат в интервале (-1, 0) Python int даёт 0, поэтому точка чуть севернее или западнее сетки ошибочно читается как ячейка [0, 0], а не как NaN.",
  "REQ-0006#C1": "trim_water вычисляет nearest = item.nearest_m or 1e9. Расстояние 0.0 ложно считается отсутствующим и заменяется на 1e9, поэтому водоток, проходящий прямо через участок, отбрасывается из пакета.",
  "REQ-0012#C1": "В проверке I-07 стоит условие not water.get(\"hidden_share\"), то есть исключается любое ненулевое значение hidden_share. По документации исключение действует только при visible=false или hidden_share ≥ 0.8; видимая река с hidden_share=0.1 должна проверяться.",
  "REQ-0013#C1": "Для пакетов без length_2km_m условие I-07 всё равно требует (crossing_angle_deg or 0) ≥ 30. Документ задаёт для старых пакетов прежний признак crossings_2km ≥ 2 без требования угла.",
  "REQ-0014#C1": "I-05 считает нарушением отсутствие поворота и площади одновременно через логическое И: (turn < 180 and area_k < 0.05). Петля с ratio ≥ 3, но только с недостаточным поворотом (или только с недостаточной площадью) проходит проверку, хотя по правилу нужны оба условия.",
  "REQ-0014#C2": "I-05 не отклоняет loop с ratio ≥ 3, поворотом ≥ 180°, но площадью кольца меньше 0.05·gap²: условие проверки площади связано через И с условием поворота.",
  "REQ-0015#C1": "I-11 проверяет наличие версии только для water и terrain, а для остальных модулей сверяет версию лишь если поле уже присутствует. Пакет с land_cover без algo.landcover не получает нарушения, хотя версия модуля, чьи числа есть в пакете, обязана быть записана."
}
>>>
