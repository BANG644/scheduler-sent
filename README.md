<div align="center">

[中文](README_zh.md) | English

# Scheduler Sent

[![Python](https://img.shields.io/badge/Python-3.9+-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![PyQt5](https://img.shields.io/badge/PyQt5-GUI-41CD52?style=flat-square&logo=qt&logoColor=white)](https://www.riverbankcomputing.com/software/pyqt/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg?style=flat-square)](LICENSE)
[![Version](https://img.shields.io/badge/Version-1.0.0-blue?style=flat-square)](#)
[![Platform](https://img.shields.io/badge/Platform-Windows-0078D6?style=flat-square&logo=windows&logoColor=white)](#)

> **A smart scheduled screen clicker with a visual GUI** — automate mouse clicks, keyboard input, and screen interactions on your schedule. Built-in coordinate capture, anti-detection jitter, and window targeting.

</div>

---

## Why Scheduler Sent?

Ever had an AI coding tool (Copilot, Cursor, Claude ...) hit its rate limit and stop working — only for the cooldown to expire while you're away? **Scheduler Sent** keeps your workflow alive: it clicks "continue", types your prompt, and sends it, all on a timer you control.

But it's not just for AI tools. Anywhere you need **repeated, timed screen interaction** — auto-refreshing a page, clicking through a course, filling forms, testing UI — Scheduler Sent handles it.

---

## Highlights

- **Visual Coordinate Capture** — full-screen overlay with crosshair; click to pick exact coordinates, no manual pixel hunting
- **Multiple Scheduling Modes** — interval (every N minutes/hours/days), one-time (specific date-time), or daily (fixed time)
- **Anti-Detection Jitter** — random time deviation (±N minutes) so automated clicks don't look like a bot
- **Window Targeting** — auto-activate and bring a specific window to the foreground before executing actions
- **Action Sequences** — chain multiple actions: click → type text → press Enter → wait → repeat
- **Max Run Limits** — set how many times an interval task runs before auto-stopping
- **Dark Theme UI** — polished high-contrast dark interface, comfortable for long sessions
- **Clipboard-Based Input** — uses system clipboard for reliable Unicode/CJK text input, not fragile `typewrite()`
- **Fail-Safe** — move mouse to screen corner to instantly abort any running task

---

## Quick Start

### Prerequisites

- Windows 10/11
- Python 3.9+

### Install

```bash
git clone https://github.com/BANG644/scheduler-sent.git
cd scheduler-sent
pip install -r requirements.txt
```

### Run

```bash
python main.py
```

Or double-click `启动.bat` on Windows.

---

## Usage

### 1. Create a Task

Click **"+ New Task"** in the toolbar. Give it a name.

### 2. Set a Schedule

Choose one of three modes:

| Mode | Use Case | Example |
|------|----------|---------|
| **Interval** | Repeating tasks with optional jitter | Every 2 hours ±10 min |
| **One-time** | Fire once at a specific time | Run at 2026-04-15 14:30 |
| **Daily** | Same time every day | Every day at 09:00 |

### 3. Add Actions

Build an action sequence from four types:

| Action | What It Does |
|--------|-------------|
| **Type Text** | Paste text via clipboard + optional Enter key |
| **Click** | Left/right/double-click at screen coordinates |
| **Key Press** | Single key or combo (e.g., `ctrl+enter`) |
| **Wait** | Pause between actions |

### 4. Capture Coordinates (No Guessing!)

When adding a click action, hit the **"Capture Coordinates"** button. The screen freezes with a dark overlay and a crosshair — just click where you want. Coordinates are captured automatically.

### 5. Target a Window (Optional)

Enable **"Activate window before execution"** and enter a window title keyword (e.g., `Visual Studio Code`). The tool will bring that window to the foreground before running actions.

---

## Features

### Scheduling Engine

Powered by [APScheduler](https://apscheduler.readthedocs.io/) with three trigger types:

- **IntervalTrigger** — configurable jitter (random offset) to avoid detection patterns
- **DateTrigger** — fire once at a precise moment, auto-removes if past
- **CronTrigger** — daily repetition at fixed time

### Window Activation

Uses `pywin32` to find and activate windows by title keyword (case-insensitive partial match). Handles minimized windows, focus restrictions, and multi-monitor setups.

### Action Executor

Each action runs in a background `QThread` to keep the UI responsive. Features:
- `pyautogui.FAILSAFE` — move mouse to (0,0) to abort
- Unicode text input via `pyperclip` clipboard paste
- Configurable per-action delay (0–30 seconds)
- Progress callbacks for real-time status updates

### Data Persistence

Tasks are saved to `tasks.json` with full serialization of all fields including jitter settings, window targets, and run counters.

---

## Architecture

<details>
<summary>Click to expand project structure</summary>

```
scheduler_sent/
├── main.py                 # Entry point, logging, crash handler
├── models.py               # Task & Action dataclasses with serialization
├── storage.py              # JSON load/save for tasks
├── scheduler_engine.py     # APScheduler wrapper (interval/once/daily)
├── automation.py           # pyautogui action executor + window activation
├── tests.py                # End-to-end test suite (13 test groups)
├── requirements.txt        # Python dependencies
├── 启动.bat                 # Windows double-click launcher
├── ui/
│   ├── __init__.py
│   ├── main_window.py      # Main window: table, toolbar, scheduler toggle
│   ├── task_dialog.py      # Task editor: schedule, window, actions
│   ├── action_dialog.py    # Action editor: type/click/key/wait
│   ├── capture_overlay.py  # Full-screen coordinate picker overlay
│   ├── window_picker.py    # Window list picker dialog
│   └── styles.py           # Dark theme stylesheet
└── LICENSE
```

**Data flow**: `main.py` → `MainWindow` loads tasks from `storage.py` → `SchedulerEngine` registers triggers → on fire → `TaskRunThread` calls `automation.execute_actions()` → actions run via `pyautogui`

</details>

---

## Testing

```bash
python tests.py
```

Runs 13 test groups covering model serialization, storage round-trip, scheduler engine, jitter, window targeting, edge cases, and more.

```
============================================================
  scheduler_sent — End-to-end Tests
============================================================
  ✅  task name preserved
  ✅  4 actions preserved
  ✅  jitter task next_run in reasonable range
  ...
  Result: 42/42 passed ✅
============================================================
```

---

## Use Cases

| Scenario | How Scheduler Sent Helps |
|----------|------------------------|
| **AI tool rate limits** | Schedule a "continue working" prompt to fire after cooldown expires |
| **Auto course progress** | Click through slides at intervals to simulate activity |
| **Form auto-fill** | Sequence: click field → type data → submit, on a timer |
| **UI smoke testing** | Repeated click sequences to stress-test a UI |
| **Kiosk/terminal reset** | Daily scheduled clicks to refresh or reset a display |
| **Batch file operations** | Open app → click buttons → wait → repeat |

---

## What This Tool Doesn't Do

> Transparent limitations to help you decide if it fits your use case.

- **Not a screen reader** — it clicks blind; it doesn't detect what's on screen or react to visual state
- **Not cross-platform (yet)** — window activation is Windows-only; macOS/Linux support planned
- **Not an OCR/recognition tool** — coordinates are absolute pixel positions, not element-aware
- **No network features** — purely local mouse/keyboard automation, no HTTP/API integration

---

## Roadmap

- [ ] macOS and Linux support (window activation via platform-specific APIs)
- [ ] Screenshot-based condition triggers (click only if a specific image appears)
- [ ] Task import/export (share task configs as JSON files)
- [ ] System tray minimization (run silently in background)
- [ ] Multi-monitor coordinate helper
- [ ] API/webhook trigger mode (fire tasks from external events)
- [ ] Desktop Agent mode — continuous screen monitoring + intelligent auto-response

---

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'feat: add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

---

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

<div align="center">

**Made with Claude Code**

</div>
