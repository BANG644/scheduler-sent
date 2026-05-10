"""Entry point for the Scheduler Sent application."""
import sys
import os
import logging
import traceback
from datetime import datetime

# Ensure project root is on sys.path regardless of working directory
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# ── Logging setup ────────────────────────────────────────────────────────────
_LOG_DIR = os.path.dirname(os.path.abspath(__file__))
_LOG_FILE = os.path.join(_LOG_DIR, "scheduler_sent.log")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-7s  %(name)s  %(message)s",
    handlers=[
        logging.FileHandler(_LOG_FILE, encoding="utf-8"),
        logging.StreamHandler(sys.stdout),
    ],
)
_logger = logging.getLogger("main")


def _global_exception_handler(exc_type, exc_value, exc_tb):
    """Catch ANY unhandled exception so the app doesn't silently vanish."""
    if issubclass(exc_type, KeyboardInterrupt):
        sys.__excepthook__(exc_type, exc_value, exc_tb)
        return
    msg = "".join(traceback.format_exception(exc_type, exc_value, exc_tb))
    _logger.critical("未捕获异常导致崩溃:\n%s", msg)
    # Also dump to a crash file for easy discovery
    crash_file = os.path.join(_LOG_DIR, "CRASH_REPORT.txt")
    with open(crash_file, "a", encoding="utf-8") as f:
        f.write(f"\n{'='*60}\n{datetime.now().isoformat()}\n{msg}\n")
    # Show in console before dying
    print(f"\n[致命错误] 程序崩溃，详情已写入:\n  {_LOG_FILE}\n  {crash_file}\n")
    sys.__excepthook__(exc_type, exc_value, exc_tb)


sys.excepthook = _global_exception_handler

from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import Qt


def main():
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)

    app = QApplication(sys.argv)
    app.setApplicationName("定时发送助手")
    app.setOrganizationName("scheduler_sent")

    from ui.styles import apply_style
    apply_style(app)

    from ui.main_window import MainWindow
    window = MainWindow()
    window.show()

    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
