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
