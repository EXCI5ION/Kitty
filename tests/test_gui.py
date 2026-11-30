from __future__ import annotations

import os
import csv
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QHeaderView

from kitty.import_dialog import MatrixSetupDialog
from kitty.main_window import ContrastDialog, MainWindow
from kitty.matrix_io import load_matrix, prepare_matrix
from kitty.project import ProjectState
from kitty.widgets import MatrixPreviewModel


@pytest.fixture(scope="module")
def application() -> QApplication:
    return QApplication.instance() or QApplication([])


def test_main_window_matches_initial_workspace(application: QApplication) -> None:
    window = MainWindow()

    assert window.windowTitle() == "Kitty"
    assert [
        window.results_tabs.tabText(index)
        for index in range(window.results_tabs.count())
    ] == ["Resumen", "Heatmap", "Fold Change", "Boxplot", "Tablas"]
    assert [
        window.sample_table.horizontalHeaderItem(column).text()
        for column in range(window.sample_table.columnCount())
    ] == ["Incluir", "Muestra", "Clase", "Individuo"]
    assert window.multiple_comparison.isChecked()
    assert window.posthoc.currentData() == "tukey"
    assert window.execute_button.isEnabled() is False
    assert all(
        window.sample_table.horizontalHeader().sectionResizeMode(column)
        == QHeaderView.Interactive
        for column in range(window.sample_table.columnCount())
    )

    window.close()


def test_planned_menus_are_present(application: QApplication) -> None:
    window = MainWindow()

    assert [action.text() for action in window.menuBar().actions()] == [
        "Archivo",
        "Editar",
        "Ver",
        "Ayuda",
    ]
    view_menu = window.menuBar().actions()[2].menu()
    theme_menu = view_menu.actions()[0].menu()
    assert [action.text() for action in theme_menu.actions()] == [
        "Claro",
        "Oscuro",
        "Clásico",
        "CRT",
    ]

    window.close()


def test_contrast_dialog_exposes_independent_test_type_and_tail(
    application: QApplication,
) -> None:
    dialog = ContrastDialog(
        ["Control", "Tratado"],
        ("Control", "Tratado"),
        "student",
        "comparison-greater",
    )

    assert dialog.test_type.currentData() == "student"
    assert dialog.alternative.currentData() == "comparison-greater"
    assert dialog.result_config() == (
        "Control",
        "Tratado",
        "student",
        "comparison-greater",
    )
    dialog.close()


def test_matrix_dialog_prepares_and_applies_selection(
    application: QApplication,
    tmp_path: Path,
) -> None:
    path = tmp_path / "matrix.csv"
    with path.open("w", encoding="utf-8", newline="") as stream:
        csv.writer(stream).writerows(
            [
                ["Muestra", "A", "B"],
                ["S1", "1", "2"],
                ["S2", "3", "4"],
            ]
        )

    dialog = MatrixSetupDialog(load_matrix(path))
    dialog.prepare_selection()
    dialog.accept_configuration()

    assert dialog.result_state is not None
    assert len(dialog.result_state.samples) == 2
    assert len(dialog.result_state.variables) == 2
    assert dialog.result_state.matrix.values == (("1", "2"), ("3", "4"))


