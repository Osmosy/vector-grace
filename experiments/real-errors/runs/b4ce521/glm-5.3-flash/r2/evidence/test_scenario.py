"""Сценарные прогоны: только вызывают код, без assert.

Все provers запускаются в одном тесте через run_all() (каждый изолирован внутри), плюс
по одному тесту на prover — чтобы записи попадали в лог независимо от порядка прогона.
"""

from provers import run_all
import provers


def test_scenario_all_provers():
    run_all()


def test_scenario_i05_loop_without_turn():
    provers.prove_i05_turn()


def test_scenario_i11_sun_missing_version():
    provers.prove_i11_sun()


def test_scenario_i07_cases():
    provers.prove_i07()


def test_scenario_i12_zero_with_cap():
    provers.prove_i12()


def test_scenario_i14_calibration():
    provers.prove_i14()


def test_scenario_i15_cover_sum():
    provers.prove_i15_sum()


def test_scenario_i10_confidence():
    provers.prove_i10()


def test_scenario_i06_confluence_dupes():
    provers.prove_i06()


def test_scenario_i08_flow_rule():
    provers.prove_i08()


def test_scenario_i09_elevations():
    provers.prove_i09()


def test_scenario_i01_mountains():
    provers.prove_i01()


def test_scenario_i02_distances():
    provers.prove_i02()


def test_scenario_i03_shares():
    provers.prove_i03()


def test_scenario_i04_closure_capped():
    provers.prove_i04()


def test_scenario_apply_to_pack():
    provers.prove_apply()


def test_scenario_i07b_out_of_circle():
    provers.prove_i07b_out_of_circle()


def test_scenario_i03_old_spirit_names():
    provers.prove_i03_spirits()


def test_scenario_i11_version_mismatch():
    provers.prove_i11_versions()
