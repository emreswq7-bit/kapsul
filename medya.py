import asyncio
from datetime import datetime, timezone

from PySide6.QtCore import QThread, Signal

try:
    from winsdk.windows.media.control import (
        GlobalSystemMediaTransportControlsSessionManager as OturumYoneticisi,
        GlobalSystemMediaTransportControlsSessionPlaybackStatus as OynatmaDurumu,
    )
    from winsdk.windows.storage.streams import Buffer, DataReader, InputStreamOptions
except ImportError:
    from winrt.windows.media.control import (
        GlobalSystemMediaTransportControlsSessionManager as OturumYoneticisi,
        GlobalSystemMediaTransportControlsSessionPlaybackStatus as OynatmaDurumu,
    )
    from winrt.windows.storage.streams import Buffer, DataReader, InputStreamOptions


REKLAM_ADLARI = {"advertisement", "reklam", "spotify", "spotify free"}
REKLAM_SANATCILARI = {"spotify", "advertisement", "reklam"}


class MedyaIzleyici(QThread):
    guncellendi = Signal(object)

    def __init__(self, aralik=1.0):
        super().__init__()
        self.aralik = aralik
        self.calisiyor = True
        self.oturum = None
        self.dongu = None

    def run(self):
        try:
            asyncio.run(self._dongu_calistir())
        except Exception:
            self.guncellendi.emit({"var": False})

    async def _dongu_calistir(self):
        self.dongu = asyncio.get_running_loop()
        yonetici = await OturumYoneticisi.request_async()
        son_anahtar = None
        kapak_alindi = False
        deneme = 0

        while self.calisiyor:
            veri = {"var": False}
            try:
                oturum = yonetici.get_current_session()
                self.oturum = oturum
                if oturum is not None:
                    ozellik = await oturum.try_get_media_properties_async()
                    durum = oturum.get_playback_info().playback_status
                    oynuyor = durum == OynatmaDurumu.PLAYING
                    anahtar = f"{ozellik.title}|{ozellik.artist}|{ozellik.album_title}"

                    if anahtar != son_anahtar:
                        son_anahtar = anahtar
                        kapak_alindi = False
                        deneme = 0

                    kapak = None
                    if not kapak_alindi and deneme < 6:
                        deneme += 1
                        kapak = await self._kapak_oku(ozellik)
                        kapak_alindi = kapak is not None

                    pozisyon, sure = self._zaman(oturum, oynuyor)
                    baslik = ozellik.title or ""
                    sanatci = ozellik.artist or ""
                    reklam = self._reklam_mi(oturum, baslik, sanatci)
                    veri = {
                        "var": True,
                        "anahtar": anahtar + ("|reklam" if reklam else ""),
                        "reklam": reklam,
                        "baslik": baslik,
                        "sanatci": sanatci,
                        "oynuyor": oynuyor,
                        "pozisyon": pozisyon,
                        "sure": sure,
                        "kapak": kapak,
                    }
                else:
                    son_anahtar = None
            except Exception:
                veri = {"var": False}

            self.guncellendi.emit(veri)
            await asyncio.sleep(self.aralik)

    def _reklam_mi(self, oturum, baslik, sanatci):
        """Spotify reklamları genelde 'Advertisement' / 'Spotify' gibi başlıkla gelir."""
        try:
            kaynak = (oturum.source_app_user_model_id or "").lower()
        except Exception:
            return False
        if "spotify" not in kaynak:
            return False
        return (baslik.strip().lower() in REKLAM_ADLARI
                or sanatci.strip().lower() in REKLAM_SANATCILARI)

    async def _kapak_oku(self, ozellik):
        try:
            referans = ozellik.thumbnail
            if referans is None:
                return None
            akim = await referans.open_read_async()
            tampon = Buffer(3_000_000)
            await akim.read_async(tampon, tampon.capacity, InputStreamOptions.READ_AHEAD)
            okuyucu = DataReader.from_buffer(tampon)
            ham = bytearray(okuyucu.unconsumed_buffer_length)
            okuyucu.read_bytes(ham)
            return bytes(ham) if ham else None
        except Exception:
            return None

    def _zaman(self, oturum, oynuyor):
        try:
            zaman = oturum.get_timeline_properties()
            sure = (zaman.end_time - zaman.start_time).total_seconds()
            pozisyon = zaman.position.total_seconds()
            if oynuyor:
                son = zaman.last_updated_time
                if son.tzinfo is None:
                    son = son.replace(tzinfo=timezone.utc)
                gecen = (datetime.now(timezone.utc) - son).total_seconds()
                if 0 <= gecen < 36000:
                    pozisyon += gecen
            if sure <= 0:
                return None, None
            return max(0.0, min(pozisyon, sure)), sure
        except Exception:
            return None, None

    def komut(self, ad, deger=None):
        oturum, dongu = self.oturum, self.dongu
        if oturum is None or dongu is None:
            return

        async def calistir():
            try:
                if ad == "oynat":
                    await oturum.try_toggle_play_pause_async()
                elif ad == "ileri":
                    await oturum.try_skip_next_async()
                elif ad == "geri":
                    await oturum.try_skip_previous_async()
                elif ad == "konum" and deger is not None:
                    await oturum.try_change_playback_position_async(int(deger * 10_000_000))
            except Exception:
                pass

        asyncio.run_coroutine_threadsafe(calistir(), dongu)

    def durdur(self):
        self.calisiyor = False
        self.wait(3000)
