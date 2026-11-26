"""Perintah pengembangan: rename app, naikkan versi, buat ikon default. Stdlib only.

    uv run tools/dev.py rename MyApp "My App"             # ganti identitas app dari starter (+ reset versi & CHANGELOG)
    uv run tools/dev.py rename MyApp --keep-history       # tanpa reset versi & CHANGELOG
    uv run tools/dev.py bump patch -m "Perbaiki ..."      # patch | minor | major | X.Y.Z (+ kerangka CHANGELOG)
    uv run tools/dev.py icon                              # ikon default -> assets/icon.ico + icon.png
"""

import argparse
import re
import struct
import sys
import zlib
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


# ============================ rename ============================
def _sub_line(text: str, pattern: str, value: str) -> str:
    new, n = re.subn(pattern, lambda m: m.group(1) + value + m.group(2), text, count=1, flags=re.M)
    if n != 1:
        sys.exit(f"Pola tidak ditemukan: {pattern}")
    return new


def cmd_rename(args) -> None:
    app_id = args.app_id
    display = args.display_name or app_id
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", app_id):
        sys.exit("app_id hanya huruf/angka/underscore, tanpa spasi, diawali huruf")
    if any(c in display for c in '"\\'):
        sys.exit('display_name tidak boleh mengandung " atau \\')
    slug = app_id.lower().replace("_", "-")

    meta_path = ROOT / "app" / "meta.py"
    meta = meta_path.read_text(encoding="utf-8")
    old_id = re.search(r'^APP_ID = "([^"]+)"', meta, re.M).group(1)
    old_display = re.search(r'^APP_DISPLAY_NAME = "([^"]+)"', meta, re.M).group(1)

    meta = _sub_line(meta, r'(^APP_ID = ")[^"]+(")', app_id)
    meta = _sub_line(meta, r'(^APP_DISPLAY_NAME = ")[^"]+(")', display)
    if not args.keep_history:
        meta = _sub_line(meta, r'(^APP_VERSION = ")[^"]+(")', "0.1.0")
    meta_path.write_text(meta, encoding="utf-8")

    py_path = ROOT / "pyproject.toml"
    py = py_path.read_text(encoding="utf-8")
    py = _sub_line(py, r'(^name = ")[^"]+(")', slug)
    if not args.keep_history:
        py = _sub_line(py, r'(^version = ")[^"]+(")', "0.1.0")
    py_path.write_text(py, encoding="utf-8")

    readme = ROOT / "README.md"
    if readme.exists():
        text = readme.read_text(encoding="utf-8")
        readme.write_text(text.replace(old_display, display).replace(old_id, app_id), encoding="utf-8")

    if not args.keep_history:
        (ROOT / "CHANGELOG.md").write_text(
            "# Changelog\n\n"
            "Format: [Keep a Changelog](https://keepachangelog.com). Setiap perubahan WAJIB dicatat di sini\n"
            "dan versi dinaikkan (`uv run tools/dev.py bump ...`).\n\n"
            f"## [0.1.0] - {date.today().isoformat()}\n"
            f"### Added\n- Proyek {display} dibuat dari starter PySide6.\n",
            encoding="utf-8",
        )

    print(f"OK: {old_id} -> {app_id} | '{old_display}' -> '{display}' | project '{slug}'")
    print("Langkah berikut: uv sync, ganti assets/icon.ico & icon.png, hapus app/features/demo bila tak perlu.")


# ============================ bump ============================
def _replace_version(path: Path, pattern: str, new: str) -> str:
    text = path.read_text(encoding="utf-8")
    m = re.search(pattern, text, re.M)
    if not m:
        sys.exit(f"Versi tidak ditemukan di {path}")
    path.write_text(text[: m.start()] + m.group(1) + new + m.group(3) + text[m.end():], encoding="utf-8")
    return m.group(2)


def cmd_bump(args) -> None:
    meta = ROOT / "app" / "meta.py"
    current = re.search(r'^APP_VERSION = "(\d+)\.(\d+)\.(\d+)"', meta.read_text(encoding="utf-8"), re.M)
    if not current:
        sys.exit("APP_VERSION tidak ditemukan / bukan format X.Y.Z")
    major, minor, patch = map(int, current.groups())

    if args.bump == "patch":
        new = f"{major}.{minor}.{patch + 1}"
    elif args.bump == "minor":
        new = f"{major}.{minor + 1}.0"
    elif args.bump == "major":
        new = f"{major + 1}.0.0"
    elif re.fullmatch(r"\d+\.\d+\.\d+", args.bump):
        new = args.bump
    else:
        sys.exit("Argumen harus patch | minor | major | X.Y.Z")

    old = _replace_version(meta, r'(^APP_VERSION = ")([^"]+)(")', new)
    _replace_version(ROOT / "pyproject.toml", r'(^version\s*=\s*")([^"]+)(")', new)

    changelog = ROOT / "CHANGELOG.md"
    note = args.message or "(isi catatan perubahan)"
    entry = f"## [{new}] - {date.today().isoformat()}\n### Changed\n- {note}\n\n"
    text = changelog.read_text(encoding="utf-8") if changelog.exists() else "# Changelog\n\n"
    idx = text.find("## [")
    text = text[:idx] + entry + text[idx:] if idx != -1 else text.rstrip() + "\n\n" + entry
    changelog.write_text(text, encoding="utf-8")

    print(f"Versi {old} -> {new}")
    if not args.message:
        print("Edit CHANGELOG.md: ganti placeholder & sesuaikan kategori (Added/Changed/Fixed).")


