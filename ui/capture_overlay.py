"""Fullscreen overlay for visually picking a screen coordinate."""
from PyQt5.QtWidgets import QWidget, QApplication
from PyQt5.QtCore import Qt, pyqtSignal, QPoint, QRect, QTimer
from PyQt5.QtGui import QPainter, QPen, QColor, QFont, QPixmap


class ScreenCaptureOverlay(QWidget):
    """
    Shows a fullscreen overlay with the current desktop screenshot.
    User clicks to select a pixel position; the widget emits `coordinate_selected`.
    Press ESC to cancel; emits `cancelled`.
    """

    coordinate_selected = pyqtSignal(int, int)
    cancelled = pyqtSignal()

    def __init__(self):
        super().__init__(None)
        # Use Window (not Tool) so it gets proper fullscreen treatment on Windows
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Window
        )
        # Do NOT use WA_DeleteOnClose – caller holds a reference
        self.setMouseTracking(True)
        self.setCursor(Qt.CursorShape.CrossCursor)

        # Capture current desktop screenshot
        screen = QApplication.primaryScreen()
        self._screenshot: QPixmap = screen.grabWindow(0)

        # Determine virtual desktop geometry
        self._virtual_rect = QRect()
        for s in QApplication.screens():
            self._virtual_rect = self._virtual_rect.united(s.geometry())

        self._mouse_pos = QPoint(
            self._virtual_rect.width() // 2,
            self._virtual_rect.height() // 2,
        )
        self._closed = False

    def start(self):
        """Call this instead of show()/showFullScreen().
        Uses setGeometry + showNormal to ensure reliable display on Windows.
        """
        self.setGeometry(self._virtual_rect)
        self.showNormal()
        # Re-apply geometry after show, as Windows may adjust it
        QTimer.singleShot(50, self._force_geometry)

    def _force_geometry(self):
        self.setGeometry(self._virtual_rect)
        self.activateWindow()
        self.setFocus()
        self.raise_()

    def showEvent(self, event):
        super().showEvent(event)
        self.activateWindow()
        self.setFocus()

    # ─── Painting ────────────────────────────────────────────────────────────
    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, False)

        # Background: screenshot
        p.drawPixmap(self.rect(), self._screenshot)

        # Dark veil
        p.fillRect(self.rect(), QColor(0, 0, 0, 110))

        x = self._mouse_pos.x()
        y = self._mouse_pos.y()
        w = self.width()
        h = self.height()

        # Full-width / full-height crosshair lines
        line_pen = QPen(QColor(255, 70, 70, 210), 1, Qt.PenStyle.DashLine)
        p.setPen(line_pen)
        p.drawLine(0, y, w, y)
        p.drawLine(x, 0, x, h)

        # Small solid circle at intersection
        p.setPen(QPen(QColor(255, 70, 70), 2))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawEllipse(QPoint(x, y), 7, 7)

        # Coordinate label – show screen-absolute coordinates
        abs_x = x + self._virtual_rect.x()
        abs_y = y + self._virtual_rect.y()
        label = f" ({abs_x}, {abs_y}) "
        label_font = QFont("Consolas", 11)
        label_font.setBold(True)
        p.setFont(label_font)
        fm = p.fontMetrics()
        lw = fm.horizontalAdvance(label) + 8
        lh = fm.height() + 6

        lx = x + 14
        ly = y - lh - 4
        if lx + lw > w:
            lx = x - lw - 14
        if ly < 0:
            ly = y + 10

        p.fillRect(lx, ly, lw, lh, QColor(20, 20, 30, 220))
        p.setPen(QPen(QColor(250, 220, 80)))
        p.drawText(lx, ly, lw, lh, Qt.AlignmentFlag.AlignCenter, label)

        # Hint bar at top
        hint_font = QFont("Microsoft YaHei UI", 13)
        p.setFont(hint_font)
        p.fillRect(0, 0, w, 46, QColor(10, 10, 20, 195))
        p.setPen(QPen(QColor(200, 220, 255)))
        p.drawText(
            QRect(0, 0, w, 46),
            Qt.AlignmentFlag.AlignCenter,
            "点击屏幕上的目标位置以选取坐标    ·    按 ESC 取消",
        )

    # ─── Events ─────────────────────────────────────────────────────────────
    def mouseMoveEvent(self, event):
        self._mouse_pos = event.pos()
        self.update()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            # Emit screen-absolute coordinates
            pos = event.pos()
            abs_x = pos.x() + self._virtual_rect.x()
            abs_y = pos.y() + self._virtual_rect.y()
            self._closed = True
            self.hide()
            self.coordinate_selected.emit(abs_x, abs_y)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self._closed = True
            self.hide()
            self.cancelled.emit()
