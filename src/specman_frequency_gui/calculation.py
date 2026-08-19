"""Integer-Hz frequency-plan calculations."""

from dataclasses import dataclass

SOURCE_MIN_GHZ = 6.0
SOURCE_MAX_GHZ = 14.0
SOURCE_STEP_HZ = 100
SEARCH_RADIUS_HZ = 10_000_000


@dataclass(frozen=True, slots=True)
class FrequencyPlan:
    """A realizable pair of source settings and its resulting frequencies."""

    lo1_hz: int
    lo2_hz: int
    actual_rf_hz: int
    rf_error_hz: int
    first_if_hz: int
    actual_dig_hz: int
    dig_error_hz: int


def ghz_to_hz(value: float) -> int:
    return int(round(value * 1e9))


def mhz_to_hz(value: float) -> int:
    return int(round(value * 1e6))


def hz_to_ghz(value: int) -> float:
    return value / 1e9


def hz_to_mhz(value: int) -> float:
    return value / 1e6


def calculate_frequency_plan(
    bridge_frequency_ghz: float,
    awg_frequency_mhz: float,
    dig_frequency_mhz: float,
    nt: int,
    nr: int,
) -> FrequencyPlan:
    """Find source settings that exactly realize DIG and minimize RF error."""
    if nt <= 0 or nr <= 0:
        raise ValueError("Nt and Nr must be positive integers.")

    target_rf = ghz_to_hz(bridge_frequency_ghz)
    awg = mhz_to_hz(awg_frequency_mhz)
    target_dig = mhz_to_hz(dig_frequency_mhz)
    ideal_lo1 = target_rf / nt - awg
    center_step = round(ideal_lo1 / SOURCE_STEP_HZ)
    search_steps = SEARCH_RADIUS_HZ // SOURCE_STEP_HZ
    source_min_hz = ghz_to_hz(SOURCE_MIN_GHZ)
    source_max_hz = ghz_to_hz(SOURCE_MAX_GHZ)

    best: tuple[float, float, int, int, int, int] | None = None
    for step in range(center_step - search_steps, center_step + search_steps + 1):
        lo1 = step * SOURCE_STEP_HZ
        rf = nt * (lo1 + awg)
        numerator = rf - lo1 - target_dig
        if numerator % nr != 0:
            continue
        lo2 = numerator // nr
        if lo2 % SOURCE_STEP_HZ != 0:
            continue
        if not source_min_hz <= lo1 <= source_max_hz:
            continue
        if not source_min_hz <= lo2 <= source_max_hz:
            continue
        rf_error = rf - target_rf
        candidate = (abs(rf_error), abs(lo1 - ideal_lo1), lo1, lo2, rf, rf_error)
        if best is None or candidate < best:
            best = candidate

    if best is None:
        raise ValueError(
            "No valid LO1/LO2 solution was found within +/-10 MHz of the "
            "ideal LO1 while satisfying the 100 Hz source grid and 6-14 GHz limits."
        )

    _, _, lo1, lo2, actual_rf, rf_error = best
    first_if = actual_rf - nr * lo2
    actual_dig = first_if - lo1
    return FrequencyPlan(
        lo1_hz=lo1,
        lo2_hz=lo2,
        actual_rf_hz=actual_rf,
        rf_error_hz=rf_error,
        first_if_hz=first_if,
        actual_dig_hz=actual_dig,
        dig_error_hz=actual_dig - target_dig,
    )

