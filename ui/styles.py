"""Modern high-contrast dark theme."""

DARK_STYLE = """
/* ═══════════════════════════════════════════
   BASE
═══════════════════════════════════════════ */
QMainWindow, QWidget {
    background-color: #12131f;
    color: #e4e8f5;
    font-family: "Microsoft YaHei UI", "Segoe UI", Arial, sans-serif;
    font-size: 14px;
}
QDialog {
    background-color: #1a1c2e;
    color: #e4e8f5;
    font-family: "Microsoft YaHei UI", "Segoe UI", Arial, sans-serif;
    font-size: 14px;
}

/* ═══════════════════════════════════════════
   BUTTONS
═══════════════════════════════════════════ */
QPushButton {
    background-color: #272a40;
    color: #dde3f5;
    border: 1px solid #3a3f5c;
    border-radius: 7px;
    padding: 7px 20px;
    min-height: 32px;
    font-size: 14px;
}
QPushButton:hover   { background-color: #323658; border-color: #5a6090; color: #ffffff; }
QPushButton:pressed { background-color: #404570; }
QPushButton:disabled { color: #4a5070; border-color: #272a40; }

QPushButton[cls="primary"] {
    background-color: #4f7bda;
    color: #ffffff;
    border: none;
    font-weight: bold;
    font-size: 14px;
}
QPushButton[cls="primary"]:hover   { background-color: #6290e8; }
QPushButton[cls="primary"]:pressed { background-color: #3d69c8; }

QPushButton[cls="danger"] {
    background-color: #c0394d;
    color: #ffffff;
    border: none;
    font-weight: bold;
}
QPushButton[cls="danger"]:hover  { background-color: #d4445b; }
QPushButton[cls="danger"]:pressed { background-color: #a8304a; }

QPushButton[cls="success"] {
    background-color: #2e9e68;
    color: #ffffff;
    border: none;
    font-weight: bold;
}
QPushButton[cls="success"]:hover  { background-color: #38b87a; }
QPushButton[cls="success"]:pressed { background-color: #268a5c; }

QPushButton[cls="warn"] {
    background-color: #c86f24;
    color: #ffffff;
    border: none;
    font-weight: bold;
}
QPushButton[cls="warn"]:hover  { background-color: #dd7f30; }
QPushButton[cls="warn"]:pressed { background-color: #b0611c; }

QPushButton[cls="icon"] {
    background-color: transparent;
    border: none;
    padding: 4px 10px;
    font-size: 16px;
    min-height: 28px;
    color: #9ba4c0;
}
QPushButton[cls="icon"]:hover {
    background-color: #272a40;
    border-radius: 5px;
    color: #e4e8f5;
}

/* ═══════════════════════════════════════════
   INPUTS
═══════════════════════════════════════════ */
QLineEdit, QTextEdit, QSpinBox, QDoubleSpinBox,
QComboBox, QDateTimeEdit, QTimeEdit {
    background-color: #1e2035;
    color: #e4e8f5;
    border: 1.5px solid #363a56;
    border-radius: 7px;
    padding: 5px 12px;
    selection-background-color: #4f7bda;
    selection-color: #ffffff;
    font-size: 14px;
}
QLineEdit:focus, QTextEdit:focus, QSpinBox:focus,
QDoubleSpinBox:focus, QComboBox:focus,
QDateTimeEdit:focus, QTimeEdit:focus {
    border-color: #4f7bda;
    background-color: #22243d;
}
QLineEdit::placeholder { color: #525880; }
QTextEdit { padding: 8px 12px; }

QSpinBox::up-button, QSpinBox::down-button,
QDoubleSpinBox::up-button, QDoubleSpinBox::down-button,
QDateTimeEdit::up-button, QDateTimeEdit::down-button,
QTimeEdit::up-button, QTimeEdit::down-button {
    background-color: #363a56;
    border: none;
    border-radius: 3px;
    width: 18px;
}
QSpinBox::up-button:hover, QSpinBox::down-button:hover,
QDoubleSpinBox::up-button:hover, QDoubleSpinBox::down-button:hover,
QDateTimeEdit::up-button:hover, QDateTimeEdit::down-button:hover,
QTimeEdit::up-button:hover, QTimeEdit::down-button:hover {
    background-color: #4f7bda;
}
QSpinBox::up-arrow, QDoubleSpinBox::up-arrow,
QDateTimeEdit::up-arrow, QTimeEdit::up-arrow {
    border-left: 4px solid transparent;
    border-right: 4px solid transparent;
    border-bottom: 5px solid #c0c8e8;
}
QSpinBox::down-arrow, QDoubleSpinBox::down-arrow,
QDateTimeEdit::down-arrow, QTimeEdit::down-arrow {
    border-left: 4px solid transparent;
    border-right: 4px solid transparent;
    border-top: 5px solid #c0c8e8;
}

/* ═══════════════════════════════════════════
   COMBOBOX
═══════════════════════════════════════════ */
QComboBox::drop-down { border: none; width: 28px; }
QComboBox::down-arrow {
    border-left: 5px solid transparent;
    border-right: 5px solid transparent;
    border-top: 6px solid #9ba4c0;
    margin-right: 8px;
}
QComboBox QAbstractItemView {
    background-color: #1e2035;
    color: #e4e8f5;
    border: 1.5px solid #4f7bda;
    border-radius: 6px;
    selection-background-color: #2e3860;
    outline: none;
    padding: 4px;
    font-size: 14px;
}
QComboBox QAbstractItemView::item {
    padding: 6px 12px;
    border-radius: 4px;
}
QComboBox QAbstractItemView::item:selected {
    background-color: #3a4878;
}

/* ═══════════════════════════════════════════
   TABLE
═══════════════════════════════════════════ */
QTableWidget {
    background-color: #14162a;
    alternate-background-color: #191b2e;
    color: #dde3f5;
    border: 1.5px solid #2a2d48;
    border-radius: 10px;
    gridline-color: #22253a;
    selection-background-color: #2c3560;
    selection-color: #8bb8ff;
    outline: none;
    font-size: 14px;
}
QTableWidget::item { padding: 8px 12px; }
QTableWidget::item:selected {
    background-color: #2c3560;
    color: #aac8ff;
}
QTableWidget::item:hover { background-color: #1e2240; }
QHeaderView::section {
    background-color: #10122a;
    color: #9ba4c0;
    border: none;
    border-bottom: 2px solid #2a2d48;
    border-right: 1px solid #22253a;
    padding: 9px 12px;
    font-weight: bold;
    font-size: 12px;
    letter-spacing: 1px;
    text-transform: uppercase;
}
QHeaderView::section:last { border-right: none; }
QTableCornerButton::section { background-color: #10122a; border: none; }

/* ═══════════════════════════════════════════
   LISTS & TREES
═══════════════════════════════════════════ */
QListWidget, QListView, QTreeWidget, QTreeView {
    background-color: #14162a;
    alternate-background-color: #191b2e;
    color: #dde3f5;
    border: 1.5px solid #2a2d48;
    border-radius: 8px;
    outline: none;
    font-size: 14px;
    padding: 2px;
}
QListWidget::item, QListView::item, QTreeWidget::item, QTreeView::item {
    padding: 8px 12px;
    border-radius: 5px;
    margin: 2px 4px;
    color: #dde3f5;
}
QListWidget::item:hover, QListView::item:hover, QTreeWidget::item:hover, QTreeView::item:hover {
    background-color: #24294a;
}
QListWidget::item:selected, QListView::item:selected, QTreeWidget::item:selected, QTreeView::item:selected {
    background-color: #3d4a8d;
    color: #ffffff;
    border: 1px solid #4f7bda;
}
QListWidget::item:selected:active, QListView::item:selected:active {
    background-color: #3d4a8d;
}
QListWidget::item:selected:!active, QListView::item:selected:!active {
    background-color: #2c3560;
    color: #aac8ff;
}

/* ═══════════════════════════════════════════
   GROUP BOX
═══════════════════════════════════════════ */
QGroupBox {
    color: #c0cae8;
    border: 1.5px solid #2e3358;
    border-radius: 10px;
    margin-top: 18px;
    padding-top: 14px;
    font-size: 13px;
    font-weight: bold;
    letter-spacing: 0.5px;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 14px;
    padding: 0 8px;
    color: #9ba4c0;
    background-color: #1a1c2e;
    border-radius: 4px;
}

/* ═══════════════════════════════════════════
   CHECKBOXES & RADIO BUTTONS
═══════════════════════════════════════════ */
QCheckBox, QRadioButton {
    spacing: 10px;
    color: #dde3f5;
    font-size: 14px;
}
QCheckBox::indicator, QRadioButton::indicator {
    width: 18px; height: 18px;
    border: 1.5px solid #4a5078;
    background-color: #1e2035;
}
QCheckBox::indicator { border-radius: 4px; }
QRadioButton::indicator { border-radius: 9px; }
QCheckBox::indicator:checked {
    background-color: #4f7bda;
    border-color: #4f7bda;
    image: none;
}
QRadioButton::indicator:checked {
    background-color: #4f7bda;
    border-color: #4f7bda;
}
QCheckBox::indicator:hover, QRadioButton::indicator:hover {
    border-color: #6290e8;
}

/* ═══════════════════════════════════════════
   SCROLLBARS
═══════════════════════════════════════════ */
QScrollBar:vertical {
    background: #12131f; width: 10px; border-radius: 5px; margin: 3px;
}
QScrollBar::handle:vertical {
    background: #363a56; border-radius: 5px; min-height: 30px;
}
QScrollBar::handle:vertical:hover { background: #5a6090; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }

QScrollBar:horizontal {
    background: #12131f; height: 10px; border-radius: 5px; margin: 3px;
}
QScrollBar::handle:horizontal {
    background: #363a56; border-radius: 5px; min-width: 30px;
}
QScrollBar::handle:horizontal:hover { background: #5a6090; }
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0; }

/* ═══════════════════════════════════════════
   STATUS BAR
═══════════════════════════════════════════ */
QStatusBar {
    background-color: #0e0f1c;
    color: #8b95b8;
    border-top: 1px solid #22253a;
    font-size: 13px;
    padding: 2px 8px;
}
QStatusBar QLabel { color: #9ba4c0; padding: 2px 4px; }

/* ═══════════════════════════════════════════
   SEPARATORS / FRAMES
═══════════════════════════════════════════ */
QFrame[frameShape="4"],  /* HLine */
QFrame[frameShape="5"]   /* VLine */ {
    color: #2e3358;
}

/* ═══════════════════════════════════════════
   MENU (context menu)
═══════════════════════════════════════════ */
QMenu {
    background-color: #1e2035;
    color: #e4e8f5;
    border: 1.5px solid #3a3f5c;
    border-radius: 8px;
    padding: 4px;
    font-size: 14px;
}
QMenu::item {
    padding: 8px 24px 8px 14px;
    border-radius: 5px;
    margin: 2px;
}
QMenu::item:selected { background-color: #2e3860; color: #aac8ff; }
QMenu::separator { height: 1px; background: #2e3358; margin: 4px 8px; }

/* ═══════════════════════════════════════════
   TOOLTIP
═══════════════════════════════════════════ */
QToolTip {
    background-color: #1e2035;
    color: #e4e8f5;
    border: 1px solid #4f7bda;
    border-radius: 6px;
    padding: 6px 10px;
    font-size: 13px;
}

/* ═══════════════════════════════════════════
   CALENDAR (used in DateTimeEdit)
═══════════════════════════════════════════ */
QCalendarWidget QWidget { background-color: #1a1c2e; color: #e4e8f5; }
QCalendarWidget QAbstractItemView {
    background-color: #1a1c2e;
    color: #e4e8f5;
    selection-background-color: #2c3560;
    selection-color: #aac8ff;
}
QCalendarWidget QToolButton {
    background-color: #272a40;
    color: #e4e8f5;
    border: none;
    border-radius: 5px;
    padding: 4px 8px;
}
QCalendarWidget QToolButton:hover { background-color: #363a56; }
"""


def apply_style(app) -> None:
    app.setStyleSheet(DARK_STYLE)
