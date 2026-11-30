from __future__ import annotations

from kitty.omnibus import calculate_omnibus_tests
from kitty.validation import NumericDataset


def _dataset(groups: dict[str, list[float]]) -> NumericDataset:
    classes: list[str] = []
    values: list[tuple[float]] = []
    names: list[str] = []
    for class_name, group_values in groups.items():
        for index, value in enumerate(group_values, start=1):
            classes.append(class_name)
            values.append((value,))
            names.append(f"{class_name}{index}")
    return NumericDataset(
        sample_ids=tuple(f"s{index}" for index in range(len(values))),
        sample_names=tuple(names),
        variable_ids=("v1",),
        variable_names=("Variable",),
        classes=tuple(classes),
        values=tuple(values),
    )


def test_equal_variances_recommend_anova_and_tukey() -> None:
    dataset = _dataset(
        {
            "A": [1, 2, 3, 4],
            "B": [2, 3, 4, 5],
            "C": [5, 6, 7, 8],
        }
    )

    entry = calculate_omnibus_tests(dataset).entries[0]

    assert entry.equal_variance_supported is True
    assert entry.method == "anova"
    assert entry.posthoc_recommendation == "tukey"
    assert entry.p_value is not None


def test_heterogeneous_variances_recommend_welch_and_games_howell() -> None:
    dataset = _dataset(
        {
            "A": [8.88, 9.12, 9.04, 8.98, 9.00, 9.08, 9.01, 8.85, 9.06, 8.99],
            "B": [8.88, 8.95, 9.29, 9.44, 9.15, 9.58, 8.36, 9.18, 8.67, 9.05],
            "C": [8.95, 9.12, 8.95, 8.85, 9.03, 8.84, 9.07, 8.98, 8.86, 8.98],
        }
    )

    entry = calculate_omnibus_tests(dataset).entries[0]

    assert entry.variance_p_value is not None
    assert entry.variance_p_value < 0.05
    assert entry.equal_variance_supported is False
    assert entry.method == "welch_anova"
    assert entry.posthoc_recommendation == "games_howell"
    assert entry.p_value is not None


def test_constant_variable_is_not_calculated() -> None:
    entry = calculate_omnibus_tests(
        _dataset({"A": [1, 1], "B": [1, 1], "C": [1, 1]})
    ).entries[0]

    assert entry.method is None
    assert entry.p_value is None
    assert "constante" in entry.observation
