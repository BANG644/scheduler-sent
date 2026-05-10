"""Execute action sequences using pyautogui + pyperclip."""
import sys
import time
import logging
from typing import List, Callable, Optional

from models import Action

logger = logging.getLogger(__name__)


def activate_window(title_pattern: str) -> bool:
    """Bring the first visible window whose title contains *title_pattern*
    to the foreground.  Windows-only; silently skips on other platforms.
    Returns True on success."""
    if not title_pattern:
        return False
    if sys.platform != "win32":
        logger.warning("窗口激活仅支持 Windows 平台，已跳过")
        return False
    try:
        import win32gui
        import win32con
        import win32api
    except ImportError:
        logger.warning("未安装 pywin32，无法激活窗口。请运行: pip install pywin32")
        return False

    pattern = title_pattern.lower()
    found: list = []

    def _enum_cb(hwnd, _):
        if win32gui.IsWindowVisible(hwnd):
            title = win32gui.GetWindowText(hwnd)
            if title and pattern in title.lower():
                found.append(hwnd)

    win32gui.EnumWindows(_enum_cb, None)

    if not found:
        logger.warning("未找到匹配窗口: %s", title_pattern)
        return False

    hwnd = found[0]
    try:
        # Restore if minimised
        if win32gui.IsIconic(hwnd):
            win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
            time.sleep(0.2)

        # A benign keybd_event resets Windows' foreground-window restriction so
        # SetForegroundWindow can succeed from a background thread.
        win32api.keybd_event(0, 0, 0, 0)
        win32gui.SetForegroundWindow(hwnd)
        time.sleep(0.35)
        logger.info("已激活窗口: %s", win32gui.GetWindowText(hwnd))
        return True
    except Exception as exc:
        logger.warning("SetForegroundWindow 失败 (%s)，尝试 BringWindowToTop …", exc)
        try:
            win32gui.BringWindowToTop(hwnd)
            time.sleep(0.35)
            return True
        except Exception as exc2:
            logger.error("窗口激活彻底失败: %s", exc2)
            return False


def execute_actions(
    actions: List[Action],
    window_title: str = "",
    on_progress: Optional[Callable[[int, int, str], None]] = None,
) -> None:
    """Run each action in sequence. on_progress(current, total, description)."""
    import pyautogui
    import pyperclip

    pyautogui.FAILSAFE = True  # Move mouse to top-left to abort

    total = len(actions)

    # Activate target window before any actions
    if window_title:
        if on_progress:
            on_progress(0, total, f"激活窗口: {window_title}")
        activate_window(window_title)

    for i, action in enumerate(actions):
        desc = action.summary()
        if on_progress:
            on_progress(i, total, desc)
        logger.info("执行动作 [%d/%d]: %s", i + 1, total, desc)

        try:
            if action.type == "click":
                x, y = action.x, action.y
                if action.click_type == "left":
                    pyautogui.click(x, y)
                elif action.click_type == "right":
                    pyautogui.rightClick(x, y)
                elif action.click_type == "double":
                    pyautogui.doubleClick(x, y)

            elif action.type == "type_text":
                # Use clipboard paste for reliable Unicode (Chinese, emoji, etc.)
                pyperclip.copy(action.text)
                time.sleep(0.05)
                pyautogui.hotkey("ctrl", "v")
                time.sleep(0.1)
                if action.press_enter:
                    pyautogui.press("enter")

            elif action.type == "key_press":
                # Support combos like "ctrl+a"
                parts = action.key.lower().split("+")
                if len(parts) > 1:
                    pyautogui.hotkey(*parts)
                else:
                    pyautogui.press(action.key)

            elif action.type == "wait":
                time.sleep(action.wait_seconds)

        except pyautogui.FailSafeException:
            logger.warning("FailSafe 触发 - 任务已中断")
            raise
        except Exception as e:
            logger.error("动作执行失败: %s — %s", desc, e)
            raise

        if action.type != "wait":
            time.sleep(max(0.0, action.delay_after))

    if on_progress:
        on_progress(total, total, "完成")
