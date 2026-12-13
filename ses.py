class SesKontrol:
    """Windows ana ses seviyesini okur ve ayarlar. pycaw yoksa sessizce devre dışı kalır."""

    def __init__(self):
        self.ses = None
        try:
            from ctypes import POINTER, cast

            from comtypes import CLSCTX_ALL
            from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume

            cihaz = AudioUtilities.GetSpeakers()
            if hasattr(cihaz, "EndpointVolume"):
                self.ses = cihaz.EndpointVolume
            else:
                arayuz = cihaz.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
                self.ses = cast(arayuz, POINTER(IAudioEndpointVolume))
        except Exception:
            self.ses = None

    @property
    def kullanilabilir(self):
        return self.ses is not None

    def oku(self):
        try:
            return round(self.ses.GetMasterVolumeLevelScalar() * 100)
        except Exception:
            return None

    def ayarla(self, yuzde):
        try:
            self.ses.SetMasterVolumeLevelScalar(max(0, min(100, yuzde)) / 100, None)
        except Exception:
            pass
