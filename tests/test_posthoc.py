from __future__ import annotations

import math

from kitty.omnibus import calculate_omnibus_tests
from kitty.posthoc import calculate_posthoc
from kitty.validation import NumericDataset


def _dataset(groups: dict[str, list[float]]) -> NumericDataset:
    classes: list[str] = []
    values: list[tuple[float]] = []
    sample_names: list[str] = []
    for class_name, group in groups.items():
        for index, value in enumerate(group, start=1):
            classes.append(class_name)
            values.append((value,))
            sample_names.append(f"{class_name}{index}")
    return NumericDataset(
        sample_ids=tuple(f"s{index}" for index in range(len(values))),
        sample_names=tuple(sample_names),
        variable_ids=("v1",),
        variable_names=("Variable",),
        classes=tuple(classes),
        values=tuple(values),
    )


def test_tukey_matches_documented_pairwise_example() -> None:
    dataset = _dataset(
        {
            "A": [24.5, 23.5, 26.4, 27.1, 29.9],
            "B": [28.4, 34.2, 29.5, 32.2, 30.1],
            "C": [26.1, 28.3, 24.3, 26.2, 27.8],
        }
    )
    omnibus = calculate_omnibus_tests(dataset)

    variable = calculate_posthoc(dataset, omnibus, method="tukey").variables[0]
    comparisons = {
        (comparison.class_a, comparison.class_b): comparison
        for comparison in variable.comparisons
    }

    assert variable.method == "tukey"
    assert len(comparisons) == 3
    assert math.isclose(comparisons[("A", "B")].mean_difference, -4.6)
    assert math.isclose(
        comparisons[("A", "B")].p_adjusted,
        0.014,
        abs_tol=0.001,
    )
    assert comparisons[("A", "B")].significant
    assert not comparisons[("A", "C")].significant


def test_games_howell_is_used_for_heterogeneous_significant_data() -> None:
    dataset = _dataset(
        {
            "A": [0.9, 1.0, 1.1, 1.2, 0.8],
            "B": [1.0, 3.0, 5.0, 7.0, 4.0],
            "C": [7.8, 8.0, 8.1, 8.2, 7.9],
        }
    )
    omnibus = calculate_omnibus_tests(dataset)
    assert omnibus.entries[0].posthoc_recommendation == "games_howell"

    variable = calculate_posthoc(
        dataset,
        omnibus,
        method="games_howell",
    ).variables[0]

    assert variable.method == "games_howell"
    assert variable.method_matches_diagnostic is True
    assert len(variable.comparisons) == 3


def test_mismatched_method_is_calculated_but_warned() -> None:
    dataset = _dataset(
        {
            "A": [0.9, 1.0, 1.1, 1.2, 0.8],
            "B": [1.0, 3.0, 5.0, 7.0, 4.0],
            "C": [7.8, 8.0, 8.1, 8.2, 7.9],
        }
    )
    omnibus = calculate_omnibus_tests(dataset)

    variable = calculate_posthoc(dataset, omnibus, method="tukey").variables[0]

    assert variable.method == "tukey"
    assert variable.method_matches_diagnostic is False
    assert "Games–Howell" in variable.observation


def test_posthoc_is_gated_by_global_significance() -> None:
    dataset = _dataset(
        {
            "A": [1, 2, 3, 4],
            "B": [1.1, 2.1, 3.1, 4.1],
            "C": [0.9, 1.9, 2.9, 3.9],
        }
    )
    omnibus = calculate_omnibus_tests(dataset)

    variable = calculate_posthoc(dataset, omnibus, method="tukey").variables[0]

    assert variable.method is None
    assert variable.comparisons == ()
    assert "no significativa" in variable.observation
