from __future__ import annotations
import uuid
import dataclasses
from dataclasses import dataclass, field, asdict
from typing import List
from datetime import datetime


@dataclass
class Action:
    id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    type: str = "type_text"   # type_text | click | key_press | wait
    # type_text
    text: str = ""
    press_enter: bool = True
    # click
    x: int = 0
    y: int = 0
    click_type: str = "left"   # left | right | double
    # key_press
    key: str = "enter"
    # wait
    wait_seconds: float = 1.0
    # common
    delay_after: float = 0.5

    def summary(self) -> str:
        if self.type == "type_text":
            preview = (self.text[:28] + "...") if len(self.text) > 28 else self.text
            suffix = "  [↵Enter]" if self.press_enter else ""
            return f"⌨  输入文字: {preview}{suffix}"
        elif self.type == "click":
            ct_map = {"left": "左键单击", "right": "右键单击", "double": "左键双击"}
            return f"🖱  点击屏幕: ({self.x}, {self.y})  {ct_map.get(self.click_type, '')}"
        elif self.type == "key_press":
            return f"⌨  按键: {self.key}"
        elif self.type == "wait":
            return f"⏱  等待: {self.wait_seconds} 秒"
        return self.type

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "Action":
        valid = {f.name for f in dataclasses.fields(cls)}
        return cls(**{k: v for k, v in d.items() if k in valid})


@dataclass
class Task:
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = "新任务"
    description: str = ""
    actions: List[Action] = field(default_factory=list)
    # schedule_type: interval | once | daily
    schedule_type: str = "interval"
    # interval
    interval_value: int = 2
    interval_unit: str = "hours"   # minutes | hours | days
    # once
    once_datetime: str = ""        # ISO format
    # daily
    daily_time: str = "09:00"
    # interval jitter (only applies to schedule_type == "interval")
    jitter_enabled: bool = False
    jitter_minutes: int = 10
    # max runs (only applies to schedule_type == "interval", 0 = unlimited)
    max_runs: int = 0
    max_runs_baseline: int = 0  # run_count snapshot when max_runs was set
    # window activation (activate a target window before running actions)
    target_window_enabled: bool = False
    target_window_title: str = ""
    # state
    enabled: bool = True
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    last_run: str = ""
    next_run: str = ""
    run_count: int = 0

    @property
    def remaining_runs(self) -> int:
        """How many runs are left. -1 means unlimited."""
        if self.max_runs <= 0:
            return -1
        done = self.run_count - self.max_runs_baseline
        return max(0, self.max_runs - done)

    @property
    def max_runs_done(self) -> int:
        """How many of the max_runs have been completed."""
        if self.max_runs <= 0:
            return 0
        return min(self.max_runs, self.run_count - self.max_runs_baseline)

    def schedule_summary(self) -> str:
        if self.schedule_type == "interval":
            unit_map = {"minutes": "分钟", "hours": "小时", "days": "天"}
            base = f"每 {self.interval_value} {unit_map.get(self.interval_unit, self.interval_unit)}"
            if self.jitter_enabled and self.jitter_minutes > 0:
                base += f" (±{self.jitter_minutes}分)"
            if self.max_runs > 0:
                remaining = self.remaining_runs
                base += f" 剩{remaining}次"
            return base
        elif self.schedule_type == "once":
            if self.once_datetime:
                try:
                    dt = datetime.fromisoformat(self.once_datetime)
                    return f"一次性: {dt.strftime('%m-%d %H:%M')}"
                except Exception:
                    pass
            return "一次性 (未设置)"
        elif self.schedule_type == "daily":
            return f"每天 {self.daily_time}"
        return ""

    def to_dict(self) -> dict:
        d = asdict(self)
        d["actions"] = [a.to_dict() for a in self.actions]
        return d

    @classmethod
    def from_dict(cls, d: dict) -> "Task":
        d = dict(d)
        actions_data = d.pop("actions", [])
        valid = {f.name for f in dataclasses.fields(cls)}
        task = cls(**{k: v for k, v in d.items() if k in valid})
        task.actions = [Action.from_dict(a) for a in actions_data]
        return task
