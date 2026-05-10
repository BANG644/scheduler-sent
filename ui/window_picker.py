"""Dialog for selecting a target window from all currently visible windows."""
import sys
from typing import List, Tuple

from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QListWidget, QListWidgetItem, QPushButton, QFrame,
)
from PyQt5.QtCore import Qt


def _get_all_windows() -> List[Tuple[int, str]]:
    """Return (hwnd, title) for every visible top-level window with a non-empty title."""
    if sys.platform != "win32":
        return []
    try:
        import win32gui
    except ImportError:
        return []

    result: List[Tuple[int, str]] = []

    def _cb(hwnd, _):
        if win32gui.IsWindowVisible(hwnd):
            title = win32gui.GetWindowText(hwnd)
            if title.strip():
                result.append((hwnd, title))

    win32gui.EnumWindows(_cb, None)
    return sorted(result, key=lambda x: x[1].lower())


class WindowPickerDialog(QDialog):
    """
    Shows a searchable list of all visible windows.
    After confirmation, call ``get_title()`` to retrieve the selected window title.
    """

    def __init__(self, parent=None, current_title: str = ""):
        super().__init__(parent)
        self._selected_title: str = ""
        self._all_windows: List[Tuple[int, str]] = []

        self.setWindowTitle("选择目标窗口")
        self.setModal(True)
        self.setMinimumSize(560, 420)
        self.setWindowFlag(Qt.WindowType.WindowContextHelpButtonHint, False)

        self._build_ui()
        self._refresh_windows(current_title)

    # ─── Build UI ─────────────────────────────────────────────────────────────
    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setSpacing(10)
        root.setContentsMargins(16, 16, 16, 16)

        hint = QLabel("选择任务执行前要激活置顶的窗口（双击或点击「确认」）：")
        root.addWidget(hint)

        # Search / filter row
        search_row = QHBoxLayout()
        search_row.addWidget(QLabel("搜索:"))
        self._search_edit = QLineEdit()
        self._search_edit.setPlaceholderText("输入关键词过滤窗口列表…")
        self._search_edit.textChanged.connect(self._on_search)
        search_row.addWidget(self._search_edit)

        self._refresh_btn = QPushButton("🔄  刷新")
        self._refresh_btn.setProperty("cls", "icon")
        self._refresh_btn.setToolTip("重新枚举当前屏幕上的所有窗口")
        self._refresh_btn.clicked.connect(lambda: self._refresh_windows())
        search_row.addWidget(self._refresh_btn)
        root.addLayout(search_row)

        # Window list
        self._list = QListWidget()
        self._list.setAlternatingRowColors(True)
        self._list.itemDoubleClicked.connect(self._on_double_click)
        self._list.itemSelectionChanged.connect(self._on_selection_changed)
        root.addWidget(self._list)

        # Warning if pywin32 is missing
        if sys.platform == "win32":
            try:
                import win32gui  # noqa: F401
            except ImportError:
                warn = QLabel("⚠  未安装 pywin32，窗口列表为空。运行: pip install pywin32")
                warn.setStyleSheet("color: #f38ba8;")
                root.addWidget(warn)

        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        root.addWidget(sep)

        # Bottom row
        bot = QHBoxLayout()
        self._status_label = QLabel("")
        self._status_label.setStyleSheet("color: #a6e3a1; font-size: 11px;")
        bot.addWidget(self._status_label)
        bot.addStretch()

        cancel_btn = QPushButton("取消")
        cancel_btn.clicked.connect(self.reject)

        self._ok_btn = QPushButton("确认选择")
        self._ok_btn.setProperty("cls", "primary")
        self._ok_btn.setEnabled(False)
        self._ok_btn.clicked.connect(self._on_ok)

        bot.addWidget(cancel_btn)
        bot.addWidget(self._ok_btn)
        root.addLayout(bot)

    # ─── Data helpers ─────────────────────────────────────────────────────────
    def _refresh_windows(self, highlight: str = ""):
        self._all_windows = _get_all_windows()
        self._populate(self._search_edit.text(), highlight)

    def _populate(self, query: str = "", highlight: str = ""):
        q = query.lower()
        self._list.clear()
        for _hwnd, title in self._all_windows:
            if q and q not in title.lower():
                continue
            item = QListWidgetItem(title)
            item.setData(Qt.ItemDataRole.UserRole, title)
            self._list.addItem(item)
            if highlight and highlight.lower() in title.lower():
                self._list.setCurrentItem(item)
        self._on_selection_changed()

    def _on_search(self, text: str):
        self._populate(text)

    # ─── Selection / confirm ──────────────────────────────────────────────────
    def _on_selection_changed(self):
        item = self._list.currentItem()
        if item:
            self._status_label.setText(f"已选: {item.text()[:70]}")
            self._ok_btn.setEnabled(True)
        else:
            self._status_label.setText("")
            self._ok_btn.setEnabled(False)

    def _on_double_click(self, item: QListWidgetItem):
        self._selected_title = item.data(Qt.ItemDataRole.UserRole)
        self.accept()

    def _on_ok(self):
        item = self._list.currentItem()
        if item:
            self._selected_title = item.data(Qt.ItemDataRole.UserRole)
            self.accept()

    def get_title(self) -> str:
        """Return the selected window title (full string as shown in the list)."""
        return self._selected_title
