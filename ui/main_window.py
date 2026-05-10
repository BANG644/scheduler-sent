"""Main application window."""
import queue
import logging
from datetime import datetime
from typing import List, Optional

from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QTableWidget, QTableWidgetItem, QLabel, QPushButton,
    QHeaderView, QAbstractItemView, QStatusBar, QMessageBox,
    QFrame, QMenu,
)
from PyQt5.QtCore import Qt, QTimer, QThread, pyqtSignal
from PyQt5.QtGui import QFont, QColor, QPalette

from models import Task
from storage import load_tasks, save_tasks
from scheduler_engine import SchedulerEngine
from automation import execute_actions

logger = logging.getLogger(__name__)

# ─────────────────────────────────────────────────────────────────────────────
# Background worker thread for running automation actions
# ─────────────────────────────────────────────────────────────────────────────


class TaskRunThread(QThread):
    finished = pyqtSignal(str, bool, str)   # task_id, success, error_msg

    def __init__(self, task: Task):
        super().__init__()
        self._task = task

    def run(self):
        try:
            window_title = (
                self._task.target_window_title
                if getattr(self._task, "target_window_enabled", False)
                else ""
            )
            execute_actions(self._task.actions, window_title=window_title)
            self.finished.emit(self._task.id, True, "")
        except Exception as exc:
            self.finished.emit(self._task.id, False, str(exc))


# ─────────────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────────────

def _fmt_dt(iso: str) -> str:
    if not iso:
        return "—"
    try:
        dt = datetime.fromisoformat(iso)
        now = datetime.now()
        if dt.date() == now.date():
            return dt.strftime("今天 %H:%M:%S")
        return dt.strftime("%m-%d %H:%M")
    except Exception:
        return iso[:16]


def _fmt_next(iso: str) -> str:
    if not iso:
        return "—"
    try:
        dt = datetime.fromisoformat(iso)
        now = datetime.now()
        diff = dt - now
        total = int(diff.total_seconds())
        if total < 0:
            return "即将执行"
        if total < 60:
            return f"{total} 秒后"
        if total < 3600:
            m, s = divmod(total, 60)
            return f"{m}分{s:02d}秒后"
        if total < 86400:
            h, r = divmod(total, 3600)
            m = r // 60
            return f"{h}小时{m:02d}分后"
        d, r = divmod(total, 86400)
        h = r // 3600
        return f"{d}天{h}小时后"
    except Exception:
        return iso[:16]


# ─────────────────────────────────────────────────────────────────────────────
# Main Window
# ─────────────────────────────────────────────────────────────────────────────

_COL_ENABLED  = 0
_COL_NAME     = 1
_COL_SCHEDULE = 2
_COL_NEXT     = 3
_COL_LAST     = 4
_COL_COUNT    = 5

