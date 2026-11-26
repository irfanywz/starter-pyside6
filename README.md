# Starter (PySide6)

Base utama untuk aplikasi GUI PySide6: struktur folder berbasis fitur, build, dan dokumentasi yang seragam.
Dirancang **portable**: semua data di folder `<APP_ID>_Data` di samping exe.

Bawaan: window frameless + titlebar kustom, tray (close = sembunyi ke tray), single instance (per folder),
jalankan saat startup (opsional), toast, dialog dengan backdrop, background worker, penangkap error global,
posisi window tersimpan, tema dark/light berbasis QSS, ikon, version info di exe.

## Jalankan (dev)
```bash
uv sync
uv run python main.py
```

## Struktur singkat
```
app/
  core/       infrastruktur tanpa widget (paths, settings, logger, context, tasks, single_instance, startup)
  ui/         widget bersama (theme, widgets, overlays)
  shell/      kerangka window (window, frameless, tray)
  features/   SATU FOLDER = SATU FITUR (home, demo, settings, about)
```

## Menambah fitur
1. Salin `app/features/home/` jadi `app/features/<nama>/`, ubah `Feature(...)` di `__init__.py` dan isi `page.py`.
2. Daftarkan di `app/features/__init__.py` (`from . import <nama>` + `<nama>.feature` di `FEATURES`).
3. Logika non-UI taruh di `service.py` dalam folder fitur yang sama; data fitur di `ctx.data_dir("<nama>")`.

## Membuat aplikasi baru dari starter
```bash
# salin folder starter, lalu di salinan:
uv run tools/dev.py rename MyApp "My App"     # ganti identitas, reset versi & CHANGELOG
uv sync
# ganti assets/icon.ico + icon.png; hapus app/features/demo bila tak perlu
```

## Alur kerja harian
```bash
uv run tools/dev.py bump patch -m "Perbaiki ..."    # patch | minor | major | X.Y.Z
uv run build.py                                     # exe + zip
```

## Build
Hasil: `release/Starter <versi>.zip`
```
Starter/
├── Starter.exe              # ikon dari assets/icon.ico
└── Starter_System/          # isi PyInstaller (pengganti _internal)
```
`Starter_Data/` dibuat otomatis di samping exe saat pertama dijalankan (settings, log, semua data).
Nama, versi, deskripsi, author (juga properti exe) dari `app/meta.py`.

## Portable
- Semua data di `<APP_ID>_Data` di samping exe; menyalin/memindah folder = memindah semuanya.
- Single instance dihitung per folder, jadi dua salinan di folder berbeda bisa jalan bersamaan.
- Satu-satunya yang menulis di luar folder: opsi "Jalankan saat startup" (registry HKCU Run, opsional, default mati; path diperbarui otomatis bila folder dipindah).

## Pola yang sering dipakai
```python
ctx.toast("Tersimpan", "success")                              # info | success | error

from app.ui.overlays import confirm
if confirm(self.window(), "Hapus?", "Data akan hilang.", ok_text="Hapus", danger=True): ...

from app.core.tasks import run_async                           # kerja berat di background
run_async(fungsi_berat, on_result=lambda r: ctx.toast("Selesai", "success"))

from app.ui.widgets import Card, PageHeader, SettingRow, ToggleSwitch
```

## Kustom tampilan
- Edit `assets/styles/app.qss` (warna lewat token `@nama@`, definisi di `app/ui/theme.py`).
- Tanpa build ulang: buat `Starter_Data/custom.qss`, dimuat terakhir dan menimpa style bawaan.

Detail struktur & konvensi: `ARCHITECTURE.md`.
