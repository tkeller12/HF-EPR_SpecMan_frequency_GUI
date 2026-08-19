import pytest

from specman_frequency_gui import FrequencyPlan, calculate_frequency_plan
from specman_frequency_gui.calculation import ghz_to_hz, hz_to_ghz, hz_to_mhz, mhz_to_hz


def test_unit_conversions():
    assert ghz_to_hz(10.5) == 10_500_000_000
    assert mhz_to_hz(250.125) == 250_125_000
    assert hz_to_ghz(10_500_000_000) == 10.5
    assert hz_to_mhz(250_125_000) == 250.125


def test_default_frequency_plan_matches_original_script():
    plan = calculate_frequency_plan(200.0, 250.0, 250.0, 18, 24)
    assert plan == FrequencyPlan(10_861_112_000, 7_870_371_000, 200_000_016_000, 16_000, 11_111_112_000, 250_000_000, 0)
    assert plan.lo1_hz % 100 == plan.lo2_hz % 100 == 0


@pytest.mark.parametrize(("nt", "nr"), [(0, 1), (1, 0), (-1, 1), (1, -1)])
def test_multipliers_must_be_positive(nt, nr):
    with pytest.raises(ValueError, match="positive integers"):
        calculate_frequency_plan(200, 250, 250, nt, nr)


def test_plan_satisfies_requested_digitizer_frequency_exactly():
    plan = calculate_frequency_plan(200.123456, 275.125, 249.875, 18, 24)
    assert plan.actual_dig_hz == mhz_to_hz(249.875)
    assert plan.dig_error_hz == 0


def test_out_of_range_plan_is_rejected():
    with pytest.raises(ValueError, match="6-14 GHz limits"):
        calculate_frequency_plan(400, 0, 250, 1, 1)


def test_tie_breaking_is_deterministic():
    first = calculate_frequency_plan(200.0, 250.0, 250.0, 18, 24)
    second = calculate_frequency_plan(200.0, 250.0, 250.0, 18, 24)
    assert first == second

