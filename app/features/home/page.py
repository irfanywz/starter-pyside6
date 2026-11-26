from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel, QVBoxLayout

from ...core.paths import DATA_DIR
from ...meta import APP_DISPLAY_NAME, APP_VERSION
from ..base import BasePage


class HomePage(BasePage):
    def __init__(self, ctx) -> None:
        super().__init__()
        self.ctx = ctx
        lay = QVBoxLayout(self)
        lay.setAlignment(Qt.AlignCenter)
        lay.setSpacing(10)
        title = QLabel(APP_DISPLAY_NAME)
        title.setObjectName("PageTitle")
        title.setAlignment(Qt.AlignCenter)
        info = QLabel(f"v{APP_VERSION}\nData: {DATA_DIR}")
        info.setObjectName("Muted")
        info.setAlignment(Qt.AlignCenter)
        info.setTextInteractionFlags(Qt.TextSelectableByMouse)
        lay.addWidget(title)
        lay.addWidget(info)
