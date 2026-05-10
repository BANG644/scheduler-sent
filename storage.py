import json
import os
from typing import List

from models import Task

_STORAGE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tasks.json")


def load_tasks() -> List[Task]:
    if not os.path.exists(_STORAGE_FILE):
        return []
    try:
        with open(_STORAGE_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        return [Task.from_dict(d) for d in data]
    except Exception:
        return []


def save_tasks(tasks: List[Task]) -> None:
    with open(_STORAGE_FILE, "w", encoding="utf-8") as f:
        json.dump([t.to_dict() for t in tasks], f, ensure_ascii=False, indent=2)
