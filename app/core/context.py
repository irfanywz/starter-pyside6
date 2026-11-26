"""AppContext: objek bersama yang dioper ke setiap fitur (settings, app, toast, sinyal tema)."""

from pathlib import Path

from PySide6.QtCore import QObject, Signal

from .paths import DATA_DIR


class AppContext(QObject):
    theme_changed = Signal(str)  # nama tema baru: "dark" | "light"

    def __init__(self, app, settings) -> None:
        super().__init__()
        self.app = app
        self.settings = settings
        self.quitting = False  # True = close benar-benar keluar (bukan ke tray)

    def toast(self, text: str, kind: str = "info", ms: int = 2500) -> None:
        """Tampilkan toast (kind: info | success | error). Implementasi dipasang oleh MainWindow."""

    def data_dir(self, name: str) -> Path:
        """Folder data milik satu fitur: <APP_ID>_Data/<name>/ (dibuat bila belum ada)."""
        path = DATA_DIR / name
        path.mkdir(parents=True, exist_ok=True)
        return path
