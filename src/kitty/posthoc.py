from __future__ import annotations

import math
import warnings
from dataclasses import dataclass
from typing import Literal

from kitty.omnibus import OmnibusResult
from kitty.validation import NumericDataset


PostHocMethod = Literal["tukey", "games_howell"]


@dataclass(frozen=True)
class PairwiseComparison:
    class_a: str
    class_b: str
    mean_difference: float
    p_adjusted: float
    confidence_low: float
    confidence_high: float
    significant: bool


@dataclass(frozen=True)
class VariablePostHocResult:
    variable_id: str
    variable_name: str
    omnibus_p_value: float | None
    method: PostHocMethod | None
    recommended_method: PostHocMethod | None
    method_matches_diagnostic: bool | None
    comparisons: tuple[PairwiseComparison, ...]
    observation: str = ""


@dataclass(frozen=True)
class PostHocResult:
    method: PostHocMethod
    alpha: float
    variables: tuple[VariablePostHocResult, ...]


def calculate_posthoc(
    dataset: NumericDataset,
    omnibus: OmnibusResult,
    *,
    method: PostHocMethod,
) -> PostHocResult:
    if method not in {"tukey", "games_howell"}:
        raise ValueError(f"Método post hoc no implementado: {method}")
    omnibus_by_variable = {entry.variable_id: entry for entry in omnibus.entries}
    class_order = tuple(dict.fromkeys(dataset.classes))
    variables: list[VariablePostHocResult] = []

    for column, (variable_id, variable_name) in enumerate(
        zip(dataset.variable_ids, dataset.variable_names)
    ):
        global_result = omnibus_by_variable[variable_id]
        recommendation = global_result.posthoc_recommendation
        if global_result.p_value is None:
            variables.append(
                _empty_variable_result(
                    variable_id,
                    variable_name,
                    None,
                    recommendation,
                    global_result.observation or "Prueba global no calculable",
                )
            )
            continue
        if global_result.p_value >= omnibus.alpha:
            variables.append(
                _empty_variable_result(
                    variable_id,
                    variable_name,
                    global_result.p_value,
                    recommendation,
                    "Prueba global no significativa; post hoc no ejecutado",
                )
            )
            continue

        groups = [
            [
                row[column]
                for row, sample_class in zip(dataset.values, dataset.classes)
                if sample_class == class_name
            ]
            for class_name in class_order
        ]
        comparisons = _calculate_pairs(
            groups,
            class_order,
            method=method,
            alpha=omnibus.alpha,
        )
        matches = recommendation == method
        observation = ""
        if not matches:
            if recommendation == "games_howell":
                observation = "Brown–Forsythe sugiere Games–Howell"
            elif recommendation == "tukey":
                observation = "Brown–Forsythe es compatible con Tukey"
        variables.append(
            VariablePostHocResult(
                variable_id=variable_id,
                variable_name=variable_name,
                omnibus_p_value=global_result.p_value,
                method=method,
                recommended_method=recommendation,
                method_matches_diagnostic=matches,
                comparisons=comparisons,
                observation=observation,
            )
        )

    return PostHocResult(
        method=method,
        alpha=omnibus.alpha,
        variables=tuple(variables),
    )


def _calculate_pairs(
    groups: list[list[float]],
    class_order: tuple[str, ...],
    *,
    method: PostHocMethod,
    alpha: float,
) -> tuple[PairwiseComparison, ...]:
    from scipy import stats

    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        result = stats.tukey_hsd(*groups, equal_var=method == "tukey")
        confidence = result.confidence_interval(confidence_level=1 - alpha)
    comparisons: list[PairwiseComparison] = []
    for first in range(len(class_order)):
        for second in range(first + 1, len(class_order)):
            values = (
                float(result.statistic[first, second]),
                float(result.pvalue[first, second]),
                float(confidence.low[first, second]),
                float(confidence.high[first, second]),
            )
            if not all(math.isfinite(value) for value in values):
                continue
            difference, p_adjusted, confidence_low, confidence_high = values
            comparisons.append(
                PairwiseComparison(
                    class_a=class_order[first],
                    class_b=class_order[second],
                    mean_difference=difference,
                    p_adjusted=p_adjusted,
                    confidence_low=confidence_low,
                    confidence_high=confidence_high,
                    significant=p_adjusted < alpha,
                )
            )
    return tuple(comparisons)


def _empty_variable_result(
    variable_id: str,
    variable_name: str,
    omnibus_p_value: float | None,
    recommendation: str | None,
    observation: str,
) -> VariablePostHocResult:
    return VariablePostHocResult(
        variable_id=variable_id,
        variable_name=variable_name,
        omnibus_p_value=omnibus_p_value,
        method=None,
        recommended_method=recommendation,
        method_matches_diagnostic=None,
        comparisons=(),
        observation=observation,
    )
