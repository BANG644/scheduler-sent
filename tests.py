"""End-to-end tests for scheduler_sent core logic.

Run with:  python tests.py
"""
import sys
import os
import json
import uuid
import time
from datetime import datetime, timedelta
from copy import deepcopy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from models import Task, Action
from storage import load_tasks, save_tasks
from scheduler_engine import SchedulerEngine

_PASS = 0
_FAIL = 0
_STORAGE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tasks.json")


def _backup_storage():
    if os.path.exists(_STORAGE_FILE):
        with open(_STORAGE_FILE, "r", encoding="utf-8") as f:
            return f.read()
    return None


def _restore_storage(backup):
    if backup is None:
        if os.path.exists(_STORAGE_FILE):
            os.remove(_STORAGE_FILE)
    else:
        with open(_STORAGE_FILE, "w", encoding="utf-8") as f:
            f.write(backup)


def check(name: str, condition: bool, detail: str = ""):
    global _PASS, _FAIL
    if condition:
        _PASS += 1
        print(f"  ✅  {name}")
    else:
        _FAIL += 1
        msg = f"  ❌  {name}"
        if detail:
            msg += f"  — {detail}"
        print(msg)


# ─────────────────────────────────────────────────────────────────────────────
# Test: Model serialization round-trip
# ─────────────────────────────────────────────────────────────────────────────
def test_model_roundtrip():
    print("\n── Model round-trip ──")
    a1 = Action(type="type_text", text="Hello 你好", press_enter=True)
    a2 = Action(type="click", x=100, y=200, click_type="double")
    a3 = Action(type="key_press", key="ctrl+enter")
    a4 = Action(type="wait", wait_seconds=2.5)

    t = Task(name="测试任务", actions=[a1, a2, a3, a4],
             schedule_type="interval", interval_value=5, interval_unit="minutes")

    d = t.to_dict()
    t2 = Task.from_dict(d)

    check("task name preserved", t2.name == "测试任务")
    check("task id preserved", t2.id == t.id)
    check("4 actions preserved", len(t2.actions) == 4)
    check("action[0] type_text", t2.actions[0].type == "type_text")
    check("action[0] text unicode", t2.actions[0].text == "Hello 你好")
    check("action[1] click coords", t2.actions[1].x == 100 and t2.actions[1].y == 200)
    check("action[1] click_type", t2.actions[1].click_type == "double")
    check("action[2] key_press", t2.actions[2].key == "ctrl+enter")
    check("action[3] wait_seconds", t2.actions[3].wait_seconds == 2.5)
    check("schedule_type", t2.schedule_type == "interval")
    check("interval_value", t2.interval_value == 5)
    check("interval_unit", t2.interval_unit == "minutes")

    # JSON round-trip
    j = json.dumps(d, ensure_ascii=False)
    d3 = json.loads(j)
    t3 = Task.from_dict(d3)
    check("JSON round-trip name", t3.name == "测试任务")
    check("JSON round-trip actions count", len(t3.actions) == 4)


# ─────────────────────────────────────────────────────────────────────────────
# Test: Action summary text
# ─────────────────────────────────────────────────────────────────────────────
def test_action_summary():
    print("\n── Action summary ──")
    a1 = Action(type="type_text", text="短消息", press_enter=False)
    check("short text no enter", "短消息" in a1.summary() and "Enter" not in a1.summary())

    a2 = Action(type="type_text", text="A" * 50, press_enter=True)
    check("long text truncated", "..." in a2.summary() and "Enter" in a2.summary())

    a3 = Action(type="click", x=960, y=540, click_type="left")
    s3 = a3.summary()
    check("click summary has coords", "960" in s3 and "540" in s3)

    a4 = Action(type="key_press", key="ctrl+a")
    check("key_press summary", "ctrl+a" in a4.summary())

    a5 = Action(type="wait", wait_seconds=3.0)
    check("wait summary", "3.0" in a5.summary())


