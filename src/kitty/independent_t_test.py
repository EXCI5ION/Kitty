from __future__ import annotations

import math
import statistics
import warnings
from dataclasses import dataclass
from typing import Literal

from kitty.validation import NumericDataset


TestType = Literal["welch", "student"]
Alternative = Literal["two-sided", "comparison-greater", "comparison-less"]


@dataclass(frozen=True)
class IndependentTTestEntry:
    variable_id: str
    variable_name: str
    statistic: float | None
    degrees_freedom: float | None
    p_value: float | None
    observation: str = ""


@dataclass(frozen=True)
class IndependentTTestResult:
    reference_class: str
    comparison_class: str
    test_type: TestType
    alternative: Alternative
    entries: tuple[IndependentTTestEntry, ...]

    def by_variable_id(self) -> dict[str, IndependentTTestEntry]:
        return {entry.variable_id: entry for entry in self.entries}


def calculate_independent_t_tests(
    dataset: NumericDataset,
    reference_class: str,
    comparison_class: str,
    *,
    test_type: TestType = "welch",
    alternative: Alternative = "two-sided",
) -> IndependentTTestResult:
    available_classes = set(dataset.classes)
    if reference_class == comparison_class:
        raise ValueError("La referencia y la comparación deben ser diferentes.")
    if reference_class not in available_classes:
        raise ValueError(f"No existe la clase de referencia «{reference_class}».")
    if comparison_class not in available_classes:
        raise ValueError(f"No existe la clase de comparación «{comparison_class}».")
    if test_type not in {"welch", "student"}:
        raise ValueError(f"Tipo de prueba t desconocido: {test_type}")
    if alternative not in {"two-sided", "comparison-greater", "comparison-less"}:
        raise ValueError(f"Alternativa desconocida: {alternative}")

    entries: list[IndependentTTestEntry] = []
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
        statistic, degrees_freedom, p_value, observation = _independent_t_test(
            reference_values,
            comparison_values,
            test_type=test_type,
            alternative=alternative,
        )
        entries.append(
            IndependentTTestEntry(
                variable_id=variable_id,
                variable_name=variable_name,
                statistic=statistic,
                degrees_freedom=degrees_freedom,
                p_value=p_value,
                observation=observation,
            )
        )

    return IndependentTTestResult(
        reference_class=reference_class,
        comparison_class=comparison_class,
        test_type=test_type,
        alternative=alternative,
        entries=tuple(entries),
    )


def _independent_t_test(
    reference_values: list[float],
    comparison_values: list[float],
    *,
    test_type: TestType,
    alternative: Alternative,
) -> tuple[float | None, float | None, float | None, str]:
    if len(reference_values) < 2 or len(comparison_values) < 2:
        return None, None, None, "Prueba t no calculable: n < 2"
    if (
        statistics.variance(reference_values) == 0
        and statistics.variance(comparison_values) == 0
    ):
        return None, None, None, "Prueba t no calculable: varianza cero en ambas clases"

    from scipy import stats

    scipy_alternative = {
        "two-sided": "two-sided",
        "comparison-greater": "less",
        "comparison-less": "greater",
    }[alternative]
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        result = stats.ttest_ind(
            reference_values,
            comparison_values,
            equal_var=test_type == "student",
            alternative=scipy_alternative,
            nan_policy="raise",
        )
    statistic = float(result.statistic)
    p_value = float(result.pvalue)
    degrees_freedom = float(result.df)
    if not all(math.isfinite(value) for value in (statistic, p_value, degrees_freedom)):
        return None, None, None, "Prueba t no calculable con estos datos"
    return statistic, degrees_freedom, p_value, ""
