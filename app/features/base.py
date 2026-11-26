"""Kontrak fitur: `Feature` (metadata + pabrik halaman) dan `BasePage` (kelas dasar halaman)."""

from dataclasses import dataclass
from typing import Callable

from PySide6.QtWidgets import QWidget


class BasePage(QWidget):
    """Kelas dasar halaman. Override on_show() bila perlu refresh data saat halaman dibuka."""

    def on_show(self) -> None:
        pass


@dataclass(frozen=True)
class Feature:
    key: str                          # id unik (juga nama folder fitur)
    title: str                        # label di sidebar
    icon: str                         # nama ikon qtawesome (mis. "fa5s.home"; prefix: fa5s / fa5 / fa5b)
    page: Callable[..., BasePage]     # dipanggil dengan ctx -> halaman
    bottom: bool = False              # True = grup bawah sidebar (setelah pembatas)
