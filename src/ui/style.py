"""Application-wide QSS stylesheet. Purely visual — no behavior changes.

Modern, friendly UI: soft neutral background, white cards with gentle
borders, a navy sidebar, and an orange accent for the main actions.
"""

# Palette
# --background: #F4F6F8 (page)
# --surface:    #FFFFFF (cards)
# --sidebar:    #263548 (dark navy)
# --primary:    #3D5A80 (navy)
# --accent:     #EE6C4D (orange, main actions)
# --border:     #E2E6EA
# --text:       #2C3E50
# --muted:      #7A8694

MAIN_STYLESHEET = """
* {
    font-family: "Segoe UI", -apple-system, "SF Pro Text", Arial, sans-serif;
    font-size: 13px;
}

QMainWindow, QWidget#root {
    background-color: #F4F6F8;
}

QWidget {
    color: #2C3E50;
}

/* ---------- Sidebar ---------- */
QFrame#sidebar {
    background-color: #263548;
    min-width: 216px;
    max-width: 216px;
    border: none;
}

QLabel#sidebarBrand {
    color: #FFFFFF;
    font-size: 16px;
    font-weight: 700;
    padding: 20px 16px 6px 20px;
}

QLabel#sidebarSub {
    color: #9AA7B5;
    font-size: 11px;
    padding: 0 20px 16px 20px;
}

#sidebar QPushButton {
    background-color: transparent;
    color: #C4CEDB;
    border: none;
    border-radius: 8px;
    text-align: left;
    padding: 11px 14px;
    margin: 2px 10px;
    font-size: 13.5px;
}

#sidebar QPushButton:hover {
    background-color: #31435B;
    color: #FFFFFF;
}

#sidebar QPushButton:checked {
    background-color: #3D5A80;
    color: #FFFFFF;
    font-weight: 600;
}

#sidebar QPushButton:checked::indicator {
    width: 0;
}

/* ---------- Page header ---------- */
QLabel#pageTitle {
    font-size: 22px;
    font-weight: 700;
    color: #22303F;
}

QLabel#pageSubtitle {
    font-size: 12.5px;
    color: #7A8694;
}

QWidget#pageDivider {
    background-color: #E2E6EA;
    margin-top: 6px;
}

/* ---------- Cards (group boxes) ---------- */
QGroupBox {
    background-color: #FFFFFF;
    border: 1px solid #E2E6EA;
    border-radius: 12px;
    margin-top: 14px;
    padding: 14px 16px 16px 16px;
    font-weight: 600;
    font-size: 13px;
    color: #22303F;
}

QGroupBox::title {
    subcontrol-origin: margin;
    left: 14px;
    top: 0px;
    padding: 0 6px;
    color: #3D5A80;
}

/* ---------- Template cards (Dashboard) ---------- */
QFrame#templateCard {
    background-color: #FFFFFF;
    border: 1px solid #E2E6EA;
    border-radius: 12px;
}

QFrame#templateCard:hover {
    border: 1px solid #3D5A80;
}

QFrame#templateCardActive {
    background-color: #FFFFFF;
    border: 2px solid #3D5A80;
    border-radius: 12px;
}

QFrame#templateCardActive:hover {
    border: 2px solid #EE6C4D;
}

QFrame#templatePreview {
    background-color: #E8EEF5;
    border: 1px solid #CBD5E1;
    border-radius: 8px;
}

QFrame#templateThumbFrame {
    background-color: #FFFFFF;
    border: 1px solid #CBD5E1;
    border-radius: 8px;
}

/* ---------- Buttons ---------- */
QPushButton {
    background-color: #FFFFFF;
    color: #3D5A80;
    border: 1px solid #C8D0DA;
    border-radius: 8px;
    padding: 8px 18px;
    font-weight: 600;
    font-size: 13px;
}

QPushButton:hover {
    background-color: #EEF2F7;
    border-color: #3D5A80;
}

QPushButton:pressed {
    background-color: #E2E8F0;
}

QPushButton:disabled {
    background-color: #F1F3F5;
    color: #B6BEC9;
    border-color: #E2E6EA;
}

/* Primary action (objectName "primary") */
QPushButton#primary {
    background-color: #EE6C4D;
    color: #FFFFFF;
    border: 1px solid #EE6C4D;
}

QPushButton#primary:hover {
    background-color: #E25B3A;
    border-color: #E25B3A;
}

QPushButton#primary:pressed {
    background-color: #C94C2D;
}

QPushButton#primary:disabled {
    background-color: #F0A58E;
    border-color: #F0A58E;
    color: #FFFFFF;
}

/* Danger (objectName "danger") */
QPushButton#danger {
    color: #C0392B;
    border-color: #E6B4AE;
}

QPushButton#danger:hover {
    background-color: #FDECEA;
    border-color: #C0392B;
}

/* ---------- Inputs ---------- */
QLineEdit, QComboBox, QSpinBox, QDateEdit {
    border: 1px solid #A8B4C2;
    border-radius: 7px;
    padding: 7px 9px;
    background-color: #FFFFFF;
    color: #22303F;
    selection-background-color: #3D5A80;
}

QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QDateEdit:focus {
    border: 1px solid #3D5A80;
}

QComboBox QAbstractItemView {
    background-color: #FFFFFF;
    color: #22303F;
    border: 1px solid #E2E6EA;
    border-radius: 6px;
    outline: 0px;
    padding: 4px;
}

QComboBox QAbstractItemView::item {
    min-height: 26px;
    padding: 4px 8px;
    background-color: #FFFFFF;
    color: #22303F;
    border-radius: 4px;
}

QComboBox QAbstractItemView::item:selected,
QComboBox QAbstractItemView::item:hover {
    background-color: #3D5A80;
    color: #FFFFFF;
}

QCalendarWidget QWidget {
    background-color: #FFFFFF;
    color: #22303F;
}

QCalendarWidget QToolButton {
    color: #22303F;
    background: transparent;
    border: none;
    border-radius: 6px;
    padding: 5px 8px;
    font-weight: 600;
}

QCalendarWidget QToolButton:hover {
    background-color: #EDF1F6;
}

QCalendarWidget QMenu {
    background-color: #FFFFFF;
    color: #22303F;
}

QCalendarWidget QSpinBox {
    background-color: #FFFFFF;
    color: #22303F;
    border: 1px solid #C8D0DA;
    border-radius: 6px;
    padding: 3px 6px;
}

QCalendarWidget QAbstractItemView {
    background-color: #FFFFFF;
    color: #4A5A6A;
    selection-background-color: #3D5A80;
    selection-color: #FFFFFF;
    alternate-background-color: #F6F8FA;
}

QCalendarWidget QAbstractItemView:disabled {
    color: #B7C0CB;
}

QDialog {
    background-color: #FFFFFF;
}

QCheckBox {
    color: #22303F;
    background: transparent;
    spacing: 8px;
}

QCheckBox::indicator {
    width: 18px;
    height: 18px;
    border: 1px solid #C8D0DA;
    border-radius: 4px;
    background-color: #FFFFFF;
    subcontrol-origin: padding;
    subcontrol-position: left center;
}

QCheckBox::indicator:hover {
    border-color: #3D5A80;
}

QCheckBox::indicator:checked {
    background-color: #3D5A80;
    border-color: #3D5A80;
}

QCalendarWidget::qt_calendar_navigationbar {
    background-color: #FFFFFF;
}

QCalendarWidget::qt_calendar_prevmonth {
    border-radius: 6px;
}

QCalendarWidget::qt_calendar_nextmonth {
    border-radius: 6px;
}

QCalendarWidget::qt_calendar_monthbutton {
    color: #22303F;
    font-weight: 600;
}

QCalendarWidget::qt_calendar_yearbutton {
    color: #22303F;
    font-weight: 600;
}

QComboBox::drop-down {
    border: none;
    width: 22px;
}

QComboBox::down-arrow {
    image: none;
    border-left: 4px solid transparent;
    border-right: 4px solid transparent;
    border-top: 5px solid #3D5A80;
    margin-right: 8px;
}

QLineEdit:read-only {
    background-color: #F6F7F9;
    color: #6B7480;
}

QLabel {
    color: #2C3E50;
}

QLabel[role="hint"] {
    color: #7A8694;
    font-size: 12px;
}

QLabel[role="success"] {
    color: #2E7D4F;
    font-size: 12px;
    font-weight: 600;
}

QToolTip {
    background-color: #263548;
    color: #FFFFFF;
    border: 1px solid #3D5A80;
    padding: 5px 8px;
}

/* ---------- Fixed action bar (Input page) ---------- */
QFrame#inputActionBar {
    background-color: #FFFFFF;
    border-top: 1px solid #E2E6EA;
}

/* ---------- Tables ---------- */
QTableWidget, QTableView {
    background-color: #FFFFFF;
    border: 1px solid #E2E6EA;
    border-radius: 8px;
    gridline-color: #EDF0F3;
    alternate-background-color: #F8FAFB;
}

/* Larger type for the daily activity grid, which is filled in by hand. */
QTableWidget#activityTable {
    font-size: 14px;
}

QTableWidget#activityTable QHeaderView::section {
    font-size: 13px;
    padding: 6px 8px;
}

QTableWidget::item:selected {
    background-color: #DCE6F0;
    color: #22303F;
}

QHeaderView::section {
    background-color: #3D5A80;
    color: #FFFFFF;
    padding: 8px 10px;
    border: none;
    font-weight: 600;
    font-size: 12.5px;
}

QTableCornerButton::section {
    background-color: #3D5A80;
    border: none;
}

/* ---------- Scroll area ---------- */
QScrollArea {
    border: none;
    background-color: transparent;
}

QScrollArea > QWidget > QWidget {
    background-color: transparent;
}

QScrollBar:vertical {
    background: transparent;
    width: 10px;
    margin: 2px;
}

QScrollBar::handle:vertical {
    background: #C9D2DC;
    border-radius: 5px;
    min-height: 24px;
}

QScrollBar::handle:vertical:hover {
    background: #B0BCC9;
}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0;
}

QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {
    background: transparent;
}

/* ---------- Status bar ---------- */
QStatusBar {
    background-color: #263548;
    color: #D7DEE7;
    padding: 3px 8px;
}

QStatusBar::item {
    border: none;
}
"""