_HEADERS = ["启用", "任务名称", "执行计划", "下次执行", "上次执行", "次数"]


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self._tasks: List[Task] = []
        self._threads: List[TaskRunThread] = []
        self._task_queue: queue.Queue = queue.Queue()
        self._selected_task_id: Optional[str] = None  # Track selection by ID

        self.setWindowTitle("定时发送助手")
        self.setMinimumSize(920, 600)
        self.resize(1120, 720)

        # Scheduler
        self._scheduler = SchedulerEngine(self._enqueue_task)

        # Build UI
        self._build_ui()
        self._build_status_bar()

        # Load data & sync
        self._tasks = load_tasks()
        self._scheduler.start()
        self._scheduler.sync_all(self._tasks)
        self._refresh_table()

        # Timers
        self._queue_timer = QTimer()
        self._queue_timer.timeout.connect(self._process_queue)
        self._queue_timer.start(500)

        self._refresh_timer = QTimer()
        self._refresh_timer.timeout.connect(self._refresh_next_runs)
        self._refresh_timer.start(8000)

        self._status_timer = QTimer()
        self._status_timer.timeout.connect(self._update_status_bar)
        self._status_timer.start(3000)

        self._update_status_bar()

    def closeEvent(self, event):
        self._scheduler.stop()
        super().closeEvent(event)

    # ─── UI Construction ─────────────────────────────────────────────────────
    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(18, 14, 18, 10)
        root.setSpacing(12)

        # Header card
        root.addWidget(self._build_header_card())

        # Toolbar
        root.addLayout(self._build_toolbar())

        # Table
        self._table = self._build_table()
        root.addWidget(self._table)

        # Bottom row: selected-task info
        root.addLayout(self._build_bottom_bar())

    def _build_header_card(self) -> QWidget:
        """Top header card with title and scheduler toggle."""
        card = QWidget()
        card.setStyleSheet(
            "QWidget { background-color: #1a1c2e; border-radius: 10px;"
            " border: 1.5px solid #2e3358; }"
        )
        row = QHBoxLayout(card)
        row.setContentsMargins(18, 12, 18, 12)
        row.setSpacing(14)

        icon_lbl = QLabel("⏰")
        icon_lbl.setFont(QFont("Segoe UI Emoji", 22))
        icon_lbl.setStyleSheet("border:none; background:transparent;")
        row.addWidget(icon_lbl)

        text_col = QVBoxLayout()
        text_col.setSpacing(1)
        title = QLabel("定时发送助手")
        title.setFont(QFont("Microsoft YaHei UI", 18, QFont.Weight.Bold))
        title.setStyleSheet(
            "color: #8bb8ff; border: none; background: transparent;"
        )
        sub = QLabel("Scheduler Sent  ·  自动化任务调度")
        sub.setStyleSheet(
            "color: #606890; font-size: 11px; border: none; background: transparent;"
        )
        text_col.addWidget(title)
        text_col.addWidget(sub)
        row.addLayout(text_col)
        row.addStretch()

        # Status indicator pill
        self._status_pill = QLabel("● 就绪")
        self._status_pill.setStyleSheet(
            "color: #2e9e68; font-size: 13px; font-weight: bold;"
            " border: none; background: transparent;"
        )
        row.addWidget(self._status_pill)

        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.VLine)
        sep.setStyleSheet("color: #2e3358; border: none; background: #2e3358;")
        sep.setFixedWidth(1)
        row.addWidget(sep)

        self._scheduler_btn = QPushButton("▶  启动调度器")
        self._scheduler_btn.setProperty("cls", "success")
        self._scheduler_btn.setMinimumWidth(130)
        self._scheduler_btn.setMinimumHeight(36)
        self._scheduler_btn.setStyleSheet(
            self._scheduler_btn.styleSheet()
        )
        self._scheduler_btn.clicked.connect(self._toggle_scheduler)
        row.addWidget(self._scheduler_btn)
        return card

    def _build_toolbar(self) -> QHBoxLayout:
        row = QHBoxLayout()
        row.setSpacing(8)

        btn_new = QPushButton("＋  新建任务")
        btn_new.setProperty("cls", "primary")
        btn_new.setMinimumHeight(34)
        btn_new.clicked.connect(self._new_task)

        self._btn_edit = QPushButton("✏  编辑")
        self._btn_edit.setMinimumHeight(34)
        self._btn_edit.clicked.connect(self._edit_task)

        self._btn_delete = QPushButton("✕  删除")
        self._btn_delete.setProperty("cls", "danger")
        self._btn_delete.setMinimumHeight(34)
        self._btn_delete.clicked.connect(self._delete_task)

        self._btn_run = QPushButton("▶  立即执行")
        self._btn_run.setProperty("cls", "warn")
        self._btn_run.setMinimumHeight(34)
        self._btn_run.clicked.connect(self._run_now)

        row.addWidget(btn_new)
        row.addWidget(self._btn_edit)
        row.addWidget(self._btn_delete)
        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.VLine)
        sep.setFixedHeight(24)
        sep.setStyleSheet("background:#2e3358;")
        row.addWidget(sep)
        row.addWidget(self._btn_run)
        row.addStretch()
        return row

    def _build_table(self) -> QTableWidget:
        t = QTableWidget()
        t.setColumnCount(len(_HEADERS))
        t.setHorizontalHeaderLabels(_HEADERS)
        t.setAlternatingRowColors(True)
        t.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        t.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        t.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        t.verticalHeader().setVisible(False)
        t.horizontalHeader().setStretchLastSection(False)
        t.horizontalHeader().setSectionResizeMode(
            _COL_NAME, QHeaderView.ResizeMode.Stretch
        )
        t.setColumnWidth(_COL_ENABLED,  58)
        t.setColumnWidth(_COL_SCHEDULE, 210)
        t.setColumnWidth(_COL_NEXT,     155)
        t.setColumnWidth(_COL_LAST,     140)
        t.setColumnWidth(_COL_COUNT,    80)
        t.verticalHeader().setDefaultSectionSize(44)
        t.itemDoubleClicked.connect(self._edit_task)
        t.itemChanged.connect(self._on_item_changed)
        t.itemSelectionChanged.connect(self._on_selection_changed)
        t.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        t.customContextMenuRequested.connect(self._show_context_menu)
        return t

    def _build_bottom_bar(self) -> QHBoxLayout:
        row = QHBoxLayout()
        self._info_label = QLabel("双击任务行编辑  ·  右键查看菜单")
        self._info_label.setStyleSheet(
            "color: #6070a0; font-size: 12px; padding: 2px 0;"
        )
        row.addWidget(self._info_label)
        row.addStretch()
        return row

    def _build_status_bar(self):
        sb = QStatusBar()
        sb.setFixedHeight(28)
        self.setStatusBar(sb)
        self._status_left = QLabel()
        self._status_left.setStyleSheet("color: #8b95b8; font-size: 12px;")
        self._status_right = QLabel()
        self._status_right.setStyleSheet("color: #606890; font-size: 12px;")
        sb.addWidget(self._status_left)
        sb.addPermanentWidget(self._status_right)

    # ─── Table population ────────────────────────────────────────────────────
    def _refresh_table(self):
        # Save current selection by task_id (not row index!)
        prev_id = self._selected_task_id

        self._table.blockSignals(True)
        self._table.setRowCount(len(self._tasks))

        restore_row = -1
        for row, task in enumerate(self._tasks):
            if task.id == prev_id:
                restore_row = row

            # Enabled checkbox
            chk = QTableWidgetItem()
            chk.setCheckState(
                Qt.CheckState.Checked if task.enabled else Qt.CheckState.Unchecked
            )
            chk.setFlags(
                Qt.ItemFlag.ItemIsUserCheckable
                | Qt.ItemFlag.ItemIsEnabled
                | Qt.ItemFlag.ItemIsSelectable
            )
            chk.setData(Qt.ItemDataRole.UserRole, task.id)
            self._table.setItem(row, _COL_ENABLED, chk)

            # Name
            name_item = QTableWidgetItem(task.name)
            name_item.setData(Qt.ItemDataRole.UserRole, task.id)
            if not task.enabled:
                name_item.setForeground(QColor("#4a5070"))
            self._table.setItem(row, _COL_NAME, name_item)

            # Schedule
            sched_item = QTableWidgetItem(task.schedule_summary())
            sched_item.setData(Qt.ItemDataRole.UserRole, task.id)
            self._table.setItem(row, _COL_SCHEDULE, sched_item)

            # Next run
            next_run = self._scheduler.get_next_run(task.id)
            if next_run:
                task.next_run = next_run.isoformat()
            next_str = _fmt_next(task.next_run) if task.enabled else "已停用"
            next_item = QTableWidgetItem(next_str)
            next_item.setData(Qt.ItemDataRole.UserRole, task.id)
            if task.enabled and task.next_run:
                next_item.setForeground(QColor("#5ecf8e"))
            elif not task.enabled:
                next_item.setForeground(QColor("#4a5070"))
            self._table.setItem(row, _COL_NEXT, next_item)

            # Last run
            last_item = QTableWidgetItem(_fmt_dt(task.last_run))
            last_item.setData(Qt.ItemDataRole.UserRole, task.id)
            self._table.setItem(row, _COL_LAST, last_item)

            # Count
            max_runs = getattr(task, "max_runs", 0)
            if max_runs > 0:
                done = task.max_runs_done
                cnt_text = f"{done}/{max_runs}"
                cnt_item = QTableWidgetItem(cnt_text)
                cnt_item.setForeground(
                    QColor("#c0394d") if task.remaining_runs <= 0 else QColor("#dde3f5")
                )
            else:
                cnt_item = QTableWidgetItem(str(task.run_count))
            cnt_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            cnt_item.setData(Qt.ItemDataRole.UserRole, task.id)
            self._table.setItem(row, _COL_COUNT, cnt_item)

        # Restore selection (signals are blocked, so manually sync _selected_task_id)
        if restore_row >= 0:
            self._table.setCurrentCell(restore_row, _COL_NAME)
        else:
            self._selected_task_id = None
        self._table.blockSignals(False)

    def _refresh_next_runs(self):
        """Update only the '下次执行' column without full refresh."""
        self._table.blockSignals(True)
        for row, task in enumerate(self._tasks):
            next_run = self._scheduler.get_next_run(task.id)
            if next_run:
                task.next_run = next_run.isoformat()
            if task.enabled:
                next_str = _fmt_next(task.next_run)
                item = QTableWidgetItem(next_str)
                item.setForeground(QColor("#5ecf8e") if task.next_run else QColor("#dde3f5"))
            else:
                item = QTableWidgetItem("已停用")
                item.setForeground(QColor("#4a5070"))
            item.setData(Qt.ItemDataRole.UserRole, task.id)
            self._table.setItem(row, _COL_NEXT, item)
        self._table.blockSignals(False)

    # ─── Toolbar actions ─────────────────────────────────────────────────────
    def _new_task(self):
        from ui.task_dialog import TaskEditDialog
        dlg = TaskEditDialog(self)
        if dlg.exec() == TaskEditDialog.DialogCode.Accepted:
            t = dlg.get_task()
            if t:
                self._tasks.append(t)
                self._scheduler.sync_task(t)
                save_tasks(self._tasks)
                self._refresh_table()
                self._info_label.setText(f"已创建任务：{t.name}")

    def _edit_task(self):
        task = self._selected_task()
        if not task:
            return
        from ui.task_dialog import TaskEditDialog
        dlg = TaskEditDialog(self, task)
        if dlg.exec() == TaskEditDialog.DialogCode.Accepted:
            result = dlg.get_task()
            if result:
                idx = next(i for i, t in enumerate(self._tasks) if t.id == result.id)
                self._tasks[idx] = result
                self._scheduler.sync_task(result)
                save_tasks(self._tasks)
                self._refresh_table()
                self._info_label.setText(f"已更新任务：{result.name}")

    def _delete_task(self):
        task = self._selected_task()
        if not task:
            return
        reply = QMessageBox.question(
            self, "确认删除",
            f"确定删除任务「{task.name}」吗？此操作不可恢复。",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            self._scheduler.remove_task(task.id)
            self._tasks = [t for t in self._tasks if t.id != task.id]
            save_tasks(self._tasks)
            self._refresh_table()
            self._info_label.setText(f"已删除任务：{task.name}")

    def _run_now(self):
        task = self._selected_task()
        if not task:
            QMessageBox.information(self, "提示", "请先选择一个任务。")
            return
        if not task.actions:
            QMessageBox.warning(self, "提示", f"任务「{task.name}」没有配置任何动作。")
            return
        self._execute_task(task)

    def _toggle_scheduler(self):
        if self._scheduler.is_running:
            self._scheduler.stop()
            self._scheduler_btn.setText("▶  启动调度器")
            self._scheduler_btn.setProperty("cls", "success")
            self._scheduler_btn.style().unpolish(self._scheduler_btn)
            self._scheduler_btn.style().polish(self._scheduler_btn)
            self._status_pill.setText("● 停止")
            self._status_pill.setStyleSheet(
                "color: #c0394d; font-size: 13px; font-weight: bold;"
                " border: none; background: transparent;"
            )
            self._status_left.setText("调度器已停止")
        else:
            self._scheduler.start()
            self._scheduler.sync_all(self._tasks)
            self._scheduler_btn.setText("⏸  停止调度器")
            self._scheduler_btn.setProperty("cls", "danger")
            self._scheduler_btn.style().unpolish(self._scheduler_btn)
            self._scheduler_btn.style().polish(self._scheduler_btn)
            self._status_pill.setText("● 就绪")
            self._status_pill.setStyleSheet(
                "color: #2e9e68; font-size: 13px; font-weight: bold;"
                " border: none; background: transparent;"
            )
            self._refresh_table()
            self._update_status_bar()

    # ─── Context menu ────────────────────────────────────────────────────────
    def _show_context_menu(self, pos):
        task = self._selected_task()
        if not task:
            return
        menu = QMenu(self)
        menu.addAction("▶  立即执行", self._run_now)
        menu.addSeparator()
        menu.addAction("✏  编辑任务", self._edit_task)
        toggle_label = "⏸  停用任务" if task.enabled else "▶  启用任务"
        menu.addAction(toggle_label, self._toggle_enabled)
        menu.addSeparator()
        menu.addAction("✕  删除任务", self._delete_task)
        menu.exec(self._table.viewport().mapToGlobal(pos))

    def _toggle_enabled(self):
        task = self._selected_task()
        if not task:
            return
        task.enabled = not task.enabled
        self._scheduler.sync_task(task)
        save_tasks(self._tasks)
        self._refresh_table()

    # ─── Item change (enable checkbox toggled by user) ────────────────────────
    def _on_item_changed(self, item: QTableWidgetItem):
        if item.column() != _COL_ENABLED:
            return
        task_id = item.data(Qt.ItemDataRole.UserRole)
        task = self._find_task(task_id)
        if not task:
            return
        new_state = item.checkState() == Qt.CheckState.Checked
        if task.enabled != new_state:
            task.enabled = new_state
            self._scheduler.sync_task(task)
            save_tasks(self._tasks)
            self._refresh_table()

    def _on_selection_changed(self):
        task = self._selected_task()
        if task:
            self._selected_task_id = task.id
            n_actions = len(task.actions)
            jitter_txt = ""
            if getattr(task, "jitter_enabled", False):
                jitter_txt = f"  ·  抖动 ±{task.jitter_minutes}分"
            max_runs = getattr(task, "max_runs", 0)
            runs_txt = ""
            if max_runs > 0:
                runs_txt = f"  ·  计划 {task.max_runs_done}/{max_runs} 次 (剩{task.remaining_runs})"
            else:
                runs_txt = f"  ·  已执行 {task.run_count} 次"
            win_txt = ""
            if getattr(task, "target_window_enabled", False) and task.target_window_title:
                win_txt = f"  ·  窗口: {task.target_window_title[:20]}"
            self._info_label.setText(
                f"已选：{task.name}  ·  {n_actions} 个动作"
                f"{runs_txt}{jitter_txt}{win_txt}"
            )
        else:
            self._selected_task_id = None
            self._info_label.setText("双击任务行编辑  ·  右键查看菜单")

    # ─── Scheduler callbacks ────────────────────────────────────────────────
    def _enqueue_task(self, task_id: str):
        """Called from APScheduler background thread."""
        self._task_queue.put(task_id)

    def _process_queue(self):
        """Called from main thread timer – run queued tasks."""
        try:
            while not self._task_queue.empty():
                task_id = self._task_queue.get_nowait()
                task = self._find_task(task_id)
                if task and task.enabled and task.actions:
                    # Skip if max_runs already reached (safety check)
                    if getattr(task, "max_runs", 0) > 0 and task.remaining_runs <= 0:
                        continue
                    self._execute_task(task)
        except Exception as e:
            logger.error("_process_queue crashed: %s", e, exc_info=True)

    def _execute_task(self, task: Task):
        from copy import deepcopy
        logger.info("开始执行任务: %s", task.name)
        # deepcopy so the background thread has an immutable snapshot
        task_copy = deepcopy(task)
        thread = TaskRunThread(task_copy)
        thread.finished.connect(self._on_task_finished)
        self._threads.append(thread)
        thread.start()
        self._status_left.setText(f"⏳ 执行中：{task.name} …")

    def _on_task_finished(self, task_id: str, success: bool, error_msg: str):
        try:
            self._on_task_finished_inner(task_id, success, error_msg)
        except Exception as e:
            logger.error("_on_task_finished crashed: %s", e, exc_info=True)

    def _on_task_finished_inner(self, task_id: str, success: bool, error_msg: str):
        # Remove finished thread
        self._threads = [t for t in self._threads if t.isRunning()]

        task = self._find_task(task_id)
        if task:
            task.last_run = datetime.now().isoformat()
            task.run_count += 1

            # Check max_runs limit (interval tasks only)
            max_runs = getattr(task, "max_runs", 0)
            reached_limit = False
            if max_runs > 0 and task.remaining_runs <= 0 and task.schedule_type == "interval":
                reached_limit = True
                task.enabled = False
                task.next_run = ""
                self._scheduler.remove_task(task_id)

            if not reached_limit:
                next_run = self._scheduler.get_next_run(task_id)
                task.next_run = next_run.isoformat() if next_run else ""

            save_tasks(self._tasks)
            self._refresh_table()

            if reached_limit:
                self._status_left.setText(
                    f"🎯 任务「{task.name}」已完成全部 {max_runs} 次，自动停用"
                )
            elif success:
                self._status_left.setText(
                    f"✅ 任务「{task.name}」执行完成  "
                    f"({datetime.now().strftime('%H:%M:%S')})"
                )
            else:
                self._status_left.setText(f"❌ 任务「{task.name}」执行失败：{error_msg}")
                QMessageBox.warning(
                    self, "任务执行失败",
                    f"任务「{task.name}」执行时出错：\n\n{error_msg}\n\n"
                    "请检查动作配置（坐标是否正确？目标窗口是否打开？）"
                )
        else:
            if success:
                self._status_left.setText(
                    f"✅ 任务执行完成  ({datetime.now().strftime('%H:%M:%S')})"
                )
            else:
                self._status_left.setText(f"❌ 任务执行失败：{error_msg}")

    # ─── Status bar ──────────────────────────────────────────────────────────
    def _update_status_bar(self):
        if self._scheduler.is_running:
            self._scheduler_btn.setText("⏸  停止调度器")
            self._scheduler_btn.setProperty("cls", "danger")
            self._scheduler_btn.style().unpolish(self._scheduler_btn)
            self._scheduler_btn.style().polish(self._scheduler_btn)
            self._status_pill.setText("● 就绪")
            self._status_pill.setStyleSheet(
                "color: #2e9e68; font-size: 13px; font-weight: bold;"
                " border: none; background: transparent;"
            )
            enabled_count = sum(1 for t in self._tasks if t.enabled)
            self._status_right.setText(
                f"调度器运行中  ·  {enabled_count} 个启用  ·  共 {len(self._tasks)} 个任务"
            )
        else:
            self._status_pill.setText("● 停止")
            self._status_pill.setStyleSheet(
                "color: #c0394d; font-size: 13px; font-weight: bold;"
                " border: none; background: transparent;"
            )
            self._status_right.setText("⏸ 调度器已停止")

    # ─── Helpers ─────────────────────────────────────────────────────────────
    def _selected_task(self) -> Optional[Task]:
        row = self._table.currentRow()
        if row < 0 or row >= len(self._tasks):
            return None
        item = self._table.item(row, _COL_NAME)
        if item is None:
            return None
        task_id = item.data(Qt.ItemDataRole.UserRole)
        return self._find_task(task_id)

    def _find_task(self, task_id: str) -> Optional[Task]:
        return next((t for t in self._tasks if t.id == task_id), None)
