"""Task editor dialog – name, schedule, and action sequence."""
from copy import deepcopy
from typing import Optional, List

from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QComboBox, QSpinBox, QRadioButton, QButtonGroup,
    QPushButton, QListWidget, QListWidgetItem, QWidget, QGroupBox,
    QDateTimeEdit, QTimeEdit, QFrame, QMenu, QStackedWidget,
    QMessageBox, QCheckBox,
)
from PyQt5.QtCore import Qt, QDateTime, QTime

from models import Task, Action
from ui.action_dialog import ActionEditDialog


def _sep():
    f = QFrame()
    f.setFrameShape(QFrame.Shape.HLine)
    f.setFrameShadow(QFrame.Shadow.Sunken)
    return f


class TaskEditDialog(QDialog):
    def __init__(self, parent=None, task: Optional[Task] = None):
        super().__init__(parent)
        self._task = deepcopy(task) if task else Task()
        self._actions: List[Action] = list(self._task.actions)
        self._result: Optional[Task] = None

        self.setWindowTitle("编辑任务" if task else "新建任务")
        self.setModal(True)
        self.setMinimumSize(580, 720)
        self.setWindowFlag(Qt.WindowType.WindowContextHelpButtonHint, False)

        self._build_ui()
        self._load_task()

    # ─── Build UI ─────────────────────────────────────────────────────────
    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setSpacing(14)
        root.setContentsMargins(20, 20, 20, 20)

        # Task name
        name_row = QHBoxLayout()
        name_row.addWidget(QLabel("任务名称:"))
        self._name_edit = QLineEdit()
        self._name_edit.setPlaceholderText("给任务取一个名字……")
        name_row.addWidget(self._name_edit)
        root.addLayout(name_row)

        # Schedule group
        root.addWidget(self._build_schedule_group())

        # Window target group
        root.addWidget(self._build_window_group())

        # Actions group
        root.addWidget(self._build_actions_group())

        root.addStretch()
        root.addWidget(_sep())

        # Dialog buttons
        btn_row = QHBoxLayout()
        btn_row.addStretch()
        cancel_btn = QPushButton("取消")
        cancel_btn.clicked.connect(self.reject)

        save_btn = QPushButton("保存任务")
        save_btn.setProperty("cls", "primary")
        save_btn.setDefault(True)
        save_btn.clicked.connect(self._on_save)

        btn_row.addWidget(cancel_btn)
        btn_row.addWidget(save_btn)
        root.addLayout(btn_row)

    def _build_schedule_group(self) -> QGroupBox:
        grp = QGroupBox("执行计划")
        layout = QVBoxLayout(grp)
        layout.setSpacing(10)

        # Radio buttons
        radio_row = QHBoxLayout()
        self._radio_interval = QRadioButton("间隔执行")
        self._radio_once = QRadioButton("指定时间（一次）")
        self._radio_daily = QRadioButton("每天定时")

        self._schedule_group = QButtonGroup()
        for rb in (self._radio_interval, self._radio_once, self._radio_daily):
            self._schedule_group.addButton(rb)
            radio_row.addWidget(rb)
        radio_row.addStretch()
        layout.addLayout(radio_row)

        # Stacked pages for schedule options
        self._sched_stack = QStackedWidget()
        layout.addWidget(self._sched_stack)

        # Page 0 – interval
        p0 = QWidget()
        p0_layout = QVBoxLayout(p0)
        p0_layout.setContentsMargins(0, 0, 0, 0)
        p0_layout.setSpacing(6)

        # Row 1: interval value + unit
        p0_row1 = QHBoxLayout()
        p0_row1.addWidget(QLabel("每隔"))
        self._interval_spin = QSpinBox()
        self._interval_spin.setRange(1, 9999)
        self._interval_spin.setValue(2)
        self._interval_spin.setMaximumWidth(90)
        p0_row1.addWidget(self._interval_spin)
        self._interval_unit_combo = QComboBox()
        self._interval_unit_combo.addItem("分钟", "minutes")
        self._interval_unit_combo.addItem("小时", "hours")
        self._interval_unit_combo.addItem("天",   "days")
        self._interval_unit_combo.setCurrentIndex(1)
        self._interval_unit_combo.setMaximumWidth(90)
        p0_row1.addWidget(self._interval_unit_combo)
        p0_row1.addWidget(QLabel("执行一次"))
        p0_row1.addStretch()
        p0_layout.addLayout(p0_row1)

        # Row 2: jitter / random deviation
        p0_row2 = QHBoxLayout()
        self._jitter_cb = QCheckBox("启用随机抖动  ±")
        self._jitter_cb.setToolTip("在计划触发时间的基础上随机提前或延迟，避免固定间隔被察觉")
        p0_row2.addWidget(self._jitter_cb)
        self._jitter_spin = QSpinBox()
        self._jitter_spin.setRange(1, 1440)
        self._jitter_spin.setValue(10)
        self._jitter_spin.setMaximumWidth(90)
        self._jitter_spin.setSuffix(" 分钟")
        self._jitter_spin.setEnabled(False)
        p0_row2.addWidget(self._jitter_spin)
        jitter_hint = QLabel("（随机偏移范围，实际间隔 = 设定值 ± 此值）")
        jitter_hint.setStyleSheet("color:#7f849c; font-size:11px;")
        p0_row2.addWidget(jitter_hint)
        p0_row2.addStretch()
        p0_layout.addLayout(p0_row2)

        # Wire jitter checkbox → spinbox enabled state
        self._jitter_cb.toggled.connect(self._jitter_spin.setEnabled)

        # Row 3: max runs
        p0_row3 = QHBoxLayout()
        self._max_runs_cb = QCheckBox("限制执行次数")
        self._max_runs_cb.setToolTip("设置此间隔任务最多执行几次后自动停止")
        p0_row3.addWidget(self._max_runs_cb)
        self._max_runs_spin = QSpinBox()
        self._max_runs_spin.setRange(1, 9999)
        self._max_runs_spin.setValue(10)
        self._max_runs_spin.setMaximumWidth(90)
        self._max_runs_spin.setSuffix(" 次")
        self._max_runs_spin.setEnabled(False)
        p0_row3.addWidget(self._max_runs_spin)
        max_runs_hint = QLabel("（从现在起执行 N 次后自动停用）")
        max_runs_hint.setStyleSheet("color:#7f849c; font-size:11px;")
        p0_row3.addWidget(max_runs_hint)
        p0_row3.addStretch()
        p0_layout.addLayout(p0_row3)

        # Wire max_runs checkbox → spinbox
        self._max_runs_cb.toggled.connect(self._max_runs_spin.setEnabled)

        self._sched_stack.addWidget(p0)

        # Page 1 – once
        p1 = QWidget()
        p1_row = QHBoxLayout(p1)
        p1_row.setContentsMargins(0, 0, 0, 0)
        p1_row.addWidget(QLabel("执行时间:"))
        self._once_dt_edit = QDateTimeEdit()
        self._once_dt_edit.setDisplayFormat("yyyy-MM-dd  HH:mm:ss")
        self._once_dt_edit.setCalendarPopup(True)
        self._once_dt_edit.setDateTime(QDateTime.currentDateTime().addSecs(3600))
        self._once_dt_edit.setMinimumWidth(220)
        p1_row.addWidget(self._once_dt_edit)
        p1_row.addStretch()
        self._sched_stack.addWidget(p1)

        # Page 2 – daily
        p2 = QWidget()
        p2_row = QHBoxLayout(p2)
        p2_row.setContentsMargins(0, 0, 0, 0)
        p2_row.addWidget(QLabel("每天执行时间:"))
        self._daily_time_edit = QTimeEdit()
        self._daily_time_edit.setDisplayFormat("HH:mm")
        self._daily_time_edit.setTime(QTime(9, 0))
        self._daily_time_edit.setMaximumWidth(100)
        p2_row.addWidget(self._daily_time_edit)
        p2_row.addStretch()
        self._sched_stack.addWidget(p2)

        # Wire radios → stack
        self._radio_interval.toggled.connect(
            lambda on: self._sched_stack.setCurrentIndex(0) if on else None
        )
        self._radio_once.toggled.connect(
            lambda on: self._sched_stack.setCurrentIndex(1) if on else None
        )
        self._radio_daily.toggled.connect(
            lambda on: self._sched_stack.setCurrentIndex(2) if on else None
        )
        self._radio_interval.setChecked(True)
        return grp

    def _build_window_group(self) -> QGroupBox:
        grp = QGroupBox("目标窗口  (执行前自动置顶)")
        layout = QVBoxLayout(grp)
        layout.setSpacing(8)

        # Enable checkbox row
        self._window_enable_cb = QCheckBox("执行前激活指定窗口（将其置于最前端）")
        self._window_enable_cb.setToolTip(
            "勾选后，任务执行前会先把指定窗口移到屏幕最前端，确保后续点击动作落在正确窗口上"
        )
        layout.addWidget(self._window_enable_cb)

        # Title + picker row
        title_row = QHBoxLayout()
        title_row.addWidget(QLabel("窗口标题关键词:"))
        self._window_title_edit = QLineEdit()
        self._window_title_edit.setPlaceholderText("输入窗口标题（部分匹配即可）…")
        self._window_title_edit.setToolTip(
            "程序会在所有可见窗口中查找标题包含此关键词的窗口并激活它\n"
            "例如填写「Visual Studio Code」可匹配任意 VSCode 窗口，\n"
            "填写完整标题「schedulr_sent - Visual Studio Code」则精确定位"
        )
        title_row.addWidget(self._window_title_edit)

        self._window_pick_btn = QPushButton("🗗  选择窗口…")
        self._window_pick_btn.setProperty("cls", "warn")
        self._window_pick_btn.setToolTip("从当前所有可见窗口中选取目标")
        self._window_pick_btn.clicked.connect(self._pick_window)
        title_row.addWidget(self._window_pick_btn)
        layout.addLayout(title_row)

        hint = QLabel(
            "提示：支持部分标题匹配（大小写不敏感）。若有多个匹配窗口，激活第一个。"
        )
        hint.setStyleSheet("color:#7f849c; font-size:11px;")
        layout.addWidget(hint)

        # Disable title edit / button when checkbox is off
        def _toggle(enabled: bool):
            self._window_title_edit.setEnabled(enabled)
            self._window_pick_btn.setEnabled(enabled)

        _toggle(False)
        self._window_enable_cb.toggled.connect(_toggle)
        return grp

    def _pick_window(self):
        from ui.window_picker import WindowPickerDialog
        dlg = WindowPickerDialog(self, self._window_title_edit.text())
        if dlg.exec() == QDialog.DialogCode.Accepted:
            title = dlg.get_title()
            if title:
                self._window_title_edit.setText(title)

    def _build_actions_group(self) -> QGroupBox:
        grp = QGroupBox("动作序列  (按顺序依次执行)")
        layout = QVBoxLayout(grp)
        layout.setSpacing(8)

        hint = QLabel(
            "典型用法：① 点击输入框  →  ② 输入文字  →  ③ 按键 Enter"
        )
        hint.setStyleSheet("color:#7f849c; font-size:11px;")
        layout.addWidget(hint)

        self._action_list = QListWidget()
        self._action_list.setAlternatingRowColors(True)
        self._action_list.setMinimumHeight(160)
        self._action_list.setDragDropMode(QListWidget.DragDropMode.InternalMove)
        self._action_list.model().rowsMoved.connect(self._sync_actions_from_list)
        self._action_list.itemDoubleClicked.connect(self._edit_selected_action)
        layout.addWidget(self._action_list)

        # Action buttons row
        btn_row = QHBoxLayout()

        add_menu = QMenu(self)
        add_menu.addAction("⌨  输入文字", lambda: self._add_action("type_text"))
        add_menu.addAction("🖱  点击屏幕", lambda: self._add_action("click"))
        add_menu.addAction("⌨  按键操作", lambda: self._add_action("key_press"))
        add_menu.addAction("⏱  等待延迟", lambda: self._add_action("wait"))

        self._add_btn = QPushButton("＋ 添加动作 ▾")
        self._add_btn.setProperty("cls", "success")
        self._add_btn.setMenu(add_menu)

        self._edit_btn = QPushButton("✏  编辑")
        self._edit_btn.clicked.connect(self._edit_selected_action)

        self._del_btn = QPushButton("✕  删除")
        self._del_btn.setProperty("cls", "danger")
        self._del_btn.clicked.connect(self._delete_selected_action)

        self._up_btn = QPushButton("▲")
        self._up_btn.setProperty("cls", "icon")
        self._up_btn.setToolTip("上移")
        self._up_btn.clicked.connect(self._move_up)

        self._down_btn = QPushButton("▼")
        self._down_btn.setProperty("cls", "icon")
        self._down_btn.setToolTip("下移")
        self._down_btn.clicked.connect(self._move_down)

        btn_row.addWidget(self._add_btn)
        btn_row.addWidget(self._edit_btn)
        btn_row.addWidget(self._del_btn)
        btn_row.addStretch()
        btn_row.addWidget(self._up_btn)
        btn_row.addWidget(self._down_btn)
        layout.addLayout(btn_row)
        return grp

    # ─── Load from task ────────────────────────────────────────────────────
    def _load_task(self):
        t = self._task
        self._name_edit.setText(t.name)

        # Schedule type
        if t.schedule_type == "once":
            self._radio_once.setChecked(True)
        elif t.schedule_type == "daily":
            self._radio_daily.setChecked(True)
        else:
            self._radio_interval.setChecked(True)

        # Interval
        self._interval_spin.setValue(t.interval_value)
        for i in range(self._interval_unit_combo.count()):
            if self._interval_unit_combo.itemData(i) == t.interval_unit:
                self._interval_unit_combo.setCurrentIndex(i)
                break

        # Jitter
        jitter_enabled = getattr(t, "jitter_enabled", False)
        jitter_minutes = getattr(t, "jitter_minutes", 10)
        self._jitter_cb.setChecked(jitter_enabled)
        self._jitter_spin.setValue(jitter_minutes if jitter_minutes > 0 else 10)
        self._jitter_spin.setEnabled(jitter_enabled)

        # Max runs
        max_runs = getattr(t, "max_runs", 0)
        if max_runs > 0:
            self._max_runs_cb.setChecked(True)
            # Show remaining runs so user sees how many are LEFT, not original total
            remaining = t.remaining_runs
            self._max_runs_spin.setValue(max(1, remaining))
            self._max_runs_spin.setEnabled(True)
        else:
            self._max_runs_cb.setChecked(False)
            self._max_runs_spin.setEnabled(False)

        # Once
        if t.once_datetime:
            from datetime import datetime as _dt
            try:
                dt_obj = _dt.fromisoformat(t.once_datetime)
                self._once_dt_edit.setDateTime(
                    QDateTime.fromString(
                        dt_obj.strftime("%Y-%m-%d %H:%M:%S"), "yyyy-MM-dd HH:mm:ss"
                    )
                )
            except Exception:
                pass

        # Daily
        try:
            h, m = t.daily_time.split(":")
            self._daily_time_edit.setTime(QTime(int(h), int(m)))
        except Exception:
            pass

        # Window target
        win_enabled = getattr(t, "target_window_enabled", False)
        win_title = getattr(t, "target_window_title", "")
        self._window_enable_cb.setChecked(win_enabled)
        self._window_title_edit.setText(win_title)
        self._window_title_edit.setEnabled(win_enabled)
        self._window_pick_btn.setEnabled(win_enabled)

        # Actions
        self._actions = list(t.actions)
        self._refresh_action_list()

    # ─── Action list helpers ───────────────────────────────────────────────
    def _refresh_action_list(self):
        self._action_list.clear()
        for i, act in enumerate(self._actions):
            item = QListWidgetItem(f"  {i + 1}.  {act.summary()}")
            item.setData(Qt.ItemDataRole.UserRole, act.id)
            self._action_list.addItem(item)

    def _sync_actions_from_list(self):
        """Rebuild self._actions to match list widget order after drag-drop."""
        id_to_action = {a.id: a for a in self._actions}
        new_actions = []
        for i in range(self._action_list.count()):
            aid = self._action_list.item(i).data(Qt.ItemDataRole.UserRole)
            if aid in id_to_action:
                new_actions.append(id_to_action[aid])
        self._actions = new_actions
        self._refresh_action_list()

    def _selected_index(self) -> int:
        row = self._action_list.currentRow()
        return row

    def _add_action(self, action_type: str):
        new_action = Action(type=action_type)
        dlg = ActionEditDialog(self, new_action)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            result = dlg.get_action()
            if result:
                self._actions.append(result)
                self._refresh_action_list()
                self._action_list.setCurrentRow(len(self._actions) - 1)

    def _edit_selected_action(self):
        idx = self._selected_index()
        if idx < 0 or idx >= len(self._actions):
            return
        dlg = ActionEditDialog(self, self._actions[idx])
        if dlg.exec() == QDialog.DialogCode.Accepted:
            result = dlg.get_action()
            if result:
                self._actions[idx] = result
                self._refresh_action_list()
                self._action_list.setCurrentRow(idx)

    def _delete_selected_action(self):
        idx = self._selected_index()
        if idx < 0 or idx >= len(self._actions):
            return
        del self._actions[idx]
        self._refresh_action_list()
        if self._actions:
            self._action_list.setCurrentRow(min(idx, len(self._actions) - 1))

    def _move_up(self):
        idx = self._selected_index()
        if idx > 0:
            self._actions[idx - 1], self._actions[idx] = (
                self._actions[idx], self._actions[idx - 1]
            )
            self._refresh_action_list()
            self._action_list.setCurrentRow(idx - 1)

    def _move_down(self):
        idx = self._selected_index()
        if 0 <= idx < len(self._actions) - 1:
            self._actions[idx], self._actions[idx + 1] = (
                self._actions[idx + 1], self._actions[idx]
            )
            self._refresh_action_list()
            self._action_list.setCurrentRow(idx + 1)

    # ─── Save ──────────────────────────────────────────────────────────────
    def _on_save(self):
        name = self._name_edit.text().strip()
        if not name:
            QMessageBox.warning(self, "提示", "请输入任务名称。")
            self._name_edit.setFocus()
            return

        t = self._task
        t.name = name
        t.actions = list(self._actions)

        if self._radio_interval.isChecked():
            t.schedule_type = "interval"
            t.interval_value = self._interval_spin.value()
            t.interval_unit = self._interval_unit_combo.currentData()
            t.jitter_enabled = self._jitter_cb.isChecked()
            t.jitter_minutes = self._jitter_spin.value() if t.jitter_enabled else 0
            if self._max_runs_cb.isChecked():
                t.max_runs = self._max_runs_spin.value()
                # Always reset baseline to current run_count:
                # "N times" means N MORE from right now
                t.max_runs_baseline = t.run_count
            else:
                t.max_runs = 0
                t.max_runs_baseline = 0
        elif self._radio_once.isChecked():
            t.schedule_type = "once"
            t.once_datetime = (
                self._once_dt_edit.dateTime()
                .toPyDateTime()
                .isoformat(timespec="seconds")
            )
        else:
            t.schedule_type = "daily"
            qt = self._daily_time_edit.time()
            t.daily_time = f"{qt.hour():02d}:{qt.minute():02d}"

        # Window target
        t.target_window_enabled = self._window_enable_cb.isChecked()
        t.target_window_title = self._window_title_edit.text().strip()
        if t.target_window_enabled and not t.target_window_title:
            QMessageBox.warning(self, "提示", "已勾选激活窗口，但未填写窗口标题关键词。")
            self._window_title_edit.setFocus()
            return

        self._result = t
        self.accept()

    def get_task(self) -> Optional[Task]:
        return self._result
