# ARCHITECTURE

Ditulis agar developer/agent AI lain cepat paham. Update setiap struktur berubah.
`<APP_ID>` = `APP_ID` di `app/meta.py` (default `Starter`). Target: aplikasi desktop **portable** (Windows).

## Stack
Python >=3.10 (uv) · PySide6 >=6.6 · qtawesome >=1.3 · PyInstaller >=6.0 (dev group). `[tool.uv] package = false`; jalankan dari root proyek.

## Struktur
```
main.py                  entry point (alur start di bawah)
build.py                 PyInstaller + version-info exe + zip (cek versi pyproject == meta)
pyproject.toml           dependency (uv), versi
tools/dev.py             rename | bump | icon  (uv run tools/dev.py ...)
assets/                  icon.ico, icon.png, styles/app.qss
app/
  meta.py                APP_ID, APP_DISPLAY_NAME, APP_VERSION, APP_DESCRIPTION, APP_AUTHOR, nama folder Data/System
  core/                  infrastruktur, TANPA QtWidgets/QtGui
    paths.py             BASE_DIR, DATA_DIR, LOG_DIR, SETTINGS_FILE, CUSTOM_QSS, ICON_PNG, QSS_FILE, resource_path(), ensure_dirs()
    settings.py          Settings: JSON di DATA_DIR, get/set/update, tulis atomic (DEFAULTS di file ini)
    logger.py            log ke DATA_DIR/logs/app.log (rotating) + console bila ada stderr
    context.py           AppContext: app, settings, theme_changed, toast(), data_dir(nama), quitting
    tasks.py             call_in_main, run_async (QThreadPool), install_error_handler / notify_error
    single_instance.py   QLocalServer/Socket; kunci = APP_ID + hash BASE_DIR (per folder)
    startup.py           jalankan saat startup (winreg HKCU Run; hanya frozen+Windows; flag --minimized)
  ui/                    widget & tema yang dipakai bersama
    theme.py             TOKENS (warna dark/light), FONT, apply_theme(): palette + font + QSS + custom.qss
    widgets.py           ToggleSwitch, Card, SettingRow, PageHeader
    overlays.py          Toast, Backdrop, AppDialog, confirm(), info()
  shell/                 kerangka window (bukan fitur)
    window.py            MainWindow: sidebar dari FEATURES, halaman, toast, tray, ukuran/posisi/maximized
    frameless.py         FramelessRoot (zona resize) + TitleBar
    tray.py              AppTray: Tampilkan/Sembunyikan/Keluar
  features/              SATU FOLDER = SATU FITUR
    __init__.py          registry FEATURES (urutan = urutan sidebar)
    base.py              Feature (dataclass), BasePage
    home/ demo/ settings/ about/    masing-masing: __init__.py (feature = Feature(...)) + page.py
```

## Aturan dependensi
`core` <- `ui` <- `features` <- `shell`. Artinya:
- `core` tidak mengimpor `ui`/`features`/`shell` dan tidak memakai QtWidgets/QtGui (QtCore/QtNetwork boleh).
- `features` boleh memakai `core`, `ui`, `meta`; **tidak boleh mengimpor fitur lain** (komunikasi lewat `ctx`/sinyal di `core`).
- `shell` membangun window dari `FEATURES`.

## Cara menambah fitur
1. Salin `app/features/home/` ke `app/features/<nama>/`.
2. `__init__.py`: `feature = Feature(key="<nama>", title="...", icon="fa5s.<ikon>", page=<NamaPage>, bottom=False)`.
3. `page.py`: turunan `BasePage`, menerima `ctx`; override `on_show()` bila perlu refresh.
4. Daftarkan di `app/features/__init__.py`. Logika non-UI di `service.py` fitur itu; data di `ctx.data_dir("<nama>")` (= `<APP_ID>_Data/<nama>/`).
Registry sengaja eksplisit (bukan auto-scan) agar mudah dibaca dan PyInstaller melihat semua modul.
Menghapus fitur: hapus folder + barisnya di registry (mis. `demo/`).

## Alur start (`main.py`)
`ensure_dirs` -> `setup_logging` -> `QApplication` -> `tasks.init()` -> `SingleInstance.try_acquire()` (gagal = instance lain jalan, sudah diberi sinyal, keluar) -> `Settings` -> `apply_theme` -> `AppContext` -> `MainWindow` -> `instance.activated -> win.show_window` -> `tasks.install_error_handler(toast)` -> `startup.sync()` -> tampilkan window (kecuali `--minimized` dan tray siap) -> `app.exec()`.

