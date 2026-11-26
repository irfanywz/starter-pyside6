"""Build exe + bundle zip.  Jalankan: `uv run python build.py`

Hasil (folder release/), contoh dengan APP_ID/APP_DISPLAY_NAME = "Starter":
    Starter <versi>.zip
    └── Starter/                 <- root tanpa versi
        ├── Starter.exe          <- ikon dari assets/icon.ico
        └── Starter_System/      <- = _internal milik PyInstaller
(Starter_Data/ dibuat otomatis saat aplikasi pertama dijalankan.)
"""

import os
import re
import shutil
import sys
import zipfile
from datetime import date
from pathlib import Path

import PyInstaller.__main__

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from app.meta import (  # noqa: E402
    APP_AUTHOR,
    APP_DESCRIPTION,
    APP_DISPLAY_NAME,
    APP_ID,
    APP_VERSION,
    SYSTEM_DIR_NAME,
)

BUILD = ROOT / "build"
DIST = BUILD / "dist"
RELEASE = ROOT / "release"


# Properti exe (Explorer > Properties > Details, Task Manager) via PyInstaller --version-file.
def make_version_text(app_id: str, display_name: str, version: str, description: str, author: str) -> str:
    m = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)", version)
    if not m:
        raise ValueError(f"Versi harus X.Y.Z, dapat: {version!r}")
    tup = tuple(int(x) for x in m.groups()) + (0,)
    dotted = ".".join(str(x) for x in tup)
    copyright_text = f"Copyright (c) {date.today().year} {author}".strip() if author else ""
    strings = [
        ("CompanyName", author),
        ("FileDescription", display_name),  # nama yang tampil di Task Manager
        ("FileVersion", dotted),
        ("InternalName", app_id),
        ("LegalCopyright", copyright_text),
        ("OriginalFilename", f"{app_id}.exe"),
        ("ProductName", display_name),
        ("ProductVersion", dotted),
        ("Comments", description),
    ]
    rows = ",\n          ".join(f"StringStruct({k!r}, {v!r})" for k, v in strings)
    return f"""# UTF-8
VSVersionInfo(
  ffi=FixedFileInfo(
    filevers={tup!r},
    prodvers={tup!r},
    mask=0x3f,
    flags=0x0,
    OS=0x40004,
    fileType=0x1,
    subtype=0x0,
    date=(0, 0)
  ),
  kids=[
    StringFileInfo([
      StringTable('040904B0', [
          {rows}
      ])
    ]),
    VarFileInfo([VarStruct('Translation', [1033, 1200])])
  ]
)
"""


def check_version() -> None:
    text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    m = re.search(r'^version\s*=\s*"([^"]+)"', text, re.M)
    if not m or m.group(1) != APP_VERSION:
        sys.exit(f"Versi tidak sama: pyproject={m.group(1) if m else '?'} meta={APP_VERSION}")


def write_version_file() -> Path:
    path = BUILD / "version_info.txt"
    BUILD.mkdir(parents=True, exist_ok=True)
    path.write_text(
        make_version_text(APP_ID, APP_DISPLAY_NAME, APP_VERSION, APP_DESCRIPTION, APP_AUTHOR),
        encoding="utf-8",
    )
    return path


def run_pyinstaller(version_file: Path) -> None:
    args = [
        str(ROOT / "main.py"),
        "--name", APP_ID,
        "--windowed",
        "--noconfirm",
        "--clean",
        "--contents-directory", SYSTEM_DIR_NAME,  # ganti nama _internal
        "--distpath", str(DIST),
        "--workpath", str(BUILD / "work"),
        "--specpath", str(BUILD),
        "--version-file", str(version_file),  # properti exe (Details)
        "--collect-data", "qtawesome",  # font ikon
        "--add-data", f"{ROOT / 'assets'}{os.pathsep}assets",
    ]
    icon = ROOT / "assets" / "icon.ico"
    if icon.exists():
        args += ["--icon", str(icon)]
    PyInstaller.__main__.run(args)


def make_zip() -> Path:
    src = DIST / APP_ID
    if not src.is_dir():
        sys.exit(f"Hasil build tidak ditemukan: {src}")
    RELEASE.mkdir(exist_ok=True)
    zip_path = RELEASE / f"{APP_DISPLAY_NAME} {APP_VERSION}.zip"
    if zip_path.exists():
        zip_path.unlink()
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for f in sorted(src.rglob("*")):
            arc = Path(APP_DISPLAY_NAME) / f.relative_to(src)
            zf.write(f, arc)
    return zip_path


def main() -> None:
    check_version()
    if BUILD.exists():
        shutil.rmtree(BUILD)
    run_pyinstaller(write_version_file())
    z = make_zip()
    print(f"\nSelesai: {z}")


if __name__ == "__main__":
    main()
