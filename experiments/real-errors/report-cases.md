# Настоящие ошибки: доказательства и новые тесты

Случаев в счёте: 19; веток: 152, непригодных: 4.

| Вопрос | Итог |
|---|---|
| Ловят ли доказательства то, что пропустили тесты проекта | **ловят изредка**: 17% |
| Доказательства против новых тестов той же модели | **заметной разницы нет**: 17% и 21%; лучше 1, хуже 2, p = 1.000 |
| Те же доказательства, когда среди входов есть воспроизводящий ошибку | 18% (верхняя граница, вывода по ней не делаем) |

| Случай | Ошибки | Доказательства | Новые тесты | С нужным входом |
|---|---|---|---|---|
| 053cf5c | E-035 E-037 E-040 E-041 E-042 E-043 E-044 | 50% из 4 | 50% из 4 | 50% |
| 0a98be6 | E-048 | 0% из 3 | 0% из 3 | 0% |
| 0e34ad1 | E-001 E-002 | 0% из 4 | 0% из 4 | 0% |
| 13ea7ca | E-011 E-012 E-013 | 50% из 4 | 50% из 4 | 50% |
| 5556bfa | E-015 E-016 | 0% из 4 | 0% из 4 | 0% |
| 5eb073a | E-027 E-028 E-029 | 0% из 4 | 0% из 4 | 0% |
| 64ac1cc | E-022 | 25% из 4 | 50% из 4 | 25% |
| 7b4ddf1 | E-020 | 0% из 4 | 0% из 4 | 0% |
| 7c29314 | E-014 | 50% из 4 | 50% из 4 | 50% |
| 8c4de7d | E-008 | 0% из 4 | 75% из 4 | 0% |
| b1f7568 | E-025 | 0% из 4 | 0% из 4 | 0% |
| b4ce521 | E-023 | 0% из 4 | 0% из 4 | 0% |
| ba3f95f | E-045 | 75% из 4 | 50% из 4 | 75% |
| c80369c | E-003 | 0% из 4 | 0% из 4 | 0% |
| caef949 | E-046 | 0% из 3 | 0% из 4 | 0% |
| cc22586 | E-010 | 0% из 4 | 0% из 4 | 0% |
| d1849d5 | E-009 | 50% из 4 | 50% из 4 | 75% |
| e34cda7 | E-018 | 25% из 4 | 25% из 4 | 25% |
| e39cf20 | E-047 | 0% из 3 | 0% из 4 | 0% |

| Модель | Ветка | Годных | Поймали | Проверок в среднем | Лишних тревог | Обрезанных ответов | Токенов |
|---|---|---|---|---|---|---|---|
| deepseek-v4.1-flash | evidence | 38 из 38 | 10 | 24.3 | 6.7 | 0 | 176481 |
| deepseek-v4.1-flash | tests | 38 из 38 | 15 | 10.1 | 7.9 | 0 | 103423 |
| glm-5.3-flash | evidence | 35 из 38 | 3 | 24.3 | 3.8 | 0 | 202044 |
| glm-5.3-flash | tests | 37 из 38 | 1 | 25.2 | 3.6 | 0 | 190556 |

## Что именно поймано

Прочитать глазами: случай засчитан по смене цвета, а не по смыслу.