# ============================ icon ============================



ASSETS = ROOT / "assets"
SIZES = [16, 24, 32, 48, 64, 128, 256]
SS = 3  # supersampling per sumbu (anti-alias)

C1 = (61, 126, 255)   # gradient atas-kiri
C2 = (122, 77, 255)   # gradient bawah-kanan
WHITE = (255, 255, 255)


def sd_round_rect(x, y, cx, cy, hw, hh, r):
    qx = abs(x - cx) - (hw - r)
    qy = abs(y - cy) - (hh - r)
    ox, oy = max(qx, 0.0), max(qy, 0.0)
    return (ox * ox + oy * oy) ** 0.5 + min(max(qx, qy), 0.0) - r


def sample(u, v):
    """Return (r, g, b, a) float 0..1 di koordinat unit (u, v)."""
    # background rounded square + gradient
    if sd_round_rect(u, v, 0.5, 0.5, 0.47, 0.47, 0.22) > 0:
        return 0.0, 0.0, 0.0, 0.0
    t = (u + v) / 2
    r, g, b = (C1[i] + (C2[i] - C1[i]) * t for i in range(3))
    # jendela putih: outline + titlebar + divider sidebar
    wx, wy, hw, hh = 0.5, 0.52, 0.29, 0.24
    sd = sd_round_rect(u, v, wx, wy, hw, hh, 0.06)
    top, left = wy - hh, wx - hw
    white = False
    if -0.045 <= sd <= 0:
        white = True
    elif sd < -0.045:
        if v < top + 0.10:
            white = True
        elif abs(u - (left + 0.14)) < 0.018 and v > top + 0.10:
            white = True
    if white:
        r, g, b = WHITE
    return r, g, b, 1.0


def render(n):
    rows = []
    for py in range(n):
        row = bytearray([0])  # filter type 0
        for px in range(n):
            ar = ag = ab = aa = 0.0
            for sy in range(SS):
                for sx in range(SS):
                    r, g, b, a = sample((px + (sx + .5) / SS) / n, (py + (sy + .5) / SS) / n)
                    ar += r * a; ag += g * a; ab += b * a; aa += a
            cnt = SS * SS
            if aa > 0:
                row += bytes((round(ar / aa), round(ag / aa), round(ab / aa), round(255 * aa / cnt)))
            else:
                row += bytes(4)
        rows.append(bytes(row))
    return b"".join(rows)


def png_bytes(n):
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", n, n, 8, 6, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", zlib.compress(render(n), 9))
        + chunk(b"IEND", b"")
    )


def cmd_icon(_args=None) -> None:
    ASSETS.mkdir(exist_ok=True)
    images = {n: png_bytes(n) for n in SIZES}
    (ASSETS / "icon.png").write_bytes(images[256])

    header = struct.pack("<HHH", 0, 1, len(SIZES))
    offset = 6 + 16 * len(SIZES)
    entries, blobs = b"", b""
    for n in SIZES:
        data = images[n]
        entries += struct.pack("<BBBBHHII", n % 256, n % 256, 0, 0, 1, 32, len(data), offset)
        blobs += data
        offset += len(data)
    (ASSETS / "icon.ico").write_bytes(header + entries + blobs)
    print("OK:", ASSETS / "icon.ico", ASSETS / "icon.png")


# ============================ CLI ============================
def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    r = sub.add_parser("rename", help="ganti identitas aplikasi")
    r.add_argument("app_id", help="tanpa spasi, mis. MyApp (nama exe & prefix folder)")
    r.add_argument("display_name", nargs="?", help="nama tampilan (boleh spasi)")
    r.add_argument("--keep-history", action="store_true", help="jangan reset versi & CHANGELOG")
    r.set_defaults(func=cmd_rename)

    b = sub.add_parser("bump", help="naikkan versi")
    b.add_argument("bump", help="patch | minor | major | X.Y.Z")
    b.add_argument("-m", "--message", help="catatan perubahan untuk CHANGELOG")
    b.set_defaults(func=cmd_bump)

    i = sub.add_parser("icon", help="buat ikon default")
    i.set_defaults(func=cmd_icon)

    args = ap.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
