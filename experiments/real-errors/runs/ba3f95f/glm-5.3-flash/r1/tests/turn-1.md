<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 43378, "completion_tokens": 6579, "total_tokens": 49957, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 4096}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0097962, "allowance": 0.0097962, "tokens": {"input": 43378, "output": 6579, "reasoning": 4096, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
```python
```
<<<FILE test_model.py
"""Проверка обещаний документации (docs/calc/sea.md, README) по модулю sea и cli.

Требования сформулированы из документации, а не из кода. Тесты офлайн и независимы.
"""

from __future__ import annotations

import gzip
import json
from pathlib import Path

from geosite import sea


def poly(name: str, distance: float, *, kind: str = "sea", area: float = 1e7,
         tags: dict | None = None) -> dict:
    return {"kind": kind, "name": name, "nearest_m": distance, "area_m2": area,
            "nearest_mountain": "庚", "tags": tags or {"natural": "water", "water": "bay"}}


def test_sea_rule1_any_osm_feature_means_present():
    """docs/calc/sea.md, правило 1: есть любой признак OSM (coastline, polygon, tidal)
    → present: true. Залив, нарисованный полигоном natural=bay, — признак OSM сам по себе;
    документация не требует второго подтверждения для правила 1."""
    got = sea.detect(water=[poly("Port Jackson", 666.5, tags={"natural": "bay"})],
                     coast_m=None, wc_share=None, gsw_share=None)
    assert got["present"] is True, (got["present"], got.get("note"), got["evidence"])
    assert got["kind"] == "bay"


def test_sea_confidence_high_within_2km():
    """docs/calc/sea.md, правило 1: уверенность high, если ближайший признак OSM
    в пределах 2 км (иначе medium)."""
    got = sea.detect(water=[poly("Bay", 1900.0, tags={"natural": "bay"})],
                     coast_m=None, wc_share=0.4)
    assert got["confidence"] == "high", (got["confidence"], got["nearest_m"])
    far = sea.detect(water=[poly("Bay", 6500.0, tags={"natural": "bay"})],
                     coast_m=None, wc_share=0.4)
    assert far["confidence"] == "medium"


def test_sea_kind_priority_harbour_over_lagoon():
    """docs/calc/sea.md: вид моря по старшинству — harbour → lagoon → bay → estuary → ocean.
    Гавань старше лагуны: при обеих площадях вид — гавань."""
    got = sea.detect(water=[poly("Lagoon", 800.0, tags={"water": "lagoon"}),
                            poly("Harbour", 900.0, tags={"water": "harbour"})],
                     coast_m=None, wc_share=0.4)
    assert got["kind"] == "harbour", (got["kind"], got["evidence"])


def test_sea_satellite_below_threshold_is_false_with_evidence():
    """docs/calc/sea.md, правило 4: ничего нет и снимок ниже порога → present: false,
    confidence: medium."""
    got = sea.detect(water=[], coast_m=None, wc_share=0.10)
    assert got["present"] is False
    assert got["confidence"] == "medium"


def test_sea_deprecated_field_is_derived():
    """docs/calc/sea.md: старое sea_in_ring — производное (present and nearest_m <= 2000)."""
    got = sea.detect(water=[poly("Bay", 1900.0, tags={"natural": "bay"})],
                     coast_m=None, wc_share=0.4)
    assert got["deprecated_sea_in_ring"] is True
    got2 = sea.detect(water=[poly("Bay", 2500.0, tags={"natural": "bay"})],
                      coast_m=None, wc_share=0.4)
    assert got2["deprecated_sea_in_ring"] is False


def test_sea_no_data_is_not_absence():
    """docs/calc/sea.md (Арктика 84.3°): нет ни OSM-признаков, ни снимка → present: null,
    confidence: low — «нет данных» не равно «моря нет»."""
    got = sea.detect(water=[], coast_m=None, wc_share=None, gsw_share=None)
    assert got["present"] is None
    assert got["confidence"] == "low"


def test_sea_tidal_evidence_requires_coast_in_15km():
    """docs/calc/sea.md: признак tidal — приливная вода, только если берег в 15 км;
    приливная река в глубине материка морем не становится."""
    tidal = {"kind": "river", "name": "Река", "nearest_m": 500.0, "tidal": True}
    got = sea.detect(water=[tidal], coast_m=None, wc_share=0.05)
    assert got["present"] is False
    assert "tidal" not in {e["kind"] for e in got["evidence"]}


def test_sea_polygon_word_port_is_not_harbour():
    """docs/calc/sea.md: слово «Port» в имени гаванью не считается — Port Jackson это залив."""
    got = sea.detect(water=[poly("Port Jackson", 700.0, tags={"natural": "bay"})],
                     coast_m=None, wc_share=0.4)
    assert got["kind"] == "bay"


def test_sea_evidence_records_source_and_numbers():
    """docs/calc/sea.md: каждый признак пишется в sea.evidence с числами и источником."""
    got = sea.detect(water=[poly("Bay", 666.5, tags={"natural": "bay"})],
                     coast_m=None, wc_share=0.5)
    polygon = next(e for e in got["evidence"] if e["kind"] == "polygon")
    assert polygon["distance_m"] == 666.5 and "OSM" in polygon["source"]
    sat = next(e for e in got["evidence"] if e["kind"] == "satellite")
    assert sat["share"] == 0.5 and sat["threshold"] == sea.SATELLITE_MIN


def test_load_osm_file_gzip_by_magic_not_extension(tmp_path):
    """README: формат файла виден по магии, а не по расширению — переименованный .gz
    иначе читался бы как текст. Сжатый JSON под именем .json обязан читаться."""
    from geosite.cli import _load_osm_file

    payload = {"elements": [{"type": "way", "id": 1}]}
    path = tmp_path / "osm-water.json"          # gzip-содержимое под «текстовым» именем
    path.write_bytes(gzip.compress(json.dumps(payload).encode("utf-8")))
    data = _load_osm_file(str(path))
    assert data["elements"] and data["elements"][0]["id"] == 1

    # и наоборот: несжатый JSON под именем .gz тоже читается
    path2 = tmp_path / "osm-water-wide.json.gz"
    path2.write_text(json.dumps(payload), encoding="utf-8")
    assert _load_osm_file(str(path2))["elements"][0]["id"] == 1


def test_load_osm_file_rejects_non_utf8(tmp_path):
    """cli._load_osm_file: файл не текст и не gzip — явная ошибка, а не тихий ноль объектов."""
    from geosite.cli import _load_osm_file

    path = tmp_path / "broken.json"
    path.write_bytes(b"\xff\xfe\x00bad")
    try:
        _load_osm_file(str(path))
    except SystemExit as exc:
        assert "gzip" in str(exc) or "текст" in str(exc)
    else:
        raise AssertionError("бинарный мусор должен отвергаться с сообщением")


def test_model_facing_empty_meso_ring_gives_null_not_zero():
    """cli._model_facing (E-029): пустые кольца отдают (None, причина), а не ноль —
    «спиной на север по умолчанию» выдумка, а не измерение."""
    from geosite.cli import _model_facing

    sectors = [{"mountain": m, "rings": [None, None, {"void_share": 1.0}, None]}
               for m in ("子", "午", "卯", "酉")]
    facing, why = _model_facing({"sectors": sectors})
    assert facing is None
    assert "пуст" in why, why


def test_model_facing_back_to_highest_meso_sector():
    """README: ось по модели — спина к главной возвышенности мезо-охвата (кольцо 2–8 км),
    фасад в противоположную сторону; максимум берётся по кольцу 2–8 км, а не по ближним."""
    from geosite.cli import _model_facing

    sectors = []
    for i, name in enumerate(("子", "癸", "丑", "艮", "寅", "甲", "卯", "乙", "辰", "巽", "巳",
                              "丙", "午", "丁", "未", "坤", "申", "庚", "酉", "辛", "戌",
                              "乾", "亥", "壬")):
        rings = [{"max_rel_elev_m": 200.0},   # ближнее кольцо: большой холм на юге
                 {"max_rel_elev_m": 200.0},
                 {"max_rel_elev_m": 150.0 if name == "午" else 10.0},  # мезо: главная — 午
                 {"max_rel_elev_m": 0.0}]
        sectors.append({"mountain": name, "rings": rings})
    facing, why = _model_facing({"sectors": sectors})
    assert facing == 0.0, (facing, why)          # спина к 午 (юг), фасад на север
    assert "午" in why
>>> 
<<<FILE bugs.json
{
  "test_sea_rule1_any_osm_feature_means_present": "docs/calc/sea.md, правило 1: «есть любой признак OSM (coastline, polygon, tidal) → present: true». Код (sea.detect) при отсутствии второго подтверждения (берег в 15 км, прилив, снимок ≥30 %) выбрасывает полигоны видов bay/harbour/lagoon из признаков (ветка corroborated/dropped), и залив natural=bay без береговой линии даёт present: false вместо true. Либо документация, либо ветка corroborated неверна — сейчас код противоречит записанному правилу.",
  "test_sea_kind_priority_harbour_over_lagoon": "docs/calc/sea.md: «Вид моря (sea.kind): harbour → lagoon → bay → estuary → ocean по старшинству тегов». В коде KIND_PRIORITY = [bay, harbour, lagoon, estuary, ocean] — bay стоит выше harbour, поэтому при наличии и гавани, и лагуны вид определяется как bay, а не harbour."
}
>>> 
```
