from __future__ import annotations

import math
import statistics
import warnings
from dataclasses import dataclass

from kitty.validation import NumericDataset


@dataclass(frozen=True)
class WelchTestEntry:
    variable_id: str
    variable_name: str
    statistic: float | None
    degrees_freedom: float | None
    p_value: float | None
    observation: str = ""


@dataclass(frozen=True)
class WelchTestResult:
    reference_class: str
    comparison_class: str
    entries: tuple[WelchTestEntry, ...]

    def by_variable_id(self) -> dict[str, WelchTestEntry]:
        return {entry.variable_id: entry for entry in self.entries}


def calculate_welch_tests(
    dataset: NumericDataset,
    reference_class: str,
    comparison_class: str,
) -> WelchTestResult:
    available_classes = set(dataset.classes)
    if reference_class == comparison_class:
        raise ValueError("La referencia y la comparación deben ser diferentes.")
    if reference_class not in available_classes:
        raise ValueError(f"No existe la clase de referencia «{reference_class}».")
    if comparison_class not in available_classes:
        raise ValueError(f"No existe la clase de comparación «{comparison_class}».")

    entries: list[WelchTestEntry] = []
    for column, (variable_id, variable_name) in enumerate(
        zip(dataset.variable_ids, dataset.variable_names)
    ):
        reference_values = [
            row[column]
            for row, class_name in zip(dataset.values, dataset.classes)
            if class_name == reference_class
        ]
        comparison_values = [
            row[column]
            for row, class_name in zip(dataset.values, dataset.classes)
            if class_name == comparison_class
        ]
        statistic, degrees_freedom, p_value, observation = _welch_test(
            reference_values,
            comparison_values,
        )
        entries.append(
            WelchTestEntry(
                variable_id=variable_id,
                variable_name=variable_name,
                statistic=statistic,
                degrees_freedom=degrees_freedom,
                p_value=p_value,
                observation=observation,
            )
        )

    return WelchTestResult(
        reference_class=reference_class,
        comparison_class=comparison_class,
        entries=tuple(entries),
    )


def _welch_test(
    reference_values: list[float],
    comparison_values: list[float],
) -> tuple[float | None, float | None, float | None, str]:
    if len(reference_values) < 2 or len(comparison_values) < 2:
        return None, None, None, "Prueba t no calculable: n < 2"

    reference_variance = statistics.variance(reference_values)
    comparison_variance = statistics.variance(comparison_values)
    if reference_variance == 0 and comparison_variance == 0:
        return None, None, None, "Prueba t no calculable: varianza cero en ambas clases"

    from scipy import stats

    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        result = stats.ttest_ind(
            reference_values,
            comparison_values,
            equal_var=False,
            alternative="two-sided",
            nan_policy="raise",
        )
    statistic = float(result.statistic)
    p_value = float(result.pvalue)
    degrees_freedom = float(result.df)
    if not all(math.isfinite(value) for value in (statistic, p_value, degrees_freedom)):
        return None, None, None, "Prueba t no calculable con estos datos"
    return statistic, degrees_freedom, p_value, ""
