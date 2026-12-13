import psutil


class SistemIzleyici:
    def __init__(self):
        psutil.cpu_percent(interval=None)  # ilk ölçümü başlat

    def oku(self, cpu=True, ram=True):
        veri = {}
        if cpu:
            veri["cpu"] = psutil.cpu_percent(interval=None)
        if ram:
            veri["ram"] = psutil.virtual_memory().percent
        return veri