## Window (frameless)
`MainWindow` (FramelessWindowHint + WA_TranslucentBackground + WindowMinMaxButtonsHint)
-> `FramelessRoot` (#Root, margin 6px = zona resize, 0 saat maximized) -> `QFrame#AppFrame` (border+rounded, property `maximized` untuk QSS)
-> `TitleBar` + body (`#Sidebar` | `QStackedWidget#Pages`).
- Resize/move native: `startSystemResize` / `startSystemMove`.
- JANGAN beri `#Root` warna rgba di QSS: Qt membaca alpha 1 sebagai opak (border hitam). Piksel alpha 1/255 untuk area resize dilukis di `FramelessRoot.paintEvent`.
- Ukuran/posisi/maximized disimpan di `closeEvent` (`_save_geometry`), dipulihkan di `__init__` (`_restore_geometry`); posisi di luar layar diabaikan.

## Tray, close, single instance
- Tray aktif bila `QSystemTrayIcon.isSystemTrayAvailable()`. `closeEvent`: bila `close_to_tray` dan tray siap -> `hide()`; keluar sungguhan lewat menu tray "Keluar" (`quit_app`, set `ctx.quitting`). `setQuitOnLastWindowClosed(False)` di `main.py`.
- Single instance per folder: exe kedua mengirim sinyal ke yang pertama lalu keluar; yang pertama memanggil `show_window()`.
- Startup: registry `HKCU\Software\Microsoft\Windows\CurrentVersion\Run\<APP_ID>` = `"<exe>" --minimized`; `startup.sync()` memperbarui path bila exe dipindah. Di dev checkbox nonaktif.

## Thread & error (`core/tasks.py`)
- `run_async(fn, on_result/on_error/on_progress/on_finished)`; callback di main thread (`call_in_main`); fungsi worker tak boleh menyentuh widget; parameter `progress` opsional.
- Exception tak tertangani (main thread, thread lain, slot Qt) -> log + toast error. Error worker tanpa `on_error` -> `notify_error`.

## Overlay (`ui/overlays.py`)
- `ctx.toast(text, kind="info"|"success"|"error", ms=2500)`: tengah bawah `AppFrame` (diganti `Toast.show_message` oleh `MainWindow`).
- `confirm(parent, title, message, ok_text, cancel_text, danger)` -> bool; `info(...)`; parent = `self.window()`. Saat tampil, `Backdrop` menggelapkan `MainWindow.backdrop_target()` (= `AppFrame`).

## Styling (QSS)
- Warna di `TOKENS`, tipografi di `FONT` (`ui/theme.py`); QSS memakai `@token@`. Urutan muat: `assets/styles/app.qss` lalu `<APP_ID>_Data/custom.qss` (override user tanpa rebuild).
- Chrome (titlebar + sidebar) = panel `surface` dengan pembatas 1px; konten = `bg`. Sidebar: item `QPushButton` (ikon+teks), aktif = indikator kiri aksen + latar `accent_soft`; grup atas/bawah dipisah `#NavDivider` (`Feature.bottom`). Ikon aktif memakai `color_on` qtawesome.
- objectName penting: `#Root #AppFrame #TitleBar #TitleLabel #TitleBtn #CloseBtn #Sidebar #NavDivider #Pages #Toast #Backdrop #DialogFrame #Card #Divider #SettingTitle #SettingDesc #CardTitle`, `QLabel#PageTitle`, `QLabel#Muted`, `QPushButton#Primary|#Danger`.
- Satu family + skala `fs_small / fs_base / fs_heading / fs_title`; jangan tulis font-family/ukuran acak di QSS/widget.
- Ikon qtawesome tidak bisa diatur QSS; warna dari `icon_color()`, di-refresh saat `theme_changed`. Prefix: `fa5s` (solid), `fa5` (regular), `fa5b` (brands).

## Konvensi
- Nama & versi hanya di `app/meta.py` (+ `pyproject.toml` untuk versi; `build.py` memvalidasi sama). Naikkan versi: `uv run tools/dev.py bump ...`.
- Path lewat `app/core/paths.py`; semua data tulis ke `DATA_DIR` (portable: tak menulis di luar folder, kecuali opsi startup).
- UI minimalis: sedikit input, simpan otomatis. Styling lewat QSS, bukan `setStyleSheet` inline. Dialog lewat `ui/overlays.py`, bukan `QMessageBox`.
- Dependency tanpa "latest"; tulis versi/rentang eksplisit.
- Setiap perubahan: catat `CHANGELOG.md` + naikkan versi.

## Data & build
| Mode | BASE_DIR | DATA_DIR | Bundel |
|------|----------|----------|--------|
| Dev | root proyek | `<root>/<APP_ID>_Data` | `<root>/assets` |
| Frozen | folder `.exe` | `<folder exe>/<APP_ID>_Data` | `<APP_ID>_System/` (`sys._MEIPASS`) |

`uv run build.py`: PyInstaller (onedir, windowed, `--icon assets/icon.ico`, `--version-file` dari `meta.py`, `--contents-directory <APP_ID>_System`) -> `build/dist/<APP_ID>/`, lalu zip `release/<APP_DISPLAY_NAME> <versi>.zip` dengan root `<APP_DISPLAY_NAME>/` (tanpa versi):
```
<APP_DISPLAY_NAME>/
├── <APP_ID>.exe
└── <APP_ID>_System/
```
`<APP_ID>_Data/` tidak ikut zip; dibuat saat first run. `build/` dan `release/` di-gitignore.
