"""Window frameless: root dengan zona resize + titlebar kustom.

- FramelessRoot: margin transparan sebagai zona resize (startSystemResize, perilaku native/snap).
- TitleBar: ikon, judul, tombol minimize / maximize-restore / close; drag = startSystemMove.
Gaya via QSS: #Root, #TitleBar, #TitleLabel, #TitleBtn, #CloseBtn.
"""

import operator
from functools import reduce

import qtawesome as qta
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QIcon, QPainter
from PySide6.QtWidgets import QHBoxLayout, QLabel, QToolButton, QVBoxLayout, QWidget

from ..core.paths import ICON_PNG
from ..ui.theme import icon_color

MARGIN = 6  # lebar zona resize (px)


class FramelessRoot(QWidget):
    """Central widget. Isi UI ditaruh di `self.layout()` (margin = zona resize)."""

    def __init__(self, window) -> None:
        super().__init__(window)
        self.setObjectName("Root")
        self.setMouseTracking(True)
        self._window = window
        lay = QVBoxLayout(self)
        lay.setSpacing(0)
        self.sync_margin()

    def paintEvent(self, _event) -> None:
        # Piksel nyaris transparan (alpha 1/255) agar margin resize tetap menerima klik di Windows.
        # JANGAN lewat QSS rgba(0,0,0,1): Qt membaca alpha 1 sebagai opak -> muncul border hitam.
        QPainter(self).fillRect(self.rect(), QColor(0, 0, 0, 1))

    def _resizable(self) -> bool:
        return not (self._window.isMaximized() or self._window.isFullScreen())

    def sync_margin(self) -> None:
        m = MARGIN if self._resizable() else 0
        self.layout().setContentsMargins(m, m, m, m)

    def _edges(self, pos):
        if not self._resizable():
            return None
        r = self.rect()
        found = []
        if pos.x() <= MARGIN:
            found.append(Qt.LeftEdge)
        if pos.x() >= r.width() - MARGIN:
            found.append(Qt.RightEdge)
        if pos.y() <= MARGIN:
            found.append(Qt.TopEdge)
        if pos.y() >= r.height() - MARGIN:
            found.append(Qt.BottomEdge)
        return reduce(operator.or_, found) if found else None

    @staticmethod
    def _cursor_for(edges) -> Qt.CursorShape:
        left, right = bool(edges & Qt.LeftEdge), bool(edges & Qt.RightEdge)
        top, bottom = bool(edges & Qt.TopEdge), bool(edges & Qt.BottomEdge)
        if (left and top) or (right and bottom):
            return Qt.SizeFDiagCursor
        if (right and top) or (left and bottom):
            return Qt.SizeBDiagCursor
        if left or right:
            return Qt.SizeHorCursor
        return Qt.SizeVerCursor

    def mouseMoveEvent(self, event) -> None:
        edges = self._edges(event.position().toPoint())
        if edges is None:
            self.unsetCursor()
        else:
            self.setCursor(self._cursor_for(edges))
        super().mouseMoveEvent(event)

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.LeftButton:
            edges = self._edges(event.position().toPoint())
            handle = self._window.windowHandle()
            if edges is not None and handle is not None:
                handle.startSystemResize(edges)
                return
        super().mousePressEvent(event)

    def leaveEvent(self, event) -> None:
        self.unsetCursor()
        super().leaveEvent(event)


class TitleBar(QWidget):
    def __init__(self, window, title: str) -> None:
        super().__init__()
        self._window = window
        self.setObjectName("TitleBar")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setFixedHeight(36)

        lay = QHBoxLayout(self)
        lay.setContentsMargins(10, 0, 0, 0)
        lay.setSpacing(8)

        icon = QLabel()
        icon.setPixmap(QIcon(str(ICON_PNG)).pixmap(18, 18))
        self.title = QLabel(title)
        self.title.setObjectName("TitleLabel")
        lay.addWidget(icon)
        lay.addWidget(self.title)
        lay.addStretch(1)

        self.btn_min = self._button("TitleBtn", self._window.showMinimized)
        self.btn_max = self._button("TitleBtn", self._toggle_max)
        self.btn_close = self._button("CloseBtn", self._window.close)
        for b in (self.btn_min, self.btn_max, self.btn_close):
            lay.addWidget(b)

    def _button(self, name: str, slot) -> QToolButton:
        b = QToolButton()
        b.setObjectName(name)
        b.setFocusPolicy(Qt.NoFocus)
        b.clicked.connect(slot)
        return b

    def _toggle_max(self) -> None:
        if self._window.isMaximized():
            self._window.showNormal()
        else:
            self._window.showMaximized()

    def refresh_icons(self, theme_name: str) -> None:
        color = icon_color(theme_name)
        maximized = self._window.isMaximized()
        self.btn_min.setIcon(qta.icon("fa5s.minus", color=color))
        self.btn_max.setIcon(qta.icon("fa5.clone" if maximized else "fa5.square", color=color))
        self.btn_close.setIcon(qta.icon("fa5s.times", color=color))

    # Drag window & double-click maximize
    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.LeftButton:
            handle = self._window.windowHandle()
            if handle is not None:
                handle.startSystemMove()
                return
        super().mousePressEvent(event)

    def mouseDoubleClickEvent(self, event) -> None:
        if event.button() == Qt.LeftButton:
            self._toggle_max()
        super().mouseDoubleClickEvent(event)