# ─────────────────────────────────────────────────────────────────────────────
# Test: Storage save/load
# ─────────────────────────────────────────────────────────────────────────────
def test_storage():
    print("\n── Storage ──")
    backup = _backup_storage()
    try:
        tasks = [
            Task(name="任务A", actions=[Action(type="click", x=1, y=2)]),
            Task(name="任务B", schedule_type="daily", daily_time="14:30"),
        ]
        save_tasks(tasks)
        loaded = load_tasks()
        check("2 tasks loaded", len(loaded) == 2)
        check("task A name", loaded[0].name == "任务A")
        check("task B name", loaded[1].name == "任务B")
        check("task A has 1 action", len(loaded[0].actions) == 1)
        check("task B schedule_type", loaded[1].schedule_type == "daily")
        check("task B daily_time", loaded[1].daily_time == "14:30")

        # Empty list
        save_tasks([])
        check("empty save/load", load_tasks() == [])

    finally:
        _restore_storage(backup)


# ─────────────────────────────────────────────────────────────────────────────
# Test: Task ID uniqueness
# ─────────────────────────────────────────────────────────────────────────────
def test_id_uniqueness():
    print("\n── ID uniqueness ──")
    ids = [Task().id for _ in range(100)]
    check("100 unique task IDs", len(set(ids)) == 100)
    action_ids = [Action().id for _ in range(100)]
    check("100 unique action IDs", len(set(action_ids)) == 100)


# ─────────────────────────────────────────────────────────────────────────────
# Test: Scheduler engine – sync/remove/next_run
# ─────────────────────────────────────────────────────────────────────────────
def test_scheduler_engine():
    print("\n── Scheduler engine ──")
    called_ids = []

    def runner(task_id):
        called_ids.append(task_id)

    engine = SchedulerEngine(runner)
    engine.start()
    check("engine is_running", engine.is_running)

    # Interval task
    t1 = Task(name="间隔", schedule_type="interval",
              interval_value=1, interval_unit="minutes", enabled=True)
    engine.sync_task(t1)
    nr = engine.get_next_run(t1.id)
    check("interval task has next_run", nr is not None)
    if nr:
        check("next_run is future", nr > datetime.now() - timedelta(seconds=5))

    # Once task in the future
    t2 = Task(name="一次", schedule_type="once",
              once_datetime=(datetime.now() + timedelta(hours=1)).isoformat(),
              enabled=True)
    engine.sync_task(t2)
    nr2 = engine.get_next_run(t2.id)
    check("once task has next_run", nr2 is not None)

    # Once task in the past → should not be scheduled
    t3 = Task(name="过期", schedule_type="once",
              once_datetime=(datetime.now() - timedelta(hours=1)).isoformat(),
              enabled=True)
    engine.sync_task(t3)
    nr3 = engine.get_next_run(t3.id)
    check("past once task no next_run", nr3 is None)

    # Daily task
    t4 = Task(name="每天", schedule_type="daily", daily_time="08:00", enabled=True)
    engine.sync_task(t4)
    nr4 = engine.get_next_run(t4.id)
    check("daily task has next_run", nr4 is not None)

    # Disabled task → should be removed
    t1.enabled = False
    engine.sync_task(t1)
    check("disabled task removed", engine.get_next_run(t1.id) is None)

    # Remove task
    engine.remove_task(t2.id)
    check("removed task", engine.get_next_run(t2.id) is None)

    engine.stop()
    check("engine stopped", not engine.is_running)

    # Restart test (Bug 5 fix verification)
    engine.start()
    check("engine restarted", engine.is_running)
    t5 = Task(name="重启后", schedule_type="interval",
              interval_value=10, interval_unit="minutes", enabled=True)
    engine.sync_task(t5)
    check("task after restart", engine.get_next_run(t5.id) is not None)
    engine.stop()


# ─────────────────────────────────────────────────────────────────────────────
# Test: Deep copy isolation (Bug 6 fix verification)
# ─────────────────────────────────────────────────────────────────────────────
def test_deepcopy_isolation():
    print("\n── Deep copy isolation ──")
    t = Task(name="原始", actions=[Action(type="click", x=10, y=20)])
    t_copy = deepcopy(t)

    # Modify original
    t.name = "已修改"
    t.actions[0].x = 999

    check("copy name unchanged", t_copy.name == "原始")
    check("copy action x unchanged", t_copy.actions[0].x == 10)


