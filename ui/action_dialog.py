"""Dialog for creating / editing a single Action."""
from copy import deepcopy
from typing import Optional

from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QFormLayout,
    QLabel, QComboBox, QSpinBox, QDoubleSpinBox,
    QCheckBox, QPushButton, QTextEdit, QStackedWidget, QWidget,
    QFrame,
)
from PyQt5.QtCore import Qt, QTimer

from models import Action


_TYPE_ITEMS = [
    ("⌨  输入文字", "type_text"),
    ("🖱  点击屏幕", "click"),
    ("⌨  按键操作", "key_press"),
    ("⏱  等待延迟", "wait"),
]

_COMMON_KEYS = [
    "enter", "tab", "escape", "space", "backspace", "delete",
    "ctrl+a", "ctrl+c", "ctrl+v", "ctrl+z", "ctrl+enter",
    "shift+enter", "ctrl+shift+enter", "f5", "f12",
]


def _sep() -> QFrame:
    f = QFrame()
    f.setFrameShape(QFrame.Shape.HLine)
    f.setFrameShadow(QFrame.Shadow.Sunken)
    return f


class ActionEditDialog(QDialog):
    def __init__(self, parent=None, action: Optional[Action] = None):
        super().__init__(parent)
        self._action = deepcopy(action) if action else Action()
        self._result: Optional[Action] = None
        self._overlay = None

        self.setWindowTitle("编辑动作")
        self.setModal(True)
        self.setMinimumWidth(480)
        self.setWindowFlag(Qt.WindowType.WindowContextHelpButtonHint, False)

        self._build_ui()
        self._load_from_action()

    # ─── Build UI ────────────────────────────────────────────────────────────
    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setSpacing(12)
        root.setContentsMargins(18, 18, 18, 18)

        # Type selector
        type_row = QHBoxLayout()
        type_row.addWidget(QLabel("动作类型:"))
        self._type_combo = QComboBox()
        for label, _ in _TYPE_ITEMS:
            self._type_combo.addItem(label)
        self._type_combo.setMinimumWidth(170)
        type_row.addWidget(self._type_combo)
        type_row.addStretch()
        root.addLayout(type_row)

        root.addWidget(_sep())

        # Stacked pages
        self._stack = QStackedWidget()
        root.addWidget(self._stack)

        self._build_page_text()
        self._build_page_click()
        self._build_page_key()
        self._build_page_wait()

        root.addWidget(_sep())

        # Common: delay after action
        delay_row = QHBoxLayout()
        delay_row.addWidget(QLabel("执行后延迟:"))
        self._delay_spin = QDoubleSpinBox()
        self._delay_spin.setRange(0.0, 30.0)
        self._delay_spin.setSingleStep(0.1)
        self._delay_spin.setSuffix(" 秒")
        self._delay_spin.setValue(0.5)
        self._delay_spin.setMaximumWidth(110)
        delay_row.addWidget(self._delay_spin)
        delay_row.addStretch()
        root.addLayout(delay_row)

        root.addStretch()
        root.addWidget(_sep())

        # Buttons
        btn_row = QHBoxLayout()
        btn_row.addStretch()
        cancel_btn = QPushButton("取消")
        cancel_btn.clicked.connect(self.reject)

        ok_btn = QPushButton("确定")
        ok_btn.setProperty("cls", "primary")
        ok_btn.setDefault(True)
        ok_btn.clicked.connect(self._on_ok)

        btn_row.addWidget(cancel_btn)
        btn_row.addWidget(ok_btn)
        root.addLayout(btn_row)

        # Signals
        self._type_combo.currentIndexChanged.connect(self._stack.setCurrentIndex)

    # ─── Pages ───────────────────────────────────────────────────────────────
    def _build_page_text(self):
        page = QWidget()
        layout = QFormLayout(page)
        layout.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
        layout.setSpacing(10)

        self._text_edit = QTextEdit()
        self._text_edit.setPlaceholderText("输入要自动发送的消息内容……")
        self._text_edit.setMinimumHeight(110)
        layout.addRow("消息内容:", self._text_edit)

        self._press_enter_cb = QCheckBox("发送后按 Enter（提交消息）")
        self._press_enter_cb.setChecked(True)
        layout.addRow("", self._press_enter_cb)

        self._stack.addWidget(page)

    def _build_page_click(self):
        page = QWidget()
        layout = QFormLayout(page)
        layout.setSpacing(10)

        coord_row = QHBoxLayout()
        self._x_spin = QSpinBox()
        self._x_spin.setRange(0, 19999)
        self._x_spin.setPrefix("X: ")
        self._x_spin.setMaximumWidth(110)

        self._y_spin = QSpinBox()
        self._y_spin.setRange(0, 19999)
        self._y_spin.setPrefix("Y: ")
        self._y_spin.setMaximumWidth(110)

        self._capture_btn = QPushButton("📷  采集坐标")
        self._capture_btn.setProperty("cls", "warn")
        self._capture_btn.setToolTip("点击后用鼠标在屏幕上选取目标位置")
        self._capture_btn.clicked.connect(self._start_capture)

        coord_row.addWidget(self._x_spin)
        coord_row.addWidget(self._y_spin)
        coord_row.addSpacing(8)
        coord_row.addWidget(self._capture_btn)
        coord_row.addStretch()
        layout.addRow("目标坐标:", coord_row)

        self._click_type_combo = QComboBox()
        self._click_type_combo.addItem("左键单击", "left")
        self._click_type_combo.addItem("右键单击", "right")
        self._click_type_combo.addItem("左键双击", "double")
        self._click_type_combo.setMaximumWidth(140)
        layout.addRow("点击方式:", self._click_type_combo)

        self._stack.addWidget(page)

    def _build_page_key(self):
        page = QWidget()
        layout = QFormLayout(page)
        layout.setSpacing(10)

        self._key_combo = QComboBox()
        self._key_combo.addItems(_COMMON_KEYS)
        self._key_combo.setEditable(True)
        self._key_combo.lineEdit().setPlaceholderText("如 enter、ctrl+a ……")
        self._key_combo.setMinimumWidth(200)

        hint = QLabel(
            "支持组合键，用 + 分隔，如 ctrl+enter\n"
            "常用键: enter, tab, escape, ctrl+v, f5 ……"
        )
        hint.setStyleSheet("color: #7f849c; font-size: 11px;")

        layout.addRow("按键名称:", self._key_combo)
        layout.addRow("", hint)
        self._stack.addWidget(page)

    def _build_page_wait(self):
        page = QWidget()
        layout = QFormLayout(page)
        layout.setSpacing(10)

        self._wait_spin = QDoubleSpinBox()
        self._wait_spin.setRange(0.1, 600.0)
        self._wait_spin.setSingleStep(0.5)
        self._wait_spin.setValue(1.0)
        self._wait_spin.setSuffix(" 秒")
        self._wait_spin.setMaximumWidth(120)
        layout.addRow("等待时长:", self._wait_spin)

        hint = QLabel("在前一个动作执行完毕之后暂停指定时间。")
        hint.setStyleSheet("color: #7f849c; font-size: 11px;")
        layout.addRow("", hint)
        self._stack.addWidget(page)

    # ─── Load / Save ─────────────────────────────────────────────────────────
    def _load_from_action(self):
        a = self._action
        type_map = {"type_text": 0, "click": 1, "key_press": 2, "wait": 3}
        idx = type_map.get(a.type, 0)
        self._type_combo.setCurrentIndex(idx)
        self._stack.setCurrentIndex(idx)

        self._text_edit.setPlainText(a.text)
        self._press_enter_cb.setChecked(a.press_enter)

        self._x_spin.setValue(a.x)
        self._y_spin.setValue(a.y)
        for i in range(self._click_type_combo.count()):
            if self._click_type_combo.itemData(i) == a.click_type:
                self._click_type_combo.setCurrentIndex(i)
                break

        all_keys = [self._key_combo.itemText(i) for i in range(self._key_combo.count())]
        if a.key in all_keys:
            self._key_combo.setCurrentText(a.key)
        else:
            self._key_combo.setEditText(a.key)

        self._wait_spin.setValue(a.wait_seconds)
        self._delay_spin.setValue(a.delay_after)

    def _save_to_action(self):
        a = self._action
        types = ["type_text", "click", "key_press", "wait"]
        a.type = types[self._type_combo.currentIndex()]

        a.text = self._text_edit.toPlainText()
        a.press_enter = self._press_enter_cb.isChecked()
        a.x = self._x_spin.value()
        a.y = self._y_spin.value()
        a.click_type = self._click_type_combo.currentData()
        a.key = self._key_combo.currentText()
        a.wait_seconds = self._wait_spin.value()
        a.delay_after = self._delay_spin.value()

    # ─── Screen capture ──────────────────────────────────────────────────────
    def _start_capture(self):
        """Hide this dialog and its parent (TaskEditDialog), then show overlay."""
        # Save references to all windows we need to restore
        self._hidden_windows = []
        # Hide this dialog
        self.hide()
        self._hidden_windows.append(self)
        # Hide parent dialog (TaskEditDialog)
        parent = self.parent()
        if parent and hasattr(parent, 'hide'):
            parent.hide()
            self._hidden_windows.append(parent)
            # Also hide grandparent (MainWindow) to get a clean screenshot
            grandparent = parent.parent()
            if grandparent and hasattr(grandparent, 'hide'):
                grandparent.hide()
                self._hidden_windows.append(grandparent)

        # Delay to allow windows to fully hide before screenshot
        QTimer.singleShot(500, self._show_overlay)

    def _show_overlay(self):
        from ui.capture_overlay import ScreenCaptureOverlay

        self._overlay = ScreenCaptureOverlay()
        self._overlay.coordinate_selected.connect(self._on_coord_selected)
        self._overlay.cancelled.connect(self._on_capture_cancelled)
        self._overlay.start()

    def _on_coord_selected(self, x: int, y: int):
        self._x_spin.setValue(x)
        self._y_spin.setValue(y)
        self._cleanup_overlay()
        self._restore_windows()

    def _on_capture_cancelled(self):
        self._cleanup_overlay()
        self._restore_windows()

    def _cleanup_overlay(self):
        if self._overlay:
            self._overlay.hide()
            self._overlay.deleteLater()
            self._overlay = None

    def _restore_windows(self):
        # Restore in reverse order (grandparent → parent → self)
        for win in reversed(getattr(self, '_hidden_windows', [])):
            win.show()
        self._hidden_windows = []
        # Ensure this dialog is on top
        self.activateWindow()
        self.raise_()

    # ─── OK button ───────────────────────────────────────────────────────────
    def _on_ok(self):
        self._save_to_action()
        self._result = self._action
        self.accept()

    def get_action(self) -> Optional[Action]:
        return self._result
