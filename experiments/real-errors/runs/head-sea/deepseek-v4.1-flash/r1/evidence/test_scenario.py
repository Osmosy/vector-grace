from __future__ import annotations


def test_scenario_standalone_bay_polygon():
    from geosite import sea

    sea.detect(
        water=[
            {
                "kind": "sea",
                "name": "Alpha",
                "nearest_m": 600.0,
                "tags": {"natural": "bay"},
            }
        ],
        coast_m=None,
        coast_wide_m=None,
        wc_share=None,
        gsw_share=None,
    )


def test_scenario_wide_coast_with_bay_polygon():
    from geosite import sea

    sea.detect(
        water=[
            {
                "kind": "sea",
                "name": "Alpha",
                "nearest_m": 600.0,
                "tags": {"natural": "bay"},
            }
        ],
        coast_m=None,
        coast_wide_m=12000.0,
        wc_share=None,
        gsw_share=None,
    )


def test_scenario_kind_precedence():
    from geosite import sea

    sea.detect(
        water=[
            {
                "kind": "sea",
                "name": "Alpha",
                "nearest_m": 700.0,
                "tags": {"water": "bay"},
            },
            {
                "kind": "sea",
                "name": "Beta",
                "nearest_m": 800.0,
                "tags": {"water": "harbour"},
            },
        ],
        coast_m=None,
        wc_share=0.60,
    )


def test_scenario_port_name_is_not_harbour():
    from geosite import sea

    sea.detect(
        water=[
            {
                "kind": "sea",
                "name": "Port Test",
                "nearest_m": 500.0,
                "tags": {"water": "bay"},
            }
        ],
        coast_m=None,
        wc_share=0.40,
    )


def test_scenario_no_data_sea():
    from geosite import sea

    sea.detect(
        water=[],
        coast_m=None,
        coast_wide_m=None,
        wc_share=None,
        gsw_share=None,
    )


def test_scenario_payload_lagoon_node_and_bay():
    from geosite import sea

    payload = {
        "elements": [
            {
                "type": "way",
                "id": 1,
                "center": {"lat": 0.001, "lon": 0.001},
                "tags": {"natural": "bay", "name": "Alpha"},
            },
            {
                "type": "way",
                "id": 2,
                "center": {"lat": 0.001, "lon": 0.002},
                "tags": {"water": "lagoon", "name": "Beta"},
            },
            {
                "type": "node",
                "id": 3,
                "lat": 0.002,
                "lon": 0.0,
                "tags": {"place": "sea", "name": "Gamma"},
            },
        ]
    }
    sea.payload_polygons(payload, 0.0, 0.0)
