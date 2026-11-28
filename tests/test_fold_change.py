from __future__ import annotations

import pytest

from kitty.fold_change import calculate_fold_changes
from kitty.validation import NumericDataset


def _dataset() -> NumericDataset:
    return NumericDataset(
        sample_ids=("a1", "a2", "b1", "b2"),
        sample_names=("A1", "A2", "B1", "B2"),
        variable_ids=("up", "down", "equal", "ref0", "cmp0", "both0", "negative"),
        variable_names=("Up", "Down", "Equal", "Ref 0", "Comp 0", "Both 0", "Negative"),
        classes=("A", "A", "B", "B"),
        values=(
            (1, 4, 3, 0, 1, 0, -1),
            (1, 4, 3, 0, 1, 0, -1),
            (2, 2, 3, 1, 0, 0, -2),
            (2, 2, 3, 1, 0, 0, -2),
        ),
    )


def test_signed_fold_change_preserves_direction() -> None:
    result = calculate_fold_changes(_dataset(), "A", "B")
    entries = {entry.variable_id: entry for entry in result.entries}

    assert entries["up"].fold_change == 2
    assert entries["down"].fold_change == -2
    assert entries["equal"].fold_change == 1

    reversed_result = calculate_fold_changes(_dataset(), "B", "A")
    reversed_entries = {entry.variable_id: entry for entry in reversed_result.entries}
    assert reversed_entries["up"].fold_change == -2
    assert reversed_entries["down"].fold_change == 2


def test_zero_and_negative_means_are_reported_as_undefined() -> None:
    result = calculate_fold_changes(_dataset(), "A", "B")
    entries = {entry.variable_id: entry for entry in result.entries}

    assert entries["ref0"].fold_change is None
    assert entries["ref0"].observation == "Media cero en A"
    assert entries["cmp0"].fold_change is None
    assert entries["cmp0"].observation == "Media cero en B"
    assert entries["both0"].fold_change is None
    assert entries["both0"].observation == "Media cero en ambas clases"
    assert entries["negative"].fold_change is None
    assert "negativas" in entries["negative"].observation


def test_contrast_classes_must_exist_and_be_different() -> None:
    dataset = _dataset()

    with pytest.raises(ValueError):
        calculate_fold_changes(dataset, "A", "A")
    with pytest.raises(ValueError):
        calculate_fold_changes(dataset, "A", "C")
