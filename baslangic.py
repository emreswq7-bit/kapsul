import os
import sys

try:
    import winreg
except ImportError:  # Windows dışında (test ortamı)
    winreg = None

RUN_ANAHTARI = r"Software\Microsoft\Windows\CurrentVersion\Run"
AD = "Kapsul"


def _komut():
    exe = sys.executable
    pyw = os.path.join(os.path.dirname(exe), "pythonw.exe")  # konsolsuz Python
    if not os.path.exists(pyw):
        pyw = exe
    main = os.path.join(os.path.dirname(os.path.abspath(__file__)), "main.py")
    return f'"{pyw}" "{main}"'


def ayarla(acik):
    """Windows açılışında otomatik başlamayı açar veya kapatır."""
    if winreg is None:
        return
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_ANAHTARI, 0, winreg.KEY_SET_VALUE) as k:
            if acik:
                winreg.SetValueEx(k, AD, 0, winreg.REG_SZ, _komut())
            else:
                try:
                    winreg.DeleteValue(k, AD)
                except FileNotFoundError:
                    pass
    except OSError:
        pass


def _kisayol_hedefi(yol):
    """Bir .lnk kısayolunun hedefini ve argümanlarını okur (PowerShell ile)."""
    import subprocess
    komut = (
        "$s=(New-Object -ComObject WScript.Shell).CreateShortcut('{}'); "
        "$s.TargetPath + ' ' + $s.Arguments + ' ' + $s.WorkingDirectory"
    ).format(yol.replace("'", "''"))
    try:
        cikti = subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command", komut],
            capture_output=True, text=True, timeout=15, creationflags=0x08000000,
        )
        return cikti.stdout
    except Exception:
        return ""


def _bizim_mi(yol, uygulama_klasoru):
    ad = os.path.basename(yol).lower()
    uzanti = os.path.splitext(yol)[1].lower()
    metin = ""
    if uzanti == ".lnk":
        metin = _kisayol_hedefi(yol)
    elif uzanti in (".vbs", ".bat", ".cmd", ".py", ".pyw", ".ps1"):
        try:
            with open(yol, encoding="utf-8", errors="ignore") as f:
                metin = f.read()
        except OSError:
            return False
    metin = metin.lower()
    return ("kapsul" in ad or uygulama_klasoru in metin
            or "kapsul" in metin or "baslat.vbs" in metin)


def tum_kayitlari_sil():
    """Silme modu: Windows açılışındaki tüm Kapsul başlatma kayıtlarını kaldırır."""
    ayarla(False)  # kayıt defteri (Run) girdisi
    appdata = os.environ.get("APPDATA")
    if not appdata:
        return
    klasor = os.path.join(appdata, r"Microsoft\Windows\Start Menu\Programs\Startup")
    if not os.path.isdir(klasor):
        return
    uygulama = os.path.dirname(os.path.abspath(__file__)).lower()
    for ad in os.listdir(klasor):
        yol = os.path.join(klasor, ad)
        if os.path.isfile(yol) and _bizim_mi(yol, uygulama):
            try:
                os.remove(yol)
            except OSError:
                pass
