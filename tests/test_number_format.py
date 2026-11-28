from __future__ import annotations

import pytest

from kitty.number_format import format_mean_standard_deviation


@pytest.mark.parametrize(
    ("mean", "deviation", "expected"),
    [
        (0.00123456, 0.00006789, "0.001235 ± 0.000068"),
        (1.23456, 0.06789, "1.235 ± 0.068"),
        (1234.4, 67.89, "1234 ± 68"),
        (0.5, 0.70710678, "0.50 ± 0.71"),
    ],
)
def test_mean_follows_deviation_decimal_place(
    mean: float,
    deviation: float,
    expected: str,
) -> None:
    assert format_mean_standard_deviation(mean, deviation) == expected


def test_undefined_and_zero_deviation_have_explicit_formats() -> None:
    assert format_mean_standard_deviation(0.0012345, None) == "0.00123 ± —"
    assert format_mean_standard_deviation(0.0012345, 0) == "0.00123 ± 0"


def test_three_significant_digits_can_be_requested() -> None:
    assert format_mean_standard_deviation(
        0.00123456,
        0.00006789,
        significant_digits=3,
    ) == "0.0012346 ± 0.0000679"
