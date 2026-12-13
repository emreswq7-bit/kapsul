import json
import os

KLASOR = os.path.dirname(os.path.abspath(__file__))
AYAR_DOSYASI = os.path.join(KLASOR, "ayarlar.json")

VARSAYILAN = {
    "konum_x": None,            # kapsülün merkezi (None = ekranın üst ortası)
    "konum_y": None,
    "yenileme_saniyesi": 2,
    "cpu_goster": True,
    "ram_goster": True,
    "muzik_goster": True,
    "animasyon_goster": True,   # şarkı başlayınca çıkan küçük bildirim
    "otomatik_baslat": True,    # Windows açılınca kendiliğinden başla
    "oyun_modu": "gizle",       # tam ekran uygulamada: gizle | yoksay | kapali
    # renkler
    "kapsul_rengi": "#0a0a0c",  # küçük kapsül ve şarkı bildirimi
    "kapak_rengi": True,        # panel arka planı albüm kapağından renk alsın
    "panel_rengi": "#1c1c24",   # kapaktan renk alma kapalıyken panel rengi
    "ayar_rengi": "#151518",    # ayarlar penceresi
    # küçük animasyonlar
    "anim_yayli": True,         # panel açılırken hafif zıplama
    "anim_kapak": True,         # kapak ve arka plan rengi yumuşak geçiş
    "anim_ekolayzir": True,     # çalarken kapakta küçük çubuklar
    "anim_dugme": True,         # düğmelere basınca küçük efekt
}


def yukle():
    ayar = dict(VARSAYILAN)
    try:
        with open(AYAR_DOSYASI, encoding="utf-8") as f:
            kayitli = json.load(f)
        for anahtar in VARSAYILAN:
            if anahtar in kayitli:
                ayar[anahtar] = kayitli[anahtar]
    except (FileNotFoundError, json.JSONDecodeError):
        pass
    return ayar


def kaydet(ayar):
    with open(AYAR_DOSYASI, "w", encoding="utf-8") as f:
        json.dump(ayar, f, ensure_ascii=False, indent=2)
