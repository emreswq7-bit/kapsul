"""Windows'a özel küçük yardımcılar: tam ekran algılama, fare durumu, tıklama geçirgenliği."""
import ctypes
import sys
from ctypes import wintypes

WINDOWS = sys.platform == "win32"

# Masaüstü ve görev çubuğu gibi sistem pencereleri tam ekran sayılmaz
YOKSAY = {
    "Progman", "WorkerW", "Shell_TrayWnd", "Shell_SecondaryTrayWnd",
    "XamlExplorerHostIslandWindow", "MultitaskingViewFrame", "ForegroundStaging",
    "Windows.UI.Core.CoreWindow",
}

if WINDOWS:
    class MONITORINFO(ctypes.Structure):
        _fields_ = [
            ("cbSize", wintypes.DWORD),
            ("rcMonitor", wintypes.RECT),
            ("rcWork", wintypes.RECT),
            ("dwFlags", wintypes.DWORD),
        ]

    user32 = ctypes.windll.user32
    user32.GetForegroundWindow.restype = wintypes.HWND
    user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
    user32.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    user32.MonitorFromWindow.argtypes = [wintypes.HWND, wintypes.DWORD]
    user32.MonitorFromWindow.restype = ctypes.c_void_p
    user32.GetMonitorInfoW.argtypes = [ctypes.c_void_p, ctypes.POINTER(MONITORINFO)]
    user32.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
    user32.GetWindowLongW.restype = ctypes.c_long
    user32.SetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_long]
    user32.SetWindowLongW.restype = ctypes.c_long
    user32.GetAsyncKeyState.argtypes = [ctypes.c_int]
    user32.GetAsyncKeyState.restype = ctypes.c_short


def fare_basili():
    """Sol veya sağ fare tuşu şu an basılı mı?"""
    if not WINDOWS:
        return False
    return bool((user32.GetAsyncKeyState(0x01) | user32.GetAsyncKeyState(0x02)) & 0x8000)


def tam_ekran_uygulamasi_var(kendi_hwnd=0):
    """Öndeki pencere bir monitörün tamamını kaplıyorsa (oyun, tam ekran video) True."""
    if not WINDOWS:
        return False
    try:
        hwnd = user32.GetForegroundWindow()
        if not hwnd or hwnd == kendi_hwnd:
            return False
        sinif = ctypes.create_unicode_buffer(64)
        user32.GetClassNameW(hwnd, sinif, 64)
        if sinif.value in YOKSAY:
            return False
        r = wintypes.RECT()
        user32.GetWindowRect(hwnd, ctypes.byref(r))
        monitor = user32.MonitorFromWindow(hwnd, 2)  # en yakın monitör
        bilgi = MONITORINFO()
        bilgi.cbSize = ctypes.sizeof(MONITORINFO)
        if not user32.GetMonitorInfoW(monitor, ctypes.byref(bilgi)):
            return False
        m = bilgi.rcMonitor
        return r.left <= m.left and r.top <= m.top and r.right >= m.right and r.bottom >= m.bottom
    except Exception:
        return False


def tiklama_gecirgen_yap(hwnd, acik):
    """Pencere görünür kalır ama tıklamalar altındaki uygulamaya geçer."""
    if not WINDOWS:
        return
    try:
        GWL_EXSTYLE = -20
        stil = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
        if acik:
            stil |= 0x20 | 0x80000       # WS_EX_TRANSPARENT | WS_EX_LAYERED
        else:
            stil &= ~0x20
        user32.SetWindowLongW(hwnd, GWL_EXSTYLE, stil)
    except Exception:
        pass
