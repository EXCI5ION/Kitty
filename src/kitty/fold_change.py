from __future__ import annotations

import statistics
from dataclasses import dataclass

from kitty.validation import NumericDataset


@dataclass(frozen=True)
class FoldChangeEntry:
    variable_id: str
    variable_name: str
    reference_mean: float
    comparison_mean: float
    fold_change: float | None
    observation: str = ""


@dataclass(frozen=True)
class FoldChangeResult:
    reference_class: str
    comparison_class: str
    entries: tuple[FoldChangeEntry, ...]


def calculate_fold_changes(
    dataset: NumericDataset,
    reference_class: str,
    comparison_class: str,
) -> FoldChangeResult:
    available_classes = set(dataset.classes)
    if reference_class == comparison_class:
        raise ValueError("La referencia y la comparación deben ser diferentes.")
    if reference_class not in available_classes:
        raise ValueError(f"No existe la clase de referencia «{reference_class}».")
    if comparison_class not in available_classes:
        raise ValueError(f"No existe la clase de comparación «{comparison_class}».")

    entries: list[FoldChangeEntry] = []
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
        reference_mean = statistics.fmean(reference_values)
        comparison_mean = statistics.fmean(comparison_values)
        fold_change, observation = _signed_fold_change(
            reference_mean,
            comparison_mean,
            reference_class,
            comparison_class,
        )
        entries.append(
            FoldChangeEntry(
                variable_id=variable_id,
                variable_name=variable_name,
                reference_mean=reference_mean,
                comparison_mean=comparison_mean,
                fold_change=fold_change,
                observation=observation,
            )
        )

    return FoldChangeResult(
        reference_class=reference_class,
        comparison_class=comparison_class,
        entries=tuple(entries),
    )


def _signed_fold_change(
    reference_mean: float,
    comparison_mean: float,
    reference_class: str,
    comparison_class: str,
) -> tuple[float | None, str]:
    if reference_mean == 0 and comparison_mean == 0:
        return None, "Media cero en ambas clases"
    if reference_mean == 0:
        return None, f"Media cero en {reference_class}"
    if comparison_mean == 0:
        return None, f"Media cero en {comparison_class}"
    if reference_mean < 0 or comparison_mean < 0:
        return None, "Fold change indefinido para medias negativas"

    ratio = comparison_mean / reference_mean
    if ratio >= 1:
        return ratio, ""
    return -(reference_mean / comparison_mean), ""