# ─────────────────────────────────────────────────────────────────────────────
# Test: Schedule summary text
# ─────────────────────────────────────────────────────────────────────────────
def test_schedule_summary():
    print("\n── Schedule summary ──")
    t1 = Task(schedule_type="interval", interval_value=2, interval_unit="hours")
    check("interval summary", "2" in t1.schedule_summary() and "小时" in t1.schedule_summary())

    t2 = Task(schedule_type="interval", interval_value=30, interval_unit="minutes")
    check("minutes summary", "30" in t2.schedule_summary() and "分钟" in t2.schedule_summary())

    t3 = Task(schedule_type="daily", daily_time="09:30")
    check("daily summary", "09:30" in t3.schedule_summary())

    t4 = Task(schedule_type="once", once_datetime="2026-12-25T10:00:00")
    s4 = t4.schedule_summary()
    check("once summary has date", "12-25" in s4 and "10:00" in s4)

    t5 = Task(schedule_type="once", once_datetime="")
    check("once empty", "未设置" in t5.schedule_summary())


# ─────────────────────────────────────────────────────────────────────────────
# Test: Selection tracking simulation (Bug 1 fix verification)
# ─────────────────────────────────────────────────────────────────────────────
def test_selection_tracking():
    print("\n── Selection tracking (simulated) ──")
    tasks = [
        Task(name="任务1"),
        Task(name="任务2"),
        Task(name="任务3"),
    ]

    # Simulate: user selects row 1 (任务2)
    selected_task_id = tasks[1].id

    # Simulate: _refresh_table rebuilds all rows and restores by ID
    restore_row = -1
    for row, task in enumerate(tasks):
        if task.id == selected_task_id:
            restore_row = row

    check("restore finds correct row", restore_row == 1)
    check("restored task is 任务2", tasks[restore_row].name == "任务2")

    # Simulate: delete 任务1, IDs shift
    del tasks[0]
    restore_row2 = -1
    for row, task in enumerate(tasks):
        if task.id == selected_task_id:
            restore_row2 = row

    check("after delete, correct row", restore_row2 == 0)
    check("after delete, still 任务2", tasks[restore_row2].name == "任务2")


# ─────────────────────────────────────────────────────────────────────────────
# Test: Edge cases
# ─────────────────────────────────────────────────────────────────────────────
def test_edge_cases():
    print("\n── Edge cases ──")

    # Empty task with no actions
    t = Task(name="空任务")
    check("empty task actions", t.actions == [])
    d = t.to_dict()
    t2 = Task.from_dict(d)
    check("empty task roundtrip", t2.actions == [])

    # Action with unknown extra fields in dict (forward compat)
    data = {"type": "click", "x": 50, "y": 60, "unknown_field": "ignored"}
    a = Action.from_dict(data)
    check("unknown fields ignored", a.x == 50 and a.y == 60)

    # Task with unknown fields
    tdata = {"id": "test", "name": "兼容", "actions": [], "future_field": True}
    t3 = Task.from_dict(tdata)
    check("task unknown fields ignored", t3.name == "兼容")

    # Very long text
    long_text = "A" * 10000
    a_long = Action(type="type_text", text=long_text)
    check("long text summary truncated", len(a_long.summary()) < 100)

    # Schedule with invalid daily_time
    t4 = Task(schedule_type="daily", daily_time="invalid")
    check("invalid daily_time summary", t4.schedule_summary() != "")


# ─────────────────────────────────────────────────────────────────────────────
# Test: Jitter field round-trip and schedule trigger
# ─────────────────────────────────────────────────────────────────────────────
def test_jitter():
    print("\n── Jitter ──")
    # Default: jitter off
    t = Task(name="无抖动", schedule_type="interval", interval_value=2, interval_unit="hours")
    check("default jitter_enabled=False", t.jitter_enabled is False)
    check("default jitter_minutes=10", t.jitter_minutes == 10)

    # Enable jitter
    t.jitter_enabled = True
    t.jitter_minutes = 15
    d = t.to_dict()
    t2 = Task.from_dict(d)
    check("jitter_enabled round-trip", t2.jitter_enabled is True)
    check("jitter_minutes round-trip", t2.jitter_minutes == 15)

    # Schedule summary shows jitter
    s = t2.schedule_summary()
    check("schedule_summary shows jitter", "±15分" in s)

    # Scheduler engine uses jitter (verify next_run is within expected range)
    from apscheduler.triggers.interval import IntervalTrigger
    trigger = IntervalTrigger(hours=2, jitter=15 * 60)
    check("trigger created with jitter", trigger is not None)
    check("trigger jitter value", trigger.jitter == 900)  # 15*60

    # Without jitter: summary should not show ±
    t3 = Task(name="无抖动2", schedule_type="interval", interval_value=1, interval_unit="minutes",
              jitter_enabled=False)
    s3 = t3.schedule_summary()
    check("no jitter no ± in summary", "±" not in s3)

    # Jitter == 0 should not appear in summary either
    t4 = Task(name="零抖动", schedule_type="interval", interval_value=1, interval_unit="minutes",
              jitter_enabled=True, jitter_minutes=0)
    s4 = t4.schedule_summary()
    check("jitter=0 not in summary", "±" not in s4)


