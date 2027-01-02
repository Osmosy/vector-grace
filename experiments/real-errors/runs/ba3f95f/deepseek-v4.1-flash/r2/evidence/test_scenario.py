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
