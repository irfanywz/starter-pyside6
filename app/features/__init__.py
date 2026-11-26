"""REGISTRY FITUR. Satu folder = satu fitur.

Menambah fitur : buat folder app/features/<nama>/ (lihat home/ sebagai contoh), lalu tambahkan
                 `from . import <nama>` dan `<nama>.feature` di FEATURES.
Menghapus fitur: hapus foldernya dan barisnya di sini.
Urutan FEATURES = urutan di sidebar (Feature.bottom=True -> grup bawah).

Aturan: fitur boleh memakai app.core, app.ui, dan app.meta; fitur TIDAK boleh mengimpor fitur lain.
"""

from . import about, demo, home, settings

FEATURES = [
    home.feature,
    demo.feature,  # contoh toast/worker/dialog/error; hapus folder demo/ untuk membuangnya
    settings.feature,
    about.feature,
]