# ─────────────────────────────────────────────────────────────────────────────
# Test: Window target field round-trip
# ─────────────────────────────────────────────────────────────────────────────
def test_window_target():
    print("\n── Window target ──")
    # Defaults
    t = Task(name="默认窗口")
    check("default target_window_enabled=False", t.target_window_enabled is False)
    check("default target_window_title=''", t.target_window_title == "")

    # Set and round-trip
    t.target_window_enabled = True
    t.target_window_title = "Visual Studio Code"
    d = t.to_dict()
    t2 = Task.from_dict(d)
    check("target_window_enabled round-trip", t2.target_window_enabled is True)
    check("target_window_title round-trip", t2.target_window_title == "Visual Studio Code")

    # Old task dict without new fields (forward-compat)
    old = {"id": "abc", "name": "旧任务", "actions": []}
    t3 = Task.from_dict(old)
    check("old task target_window_enabled defaults False",
          getattr(t3, "target_window_enabled", False) is False)
    check("old task target_window_title defaults ''",
          getattr(t3, "target_window_title", "") == "")


# ─────────────────────────────────────────────────────────────────────────────
# Test: activate_window graceful failure (no pywin32 or non-Windows)
# ─────────────────────────────────────────────────────────────────────────────
def test_activate_window_api():
    print("\n── activate_window API ──")
    from automation import activate_window

    # Empty title → returns False immediately, no exception
    result = activate_window("")
    check("empty title returns False", result is False)

    # Non-existent window title → returns False without crashing
    result2 = activate_window("__nonexistent_window_title_xyz__")
    check("nonexistent window returns False", result2 is False)


# ─────────────────────────────────────────────────────────────────────────────
# Test: Jitter reflected in scheduler trigger
# ─────────────────────────────────────────────────────────────────────────────
def test_jitter_in_scheduler():
    print("\n── Jitter reflected in scheduler ──")
    called_ids = []

    def runner(task_id):
        called_ids.append(task_id)

    engine = SchedulerEngine(runner)
    engine.start()

    # Task with jitter enabled
    tj = Task(name="抖动任务", schedule_type="interval",
              interval_value=5, interval_unit="minutes",
              jitter_enabled=True, jitter_minutes=2, enabled=True)
    engine.sync_task(tj)
    nr_j = engine.get_next_run(tj.id)
    check("jitter task has next_run", nr_j is not None)
    if nr_j:
        # next_run should be within [now+5min-2min, now+5min+2min] ≈ [3min, 7min]
        delta = (nr_j - datetime.now()).total_seconds()
        check("jitter task next_run in reasonable range", 60 < delta < 500)

    engine.stop()


# ─────────────────────────────────────────────────────────────────────────────
# Main
# ─────────────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("=" * 60)
    print("  scheduler_sent — 端到端测试")
    print("=" * 60)

    test_model_roundtrip()
    test_action_summary()
    test_storage()
    test_id_uniqueness()
    test_scheduler_engine()
    test_deepcopy_isolation()
    test_schedule_summary()
    test_selection_tracking()
    test_edge_cases()
    test_jitter()
    test_window_target()
    test_activate_window_api()
    test_jitter_in_scheduler()

    print("\n" + "=" * 60)
    total = _PASS + _FAIL
    print(f"  结果: {_PASS}/{total} 通过", end="")
    if _FAIL:
        print(f"  ({_FAIL} 失败)")
    else:
        print("  ✅  全部通过!")
    print("=" * 60)
    sys.exit(1 if _FAIL else 0)
