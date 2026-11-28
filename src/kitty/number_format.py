from __future__ import annotations

import math


def format_mean_standard_deviation(
    mean: float,
    standard_deviation: float | None,
    *,
    significant_digits: int = 2,
) -> str:
    if standard_deviation is None:
        return f"{_format_significant(mean, 3)} ± —"
    if standard_deviation == 0:
        return f"{_format_significant(mean, 3)} ± 0"
    if standard_deviation < 0:
        raise ValueError("La desviación estándar no puede ser negativa.")
    if significant_digits < 1:
        raise ValueError("Se requiere al menos una cifra significativa.")

    exponent = math.floor(math.log10(standard_deviation))
    decimal_places = significant_digits - 1 - exponent
    rounded_deviation = round(standard_deviation, decimal_places)

    if rounded_deviation:
        rounded_exponent = math.floor(math.log10(rounded_deviation))
        if rounded_exponent != exponent:
            decimal_places = significant_digits - 1 - rounded_exponent

    mean_text = _format_at_decimal_place(mean, decimal_places)
    deviation_text = _format_at_decimal_place(
        standard_deviation,
        decimal_places,
    )
    return f"{mean_text} ± {deviation_text}"


def _format_at_decimal_place(value: float, decimal_places: int) -> str:
    rounded = round(value, decimal_places)
    if rounded == 0:
        rounded = 0.0
    if decimal_places > 0:
        return f"{rounded:.{decimal_places}f}"
    return f"{rounded:.0f}"


def _format_significant(value: float, digits: int) -> str:
    return format(value, f".{digits}g")
