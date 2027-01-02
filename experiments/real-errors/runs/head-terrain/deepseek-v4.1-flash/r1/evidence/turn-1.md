<!-- model: deepseek-v4.1-flash finish: stop usage: {"prompt_tokens": 30151, "completion_tokens": 61919, "total_tokens": 92070, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 51296}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.04167405, "allowance": 0.02500443, "tokens": {"input": 30151, "output": 61919, "reasoning": 51296, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "polar_frame возвращает для каждого пикселя расстояние и истинный азимут от точки участка; в UTM учитывается сходимость меридианов, в азимутальной проекции поправка нулевая.",
    "source": "src/geosite/terrain.py: polar_frame docstring; README, раздел «Азимуты истинные»",
    "claims": [
      {
        "id": "C1",
        "text": "При явно заданной поправке азимут и расстояние до пикселя совпадают с независимо посчитанными по координатам сетки.",
        "expect": [
          {
            "match": {
              "event": "TERRAIN.POLAR",
              "detail.explicit_offset": true,
              "detail.bearing_ok": true,
              "detail.dist_ok": true
            },
            "min": 1
          },
          {
            "none": {
              "event": "TERRAIN.POLAR",
              "detail.explicit_offset": true,
              "detail.bearing_ok": false
            }
          },
          {
            "none": {
              "event": "TERRAIN.POLAR",
              "detail.explicit_offset": true,
              "detail.dist_ok": false
            }
          }
        ]
      },
      {
        "id": "C2",
        "text": "Без явной поправки на небольшой UTM-сетке азимут пикселя совпадает с истинным геодезическим азимутом.",
        "expect": [
          {
            "match": {
              "event": "TERRAIN.POLAR",
              "detail.small_grid": true,
              "detail.explicit_offset": false,
              "detail.default_true_az_ok": true
            },
            "min": 1
          },
          {
            "none": {
              "event": "TERRAIN.POLAR",
              "detail.small_grid": true,
              "detail.explicit_offset": false,
              "detail.default_true_az_ok": false
            }
          }
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "sector_slice корректно отбирает точки полуинтервального сектора, в том числе при переходе через 360°.",
    "source": "src/geosite/terrain.py: sector_slice docstring; README, «24 горы»",
    "claims": [
      {
        "id": "C1",
        "text": "Для сектора 352.5°…7.5° точки у 359°, 0° и 5° входят в сектор, а 7.5° и 180° не входят.",
        "expect": [
          {
            "match": {
              "event": "TERRAIN.SLICE",
              "detail.has_wrap": true,
              "detail.all_ok": true
            },
            "min": 1
          },
          {
            "none": {
              "event": "TERRAIN.SLICE",
              "detail.has_wrap": true,
              "detail.all_ok": false
            }
          }
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "mountain_sectors даёт 24 горы по 15° и кольца с максимумом, средним превышением, углом горизонта, долей возвышенностей и азимутом максимального луча; пустые пиксели не считаются нулём, а дают null и void_share.",
    "source": "README, «Что именно считается / 24 горы»; src/geosite/terrain.py: mountain_sectors и комментарии G4.4/S5",
    "claims": [
      {
        "id": "C1",
        "text": "Результат всегда содержит 24 горы в каноническом порядке и по одному кольцу на каждый запрошенный интервал.",
        "expect": [
          {
            "match": {
              "event": "TERRAIN.SECTORS",
              "detail.dims_ok": true,
              "detail.names_ok": true
            },
            "min": 1
          },
          {
            "none": {
              "event": "TERRAIN.SECTORS",
              "detail.dims_ok": false
            }
          },
          {
            "none": {
              "event": "TERRAIN.SECTORS",
              "detail.names_ok": false
            }
          }
        ]
      },
      {
        "id": "C2",
        "text": "Числовые метрики колец согласованы: max не меньше mean, доли лежат в 0…1, а азимут горизонта находится внутри своего 15-градусного сектора.",
        "expect": [
          {
            "match": {
              "event": "TERRAIN.SECTORS",
              "detail.metrics_sane": true,
              "detail.horizon_ok": true
            },
            "min": 1
          },
          {
            "none": {
              "event": "TERRAIN.SECTORS",
              "detail.metrics_sane": false
            }
          },
          {
            "none": {
              "event": "TERRAIN.SECTORS",
              "detail.horizon_ok": false
            }
          }
        ]
      },
      {
        "id": "C3",
        "text": "Кольцо, целиком состоящее из пустот, имеет null вместо высот и долю возвышенностей, а не нулевые измерения.",
        "expect": [
          {
            "match": {
              "event": "TERRAIN.SECTORS",
              "detail.full_void_count": {"gt": 0},
              "detail.void_null_ok": true
            },
            "min": 1
          },
          {
            "none": {
              "event": "TERRAIN.SECTORS",
              "detail.full_void_count": {"gt": 0},
              "detail.void_null_ok": false
            }
          }
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "Четыре духа считаются от оси участка: спереди — по фасаду, сзади — противоположно фасаду, слева — на 90° против часовой стрелки от фасада, справа — на 90° по часовой; left_vs_right равен разнице высот слева и справа.",
    "source": "README, «Четыре духа»; src/geosite/terrain.py: four_spirits docstring",
    "claims": [
      {
        "id": "C1",
        "text": "Холм на востоке при фасаде на север попадает вправо, а при фасаде на юг — влево.",
        "expect": [
          {
            "match": {
              "event": "TERRAIN.SPIRITS",
              "detail.facing_deg": 0,
              "detail.right_rel_elev_m": {"gt": 50},
              "detail.left_lt_right": true
            },
            "min": 1
          },
          {
            "match": {
              "event": "TERRAIN.SPIRITS",
              "detail.facing_deg": 180,
              "detail.left_rel_elev_m": {"gt": 50},
              "detail.left_gt_right": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Холм на юге при фасаде на север попадает в спину и не попадает вперёд.",
        "expect": [
          {
            "match": {
              "event": "TERRAIN.SPIRITS",
              "detail.facing_deg": 0,
              "detail.back_rel_elev_m": {"gt": 50},
              "detail.front_rel_elev_m": {"lt": 5}
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C3",
        "text": "Структура ответа и разница left_vs_right согласованы с полями сторон; непрерывность лежит в 0…1, расстояние не превышает мезо-охват.",
        "expect": [
          {
            "match": {
              "event": "TERRAIN.SPIRITS",
              "detail.metrics_ok": true
            },
            "min": 1
          },
          {
            "none": {
              "event": "TERRAIN.SPIRITS",
              "detail.metrics_ok": false
            }
          },
          {
            "none": {
              "event": "TERRAIN.SPIRITS",
              "detail.lv_ok": false
            }
          }
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "Драконья жила — восхождение от точки до локального максимума: длина пути соответствует фактическим шагам, перепад и вершина согласованы, изгибы и сёдла неотрицательны; при отсутствии подъёма допускаются только несколько плоских шагов, а не спуск и не блуждание.",
    "source": "README, «Драконья жила»; src/geosite/terrain.py: dragon_vein docstring и комментарий о «плоских» шагах",
    "claims": [
      {
        "id": "C1",
        "text": "Путь начинается в точке участка, length_km равен сумме длин сегментов пути, drop_m согласован с peak_elev и z0, а bends/saddles неотрицательны.",
        "expect": [
          {
            "match": {
              "event": "TERRAIN.VEIN",
              "detail.path_first_ok": true,
              "detail.length_consistent": true,
              "detail.drop_consistent": true,
              "detail.nonnegative": true
            },
            "min": 1
          },
          {
            "none": {
              "event": "TERRAIN.VEIN",
              "detail.path_first_ok": false
            }
          },
          {
            "none": {
              "event": "TERRAIN.VEIN",
              "detail.length_consistent": false
            }
          },
          {
            "none": {
              "event": "TERRAIN.VEIN",
              "detail.drop_consistent": false
            }
          },
          {
            "none": {
              "event": "TERRAIN.VEIN",
              "detail.nonnegative": false
            }
          }
        ]
      },
      {
        "id": "C2",
        "text": "Если рядом с точкой есть заметно более высокая точка, жила поднимается, а не заканчивается с нулевым или отрицательным перепадом.",
        "expect": [
          {
            "match": {
              "event": "TERRAIN.VEIN",
              "detail.rising_neighbor": true
            },
            "min": 1
          },
          {
            "none": {
              "event": "TERRAIN.VEIN",
              "detail.rising_neighbor": true,
              "detail.drop_m": {"lte": 0}
            }
          }
        ]
      },
      {
        "id": "C3",
        "text": "На плоской равнине жила не уходит дальше разрешённых нескольких плоских шагов.",
        "expect": [
          {
            "match": {
              "event": "TERRAIN.VEIN",
              "detail.flat_local_max": true
            },
            "min": 1
          },
          {
            "none": {
              "event": "TERRAIN.VEIN",
              "detail.flat_local_max": true,
              "detail.length_km": {"gt": 2.1}
            }
          }
        ]
      },
      {
        "id": "C4",
        "text": "В локальном максимуме с пологим спуском меньше метра на шаг жила не должна уходить вниз или осциллировать: допустимы лишь плоские шаги, длина не больше предела плоских шагов и перепад не отрицательный.",
        "expect": [
          {
            "match": {
              "event": "TERRAIN.VEIN",
              "detail.soft_local_max": true
            },
            "min": 1
          },
          {
            "none": {
              "event": "TERRAIN.VEIN",
              "detail.soft_local_max": true,
              "detail.length_km": {"gt": 2.1}
            }
          },
          {
            "none": {
              "event": "TERRAIN.VEIN",
              "detail.soft_local_max": true,
              "detail.drop_m": {"lt": -0.1}
            }
          }
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "point_description измеряет уклон, экспозицию и форму места; если окрестность не измерена, форма обязана быть «не измерено», а не «склон» или «плоско»; точка вне сетки получает «вне сетки».",
    "source": "README, «Точка»; src/geosite/terrain.py: point_description и комментарий S5",
    "claims": [
      {
        "id": "C1",
        "text": "Единственный измеренный пиксель без измеренных соседей не даёт уклона и формы склона/плоскости: форма должна быть «не измерено».",
        "expect": [
          {
            "match": {
              "event": "TERRAIN.POINT",
              "detail.single_measured_pixel": true
            },
            "min": 1
          },
          {
            "none": {
              "event": "TERRAIN.POINT",
              "detail.single_measured_pixel": true,
              "detail.shape": {"ne": "не измерено"}
            }
          },
          {
            "none": {
              "event": "TERRAIN.POINT",
              "detail.single_measured_pixel": true,
              "detail.slope_present": true
            }
          }
        ]
      },
      {
        "id": "C2",
        "text": "На плоскости, падающей к югу с уклоном 0.2, point_description даёт склон около 11.3° и экспозицию около 180°.",
        "expect": [
          {
            "match": {
              "event": "TERRAIN.POINT",
              "detail.shape": "склон",
              "detail.slope_deg": {"gt": 10},
              "detail.south_aspect_ok": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C3",
        "text": "Точка далеко за пределами сетки получает форму «вне сетки».",
        "expect": [
          {
            "match": {
              "event": "TERRAIN.POINT",
              "detail.outside_grid": true,
              "detail.shape": "вне сетки"
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0007": {
    "text": "measure_site собирает полный замер рельефа; если высота точки не измерена из-за пустоты DEM, четыре духа и драконья жила не считаются, dragon_vein равен null, а причина пишется в terrain_notes.",
    "source": "src/geosite/terrain.py: measure_site, комментарий E-031; README о пустотах и неполноте пакета",
    "claims": [
      {
        "id": "C1",
        "text": "При измеренной высоте результат содержит 24 сектора, описание точки и блок драконьей жилы.",
        "expect": [
          {
            "match": {
              "event": "TERRAIN.MEASURE",
              "detail.normal_result_ok": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "При не измеренной высоте точки четыре духа не вычисляются вовсе.",
        "expect": [
          {
            "match": {
              "event": "TERRAIN.MEASURE",
              "detail.point_unmeasured": true
            },
            "min": 1
          },
          {
            "none": {
              "event": "TERRAIN.MEASURE",
              "detail.point_unmeasured": true,
              "detail.has_four_spirits": true
            }
          }
        ]
      },
      {
        "id": "C3",
        "text": "При не измеренной высоте точки dragon_vein равен null, а в terrain_notes есть причина про не измеренную высоту точки.",
        "expect": [
          {
            "match": {
              "event": "TERRAIN.MEASURE",
              "detail.point_unmeasured": true
            },
            "min": 1
          },
          {
            "none": {
              "event": "TERRAIN.MEASURE",
              "detail.point_unmeasured": true,
              "detail.dragon_vein_is_none": false
            }
          },
          {
            "none": {
              "event": "TERRAIN.MEASURE",
              "detail.point_unmeasured": true,
              "detail.has_dem_note": false
            }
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

import numpy as np
from probe import emit


def _finite(x):
    try:
        return x is not None and math.isfinite(float(x))
    except Exception:
        return False


def _adiff(a, b):
    return abs((float(a) - float(b) + 180.0) % 360.0 - 180.0)


def prove_polar(args, result):
    try:
        grid = args.get("grid")
        x0 = args.get("x0")
        y0 = args.get("y0")
        if grid is None or x0 is None or y0 is None:
            return
        tr = grid.transform
        h, w = grid.data.shape
        res_m = float(getattr(grid, "resolution_m", 0.0) or 0.0)
        small_grid = bool(res_m > 0 and max(h, w) * res_m <= 5000.0)
        off = args.get("offset_deg", None)
        explicit = off is not None

        r, c = 0, 0
        xs = tr.c + (c + 0.5) * tr.a
        ys = tr.f + (r + 0.5) * tr.e
        dx, dy = xs - x0, ys - y0

        detail = {
            "explicit_offset": bool(explicit),
            "small_grid": small_grid,
            "valid_shape_ok": bool(getattr(result, "valid").shape == grid.data.shape),
        }

        if explicit:
            expected_b = (math.degrees(math.atan2(dx, dy)) + float(off)) % 360.0
            got_b = float(result.bearing[r, c])
            expected_d = math.hypot(dx, dy)
            got_d = float(result.dist[r, c])
            detail["offset_deg"] = float(off)
            detail["bearing_ok"] = bool(_adiff(got_b, expected_b) <= 0.05)
            detail["dist_ok"] = bool(abs(got_d - expected_d) <= max(1e-3, 1e-6 * expected_d))
        elif small_grid and getattr(grid, "crs", None) is not None:
            # Независимая проверка истинного азимута через геодезию WGS84.
            ok = None
            try:
                from pyproj import Geod, Transformer

                to_geo = Transformer.from_crs(grid.crs, "EPSG:4326", always_xy=True)
                lon0, lat0 = to_geo.transform(x0, y0)
                lon1, lat1 = to_geo.transform(xs, ys)
                az12, _, geod_dist = Geod(ellps="WGS84").inv(lon0, lat0, lon1, lat1)
                if geod_dist and geod_dist > 1.0:
                    got_b = float(result.bearing[r, c])
                    ok = bool(_adiff(got_b, az12) <= 0.25)
            except Exception:
                ok = None
            if ok is not None:
                detail["default_true_az_ok"] = ok

        emit("TERRAIN.POLAR", req=["REQ-0001"], detail=detail)
    except Exception:
        return


def prove_sector_slice(args, result):
    try:
        bearing = args.get("bearing")
        lo = args.get("lo")
        hi = args.get("hi")
        if bearing is None or lo is None or hi is None:
            return
        arr = np.asarray(bearing, dtype=float)
        if arr.size > 10:
            return
        lo_n = float(lo) % 360.0
        hi_n = float(hi) % 360.0
        if lo_n <= hi_n:
            expected = (arr >= lo_n) & (arr < hi_n)
        else:
            expected = (arr >= lo_n) | (arr < hi_n)
        got = np.asarray(result, dtype=bool)
        emit(
            "TERRAIN.SLICE",
            req=["REQ-0002"],
            detail={
                "n": int(arr.size),
                "lo": lo_n,
                "hi": hi_n,
                "has_wrap": bool(lo_n > hi_n),
                "all_ok": bool(got.shape == expected.shape and np.array_equal(got, expected)),
            },
        )
    except Exception:
        return


def prove_mountain_sectors(args, result):
    try:
        from geosite import geo as geo_mod

        sectors = list(result)
        rings_arg = args.get("rings")
        if rings_arg is None:
            expected_rings = [(0.0, 0.5), (0.5, 2.0), (2.0, 8.0), (8.0, 50.0)]
        else:
            expected_rings = list(rings_arg)
        n_expected = len(expected_rings)

        dims_ok = len(sectors) == 24
        names = [getattr(s, "name", None) for s in sectors]
        try:
            names_ok = names == list(geo_mod.MOUNTAINS)
        except Exception:
            names_ok = len(names) == 24 and all(isinstance(n, str) for n in names)

        metrics_sane = True
        horizon_ok = True
        full_void_count = 0
        void_null_ok = True

        for idx, sector in enumerate(sectors):
            rings = list(getattr(sector, "rings", []))
            if len(rings) != n_expected:
                dims_ok = False
            center = idx * 15.0
            for ring in rings:
                mx = ring.get("max_rel_elev_m")
                mn = ring.get("mean_rel_elev_m")
                hz = ring.get("horizon_deg")
                az = ring.get("horizon_azimuth")
                hs = ring.get("hill_share")
                vs = ring.get("void_share")

                if vs is not None and abs(float(vs) - 1.0) < 1e-9:
                    full_void_count += 1
                    if (
                        mx is not None
                        or mn is not None
                        or hz is not None
                        or az is not None
                        or hs is not None
                    ):
                        void_null_ok = False

                if mx is None:
                    if mn is not None or hz is not None or az is not None or hs is not None:
                        metrics_sane = False
                    continue

                if not (_finite(mx) and _finite(mn) and _finite(hz) and _finite(hs)):
                    metrics_sane = False
                    continue
                if float(mn) > float(mx) + 0.11:
                    metrics_sane = False
                if not (-0.001 <= float(hs) <= 1.001):
                    metrics_sane = False
                if az is None or not _finite(az):
                    horizon_ok = False
                else:
                    d = abs((float(az) - center + 180.0) % 360.0 - 180.0)
                    if d > 7.6:
                        horizon_ok = False

        emit(
            "TERRAIN.SECTORS",
            req=["REQ-0003"],
            detail={
                "n_sectors": len(sectors),
                "dims_ok": bool(dims_ok),
                "names_ok": bool(names_ok),
                "metrics_sane": bool(metrics_sane),
                "horizon_ok": bool(horizon_ok),
                "full_void_count": int(full_void_count),
                "void_null_ok": bool(void_null_ok),
            },
        )
    except Exception:
        return


def prove_four_spirits(args, result):
    try:
        if not isinstance(result, dict):
            return
        facing = args.get("facing_deg")
        meso = args.get("meso_km", 8.0)
        if facing is None:
            return
        meso = float(meso)
        expected_keys = {"back", "front", "left", "right", "left_vs_right"}
        keys_ok = set(result.keys()) == expected_keys
        metrics_ok = bool(keys_ok)

        values = {}
        for side in ("back", "front", "left", "right"):
            d = result.get(side)
            if not isinstance(d, dict):
                metrics_ok = False
                values[side] = None
                continue
            rel = d.get("rel_elev_m")
            dist = d.get("dist_km")
            cont = d.get("continuity")
            if not (_finite(rel) and _finite(dist) and _finite(cont)):
                metrics_ok = False
                values[side] = None
                continue
            if not (-0.001 <= float(cont) <= 1.001):
                metrics_ok = False
            if not (-0.001 <= float(dist) <= meso + 0.02):
                metrics_ok = False
            values[side] = float(rel)

        lv = result.get("left_vs_right")
        lv_ok = False
        if _finite(lv):
            if values.get("left") is not None and values.get("right") is not None:
                lv_ok = abs(float(lv) - (values["left"] - values["right"])) <= 0.11
            else:
                lv_ok = False
        else:
            metrics_ok = False

        left_v = values.get("left")
        right_v = values.get("right")
        back_v = values.get("back")
        front_v = values.get("front")

        emit(
            "TERRAIN.SPIRITS",
            req=["REQ-0004"],
            detail={
                "facing_deg": float(facing) % 360.0,
                "left_rel_elev_m": left_v,
                "right_rel_elev_m": right_v,
                "back_rel_elev_m": back_v,
                "front_rel_elev_m": front_v,
                "left_gt_right": bool(left_v is not None and right_v is not None and left_v > right_v),
                "left_lt_right": bool(left_v is not None and right_v is not None and left_v < right_v),
                "metrics_ok": bool(metrics_ok),
                "lv_ok": bool(lv_ok),
            },
        )
    except Exception:
        return


def prove_dragon_vein(args, result):
    try:
        grid = args.get("grid")
        x0 = args.get("x0")
        y0 = args.get("y0")
        z0 = args.get("z0")
        if grid is None or x0 is None or y0 is None:
            return

        path = list(getattr(result, "path", []))
        length_km = float(getattr(result, "length_km"))
        drop_m = float(getattr(result, "drop_m"))
        bends = int(getattr(result, "bends"))
        saddles = int(getattr(result, "saddles"))
        peak_elev = float(getattr(result, "peak_elev"))

        if path:
            first_ok = abs(path[0][0] - x0) < 1e-6 and abs(path[0][1] - y0) < 1e-6
        else:
            first_ok = False

        total = 0.0
        for p, q in zip(path[:-1], path[1:]):
            total += math.hypot(q[0] - p[0], q[1] - p[1])
        length_consistent = abs(total / 1000.0 - length_km) <= 0.03

        z0f = float(z0) if z0 is not None else float("nan")
        drop_consistent = True
        if math.isfinite(z0f) and math.isfinite(peak_elev) and math.isfinite(drop_m):
            drop_consistent = abs((peak_elev - z0f) - drop_m) <= 0.21

        nonnegative = bool(bends >= 0 and saddles >= 0 and length_km >= 0.0)

        steps = args.get("steps_m")
        if steps is None:
            steps = (500.0, 1000.0, 2000.0)
        else:
            steps = tuple(float(s) for s in steps)

        best = None
        if math.isfinite(z0f):
            for step in steps:
                for ang in range(0, 360, 45):
                    dx = math.cos(math.radians(ang)) * step
                    dy = math.sin(math.radians(ang)) * step
                    try:
                        zz = grid.point_value(x0 + dx, y0 + dy)
                    except Exception:
                        continue
                    if _finite(zz):
                        zzf = float(zz)
                        if best is None or zzf > best:
                            best = zzf

        soft_local_max = False
        flat_local_max = False
        rising_neighbor = False
        if best is not None and math.isfinite(z0f):
            diff_up = best - z0f
            diff_down = z0f - best
            soft_local_max = bool(0.05 < diff_down < 1.0)
            flat_local_max = bool(abs(diff_up) <= 0.02)
            rising_neighbor = bool(diff_up > 0.5)

        emit(
            "TERRAIN.VEIN",
            req=["REQ-0005"],
            detail={
                "path_first_ok": bool(first_ok),
                "length_consistent": bool(length_consistent),
                "drop_consistent": bool(drop_consistent),
                "nonnegative": bool(nonnegative),
                "length_km": length_km,
                "drop_m": drop_m if math.isfinite(drop_m) else None,
                "bends": bends,
                "saddles": saddles,
                "soft_local_max": bool(soft_local_max),
                "flat_local_max": bool(flat_local_max),
                "rising_neighbor": bool(rising_neighbor),
            },
        )
    except Exception:
        return


def prove_point_description(args, result):
    try:
        grid = args.get("grid")
        x0 = args.get("x0")
        y0 = args.get("y0")
        if grid is None or x0 is None or y0 is None or not isinstance(result, dict):
            return

        col, row = ~grid.transform @ (x0, y0)
        r, c = int(row), int(col)
        h, w = grid.data.shape
        inside = bool(0 <= r < h and 0 <= c < w)

        center_finite = False
        single = False
        if inside:
            center_finite = bool(np.isfinite(grid.data[r, c]))
            try:
                total_finite = int(np.isfinite(grid.data).sum())
            except Exception:
                total_finite = -1
            single = bool(center_finite and total_finite == 1)

        slope = result.get("slope_deg")
        aspect = result.get("aspect_deg")
        slope_present = _finite(slope)
        aspect_present = _finite(aspect)
        slope_f = float(slope) if slope_present else None
        aspect_f = float(aspect) if aspect_present else None

        south_aspect_ok = bool(
            slope_present
            and aspect_present
            and 170.0 <= float(aspect) <= 190.0
            and 10.0 <= float(slope) <= 12.0
        )

        emit(
            "TERRAIN.POINT",
            req=["REQ-0006"],
            detail={
                "outside_grid": bool(not inside),
                "center_finite": bool(center_finite),
                "single_measured_pixel": bool(single),
                "shape": result.get("shape"),
                "slope_present": bool(slope_present),
                "aspect_present": bool(aspect_present),
                "slope_deg": slope_f,
                "aspect_deg": aspect_f,
                "south_aspect_ok": south_aspect_ok,
            },
        )
    except Exception:
        return


def prove_measure_site(args, result):
    try:
        if not isinstance(result, dict):
            return

        point_unmeasured = result.get("elev_m") is None
        vein = result.get("dragon_vein")
        vein_none = vein is None
        has_four_spirits = result.get("four_spirits") is not None
        sectors = result.get("sectors") or []
        point_block = result.get("point")
        sectors_ok = len(sectors) == 24
        normal_result_ok = bool(
            (not point_unmeasured)
            and sectors_ok
            and isinstance(point_block, dict)
            and isinstance(vein, dict)
        )

        notes_raw = result.get("terrain_notes") or []
        if isinstance(notes_raw, str):
            notes_text = notes_raw
        else:
            notes_text = " ".join(str(x) for x in notes_raw)
        has_dem_note = bool("высота точки" in notes_text and "не измерен" in notes_text)

        emit(
            "TERRAIN.MEASURE",
            req=["REQ-0007"],
            detail={
                "point_unmeasured": bool(point_unmeasured),
                "dragon_vein_is_none": bool(vein_none),
                "has_four_spirits": bool(has_four_spirits),
                "has_dem_note": bool(has_dem_note),
                "sectors_24": bool(sectors_ok),
                "normal_result_ok": normal_result_ok,
            },
        )
    except Exception:
        return


PROVE = {
    "geosite.terrain:polar_frame": prove_polar,
    "geosite.terrain:sector_slice": prove_sector_slice,
    "geosite.terrain:mountain_sectors": prove_mountain_sectors,
    "geosite.terrain:four_spirits": prove_four_spirits,
    "geosite.terrain:dragon_vein": prove_dragon_vein,
    "geosite.terrain:point_description": prove_point_description,
    "geosite.terrain:measure_site": prove_measure_site,
}
>>>
<<<FILE test_scenario.py
from __future__ import annotations

import numpy as np
from affine import Affine
from pyproj import Transformer

from geosite import terrain
from geosite.dem import DemGrid

LONDON = (51.5138, -0.0984)


def _grid_values(fn, n=201, res=100.0, crs="EPSG:32630"):
    xs = (np.arange(n) + 0.5) * res
    ys = (n - np.arange(n) - 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    data = np.asarray(fn(xx, yy), dtype="float32")
    return DemGrid(data, Affine(res, 0.0, 0.0, 0.0, -res, n * res), crs, res)


def _centred_grid(x0, y0, n, res, fill, crs="EPSG:32630"):
    data = np.full((n, n), fill, dtype="float32")
    tr = Affine(res, 0.0, x0 - n * res / 2.0, 0.0, -res, y0 + n * res / 2.0)
    return DemGrid(data, tr, crs, res)


def test_scenario_polar_and_sector_slice():
    g = _grid_values(lambda x, y: np.zeros_like(x), n=21, res=100.0)
    terrain.polar_frame(g, 1050.0, 1050.0, offset_deg=90.0)

    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    x0, y0 = tr.transform(LONDON[1], LONDON[0])
    n, res = 21, 100.0
    g2 = DemGrid(
        np.zeros((n, n), dtype="float32"),
        Affine(res, 0.0, x0 - n * res / 2.0, 0.0, -res, y0 + n * res / 2.0),
        "EPSG:32630",
        res,
    )
    terrain.polar_frame(g2, x0, y0)

    bearings = np.array([0.0, 5.0, 7.49, 7.5, 180.0, 352.49, 352.5, 359.0])
    terrain.sector_slice(bearings, 352.5, 7.5)


def test_scenario_mountain_sectors():
    n, res = 161, 100.0
    cx = cy = n * res / 2.0
    g = _grid_values(
        lambda x, y: 100.0
        + 60.0
        * np.exp(-((x - cx) ** 2 + (y - (cy + 3000.0)) ** 2) / (2.0 * 800.0 ** 2)),
        n=n,
        res=res,
    )
    frame = terrain.polar_frame(g, cx, cy, offset_deg=0.0)
    terrain.mountain_sectors(g, frame, float(g.point_value(cx, cy)))

    gn = DemGrid(
        np.full((41, 41), np.nan, dtype="float32"),
        Affine(100.0, 0.0, 0.0, 0.0, -100.0, 4100.0),
        "EPSG:32630",
        100.0,
    )
    frame_n = terrain.polar_frame(gn, 2050.0, 2050.0, offset_deg=0.0)
    terrain.mountain_sectors(gn, frame_n, 0.0)


def test_scenario_four_spirits():
    n, res = 201, 200.0
    cx = cy = n * res / 2.0

    g_east = _grid_values(
        lambda x, y: 100.0
        + 80.0
        * np.exp(-((x - (cx + 3000.0)) ** 2 + (y - cy) ** 2) / (2.0 * 1000.0 ** 2)),
        n=n,
        res=res,
    )
    frame_e = terrain.polar_frame(g_east, cx, cy, offset_deg=0.0)
    z_e = float(g_east.point_value(cx, cy))
    terrain.four_spirits(g_east, frame_e, z_e, facing_deg=0.0, meso_km=8.0)
    terrain.four_spirits(g_east, frame_e, z_e, facing_deg=180.0, meso_km=8.0)

    g_south = _grid_values(
        lambda x, y: 100.0
        + 80.0
        * np.exp(-((x - cx) ** 2 + (y - (cy - 3000.0)) ** 2) / (2.0 * 1000.0 ** 2)),
        n=n,
        res=res,
    )
    frame_s = terrain.polar_frame(g_south, cx, cy, offset_deg=0.0)
    z_s = float(g_south.point_value(cx, cy))
    terrain.four_spirits(g_south, frame_s, z_s, facing_deg=0.0, meso_km=8.0)


def test_scenario_dragon_vein():
    # Конус: есть подъём к вершине.
    n, res = 201, 200.0
    cx = cy = n * res / 2.0
    peak_x, peak_y = cx + 6000.0, cy + 6000.0
    g_cone = _grid_values(
        lambda x, y: 100.0
        + 150.0
        * np.exp(-((x - peak_x) ** 2 + (y - peak_y) ** 2) / (2.0 * 3000.0 ** 2)),
        n=n,
        res=res,
    )
    z_cone = float(g_cone.point_value(cx, cy))
    terrain.dragon_vein(g_cone, cx, cy, z_cone, max_km=30.0)

    # Плоская равнина.
    n2, res2 = 201, 100.0
    c2 = n2 * res2 / 2.0
    g_flat = _grid_values(lambda x, y: 50.0 + 0.0 * x, n=n2, res=res2)
    terrain.dragon_vein(g_flat, c2, c2, 50.0, max_km=10.0)

    # Пологий локальный максимум: спуск на 0.5 м на 500 м.
    g_soft = _grid_values(
        lambda x, y: 100.0 - 0.001 * np.hypot(x - c2, y - c2),
        n=n2,
        res=res2,
    )
    z_soft = float(g_soft.point_value(c2, c2))
    terrain.dragon_vein(g_soft, c2, c2, z_soft, max_km=3.0)


def test_scenario_point_description():
    g_iso = DemGrid(
        np.full((41, 41), np.nan, dtype="float32"),
        Affine(100.0, 0.0, 0.0, 0.0, -100.0, 4100.0),
        "EPSG:32630",
        100.0,
    )
    g_iso.data[20, 20] = 123.0
    terrain.point_description(g_iso, 2050.0, 2050.0)

    n, res = 201, 100.0
    c = n * res / 2.0
    g_plane = _grid_values(lambda x, y: 300.0 + 0.2 * y, n=n, res=res)
    terrain.point_description(g_plane, c, c)
    terrain.point_description(g_plane, -99999.0, -99999.0)


def test_scenario_measure_site_void_and_normal():
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    x0, y0 = tr.transform(LONDON[1], LONDON[0])
    n, res = 81, 100.0

    g_ok = _centred_grid(x0, y0, n, res, 0.0)
    terrain.measure_site(
        LONDON[0],
        LONDON[1],
        crs="EPSG:32630",
        resolution_m=res,
        macro_grid=g_ok,
        meso_grid=g_ok,
        facing_deg=180.0,
        with_landforms=False,
    )

    g_void = _centred_grid(x0, y0, n, res, np.nan)
    terrain.measure_site(
        LONDON[0],
        LONDON[1],
        crs="EPSG:32630",
        resolution_m=res,
        macro_grid=g_void,
        meso_grid=g_void,
        facing_deg=0.0,
        with_landforms=False,
    )
>>>
<<<FILE bugs.json
{
  "REQ-0005#C4": "dragon_vein принимает спуск меньше 1 м за шаг за допустимый «плоский» шаг. На локальном максимуме с пологим спуском (0.5 м на 500 м) он уходит с вершины, возвращается к ней и осциллирует до исчерпания max_km: получена length_km=3.0 при max_km=3.0 вместо остановки. Обещан только подъём до локального максимума и несколько плоских шагов при отсутствии подъёма.",
  "REQ-0006#C1": "point_description считает окрестность измеренной, если в ней есть сам центр: при единственном конечном пикселе среди NaN lifted=0, и форма получается «склон»/«плоско / уступ» вместо «не измерено» (нарушение S5: отсутствие соседей не равно ровной площадке).",
  "REQ-0007#C2": "measure_site проверяет `if z0 is None`, хотя point_value при пустоте DEM возвращает NaN. При NaN высоты точки условие ложно, поэтому measure_site всё равно вызывает four_spirits и записывает блок четырех духов, хотя по E-031 они считаться не должны.",
  "REQ-0007#C3": "При NaN высоты точки measure_site также вызывает dragon_vein и записывает его словарь вместо null; причина «высота точки не измерена» в terrain_notes не появляется, потому что ветка E-031 не срабатывает."
}
>>>
