from __future__ import annotations

import math

from kitty.independent_t_test import calculate_independent_t_tests
from kitty.validation import NumericDataset


def test_welch_test_matches_known_two_sided_result() -> None:
    dataset = NumericDataset(
        sample_ids=("a1", "a2", "a3", "b1", "b2", "b3"),
        sample_names=("A1", "A2", "A3", "B1", "B2", "B3"),
        variable_ids=("v1",),
        variable_names=("Variable",),
        classes=("A", "A", "A", "B", "B", "B"),
        values=((1,), (2,), (3,), (4,), (5,), (6,)),
    )

    entry = calculate_independent_t_tests(dataset, "A", "B").entries[0]

    assert math.isclose(entry.statistic or 0, -3.6742346141747673)
    assert math.isclose(entry.degrees_freedom or 0, 4.0)
    assert math.isclose(entry.p_value or 0, 0.021311641128756727)
    assert entry.observation == ""


def test_welch_test_reports_insufficient_replicates() -> None:
    dataset = NumericDataset(
        sample_ids=("a1", "b1", "b2"),
        sample_names=("A1", "B1", "B2"),
        variable_ids=("v1",),
        variable_names=("Variable",),
        classes=("A", "B", "B"),
        values=((1,), (2,), (3,)),
    )

    entry = calculate_independent_t_tests(dataset, "A", "B").entries[0]

    assert entry.p_value is None
    assert "n < 2" in entry.observation


def test_welch_test_reports_zero_variance_in_both_classes() -> None:
    dataset = NumericDataset(
        sample_ids=("a1", "a2", "b1", "b2"),
        sample_names=("A1", "A2", "B1", "B2"),
        variable_ids=("v1",),
        variable_names=("Variable",),
        classes=("A", "A", "B", "B"),
        values=((1,), (1,), (2,), (2,)),
    )

    entry = calculate_independent_t_tests(dataset, "A", "B").entries[0]

    assert entry.statistic is None
    assert entry.degrees_freedom is None
    assert entry.p_value is None
    assert "varianza cero" in entry.observation


def test_one_sided_alternatives_preserve_comparison_direction() -> None:
    dataset = NumericDataset(
        sample_ids=("a1", "a2", "a3", "b1", "b2", "b3"),
        sample_names=("A1", "A2", "A3", "B1", "B2", "B3"),
        variable_ids=("v1",),
        variable_names=("Variable",),
        classes=("A", "A", "A", "B", "B", "B"),
        values=((1,), (2,), (3,), (4,), (5,), (6,)),
    )

    greater = calculate_independent_t_tests(
        dataset,
        "A",
        "B",
        alternative="comparison-greater",
    ).entries[0]
    less = calculate_independent_t_tests(
        dataset,
        "A",
        "B",
        alternative="comparison-less",
    ).entries[0]

    assert greater.p_value is not None and greater.p_value < 0.05
    assert less.p_value is not None and less.p_value > 0.95


def test_student_type_uses_equal_variance_degrees_of_freedom() -> None:
    dataset = NumericDataset(
        sample_ids=("a1", "a2", "a3", "b1", "b2", "b3", "b4"),
        sample_names=("A1", "A2", "A3", "B1", "B2", "B3", "B4"),
        variable_ids=("v1",),
        variable_names=("Variable",),
        classes=("A", "A", "A", "B", "B", "B", "B"),
        values=((1,), (2,), (4,), (3,), (6,), (8,), (12,)),
    )

    entry = calculate_independent_t_tests(
        dataset,
        "A",
        "B",
        test_type="student",
    ).entries[0]

    assert entry.degrees_freedom == 5
