"""Tugas & thread: jembatan ke main thread, background worker, penangkap error global.

    from app.core.tasks import run_async

    def heavy(progress):               # parameter `progress` opsional
        for i in range(10):
            ...; progress(i + 1)
        return "selesai"

    run_async(heavy, on_result=lambda r: ctx.toast(r, "success"),
              on_progress=lambda v: ..., on_error=lambda e: ...)

- Semua callback (on_result/on_error/on_progress/on_finished) berjalan di MAIN thread.
- Tanpa on_error: error dicatat ke log + toast error otomatis.
- Panggil run_async dari main thread. Jangan sentuh widget di dalam fungsi worker.
- main.py memanggil `init()` (setelah QApplication) dan `install_error_handler(show)` sekali.
"""

import functools
import inspect
import logging
import sys
import threading
from typing import Any, Callable

from PySide6.QtCore import QObject, QRunnable, QThreadPool, Signal

log = logging.getLogger("app.tasks")


# ---------- jembatan ke main thread ----------
class _Bridge(QObject):
    _call = Signal(object)

    def __init__(self) -> None:
        super().__init__()
        self._call.connect(self._run)

    def _run(self, fn) -> None:
        fn()


_bridge: _Bridge | None = None


def init() -> None:
    global _bridge
    _bridge = _Bridge()  # lahir di main thread -> slot selalu jalan di main thread


def call_in_main(fn, *args, **kwargs) -> None:
    """Jalankan fn di main thread (aman dipanggil dari thread mana pun)."""
    if _bridge is None:
        raise RuntimeError("tasks.init() belum dipanggil")
    _bridge._call.emit(functools.partial(fn, *args, **kwargs))


# ---------- penangkap error global ----------
_show = None  # callable(text) -> menampilkan toast error


def _message(exc: BaseException) -> str:
    text = str(exc) or exc.__class__.__name__
    if len(text) > 120:
        text = text[:117] + "..."
    return f"Terjadi kesalahan: {text}"


def notify_error(exc: BaseException) -> None:
    """Tampilkan toast error (aman dari thread mana pun). Tidak mencatat log."""
    if _show is not None:
        call_in_main(_show, _message(exc))


def _excepthook(exc_type, exc_value, exc_tb) -> None:
    if issubclass(exc_type, KeyboardInterrupt):
        sys.__excepthook__(exc_type, exc_value, exc_tb)
        return
    log.error("Exception tidak tertangani", exc_info=(exc_type, exc_value, exc_tb))
    notify_error(exc_value)


def _thread_hook(args) -> None:
    _excepthook(args.exc_type, args.exc_value, args.exc_traceback)


def install_error_handler(show) -> None:
    """Pasang excepthook global (main thread & thread lain): log + show(text)."""
    global _show
    _show = show
    sys.excepthook = _excepthook
    threading.excepthook = _thread_hook


# ---------- background worker ----------
class Worker(QRunnable):
    def __init__(self, fn, args, kwargs, on_result, on_error, on_progress, on_finished) -> None:
        super().__init__()
        self.setAutoDelete(True)
        self._fn, self._args, self._kwargs = fn, args, kwargs
        self._on_result, self._on_error = on_result, on_error
        self._on_progress, self._on_finished = on_progress, on_finished
        try:
            self._wants_progress = "progress" in inspect.signature(fn).parameters
        except (TypeError, ValueError):
            self._wants_progress = False

    def run(self) -> None:
        kwargs = dict(self._kwargs)
        if self._wants_progress:
            cb = self._on_progress
            kwargs["progress"] = (lambda v: call_in_main(cb, v)) if cb else (lambda v: None)
        try:
            result = self._fn(*self._args, **kwargs)
        except Exception as exc:
            log.exception("Worker gagal: %s", getattr(self._fn, "__name__", self._fn))
            if self._on_error:
                call_in_main(self._on_error, exc)
            else:
                notify_error(exc)
        else:
            if self._on_result:
                call_in_main(self._on_result, result)
        finally:
            if self._on_finished:
                call_in_main(self._on_finished)


def run_async(
    fn: Callable[..., Any],
    *args,
    on_result: Callable[[Any], None] | None = None,
    on_error: Callable[[Exception], None] | None = None,
    on_progress: Callable[[Any], None] | None = None,
    on_finished: Callable[[], None] | None = None,
    **kwargs,
) -> Worker:
    worker = Worker(fn, args, kwargs, on_result, on_error, on_progress, on_finished)
    QThreadPool.globalInstance().start(worker)
    return worker