- 053cf5c deepseek-v4.1-flash r1 evidence: `REQ-0002#C1` — ожидалось ≥1 записей {"event": "PACK.BUILD", "detail.has_algo_sea": true, "detail.algo_sea_matches": true}, найдено 0
- 053cf5c deepseek-v4.1-flash r1 evidence: `REQ-0003#C1` — ожидалось ≥1 записей {"event": "PACK.PRUNE", "detail.present_key_present": true, "detail.present_value_none": true}, найдено 0
- 053cf5c deepseek-v4.1-flash r1 tests: `::test_prune_keeps_sea_present_null_as_answer` — AssertionError
- 053cf5c deepseek-v4.1-flash r2 evidence: `REQ-0005#C1` — ожидалось ≥1 записей {"event": "PACK.SEA_FINAL", "detail.has_present": true, "detail.present_state": "null"}, найдено 0
- 053cf5c deepseek-v4.1-flash r2 evidence: `REQ-0006#C1` — ожидалось ≥1 записей {"event": "PACK.ALGO", "detail.has_sea_version": true}, найдено 0
- 053cf5c deepseek-v4.1-flash r2 tests: `::test_pack_keeps_explicit_null_sea_present` — AssertionError
- 053cf5c deepseek-v4.1-flash r2 tests: `::test_algo_versions_include_sea_module` — AssertionError
- 13ea7ca deepseek-v4.1-flash r1 evidence: `REQ-0001#C1` — ожидалось ≥1 записей {"event": {"eq": "WATER.MEASURE_PAYLOAD"}, "detail.payload_supplied": {"eq": true}}, найдено 0
- 13ea7ca deepseek-v4.1-flash r1 tests: `::test_cli_osm_file_payload_is_used_for_metrics` — AssertionError
- 13ea7ca deepseek-v4.1-flash r2 evidence: `REQ-0006#C1` — ожидалось ≥1 записей {"event": "CLI.MEASURE_WATER", "detail.probe_payload": true, "detail.probe_result": true}, найдено 0
- 13ea7ca deepseek-v4.1-flash r2 tests: `::test_cli_osm_file_payload_avoids_network_fetch` — AssertionError
- 64ac1cc deepseek-v4.1-flash r1 tests: `::test_overpass_query_requests_landuse_reservoirs_and_basins` — AssertionError
- 64ac1cc deepseek-v4.1-flash r2 tests: `::test_water_query_requests_documented_area_polygons` — AssertionError
- 64ac1cc glm-5.3-flash r1 evidence: `REQ-0007#C1` — ожидалось ≥1 записей {"event": "LINKS.LINE", "detail.name": "Inlet", "detail.n": {"gte": 1}, "detail.kind": "enters_waterbody"}, найдено 0
- 7c29314 deepseek-v4.1-flash r1 evidence: `REQ-0001#C1` — ожидалось ≥1 записей {"event": "WATER.MERGE", "detail.has_prepend": true, "detail.output_count": 1}, найдено 0
- 7c29314 deepseek-v4.1-flash r1 tests: `::test_confluences_do_not_treat_same_waterway_as_different` — AssertionError
- 7c29314 deepseek-v4.1-flash r2 evidence: `REQ-0002#C2` — ожидалось ≥1 записей {"event": "WATER.MERGE_GROUP", "detail.name": "ProbePrepend", "detail.lines_out": 1}, найдено 0
- 7c29314 deepseek-v4.1-flash r2 tests: `::test_merge_reports_ways_count_for_each_disconnected_line` — AssertionError
- 7c29314 deepseek-v4.1-flash r2 tests: `::test_merge_continues_chain_when_longest_piece_is_on_the_right` — AssertionError
- 8c4de7d deepseek-v4.1-flash r1 tests: `::test_water_geometry_matches_package_ids` — AssertionError
- 8c4de7d deepseek-v4.1-flash r2 tests: `::test_water_geometry_ids_match_pack` — AssertionError
- 8c4de7d glm-5.3-flash r1 tests: `::test_water_geometry_matches_ids` — AssertionError
- ba3f95f deepseek-v4.1-flash r1 evidence: `REQ-0005#C2` — ожидалось ≥1 записей {"event": "SEA.DETECT", "detail.scenario": "tidal_wide_coast", "detail.has_tidal_evidence": {"eq": true}}, найдено 0
- ba3f95f deepseek-v4.1-flash r1 tests: `::test_missing_sea_input_warning_matches_known_sea` — AssertionError
- ba3f95f deepseek-v4.1-flash r1 tests: `::test_tidal_evidence_with_coastline_wide` — AssertionError
- ba3f95f deepseek-v4.1-flash r2 evidence: `REQ-0008#C1` — ожидалось ≥1 записей {"event": "SEA.DETECT", "detail.case": "TIDAL_WIDE", "detail.present_is_true": true, "detail.has_tidal": true}, найдено 0
- ba3f95f deepseek-v4.1-flash r2 tests: `::test_tidal_counts_with_wide_coast_only` — AssertionError
- ba3f95f glm-5.3-flash r2 evidence: `REQ-0003#C1` — ожидалось ≥1 записей {"event": "SEA.DETECT", "detail.case": "tidal_with_wide_coast", "detail.has_tidal_evidence": "true"}, найдено 0
- d1849d5 deepseek-v4.1-flash r1 evidence: `REQ-0012#C1` — ожидалось ≥1 записей {"event": "TO_OBJECTS.DONE", "detail.flow_total": {"gte": 1}, "detail.flow_all_preserved": true}, найдено 0
- d1849d5 deepseek-v4.1-flash r1 evidence: `REQ-0013#C1` — ожидалось ≥1 записей {"event": "TO_OBJECTS.DONE", "detail.cap_total": {"gte": 1}, "detail.cap_all_preserved": true}, найдено 0
- d1849d5 deepseek-v4.1-flash r1 tests: `::test_to_objects_preserves_flow_choice_metadata` — AssertionError
- d1849d5 deepseek-v4.1-flash r1 tests: `::test_to_objects_preserves_water_mouth_cap_details` — AssertionError
- d1849d5 deepseek-v4.1-flash r2 tests: `::test_to_objects_keeps_water_mouth_measurements` — AssertionError
- d1849d5 glm-5.3-flash r2 evidence: `REQ-0004#C1` — найдено 27 записей, которых быть не должно: {"event": "WATER.FLOW", "detail.lost": {"eq": true}}
- d1849d5 glm-5.3-flash r2 evidence: `REQ-0005#C1` — найдено 1 записей, которых быть не должно: {"event": "WATER.MOUTH", "detail.lost_any": {"eq": true}}
- e34cda7 deepseek-v4.1-flash r1 evidence: `REQ-0009#C3` — ожидалось ≥1 записей {"event": "PARSE.POLYGONS", "detail.riverbank_area_kept": {"eq": true}}, найдено 0
- e34cda7 deepseek-v4.1-flash r1 tests: `::test_landuse_reservoir_polygon_is_counted_in_water_share` — AssertionError
- e34cda7 deepseek-v4.1-flash r1 tests: `::test_one_entry_per_name_keeps_distinct_water_types` — AssertionError
