"""Demo fitur starter (toast, worker, dialog, error handler). Hapus folder demo/ di aplikasi nyata."""

import time

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QPushButton, QVBoxLayout

from ...core.tasks import run_async
from ...ui.overlays import confirm
from ...ui.widgets import Card, PageHeader
from ..base import BasePage


def _slow_task(progress):
    """Contoh pekerjaan berat di background thread."""
    for step in range(1, 4):
        time.sleep(0.6)
        progress(step)
    return "3 langkah"


class DemoPage(BasePage):
    def __init__(self, ctx) -> None:
        super().__init__()
        self.ctx = ctx
        lay = QVBoxLayout(self)
        lay.setContentsMargins(24, 20, 24, 20)
        lay.setSpacing(14)
        lay.setAlignment(Qt.AlignTop)
        lay.addWidget(PageHeader("Demo", "Contoh pemakaian fitur bawaan starter"))

        toast_card = Card("Toast")
        row = QHBoxLayout()
        row.setSpacing(8)
        for label, kind, text in (
            ("Info", "info", "Ini toast info"),
            ("Sukses", "success", "Berhasil disimpan"),
            ("Error", "error", "Terjadi kesalahan"),
        ):
            btn = QPushButton(label)
            btn.clicked.connect(lambda _=False, t=text, k=kind: ctx.toast(t, k))
            row.addWidget(btn)
        row.addStretch(1)
        toast_card.body.addLayout(row)
        lay.addWidget(toast_card)

        other_card = Card("Lainnya")
        row2 = QHBoxLayout()
        row2.setSpacing(8)
        for label, slot in (
            ("Uji Worker", self._test_worker),
            ("Uji Dialog", self._test_dialog),
            ("Uji Error", self._test_error),
        ):
            btn = QPushButton(label)
            btn.clicked.connect(slot)
            row2.addWidget(btn)
        row2.addStretch(1)
        other_card.body.addLayout(row2)
        lay.addWidget(other_card)

    def _test_worker(self) -> None:
        self.ctx.toast("Worker berjalan di background...", "info", 1200)
        run_async(
            _slow_task,
            on_progress=lambda v: self.ctx.toast(f"Langkah {v}/3", "info", 700),
            on_result=lambda r: self.ctx.toast(f"Worker selesai: {r}", "success"),
        )

    def _test_dialog(self) -> None:
        ok = confirm(
            self.window(), "Hapus data?", "Ini contoh dialog konfirmasi bergaya frameless.",
            ok_text="Hapus", danger=True,
        )
        self.ctx.toast("Dikonfirmasi" if ok else "Dibatalkan", "success" if ok else "info")

    def _test_error(self) -> None:
        raise RuntimeError("Contoh error tidak tertangani")  # ditangkap tasks.py -> log + toast
