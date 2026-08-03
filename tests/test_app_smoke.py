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
