"""Application-wide QSS stylesheet. Purely visual — no behavior changes."""

MAIN_STYLESHEET = """
QWidget {
    font-family: "Segoe UI", Arial, sans-serif;
    font-size: 13px;
    color: #2C3E50;
    background-color: #F4F6F8;
}

QMainWindow {
    background-color: #F4F6F8;
}

/* Sidebar */
#sidebar {
    background-color: #2C3E50;
    min-width: 190px;
}

#sidebar QPushButton {
    background-color: transparent;
    color: #ECF0F1;
    border: none;
    border-left: 4px solid transparent;
    text-align: left;
    padding: 12px 16px;
    font-size: 14px;
}

#sidebar QPushButton:hover {
    background-color: #34495E;
}

#sidebar QPushButton:checked {
    background-color: #3D5A80;
    border-left: 4px solid #EE6C4D;
    font-weight: bold;
}

/* Group boxes */
QGroupBox {
    border: 1px solid #D0D3D6;
    border-radius: 6px;
    margin-top: 14px;
    padding-top: 12px;
    font-weight: bold;
    background-color: #FFFFFF;
}

QGroupBox::title {
    subcontrol-origin: margin;
    left: 10px;
    padding: 0 6px;
    color: #2C3E50;
    background-color: #F4F6F8;
}

/* Buttons */
QPushButton {
    background-color: #3D5A80;
    color: #FFFFFF;
    border: none;
    border-radius: 4px;
    padding: 8px 16px;
}

QPushButton:hover {
    background-color: #2E4666;
}

QPushButton:pressed {
    background-color: #24374F;
}

QPushButton:disabled {
    background-color: #B0B7BE;
    color: #E8E8E8;
}

/* Inputs */
QLineEdit, QComboBox, QSpinBox, QDateEdit {
    border: 1px solid #C7CBCF;
    border-radius: 4px;
    padding: 5px 8px;
    background-color: #FFFFFF;
}

QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QDateEdit:focus {
    border: 1px solid #3D5A80;
}

QLineEdit:read-only {
    background-color: #F0F0F0;
    color: #6B6B6B;
}

/* Tables */
QTableWidget {
    border: 1px solid #D0D3D6;
    gridline-color: #E3E6E9;
    background-color: #FFFFFF;
}

QHeaderView::section {
    background-color: #3D5A80;
    color: #FFFFFF;
    padding: 6px;
    border: none;
    font-weight: bold;
}

/* Status bar & toolbar */
QStatusBar {
    background-color: #2C3E50;
    color: #ECF0F1;
}

QToolBar {
    background-color: #FFFFFF;
    border-bottom: 1px solid #D0D3D6;
    spacing: 6px;
    padding: 4px;
}
"""