def test_loading_uses_default_region_without_opening_setup_dialog(
    application: QApplication,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    path = tmp_path / "direct.csv"
    with path.open("w", encoding="utf-8", newline="") as stream:
        csv.writer(stream).writerows(
            [
                ["Muestra", "A", "B"],
                ["S1", "1", "2"],
                ["S2", "3", "4"],
            ]
        )
    source = load_matrix(path)
    window = MainWindow()
    monkeypatch.setattr(window, "_choose_source", lambda: source)
    monkeypatch.setattr(
        MatrixSetupDialog,
        "exec",
        lambda _dialog: pytest.fail("No debe abrirse el diálogo de tabla al cargar"),
    )

    window.load_project_matrix()

    assert window.project is not None
    assert window.sample_table.rowCount() == 2
    assert [sample.display_name for sample in window.project.samples] == ["S1", "S2"]
    window.close()


def test_transpose_action_applies_immediately_without_dialog(
    application: QApplication,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    path = tmp_path / "variables_by_rows.csv"
    with path.open("w", encoding="utf-8", newline="") as stream:
        csv.writer(stream).writerows(
            [
                ["Variable", "S1", "S2"],
                ["A", "1", "3"],
                ["B", "2", "4"],
            ]
        )
    window = MainWindow()
    source = load_matrix(path)
    monkeypatch.setattr(window, "_choose_source", lambda: source)
    monkeypatch.setattr(
        MatrixSetupDialog,
        "exec",
        lambda _dialog: pytest.fail("Trasponer no debe abrir el diálogo de tabla"),
    )
    window.load_project_matrix()

    window.transpose_action.trigger()

    assert window.transpose_action.text() == "Trasponer"
    assert window.project is not None
    assert window.project.matrix.transposed is True
    assert [sample.display_name for sample in window.project.samples] == ["S1", "S2"]
    assert [variable.display_name for variable in window.project.variables] == ["A", "B"]
    assert window.project.matrix.values == (("1", "2"), ("3", "4"))

    window.transpose_action.trigger()
    assert window.project.matrix.transposed is False
    window.close()


def test_direct_transpose_preserves_selected_matrix_region(
    application: QApplication,
    tmp_path: Path,
) -> None:
    path = tmp_path / "bounded.csv"
    with path.open("w", encoding="utf-8", newline="") as stream:
        csv.writer(stream).writerows(
            [
                ["Nota", "", "", ""],
                ["Muestra", "A", "B", "Media"],
                ["S1", "1", "2", "1.5"],
                ["S2", "3", "4", "3.5"],
                ["Media", "2", "3", "2.5"],
            ]
        )
    source = load_matrix(path)
    prepared = prepare_matrix(
        source,
        transposed=False,
        header_row=2,
        identifier_column=1,
        last_sample_row=4,
        last_variable_column=3,
    )
    window = MainWindow()
    window.project = ProjectState.from_prepared(prepared)
    window._populate_samples()
    window._update_actions()

    window.transpose_matrix()

    assert window.project is not None
    assert [sample.display_name for sample in window.project.samples] == ["A", "B"]
    assert [variable.display_name for variable in window.project.variables] == [
        "S1",
        "S2",
    ]
    assert window.project.matrix.values == (("1", "3"), ("2", "4"))
    window.close()


def test_light_and_classic_themes_restore_native_appearance(
    application: QApplication,
) -> None:
    window = MainWindow()

    window.apply_theme("dark")
    assert window.styleSheet()
    window.apply_theme("light")
    assert window.styleSheet() == ""
    window.apply_theme("classic")
    assert window.styleSheet() == ""

    window.apply_theme("light")
    window.close()


def test_crt_theme_uses_terminal_palette(application: QApplication) -> None:
    window = MainWindow()

    window.apply_theme("crt")

    assert "#39ff6a" in window.styleSheet()
    assert "Consolas" in window.styleSheet()
    window.apply_theme("light")
    window.close()


def test_matrix_preview_uses_dark_cell_backgrounds(
    application: QApplication,
    tmp_path: Path,
) -> None:
    path = tmp_path / "preview.csv"
    with path.open("w", encoding="utf-8", newline="") as stream:
        csv.writer(stream).writerows([["Muestra", "A"], ["S1", "1"]])
    model = MatrixPreviewModel()
    model.set_source(load_matrix(path))

    model.set_theme("dark")
    assert model.data(model.index(1, 1), Qt.BackgroundRole).name() == "#293138"
    model.set_theme("crt")
    assert model.data(model.index(1, 1), Qt.BackgroundRole).name() == "#09140d"


def test_execute_validates_data_and_updates_summary(
    application: QApplication,
    tmp_path: Path,
) -> None:
    path = tmp_path / "validation.csv"
    with path.open("w", encoding="utf-8", newline="") as stream:
        csv.writer(stream).writerows(
            [
                ["Muestra", "A", "B"],
                ["C1", "0", "10"],
                ["C2", "1", "12"],
                ["T1", "2", "14"],
                ["T2", "3", "16"],
            ]
        )
    window = MainWindow()
    source = load_matrix(path)
    monkey_source = lambda: source
    window._choose_source = monkey_source
    window.load_project_matrix()
    assert window.project is not None
    for sample, class_name in zip(
        window.project.samples,
        ("Control", "Control", "Tratado", "Tratado"),
    ):
        sample.class_name = class_name
    window.direct_contrast = ("Control", "Tratado")

    window.execute_analysis()

    assert window.validation_report is not None
    assert window.validation_report.is_valid
    assert "Datos listos" in window.summary_label.text()
    assert "1 ceros" in window.summary_label.text()
    assert window.descriptive_result is not None
    assert window.table_variable_combo.currentText() == "Todo"
    assert window.table_variable_combo.count() == 3
    assert window.descriptive_table.columnCount() == 5
    assert window.descriptive_table.rowCount() == 4
    assert window.descriptive_table.item(0, 0).text() == "A"
    assert window.descriptive_table.item(0, 1).text() == "Control"
    assert window.descriptive_table.item(0, 2).text() == "2"
    assert window.descriptive_table.item(0, 3).text() == "0.50 ± 0.71"
    window.table_variable_combo.setCurrentIndex(1)
    assert window.table_variable_combo.currentText() == "A"
    assert window.descriptive_table.columnCount() == 4
    assert window.descriptive_table.item(0, 0).text() == "Control"
    assert window.fold_change_result is not None
    assert window.independent_test_result is not None
    assert window.omnibus_result is not None
    assert window.posthoc_result is not None
    assert window.foldchange_contrast_label.text() == (
        "Welch bilateral · Tratado / Control"
    )
    assert window.foldchange_table.rowCount() == 2
    assert window.foldchange_table.item(0, 1).text() == "5.000"
    assert window.foldchange_table.item(0, 2).text() == "0.106"
    assert "2 compatibles con Tukey" in window.summary_label.text()
    previous_omnibus = window.omnibus_result
    previous_posthoc = window.posthoc_result
    window.multiple_comparison.setChecked(False)
    window.execute_analysis()
    assert window.omnibus_result is previous_omnibus
    assert window.posthoc_result is previous_posthoc
    assert "resultado anterior conservado" in window.summary_label.text()
    window.close()
