def test_main_window_wiring(qapp, db):
    from ui.main_window import MainWindow

    window = MainWindow()
    window._show_page(3)

    assert window.input_page.signer_combo.count() >= 1
    assert window.input_page.employee_combo.count() >= 1
    assert len(window.activity_page.get_records()) == 31
    assert window.report_state.input_data is not None
    assert len(window.report_state.activity_records) == 31

    window._show_page(4)
    assert window.report_state.input_data is not None
    assert window.report_state.input_data["output_folder"] == ""

def test_activating_template_in_settings_syncs_other_pages(qapp, db):
    from PySide6.QtCore import Qt

    from ui.main_window import MainWindow

    window = MainWindow()
    copied = window.template_registry.duplicate(window.template_registry.get_active())
    window.settings_page.refresh_templates()

    table = window.settings_page.template_table
    row = next(
        index
        for index in range(table.rowCount())
        if table.item(index, 0).data(Qt.UserRole) == copied.id
    )
    table.setCurrentCell(row, 0)
    window.settings_page.activate_template_button.click()

    assert window.template_registry.get_active().id == copied.id
    assert window.report_state.template.id == copied.id
    assert window.input_page.template_combo.currentData() == copied.id
    assert window.input_page.template_combo.currentText() == copied.name
    assert len(window.activity_page.get_records()) == 31
