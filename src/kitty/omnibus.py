from __future__ import annotations

import math
import statistics
import warnings
from dataclasses import dataclass
from typing import Literal

from kitty.validation import NumericDataset


OmnibusMethod = Literal["anova", "welch_anova"]
PostHocRecommendation = Literal["tukey", "games_howell"]


@dataclass(frozen=True)
class OmnibusEntry:
    variable_id: str
    variable_name: str
    variance_p_value: float | None
    equal_variance_supported: bool | None
    method: OmnibusMethod | None
    statistic: float | None
    p_value: float | None
    posthoc_recommendation: PostHocRecommendation | None
    observation: str = ""


@dataclass(frozen=True)
class OmnibusResult:
    entries: tuple[OmnibusEntry, ...]
    alpha: float


def calculate_omnibus_tests(
    dataset: NumericDataset,
    *,
    alpha: float = 0.05,
) -> OmnibusResult:
    if not 0 < alpha < 1:
        raise ValueError("El nivel alfa debe estar entre cero y uno.")
    class_order = tuple(dict.fromkeys(dataset.classes))
    if len(class_order) < 2:
        raise ValueError("Se necesitan al menos dos clases.")

    entries: list[OmnibusEntry] = []
    for column, (variable_id, variable_name) in enumerate(
        zip(dataset.variable_ids, dataset.variable_names)
    ):
        groups = [
            [
                row[column]
                for row, sample_class in zip(dataset.values, dataset.classes)
                if sample_class == class_name
            ]
            for class_name in class_order
        ]
        entries.append(
            _calculate_variable(
                variable_id,
                variable_name,
                groups,
                alpha,
            )
        )
    return OmnibusResult(entries=tuple(entries), alpha=alpha)


def _calculate_variable(
    variable_id: str,
    variable_name: str,
    groups: list[list[float]],
    alpha: float,
) -> OmnibusEntry:
    if any(len(group) < 2 for group in groups):
        return _undefined_entry(
            variable_id,
            variable_name,
            "Prueba global no calculable: alguna clase tiene n < 2",
        )

    variances = [statistics.variance(group) for group in groups]
    means = [statistics.fmean(group) for group in groups]
    if all(variance == 0 for variance in variances):
        message = (
            "Prueba global no calculable: variable constante"
            if len(set(means)) == 1
            else "Prueba global no calculable: varianza cero dentro de todas las clases"
        )
        return _undefined_entry(variable_id, variable_name, message)

    from scipy import stats

    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        variance_result = stats.levene(*groups, center="median")
    variance_p_value = float(variance_result.pvalue)
    diagnostic_note = ""
    if math.isfinite(variance_p_value):
        equal_variance_supported: bool | None = variance_p_value >= alpha
    elif len(set(variances)) == 1:
        variance_p_value = 1.0
        equal_variance_supported = True
        diagnostic_note = "Brown–Forsythe indeterminado; varianzas muestrales iguales"
    else:
        variance_p_value = math.nan
        equal_variance_supported = None
        diagnostic_note = "Diagnóstico de varianzas indeterminado"

    method: OmnibusMethod = (
        "anova" if equal_variance_supported is True else "welch_anova"
    )
    recommendation: PostHocRecommendation = (
        "tukey" if method == "anova" else "games_howell"
    )
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        result = stats.f_oneway(
            *groups,
            equal_var=method == "anova",
            nan_policy="raise",
        )
    statistic = float(result.statistic)
    p_value = float(result.pvalue)
    if not math.isfinite(statistic) or not math.isfinite(p_value):
        return OmnibusEntry(
            variable_id=variable_id,
            variable_name=variable_name,
            variance_p_value=(
                variance_p_value if math.isfinite(variance_p_value) else None
            ),
            equal_variance_supported=equal_variance_supported,
            method=None,
            statistic=None,
            p_value=None,
            posthoc_recommendation=None,
            observation="Prueba global no calculable con estos datos",
        )
    return OmnibusEntry(
        variable_id=variable_id,
        variable_name=variable_name,
        variance_p_value=(
            variance_p_value if math.isfinite(variance_p_value) else None
        ),
        equal_variance_supported=equal_variance_supported,
        method=method,
        statistic=statistic,
        p_value=p_value,
        posthoc_recommendation=recommendation,
        observation=diagnostic_note,
    )


def _undefined_entry(
    variable_id: str,
    variable_name: str,
    observation: str,
) -> OmnibusEntry:
    return OmnibusEntry(
        variable_id=variable_id,
        variable_name=variable_name,
        variance_p_value=None,
        equal_variance_supported=None,
        method=None,
        statistic=None,
        p_value=None,
        posthoc_recommendation=None,
        observation=observation,
    )
