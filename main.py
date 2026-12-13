import os
import sys

KLASOR = os.path.dirname(os.path.abspath(__file__))


def _log_hazirla():
    """pythonw ile (konsolsuz) çalışırken hatalar kapsul.log dosyasına yazılır."""
    if sys.stdout is not None and sys.stderr is not None:
        return
    yol = os.path.join(KLASOR, "kapsul.log")
    try:
        mod = "w" if os.path.exists(yol) and os.path.getsize(yol) > 200_000 else "a"
        log = open(yol, mod, encoding="utf-8", buffering=1)
    except OSError:
        log = open(os.devnull, "w")
    if sys.stdout is None:
        sys.stdout = log
    if sys.stderr is None:
        sys.stderr = log


_log_hazirla()

import math
import time

from PySide6.QtCore import (
    Qt, QTimer, QPropertyAnimation, QEasingCurve, QRect, QRectF, QPoint, QPointF,
    Signal, QVariantAnimation,
    QCoreApplication, QEvent,
)
from PySide6.QtGui import (
    QPainter, QColor, QPixmap, QPainterPath, QLinearGradient, QFont, QPen, QPolygonF,
    QTransform, QCursor, QIcon, QConicalGradient,
)
from PySide6.QtWidgets import (
    QApplication, QWidget, QLabel, QVBoxLayout, QHBoxLayout, QBoxLayout, QLayout, QAbstractButton,
    QFrame, QMenu, QDialog, QComboBox,
    QSlider, QPushButton, QTabWidget, QScrollArea, QMessageBox, QSystemTrayIcon,
    QColorDialog,
)
from PySide6.QtNetwork import QLocalServer, QLocalSocket

import baslangic
import config
import pencere_araclari as pa
from monitor import SistemIzleyici
from medya import MedyaIzleyici
from ses import SesKontrol

KOMPAKT_YATAY = (76, 30)   # kapalı kapsül (düz siyah)
KOMPAKT_DIKEY = (30, 76)   # yan kenara yapışınca
TOAST = (290, 54)          # şarkı başlayınca çıkan küçük bildirim
YAN_GENISLIK = 260         # yan kenardayken açılan dar ve uzun panel
TAM_GENISLIK = 400         # tıklayınca açılan büyük panel
KENAR_BOSLUK = 8           # ekran kenarına uzaklık
YAPISMA = 40               # kenara bu kadar yaklaşınca yapışır

STIL = """
QSlider::groove:horizontal { height: 4px; background: rgba(255,255,255,45); border-radius: 2px; }
QSlider::sub-page:horizontal { background: rgba(255,255,255,230); border-radius: 2px; }
QSlider::handle:horizontal { background: #ffffff; width: 12px; height: 12px; margin: -4px 0; border-radius: 6px; }
QSlider::sub-page:horizontal:disabled { background: rgba(255,255,255,45); }
QSlider::handle:horizontal:disabled { background: transparent; }
QMenu { background-color: #1c1c1f; color: #f5f5f7; border: 1px solid #2c2c30; padding: 4px; font-family: 'Segoe UI'; font-size: 12px; }
QMenu::item { padding: 6px 22px; border-radius: 6px; }
QMenu::item:selected { background-color: #2f2f35; }
"""


# ---------------------------------------------------------------- yardımcılar
def sure_yaz(sn):
    if sn is None:
        return "--:--"
    sn = int(sn)
    return f"{sn // 60}:{sn % 60:02d}"


def etiket(metin="", boyut=12, kalin=False, renk="#f5f5f7"):
    yazi = QLabel(metin)
    font = QFont("Segoe UI")
    font.setPixelSize(boyut)
    font.setBold(kalin)
    yazi.setFont(font)
    yazi.setStyleSheet(f"color: {renk}; background: transparent;")
    return yazi


def yuvarlak_kapak(pix, boyut, yaricap):
    """Resmi kareye kırpar ve köşelerini yuvarlar. Resim yoksa düz bir yer tutucu çizer."""
    hedef = QPixmap(boyut, boyut)
    hedef.fill(Qt.transparent)
    p = QPainter(hedef)
    p.setRenderHint(QPainter.Antialiasing)
    p.setRenderHint(QPainter.SmoothPixmapTransform)
    yol = QPainterPath()
    yol.addRoundedRect(QRectF(0, 0, boyut, boyut), yaricap, yaricap)
    p.setClipPath(yol)
    if pix is None or pix.isNull():
        degrade = QLinearGradient(0, 0, boyut, boyut)
        degrade.setColorAt(0, QColor("#3a3a40"))
        degrade.setColorAt(1, QColor("#1c1c20"))
        p.fillRect(0, 0, boyut, boyut, degrade)
    else:
        olcekli = pix.scaled(boyut, boyut, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
        p.drawPixmap(-(olcekli.width() - boyut) // 2, -(olcekli.height() - boyut) // 2, olcekli)
    p.end()
    return hedef


def baskin_renk(pix):
    """Kapaktan koyu bir ton çıkarır; panel arka planı buna göre renklenir."""
    if pix is None or pix.isNull():
        return None
    ort = pix.toImage().scaled(1, 1, Qt.IgnoreAspectRatio, Qt.SmoothTransformation).pixelColor(0, 0)
    ton = max(ort.hue(), 0)
    return QColor.fromHsv(ton, min(ort.saturation(), 200), 78)


def karistir(a, b, t):
    return QColor(
        int(a.red() + (b.red() - a.red()) * t),
        int(a.green() + (b.green() - a.green()) * t),
        int(a.blue() + (b.blue() - a.blue()) * t),
    )


def koyu_tut(renk, sinir=0.5):
    """Beyaz yazı okunsun diye çok açık renkleri biraz koyulaştırır."""
    c = QColor(renk)
    if not c.isValid():
        return QColor("#0a0a0c")
    if c.lightnessF() > sinir:
        c = QColor.fromHslF(max(c.hslHueF(), 0.0), c.hslSaturationF(), sinir)
    return c


# ---------------------------------------------------------------- özel bileşenler
class IkonDugme(QAbstractButton):
    """Emoji yerine kendi çizdiğimiz temiz simgeler."""

    animasyon_acik = True   # ayarlardan "Düğme efekti"

    def __init__(self, tur, boyut, parent=None):
        super().__init__(parent)
        self.tur = tur
        self._uzerinde = False
        self._olcek = 1.0
        self._pop = QVariantAnimation(self)
        self._pop.valueChanged.connect(self._olcek_ayarla)
        self.setFixedSize(boyut, boyut)
        self.setCursor(Qt.ArrowCursor if tur == "ses" else Qt.PointingHandCursor)

    def tur_ayarla(self, tur):
        if tur != self.tur:
            self.tur = tur
            self.update()

    def enterEvent(self, e):
        self._uzerinde = True
        self.update()
        super().enterEvent(e)

    def leaveEvent(self, e):
        self._uzerinde = False
        self.update()
        super().leaveEvent(e)

    def _olcek_ayarla(self, deger):
        self._olcek = float(deger)
        self.update()

    def _pop_baslat(self, hedef, ms, egri):
        self._pop.stop()
        self._pop.setStartValue(self._olcek)
        self._pop.setEndValue(hedef)
        self._pop.setDuration(ms)
        self._pop.setEasingCurve(egri)
        self._pop.start()

    def mousePressEvent(self, e):
        if IkonDugme.animasyon_acik and self.tur != "ses":
            self._pop_baslat(0.86, 70, QEasingCurve.OutCubic)
        super().mousePressEvent(e)

    def mouseReleaseEvent(self, e):
        # tıklama işleyicisi pencere açabilir; o yüzden animasyonu önce başlatıyoruz
        if IkonDugme.animasyon_acik and self.tur != "ses":
            self._pop_baslat(1.0, 200, QEasingCurve.OutBack)
        super().mouseReleaseEvent(e)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        cx, cy = w / 2, h / 2
        s = min(w, h) * 0.26
        if self._olcek != 1.0:
            p.translate(cx, cy)
            p.scale(self._olcek, self._olcek)
            p.translate(-cx, -cy)
        beyaz = QColor(255, 255, 255, 255 if self._uzerinde else 215)

        if self.tur in ("oynat", "duraklat"):
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(255, 255, 255, 255 if self._uzerinde else 240))
            p.drawEllipse(QRectF(1, 1, w - 2, h - 2))
            p.setBrush(QColor(14, 14, 16))
            if self.tur == "oynat":
                p.drawPolygon(QPolygonF([
                    QPointF(cx - s * 0.6, cy - s * 1.05),
                    QPointF(cx - s * 0.6, cy + s * 1.05),
                    QPointF(cx + s * 1.0, cy),
                ]))
            else:
                p.drawRoundedRect(QRectF(cx - s * 0.85, cy - s, s * 0.6, s * 2), 1.5, 1.5)
                p.drawRoundedRect(QRectF(cx + s * 0.25, cy - s, s * 0.6, s * 2), 1.5, 1.5)

        elif self.tur == "sonraki":
            p.setPen(Qt.NoPen)
            p.setBrush(beyaz)
            p.drawPolygon(QPolygonF([
                QPointF(cx - s, cy - s), QPointF(cx - s, cy + s), QPointF(cx + s * 0.7, cy),
            ]))
            p.drawRoundedRect(QRectF(cx + s * 0.8, cy - s, s * 0.35, s * 2), 1.5, 1.5)

        elif self.tur == "onceki":
            p.setPen(Qt.NoPen)
            p.setBrush(beyaz)
            p.drawPolygon(QPolygonF([
                QPointF(cx + s, cy - s), QPointF(cx + s, cy + s), QPointF(cx - s * 0.7, cy),
            ]))
            p.drawRoundedRect(QRectF(cx - s * 1.15, cy - s, s * 0.35, s * 2), 1.5, 1.5)

        elif self.tur == "kapat":
            p.setPen(QPen(beyaz, 2.2, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            p.setBrush(Qt.NoBrush)
            p.drawPolyline(QPolygonF([
                QPointF(cx - s, cy + s * 0.4), QPointF(cx, cy - s * 0.6), QPointF(cx + s, cy + s * 0.4),
            ]))

        elif self.tur == "ayar":
            govde = QPainterPath()
            govde.setFillRule(Qt.WindingFill)
            govde.addEllipse(QPointF(cx, cy), s * 1.05, s * 1.05)
            for i in range(8):
                d = QTransform()
                d.translate(cx, cy)
                d.rotate(i * 45)
                di = QPainterPath()
                di.addRoundedRect(QRectF(-s * 0.3, -s * 1.6, s * 0.6, s * 0.8), 1, 1)
                govde.addPath(d.map(di))
            delik = QPainterPath()
            delik.addEllipse(QPointF(cx, cy), s * 0.45, s * 0.45)
            p.setPen(Qt.NoPen)
            p.setBrush(beyaz)
            p.drawPath(govde.subtracted(delik))

        elif self.tur == "ses":
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(255, 255, 255, 190))
            yol = QPainterPath()
            yol.moveTo(cx - 8, cy - 3)
            yol.lineTo(cx - 4.5, cy - 3)
            yol.lineTo(cx, cy - 7)
            yol.lineTo(cx, cy + 7)
            yol.lineTo(cx - 4.5, cy + 3)
            yol.lineTo(cx - 8, cy + 3)
            yol.closeSubpath()
            p.drawPath(yol)
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(QColor(255, 255, 255, 190), 1.6, Qt.SolidLine, Qt.RoundCap))
            p.drawArc(QRectF(cx - 4, cy - 4.5, 9, 9), -50 * 16, 100 * 16)
            p.drawArc(QRectF(cx - 6.5, cy - 7.5, 15, 15), -50 * 16, 100 * 16)


class EkolayzirCubuklari(QWidget):
    """Müzik çalarken oynayan minik çubuklar (ilerleme satırında ve şarkı bildiriminde)."""

    def __init__(self):
        super().__init__()
        self.setFixedSize(18, 16)
        self.caliyor = False
        self.etkin = True
        self._faz = 0.0
        self._zaman = QTimer(self)
        self._zaman.timeout.connect(self._adim)

    def durum_ayarla(self, caliyor, etkin):
        self.caliyor = caliyor
        self.etkin = etkin
        self.setVisible(etkin)   # kapalıyken yer de kaplamasın
        self._durum()

    def _durum(self):
        aktif = self.etkin and self.caliyor and self.isVisible()
        if aktif and not self._zaman.isActive():
            self._zaman.start(80)
        elif not aktif and self._zaman.isActive():
            self._zaman.stop()
        self.update()

    def showEvent(self, e):
        self._durum()
        super().showEvent(e)

    def hideEvent(self, e):
        self._durum()
        super().hideEvent(e)

    def _adim(self):
        self._faz += 0.45
        self.update()

    def paintEvent(self, e):
        if not self.etkin:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(255, 255, 255, 225))
        for i in range(3):
            yuk = 4 + 10 * (0.5 + 0.5 * math.sin(self._faz + i * 1.9)) if self.caliyor else 4
            p.drawRoundedRect(QRectF(2 + i * 6, 15 - yuk, 4, yuk), 2, 2)


class KapakEtiketi(QWidget):
    """Albüm kapağı: değişirken yumuşakça geçer, çalarken küçük ekolayzır çubukları gösterebilir."""

    def __init__(self, boyut, yaricap):
        super().__init__()
        self.boyut = boyut
        self.yaricap = yaricap
        self._pix = None
        self.setFixedSize(boyut, boyut)
        self._yeni = yuvarlak_kapak(None, boyut, yaricap)
        self._eski = None
        self._oran = 1.0
        self.ekolayzir = False
        self.caliyor = False
        self.eslikciler = []
        self._faz = 0.0

        self._gecis = QVariantAnimation(self)
        self._gecis.setDuration(300)
        self._gecis.setStartValue(0.0)
        self._gecis.setEndValue(1.0)
        self._gecis.valueChanged.connect(self._oran_ayarla)
        self._gecis.finished.connect(self._gecis_bitti)

        self._eq = QTimer(self)
        self._eq.timeout.connect(self._eq_adim)

    def kapak_ayarla(self, pix, animasyonlu):
        self._pix = pix
        yeni = yuvarlak_kapak(pix, self.boyut, self.yaricap)
        self._gecis.stop()
        if animasyonlu and self.isVisible():
            self._eski = self._yeni
            self._yeni = yeni
            self._oran = 0.0
            self._gecis.start()
        else:
            self._eski = None
            self._yeni = yeni
            self._oran = 1.0
        self.update()

    def boyut_ayarla(self, boyut, yaricap):
        """Panel yana geçince kapak büyür, normale dönünce küçülür."""
        if boyut == self.boyut and yaricap == self.yaricap:
            return
        self.boyut = boyut
        self.yaricap = yaricap
        self._gecis.stop()
        self._eski = None
        self._oran = 1.0
        self._yeni = yuvarlak_kapak(self._pix, boyut, yaricap)
        self.setFixedSize(boyut, boyut)
        self._eq_durum()
        self.update()

    def _oran_ayarla(self, deger):
        self._oran = float(deger)
        self.update()

    def _gecis_bitti(self):
        self._eski = None
        self._oran = 1.0
        self.update()

    def durum_ayarla(self, caliyor, ekolayzir):
        # Çubuklar artık kapağın üstünde değil; ilerleme satırındaki ve bildirimdeki çubuklara iletilir
        for c in self.eslikciler:
            c.durum_ayarla(caliyor, ekolayzir)

    def _eq_durum(self):
        # Çubuklar sadece görünürken ve müzik çalarken hareket eder; aksi halde zamanlayıcı durur.
        aktif = self.ekolayzir and self.caliyor and self.isVisible() and self.boyut >= 80
        if aktif and not self._eq.isActive():
            self._eq.start(80)
        elif not aktif and self._eq.isActive():
            self._eq.stop()
            self.update()

    def showEvent(self, e):
        self._eq_durum()
        super().showEvent(e)

    def hideEvent(self, e):
        self._eq_durum()
        super().hideEvent(e)

    def _eq_adim(self):
        self._faz += 0.45
        self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        if self._eski is not None:
            p.drawPixmap(0, 0, self._eski)
        p.setOpacity(self._oran)
        p.drawPixmap(0, 0, self._yeni)
        p.setOpacity(1.0)
        if self.ekolayzir and self.caliyor and self.boyut >= 80:
            kutu = QRectF(8, self.boyut - 26, 30, 18)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(0, 0, 0, 150))
            p.drawRoundedRect(kutu, 9, 9)
            p.setBrush(QColor(255, 255, 255, 235))
            for i in range(3):
                yuk = 3 + 8 * (0.5 + 0.5 * math.sin(self._faz + i * 1.9))
                p.drawRoundedRect(QRectF(kutu.left() + 7 + i * 7, kutu.bottom() - 4 - yuk, 4, yuk), 1.5, 1.5)


class HizliSlider(QSlider):
    """Çubuğun neresine tıklanırsa oraya atlar."""

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton and self.maximum() > self.minimum():
            oran = min(1.0, max(0.0, e.position().x() / max(1, self.width())))
            self.setValue(self.minimum() + round((self.maximum() - self.minimum()) * oran))
        super().mousePressEvent(e)


# ---------------------------------------------------------------- ayar penceresi
AYAR_STIL = """
QDialog { background-color: @BG@; }
QLabel { color: #f2f2f5; font-family: 'Segoe UI'; font-size: 13px; background: transparent; }
QLabel#baslik { font-size: 20px; font-weight: 600; }
QLabel#aciklama { color: @YAZI2@; font-size: 11px; }
QLabel#bolum { color: @YAZI2@; font-size: 11px; font-weight: 600; padding-top: 16px; padding-bottom: 2px; }
QTabWidget::pane { border: none; }
QTabWidget::tab-bar { alignment: left; }
QTabBar { qproperty-drawBase: 0; }
QTabBar::tab { background: @SEKME@; color: #b4b4ba; padding: 8px 22px; border-radius: 10px; margin-right: 8px; font-family: 'Segoe UI'; font-size: 13px; }
QTabBar::tab:selected { background: @SEKME_S@; color: #ffffff; }
QTabBar::tab:hover:!selected { background: @SEKME_H@; }
QPushButton { background: @KONTROL@; color: #f2f2f5; border: none; border-radius: 8px; padding: 8px 16px; font-family: 'Segoe UI'; font-size: 12px; }
QPushButton:hover { background: @KONTROL_H@; }
QPushButton:disabled { color: #6c6c70; }
QPushButton#birincil { background: #0a84ff; color: #ffffff; }
QPushButton#birincil:hover { background: #2b95ff; }
QPushButton#tehlike { background: #4a1f22; color: #ff6b6b; }
QPushButton#tehlike:hover { background: #5e2629; }
QComboBox { background: @KONTROL@; color: #f2f2f5; border: none; border-radius: 8px; padding: 6px 10px; font-family: 'Segoe UI'; font-size: 12px; }
QComboBox::drop-down { border: none; width: 18px; }
QComboBox QAbstractItemView { background: @KONTROL@; color: #f2f2f5; selection-background-color: @SEKME_S@; border: none; outline: none; }
QScrollBar:vertical { background: transparent; width: 8px; margin: 2px; }
QScrollBar::handle:vertical { background: @SEKME_S@; border-radius: 3px; min-height: 24px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QMessageBox { background-color: @BG@; }
"""


def ayar_stili(taban):
    """Ayar penceresinin tüm tonlarını seçilen taban renkten türetir."""
    beyaz = QColor(255, 255, 255)

    def ton(t):
        return karistir(taban, beyaz, t).name()

    degerler = {
        "@BG@": taban.name(), "@KONTROL@": ton(0.12), "@KONTROL_H@": ton(0.19),
        "@SEKME@": ton(0.08), "@SEKME_S@": ton(0.20), "@SEKME_H@": ton(0.13), "@YAZI2@": ton(0.55),
    }
    metin = AYAR_STIL
    for anahtar, deger in degerler.items():
        metin = metin.replace(anahtar, deger)
    return metin


class Anahtar(QAbstractButton):
    """Aç/kapa düğmesi (switch)."""

    def __init__(self, acik=False):
        super().__init__()
        self.setCheckable(True)
        self.setChecked(acik)
        self.setFixedSize(44, 26)
        self.setCursor(Qt.PointingHandCursor)
        self.kapali_renk = QColor("#48484d")

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#30d158") if self.isChecked() else self.kapali_renk)
        p.drawRoundedRect(QRectF(self.rect()), 13, 13)
        p.setBrush(QColor("#ffffff"))
        x = self.width() - 23 if self.isChecked() else 3
        p.drawEllipse(QRectF(x, 3, 20, 20))


def satir(baslik, aciklama, kontrol):
    """Ayar satırı: solda başlık ve açıklama, sağda kontrol. Yeni özellik eklemek için bunu kullan."""
    kap = QWidget()
    h = QHBoxLayout(kap)
    h.setContentsMargins(0, 8, 0, 8)
    h.setSpacing(14)
    sol = QVBoxLayout()
    sol.setSpacing(2)
    sol.addWidget(QLabel(baslik))
    if aciklama:
        a = QLabel(aciklama)
        a.setObjectName("aciklama")
        a.setWordWrap(True)
        sol.addWidget(a)
    h.addLayout(sol, 1)
    h.addWidget(kontrol, 0, Qt.AlignVCenter)
    return kap


def bolum(metin):
    yazi = QLabel(metin)
    yazi.setObjectName("bolum")
    return yazi


class RenkDugme(QAbstractButton):
    """Tek bir renk yuvarlağı. 'ozel' olanı gökkuşağı gösterir ve renk seçici açar."""

    def __init__(self, renk, ozel=False):
        super().__init__()
        self.renk = QColor(renk)
        self.ozel = ozel
        self.secili = False
        self.setFixedSize(26, 26)
        self.setCursor(Qt.PointingHandCursor)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setOpacity(1.0 if self.isEnabled() else 0.35)
        if self.ozel and not self.secili:
            gk = QConicalGradient(13, 13, 0)
            renkler = ("#ff453a", "#ff9f0a", "#ffd60a", "#30d158", "#64d2ff", "#0a84ff", "#bf5af2", "#ff453a")
            for i, c in enumerate(renkler):
                gk.setColorAt(i / 7, QColor(c))
            p.setBrush(gk)
        else:
            p.setBrush(self.renk)
        p.setPen(QPen(QColor(255, 255, 255, 40), 1))
        p.drawEllipse(QRectF(4, 4, 18, 18))
        if self.secili:
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(QColor(255, 255, 255), 2))
            p.drawEllipse(QRectF(1.5, 1.5, 23, 23))


class RenkSecici(QWidget):
    """Hazır renkler ve 'özel renk' yuvarlağı. Çok açık renkleri yazı okunsun diye koyulaştırır."""
    degisti = Signal(str)

    def __init__(self, renk, hazir):
        super().__init__()
        self.renk = koyu_tut(renk).name()
        h = QHBoxLayout(self)
        h.setContentsMargins(0, 2, 0, 6)
        h.setSpacing(6)
        self._hazir = []
        for r in hazir:
            d = RenkDugme(r)
            d.clicked.connect(lambda _=False, r=r: self.ayarla(r))
            h.addWidget(d)
            self._hazir.append(d)
        self._ozel = RenkDugme(self.renk, ozel=True)
        self._ozel.clicked.connect(self._ozel_sec)
        h.addWidget(self._ozel)
        h.addStretch()
        self._yenile()

    def ayarla(self, renk):
        self.renk = koyu_tut(renk).name()
        self._yenile()
        self.degisti.emit(self.renk)

    def _yenile(self):
        eslesen = False
        for d in self._hazir:
            d.secili = d.renk.name() == self.renk
            eslesen = eslesen or d.secili
            d.update()
        self._ozel.renk = QColor(self.renk)
        self._ozel.secili = not eslesen
        self._ozel.update()

    def _ozel_sec(self):
        c = QColorDialog.getColor(QColor(self.renk), self, "Renk seç")
        if c.isValid():
            self.ayarla(c.name())


def renk_satiri(baslik, aciklama, secici):
    kap = QWidget()
    v = QVBoxLayout(kap)
    v.setContentsMargins(0, 8, 0, 4)
    v.setSpacing(2)
    v.addWidget(QLabel(baslik))
    if aciklama:
        a = QLabel(aciklama)
        a.setObjectName("aciklama")
        a.setWordWrap(True)
        v.addWidget(a)
    v.addWidget(secici)
    return kap


KAPSUL_RENKLERI = ["#0a0a0c", "#1c1c1e", "#0b1a33", "#2a1245", "#0f2a1d", "#331015", "#2b1d12", "#10303a"]
PANEL_RENKLERI = ["#1c1c24", "#24242b", "#12284a", "#3a1a5c", "#163d2a", "#4a1820", "#3d2a18", "#163f4d"]
AYAR_RENKLERI = ["#151518", "#1c1c1e", "#0d1626", "#1b1030", "#0e1f17", "#26110f", "#1f1810", "#0c2229"]


class AyarPenceresi(QDialog):
    """İki sekme: Özelleştirme ve Ayarlar."""

    def __init__(self, ayar):
        super().__init__()
        self.setWindowFlags(self.windowFlags() | Qt.WindowStaysOnTopHint)
        self.setWindowTitle("Kapsül Ayarları")
        self.setFixedWidth(520)
        self.setMinimumHeight(640)
        self._ayar = dict(ayar)
        self._sifirla = False
        self.eylem = None            # None | "uyku" | "sil"
        self._anahtarlar = []

        ana = QVBoxLayout(self)
        ana.setContentsMargins(24, 22, 24, 18)
        ana.setSpacing(12)
        baslik = QLabel("Kapsül")
        baslik.setObjectName("baslik")
        ana.addWidget(baslik)

        self.sekmeler = QTabWidget()
        self.sekmeler.addTab(self._ozellestirme(ayar), "Özelleştirme")
        self.sekmeler.addTab(self._ayarlar(ayar), "Ayarlar")
        ana.addWidget(self.sekmeler, 1)

        alt = QHBoxLayout()
        alt.addStretch()
        iptal = QPushButton("İptal")
        kaydet = QPushButton("Kaydet")
        kaydet.setObjectName("birincil")
        iptal.clicked.connect(self.reject)
        kaydet.clicked.connect(self.accept)
        alt.addWidget(iptal)
        alt.addWidget(kaydet)
        ana.addLayout(alt)

        self._stil_yenile(ayar["ayar_rengi"])

    def _anahtar(self, acik):
        a = Anahtar(acik)
        self._anahtarlar.append(a)
        return a

    def _stil_yenile(self, renk):
        """Pencere rengini anında uygular (seçerken önizleme)."""
        taban = koyu_tut(renk)
        self.setStyleSheet(ayar_stili(taban))
        kapali = karistir(taban, QColor(255, 255, 255), 0.28)
        for a in self._anahtarlar:
            a.kapali_renk = kapali
            a.update()

    def _sekme(self):
        kaydirma = QScrollArea()
        kaydirma.setWidgetResizable(True)
        kaydirma.setFrameShape(QFrame.NoFrame)
        kaydirma.setStyleSheet(
            "QScrollArea { background: transparent; border: none; }"
            "QScrollArea > QWidget > QWidget { background: transparent; }"
        )
        icerik = QWidget()
        v = QVBoxLayout(icerik)
        v.setContentsMargins(2, 4, 12, 4)
        v.setSpacing(0)
        kaydirma.setWidget(icerik)
        return kaydirma, v

    def _ozellestirme(self, a):
        kaydirma, v = self._sekme()

        v.addWidget(bolum("KAPSÜL"))
        self.tasima = self._anahtar(False)
        v.addWidget(satir(
            "Hareket ettirme modu",
            "Açıkken kapsülü sürükleyip istediğin yere bırakabilirsin. Kaydedince başlar, "
            "bitirmek için kapsülün üstündeki tik işaretine bas.",
            self.tasima))
        self.sifirla_dugme = QPushButton("Üst ortaya al")
        self.sifirla_dugme.clicked.connect(self._sifirla_tikla)
        v.addWidget(satir("Konumu sıfırla", "Kapsülü ekranın üst ortasına geri götürür.", self.sifirla_dugme))

        v.addWidget(bolum("RENKLER"))
        self.kapsul_rengi = RenkSecici(a["kapsul_rengi"], KAPSUL_RENKLERI)
        v.addWidget(renk_satiri("Kapsül rengi", "Küçük kapsülün ve şarkı bildiriminin rengi.", self.kapsul_rengi))
        self.kapak_rengi = self._anahtar(a["kapak_rengi"])
        v.addWidget(satir(
            "Kapaktan renk al",
            "Panelin arka planı çalan şarkının albüm kapağındaki renge göre değişir.", self.kapak_rengi))
        self.panel_rengi = RenkSecici(a["panel_rengi"], PANEL_RENKLERI)
        self.panel_rengi.setEnabled(not a["kapak_rengi"])
        self.kapak_rengi.toggled.connect(lambda acik: self.panel_rengi.setEnabled(not acik))
        v.addWidget(renk_satiri("Panel rengi", "Kapaktan renk almak kapalıyken panelin rengi.", self.panel_rengi))
        self.ayar_rengi = RenkSecici(a["ayar_rengi"], AYAR_RENKLERI)
        self.ayar_rengi.degisti.connect(self._stil_yenile)
        v.addWidget(renk_satiri("Ayarlar penceresi rengi", "Bu pencerenin arka plan rengi.", self.ayar_rengi))

        v.addWidget(bolum("PANELDE GÖSTER"))
        self.muzik = self._anahtar(a["muzik_goster"])
        self.cpu = self._anahtar(a["cpu_goster"])
        self.ram = self._anahtar(a["ram_goster"])
        v.addWidget(satir("Müzik kontrolleri", "Kapak, ilerleme çubuğu, ses ve oynatma düğmeleri.", self.muzik))
        v.addWidget(satir("İşlemci (CPU) kullanımı", None, self.cpu))
        v.addWidget(satir("RAM kullanımı", None, self.ram))

        v.addWidget(bolum("ANİMASYONLAR"))
        self.animasyon = self._anahtar(a["animasyon_goster"])
        self.anim_yayli = self._anahtar(a["anim_yayli"])
        self.anim_kapak = self._anahtar(a["anim_kapak"])
        self.anim_ekolayzir = self._anahtar(a["anim_ekolayzir"])
        self.anim_dugme = self._anahtar(a["anim_dugme"])
        v.addWidget(satir("Şarkı bildirimi", "Şarkı başlayınca kapsül kapakla birlikte kısa süre genişler.", self.animasyon))
        v.addWidget(satir("Yaylı açılma", "Panel ve bildirim açılırken hafifçe zıplar.", self.anim_yayli))
        v.addWidget(satir("Kapak geçişi", "Şarkı değişince kapak ve arka plan rengi yumuşakça geçer.", self.anim_kapak))
        v.addWidget(satir("Ekolayzır", "Müzik çalarken kapağın köşesinde küçük çubuklar oynar.", self.anim_ekolayzir))
        v.addWidget(satir("Düğme efekti", "Düğmelere basınca küçük bir basılma animasyonu.", self.anim_dugme))

        v.addStretch()
        return kaydirma

    def _ayarlar(self, a):
        kaydirma, v = self._sekme()

        v.addWidget(bolum("GENEL"))
        self.baslat = self._anahtar(a["otomatik_baslat"])
        v.addWidget(satir("Windows ile başlat", "Bilgisayar açılınca kapsül kendiliğinden çalışır.", self.baslat))

        self.oyun = QComboBox()
        for yazi, deger in (
            ("Kapsülü gizle", "gizle"),
            ("Tıklamaları yok say", "yoksay"),
            ("Hiçbir şey yapma", "kapali"),
        ):
            self.oyun.addItem(yazi, deger)
        self.oyun.setCurrentIndex(max(0, self.oyun.findData(a["oyun_modu"])))
        v.addWidget(satir(
            "Tam ekran uygulamada",
            "Oyun veya tam ekran videoda yanlışlıkla tıklanmasını engeller.", self.oyun))

        self.aralik = QComboBox()
        for sn in (1, 2, 3, 5, 10):
            self.aralik.addItem(f"{sn} sn", sn)
        self.aralik.setCurrentIndex(max(0, self.aralik.findData(a["yenileme_saniyesi"])))
        v.addWidget(satir("Güncelleme aralığı", "CPU ve RAM bilgisinin ne sıklıkla yenileneceği.", self.aralik))

        v.addWidget(bolum("GÜÇ"))
        uyku = QPushButton("Uyku moduna al")
        uyku.clicked.connect(self._uyku_tikla)
        v.addWidget(satir(
            "Uyku modu",
            "Kapsül gizlenir ve arka planda hiçbir şey çalışmaz. Geri açmak için bildirim "
            "alanındaki simgeye tıkla ya da baslat.vbs dosyasını aç.", uyku))
        sil = QPushButton("Tamamen kapat")
        sil.setObjectName("tehlike")
        sil.clicked.connect(self._sil_tikla)
        v.addWidget(satir(
            "Silme modu",
            "Kapsülü her yerden kapatır ve Windows açılışında başlamasını kaldırır. "
            "Tekrar başlatmak için baslat.vbs dosyasını kendin açman gerekir.", sil))

        v.addStretch()
        return kaydirma

    def _sifirla_tikla(self):
        self._sifirla = True
        self.sifirla_dugme.setText("Kaydedince sıfırlanır")
        self.sifirla_dugme.setEnabled(False)

    def _uyku_tikla(self):
        self.eylem = "uyku"
        self.accept()

    def _sil_tikla(self):
        kutu = QMessageBox(self)
        kutu.setIcon(QMessageBox.Warning)
        kutu.setWindowTitle("Silme modu")
        kutu.setText("Kapsül tamamen kapatılacak ve Windows açılışında başlamayacak.")
        kutu.setInformativeText("Tekrar kullanmak için baslat.vbs dosyasını kendin açman gerekir. Devam edilsin mi?")
        evet = kutu.addButton("Evet, kapat", QMessageBox.AcceptRole)
        kutu.addButton("Vazgeç", QMessageBox.RejectRole)
        kutu.exec()
        if kutu.clickedButton() is evet:
            self.eylem = "sil"
            self.accept()

    @property
    def tasima_istendi(self):
        return self.tasima.isChecked()

    def yeni_ayar(self):
        yeni = dict(self._ayar)
        yeni.update({
            "yenileme_saniyesi": self.aralik.currentData(),
            "cpu_goster": self.cpu.isChecked(),
            "ram_goster": self.ram.isChecked(),
            "muzik_goster": self.muzik.isChecked(),
            "animasyon_goster": self.animasyon.isChecked(),
            "otomatik_baslat": self.baslat.isChecked(),
            "oyun_modu": self.oyun.currentData(),
            "kapsul_rengi": self.kapsul_rengi.renk,
            "kapak_rengi": self.kapak_rengi.isChecked(),
            "panel_rengi": self.panel_rengi.renk,
            "ayar_rengi": self.ayar_rengi.renk,
            "anim_yayli": self.anim_yayli.isChecked(),
            "anim_kapak": self.anim_kapak.isChecked(),
            "anim_ekolayzir": self.anim_ekolayzir.isChecked(),
            "anim_dugme": self.anim_dugme.isChecked(),
        })
        if self._sifirla:
            yeni["konum_x"] = None
            yeni["konum_y"] = None
        return yeni


# ---------------------------------------------------------------- kapsül
class Kapsul(QWidget):
    def __init__(self):
        super().__init__()
        self.ayar = config.yukle()
        self.durum = "kompakt"        # kompakt | toast | tam
        self.dikey = False            # yan kenara yapışınca True
        self.kenar = None             # "sol" | "sag" | None
        self.cx = 0                   # kapalı kapsülün merkezi
        self.cy = 0
        self.oyun_modu = False
        self.tasima_modu = False      # sürükleyip yerleştirme modu
        self.uyku = False             # uyku modu: gizli ve hiçbir şey çalışmıyor
        self.ayar_acik = False
        self._eski_izleyiciler = []
        self._hareket_etti = False
        self._basili = None
        self._pencere_basi = QPoint()
        self._surukleniyor = False
        self._fare_onceki = False

        self.anahtar = None
        self.kapak_pix = None
        self.tint = None
        self.oynuyor = False
        self.sure = None
        self.poz = 0.0
        self.poz_zaman = time.monotonic()
        self.toast_hak = 0
        self.tam_yuk = 300
        self.tam_gen = TAM_GENISLIK
        self._baslik_txt = "Müzik çalmıyor"
        self._sanatci_txt = ""
        self.kapsul_renk = QColor("#0a0a0c")
        self.panel_renk = QColor("#1c1c24")
        self._tint_eski = None
        self._tint_oran = 1.0
        self._tint_anim = QVariantAnimation(self)
        self._tint_anim.setDuration(350)
        self._tint_anim.setStartValue(0.0)
        self._tint_anim.setEndValue(1.0)
        self._tint_anim.valueChanged.connect(self._tint_oran_ayarla)
        self._tint_anim.finished.connect(lambda: self._tint_oran_ayarla(1.0))

        # Odak almaz: tıklayınca arkadaki uygulamanın (oyunun) odağı çalınmaz.
        self.setWindowFlags(
            Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool | Qt.WindowDoesNotAcceptFocus
        )
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setContextMenuPolicy(Qt.CustomContextMenu)
        self.customContextMenuRequested.connect(self.menu_goster)
        self.setStyleSheet(STIL)

        self.izleyici = SistemIzleyici()
        self.ses = SesKontrol()

        self._tam_olustur()
        self._toast_olustur()
        self.kapak_buyuk.eslikciler = [self.eq_ilerleme, self.eq_toast]
        self.tam.hide()
        self.toast.hide()

        self.zamanlayici = QTimer(self)
        self.zamanlayici.timeout.connect(self.sistem_guncelle)
        self.ilerleme_zamanlayici = QTimer(self)
        self.ilerleme_zamanlayici.timeout.connect(self.ilerleme_guncelle)
        self.toast_zamanlayici = QTimer(self)
        self.toast_zamanlayici.setSingleShot(True)
        self.toast_zamanlayici.timeout.connect(self.toast_bitti)
        self.disari_zamanlayici = QTimer(self)
        self.disari_zamanlayici.timeout.connect(self.disari_tik_kontrol)
        self.oyun_zamanlayici = QTimer(self)
        self.oyun_zamanlayici.timeout.connect(self.oyun_kontrol)
        self.oyun_zamanlayici.start(1000)

        self._anim = QPropertyAnimation(self, b"geometry", self)
        self._anim.setEasingCurve(QEasingCurve.OutCubic)
        self._anim.finished.connect(self._anim_bitti)

        self._konum_yukle()
        self._kapak_guncelle()
        self.ayarlari_uygula()

        self._tepsi_olustur()
        self._izleyici_baslat()
        self.show()

    def _izleyici_baslat(self):
        self.medya = MedyaIzleyici(1.0)
        self.medya.guncellendi.connect(self.medya_guncelle)
        self.medya.start()

    # ------------------------------------------------------------ arayüz kurulumu
    def _tam_olustur(self):
        self.tam = QWidget(self)
        v = QVBoxLayout(self.tam)
        v.setContentsMargins(20, 18, 20, 16)
        v.setSpacing(0)

        # müzik kapalıyken sağ üstteki düğmelere yer açar
        self.ust_bosluk = QWidget()
        self.ust_bosluk.setFixedHeight(28)
        v.addWidget(self.ust_bosluk)

        # --- müzik bloğu
        self.muzik_blok = QWidget()
        m = QVBoxLayout(self.muzik_blok)
        m.setContentsMargins(0, 0, 0, 0)
        m.setSpacing(0)

        ust = QBoxLayout(QBoxLayout.LeftToRight)
        self.ust_duzen = ust
        ust.setSpacing(16)
        self.kapak_buyuk = KapakEtiketi(100, 14)
        ust.addWidget(self.kapak_buyuk)
        metin = QVBoxLayout()
        metin.setSpacing(3)
        self.baslik = etiket("Müzik çalmıyor", 16, True)
        self.sanatci = etiket("", 12, renk="#a1a1a8")
        metin.addStretch()
        metin.addWidget(self.baslik)
        metin.addWidget(self.sanatci)
        metin.addStretch()
        ust.addLayout(metin, 1)
        m.addLayout(ust)
        m.addSpacing(16)

        ilerleme = QHBoxLayout()
        ilerleme.setSpacing(8)
        self.sure_sol = etiket("0:00", 11, renk="#a1a1a8")
        self.sure_sag = etiket("--:--", 11, renk="#a1a1a8")
        self.sure_sol.setFixedWidth(36)
        self.sure_sag.setFixedWidth(36)
        self.sure_sag.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.konum_cubugu = HizliSlider(Qt.Horizontal)
        self.konum_cubugu.setRange(0, 1000)
        self.konum_cubugu.setEnabled(False)
        self.konum_cubugu.sliderReleased.connect(self.konum_birakildi)
        self.konum_cubugu.valueChanged.connect(self.konum_degisti)
        self.eq_ilerleme = EkolayzirCubuklari()
        ilerleme.addWidget(self.eq_ilerleme)
        ilerleme.addWidget(self.sure_sol)
        ilerleme.addWidget(self.konum_cubugu, 1)
        ilerleme.addWidget(self.sure_sag)
        m.addLayout(ilerleme)
        m.addSpacing(6)

        kontrol = QHBoxLayout()
        kontrol.setSpacing(22)
        geri = IkonDugme("onceki", 34)
        self.oynat = IkonDugme("oynat", 42)
        ileri = IkonDugme("sonraki", 34)
        geri.clicked.connect(lambda: self.medya.komut("geri"))
        self.oynat.clicked.connect(lambda: self.medya.komut("oynat"))
        ileri.clicked.connect(lambda: self.medya.komut("ileri"))
        kontrol.addStretch()
        kontrol.addWidget(geri)
        kontrol.addWidget(self.oynat)
        kontrol.addWidget(ileri)
        kontrol.addStretch()
        m.addLayout(kontrol)
        m.addSpacing(10)

        self.ses_blok = QWidget()
        s = QHBoxLayout(self.ses_blok)
        s.setContentsMargins(0, 0, 0, 0)
        s.setSpacing(10)
        self.ses_cubugu = HizliSlider(Qt.Horizontal)
        self.ses_cubugu.setRange(0, 100)
        self.ses_cubugu.valueChanged.connect(self.ses_degisti)
        s.addWidget(IkonDugme("ses", 22))
        s.addWidget(self.ses_cubugu, 1)
        m.addWidget(self.ses_blok)

        v.addWidget(self.muzik_blok)

        # --- sistem bilgisi bloğu
        self.stat_blok = QWidget()
        sv = QVBoxLayout(self.stat_blok)
        sv.setContentsMargins(0, 12, 0, 0)
        sv.setSpacing(10)
        cizgi = QFrame()
        cizgi.setFixedHeight(1)
        cizgi.setStyleSheet("background: rgba(255,255,255,28); border: none;")
        sv.addWidget(cizgi)
        satir_ = QHBoxLayout()
        satir_.setContentsMargins(0, 0, 0, 0)
        self.cpu_lbl = etiket("", 12)
        self.ram_lbl = etiket("", 12)
        for yazi in (self.cpu_lbl, self.ram_lbl):
            yazi.setTextFormat(Qt.RichText)
        satir_.addStretch()
        satir_.addWidget(self.cpu_lbl)
        satir_.addSpacing(32)
        satir_.addWidget(self.ram_lbl)
        satir_.addStretch()
        sv.addLayout(satir_)
        v.addWidget(self.stat_blok)

        self.bos_lbl = etiket("Gösterilecek modül yok", 12, renk="#a1a1a8")
        self.bos_lbl.setAlignment(Qt.AlignCenter)
        v.addWidget(self.bos_lbl)

        self._stat_yaz(None, None)

        # sağ üst köşe: ayarlar ve küçült
        self.kapat_dugme = IkonDugme("kapat", 28, self.tam)
        self.kapat_dugme.clicked.connect(self.kapat)
        self.ayar_dugme = IkonDugme("ayar", 28, self.tam)
        self.ayar_dugme.clicked.connect(self.ayarlari_ac)

    def _toast_olustur(self):
        self.toast = QWidget(self)
        self.toast.setFixedSize(*TOAST)
        h = QHBoxLayout(self.toast)
        h.setContentsMargins(9, 0, 14, 0)
        h.setSpacing(10)
        self.kapak_kucuk = KapakEtiketi(36, 9)
        h.addWidget(self.kapak_kucuk, 0, Qt.AlignVCenter)
        t = QVBoxLayout()
        t.setSpacing(0)
        self.toast_baslik = etiket("", 12, True)
        self.toast_sanatci = etiket("", 10, renk="#a1a1a8")
        t.addStretch()
        t.addWidget(self.toast_baslik)
        t.addWidget(self.toast_sanatci)
        t.addStretch()
        h.addLayout(t, 1)
        self.eq_toast = EkolayzirCubuklari()
        h.addWidget(self.eq_toast, 0, Qt.AlignVCenter)

    # ------------------------------------------------------------ çizim
    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect())
        yar = min(min(r.width(), r.height()) / 2, 28)
        yol = QPainterPath()
        yol.addRoundedRect(r, yar, yar)

        kapsul = self.kapsul_renk
        t = max(0.0, min(1.0, (min(r.width(), r.height()) - 54) / 120.0))
        if self.ayar["kapak_rengi"]:
            panel_ust, panel_alt = self._tint_goster(), kapsul
        else:
            panel_ust, panel_alt = self.panel_renk, self.panel_renk.darker(150)
        degrade = QLinearGradient(0, 0, 0, r.height())
        degrade.setColorAt(0, karistir(kapsul, panel_ust, t))
        degrade.setColorAt(1, karistir(kapsul, panel_alt, t))
        p.fillPath(yol, degrade)

        if t > 0:
            p.setPen(QPen(QColor(255, 255, 255, int(24 * t)), 1))
            p.setBrush(Qt.NoBrush)
            p.drawRoundedRect(r.adjusted(0.5, 0.5, -0.5, -0.5), yar, yar)

        if self.tasima_modu and self.durum == "kompakt":
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(QColor("#0a84ff"), 2))
            p.drawRoundedRect(r.adjusted(1, 1, -1, -1), yar, yar)
            p.setPen(QPen(QColor(255, 255, 255), 2.4, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            mx, my = r.width() / 2, r.height() / 2
            p.drawPolyline(QPolygonF([
                QPointF(mx - 6, my), QPointF(mx - 1.5, my + 4.5), QPointF(mx + 6.5, my - 4.5),
            ]))

    def resizeEvent(self, e):
        for sayfa in (self.tam, self.toast):
            sayfa.move((self.width() - sayfa.width()) // 2, 0)
        super().resizeEvent(e)

    # ------------------------------------------------------------ konum ve boyut
    def _ekran(self):
        return QApplication.screenAt(QPoint(self.cx, self.cy)) or QApplication.primaryScreen()

    def _boyut(self, durum):
        if durum == "tam":
            return (self.tam_gen, self.tam_yuk)
        if durum == "toast":
            return TOAST
        return KOMPAKT_DIKEY if self.dikey else KOMPAKT_YATAY

    def _konum_yukle(self):
        x, y = self.ayar.get("konum_x"), self.ayar.get("konum_y")
        if x is None or y is None or QApplication.screenAt(QPoint(int(x), int(y))) is None:
            ekr = QApplication.primaryScreen().geometry()
            x = ekr.center().x()
            y = ekr.top() + KENAR_BOSLUK + KOMPAKT_YATAY[1] // 2
        self.cx, self.cy = int(x), int(y)
        self._yapistir()

    def _yapistir(self):
        """Kapsülü ekran kenarlarına göre hizalar; sol/sağ kenarda dikey döner."""
        ekr = self._ekran().geometry()
        kw = KOMPAKT_YATAY[0]
        sol = (self.cx - kw // 2) - ekr.left()
        sag = ekr.right() - (self.cx + kw // 2)
        self.kenar = "sol" if sol < YAPISMA else ("sag" if sag < YAPISMA else None)
        self.dikey = self.kenar is not None
        w, h = self._boyut("kompakt")

        if self.kenar == "sol":
            self.cx = ekr.left() + KENAR_BOSLUK + w // 2
        elif self.kenar == "sag":
            self.cx = ekr.right() + 1 - KENAR_BOSLUK - w // 2
        else:
            self.cx = max(ekr.left() + KENAR_BOSLUK + w // 2,
                          min(self.cx, ekr.right() + 1 - KENAR_BOSLUK - w // 2))

        if self.cy - h // 2 < ekr.top() + YAPISMA:
            self.cy = ekr.top() + KENAR_BOSLUK + h // 2
        elif ekr.bottom() + 1 - (self.cy + h // 2) < YAPISMA:
            self.cy = ekr.bottom() + 1 - KENAR_BOSLUK - h // 2
        self.cy = max(ekr.top() + KENAR_BOSLUK + h // 2,
                      min(self.cy, ekr.bottom() + 1 - KENAR_BOSLUK - h // 2))

    def _konum_kaydet(self):
        self.ayar["konum_x"] = self.cx
        self.ayar["konum_y"] = self.cy
        try:
            config.kaydet(self.ayar)
        except OSError:
            pass

    def hedef_rect(self, w, h):
        """Kapsülün bulunduğu yere göre pencerenin yerini verir. Alt yarıdaysa yukarı doğru büyür."""
        ekr = self._ekran().geometry()
        kh = self._boyut("kompakt")[1]
        if self.kenar == "sol":
            x = ekr.left() + KENAR_BOSLUK
        elif self.kenar == "sag":
            x = ekr.right() + 1 - KENAR_BOSLUK - w
        else:
            x = self.cx - w // 2
        if self.cy < ekr.center().y():
            y = self.cy - kh // 2
        else:
            y = self.cy + kh // 2 - h
        x = max(ekr.left() + 4, min(x, ekr.right() + 1 - w - 4))
        y = max(ekr.top() + 4, min(y, ekr.bottom() + 1 - h - 4))
        return QRect(x, y, w, h)

    # ------------------------------------------------------------ geçişler
    def _gecis(self, yeni):
        self.durum = yeni
        if yeni == "tam":
            self.toast.hide()
            self.tam.show()
        elif yeni == "toast":
            self.tam.hide()
            self.toast.show()
        genislik, yukseklik = self._boyut(yeni)
        self._anim.stop()
        if yeni in ("tam", "toast") and self.ayar.get("anim_yayli", True):
            egri = QEasingCurve(QEasingCurve.OutBack)
            egri.setOvershoot(1.2)
            self._anim.setEasingCurve(egri)
            self._anim.setDuration(380)
        else:
            self._anim.setEasingCurve(QEasingCurve.OutCubic)
            self._anim.setDuration(320 if yeni == "tam" else 260)
        self._anim.setStartValue(self.geometry())
        self._anim.setEndValue(self.hedef_rect(genislik, yukseklik))
        self._anim.start()

    def _anim_bitti(self):
        if self.durum == "kompakt":
            self.tam.hide()
            self.toast.hide()

    def ac(self):
        self.toast_zamanlayici.stop()
        if self.durum == "tam" or self.oyun_modu or self.tasima_modu or self.uyku:
            return
        self._tam_boyutla()
        self._gecis("tam")
        self.sistem_guncelle()
        self.ilerleme_guncelle()
        self.zamanlayici.start(self.ayar["yenileme_saniyesi"] * 1000)
        self.ilerleme_zamanlayici.start(500)
        self._fare_onceki = pa.fare_basili()
        self.disari_zamanlayici.start(60)

    def kapat(self):
        self.zamanlayici.stop()
        self.ilerleme_zamanlayici.stop()
        self.toast_zamanlayici.stop()
        self.disari_zamanlayici.stop()
        self._gecis("kompakt")

    def toast_goster(self):
        if not (self.ayar["muzik_goster"] and self.ayar["animasyon_goster"]):
            return
        if self.oyun_modu and self.ayar["oyun_modu"] == "gizle":
            return
        if self.tasima_modu or self.uyku:
            return
        if self.durum == "tam":
            return
        if self.durum == "kompakt":
            self._gecis("toast")
        self.toast_zamanlayici.start(3300)

    def toast_bitti(self):
        if self.durum == "toast":
            self._gecis("kompakt")

    def disari_tik_kontrol(self):
        """Panel açıkken kapsülün dışına tıklanırsa küçülür (odak almadığımız için fareyi biz izleriz)."""
        if self.durum != "tam" or self.ayar_acik:
            return
        basili = pa.fare_basili()
        if basili and not self._fare_onceki:
            if not self.frameGeometry().contains(QCursor.pos()):
                self.kapat()
        self._fare_onceki = basili

    # ------------------------------------------------------------ oyun / tam ekran koruması
    def oyun_kontrol(self):
        if self.uyku:
            return
        davranis = self.ayar["oyun_modu"]
        tam = davranis != "kapali" and pa.tam_ekran_uygulamasi_var(int(self.winId()))
        if tam and not self.oyun_modu:
            self._oyun_moduna_gir(davranis)
        elif not tam and self.oyun_modu:
            self._oyun_modundan_cik()

    def _oyun_moduna_gir(self, davranis):
        self.oyun_modu = True
        self.kapat()
        if davranis == "gizle":
            self.hide()
        else:
            pa.tiklama_gecirgen_yap(int(self.winId()), True)

    def _oyun_modundan_cik(self):
        self.oyun_modu = False
        pa.tiklama_gecirgen_yap(int(self.winId()), False)
        if not self.isVisible():
            self.show()

    # ------------------------------------------------------------ fare: sürükle ve tıkla
    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton and self.durum in ("kompakt", "toast") and not self.oyun_modu:
            self._basili = e.globalPosition().toPoint()
            self._pencere_basi = self.frameGeometry().topLeft()
            self._surukleniyor = False
            self._hareket_etti = False

    def mouseMoveEvent(self, e):
        if self._basili is None or not (e.buttons() & Qt.LeftButton):
            return
        fark = e.globalPosition().toPoint() - self._basili
        if fark.manhattanLength() >= 6:
            self._hareket_etti = True
        if not self._surukleniyor:
            # Sürükleme sadece "Hareket ettirme modu" açıkken çalışır
            if not self.tasima_modu or self.durum != "kompakt" or fark.manhattanLength() < 6:
                return
            self._surukleniyor = True
            self._anim.stop()
            self.tam.hide()
            self.toast.hide()
        self.move(self._pencere_basi + fark)

    def mouseReleaseEvent(self, e):
        if e.button() != Qt.LeftButton or self._basili is None:
            return
        self._basili = None
        if self._surukleniyor:
            self._surukleniyor = False
            g = self.frameGeometry()
            self.cx, self.cy = g.center().x(), g.center().y()
            self._yapistir()
            self._gecis("kompakt")      # bırakılan yere yumuşakça yerleşir, kenardaysa döner
            self._konum_kaydet()
        elif self._hareket_etti:
            return                      # yanlışlıkla sürüklemek paneli açmasın
        elif self.tasima_modu:
            self.tasima_bitir()         # tik işaretine basınca taşıma modu biter
        elif self.durum in ("kompakt", "toast"):
            self.ac()

    # ------------------------------------------------------------ taşıma modu
    def tasima_baslat(self):
        if self.durum != "kompakt":
            self.kapat()
        self.tasima_modu = True
        self.setCursor(Qt.SizeAllCursor)
        self.update()

    def tasima_bitir(self):
        if not self.tasima_modu:
            return
        self.tasima_modu = False
        self.unsetCursor()
        self.update()

    # ------------------------------------------------------------ uyku modu
    def _tepsi_olustur(self):
        pix = QPixmap(32, 32)
        pix.fill(Qt.transparent)
        p = QPainter(pix)
        p.setRenderHint(QPainter.Antialiasing)
        p.setBrush(QColor(20, 20, 22))
        p.setPen(QPen(QColor(255, 255, 255), 2))
        p.drawRoundedRect(QRectF(2, 9, 28, 14), 7, 7)
        p.end()
        self.tepsi = QSystemTrayIcon(QIcon(pix), self)
        self.tepsi.setToolTip("Kapsül uyku modunda. Uyandırmak için tıkla.")
        self.tepsi_menu = QMenu()
        self.tepsi_menu.addAction("Uyku modunu kapat", self.uyku_kapat)
        self.tepsi_menu.addAction("Tamamen kapat", lambda: QApplication.instance().quit())
        self.tepsi.setContextMenu(self.tepsi_menu)
        self.tepsi.activated.connect(self._tepsi_tikla)

    def _tepsi_tikla(self, neden):
        if neden in (QSystemTrayIcon.Trigger, QSystemTrayIcon.DoubleClick):
            self.uyku_kapat()

    def uyku_ac(self):
        """Her şeyi durdurur ve kapsülü gizler. Boşta sıfıra yakın kaynak kullanır."""
        if self.uyku:
            return
        self.tasima_bitir()
        self.kapat()
        self._anim.stop()
        if self.oyun_modu:
            self._oyun_modundan_cik()
        self.oyun_zamanlayici.stop()
        try:
            self.medya.guncellendi.disconnect(self.medya_guncelle)
        except (RuntimeError, TypeError):
            pass
        self.medya.durdur()
        self._eski_izleyiciler.append(self.medya)
        self.uyku = True
        self.hide()
        self.tepsi.show()

    def uyku_kapat(self):
        """Uykudan hemen çıkar: kapsül geri gelir ve medya izleme yeniden başlar."""
        if not self.uyku:
            return
        self.uyku = False
        self.tepsi.hide()
        self._izleyici_baslat()
        self.oyun_zamanlayici.start(1000)
        self.show()

    # ------------------------------------------------------------ silme modu ve kapanış
    def silme_modu(self):
        """Her yerden kapat: Windows ile başlamayı kaldır ve uygulamayı sonlandır."""
        self.ayar["otomatik_baslat"] = False
        try:
            config.kaydet(self.ayar)
        except OSError:
            pass
        try:
            baslangic.tum_kayitlari_sil()
        except Exception:
            pass
        QApplication.instance().quit()

    def kapanis(self):
        self.tepsi.hide()
        try:
            self.medya.durdur()
        except Exception:
            pass

    # ------------------------------------------------------------ medya
    def _yaz(self, yazi, metin, genislik):
        yazi.setText(yazi.fontMetrics().elidedText(metin, Qt.ElideRight, genislik))

    def _tint_goster(self):
        hedef = self.tint or QColor(36, 36, 42)
        if self._tint_eski is None or self._tint_oran >= 1.0:
            return hedef
        return karistir(self._tint_eski, hedef, self._tint_oran)

    def _tint_oran_ayarla(self, deger):
        self._tint_oran = float(deger)
        self.update()

    def _tint_ayarla(self, yeni):
        eski = self._tint_goster()
        self.tint = yeni
        if self.ayar.get("anim_kapak", True) and self.durum == "tam":
            self._tint_eski = eski
            self._tint_oran = 0.0
            self._tint_anim.stop()
            self._tint_anim.start()
        else:
            self._tint_eski = None
            self._tint_oran = 1.0
        self.update()

    def _kapak_guncelle(self):
        anim = self.ayar.get("anim_kapak", True)
        self.kapak_buyuk.kapak_ayarla(self.kapak_pix, anim)
        self.kapak_kucuk.kapak_ayarla(self.kapak_pix, anim)
        self.update()

    def medya_guncelle(self, v):
        if self.uyku:
            return
        if not v.get("var"):
            self.anahtar = None
            self.oynuyor = False
            self.kapak_buyuk.durum_ayarla(False, self.ayar["anim_ekolayzir"])
            self.sure = None
            self._baslik_txt = "Müzik çalmıyor"
            self._sanatci_txt = ""
            self._yazilari_yaz()
            self.sure_sag.setText("--:--")
            self.oynat.tur_ayarla("oynat")
            self.konum_cubugu.setEnabled(False)
            if self.kapak_pix is not None:
                self.kapak_pix = None
                self._tint_ayarla(None)
                self._kapak_guncelle()
            return

        reklam = bool(v.get("reklam"))
        if v["anahtar"] != self.anahtar:
            self.anahtar = v["anahtar"]
            self.kapak_pix = None
            self._tint_ayarla(None)
            self.toast_hak = 0 if reklam else 4
            self._kapak_guncelle()

        if v.get("kapak") and not reklam:
            pix = QPixmap()
            if pix.loadFromData(v["kapak"]):
                self.kapak_pix = pix
                self._tint_ayarla(baskin_renk(pix))
                self._kapak_guncelle()

        baslik = "Reklam" if reklam else (v["baslik"] or "Bilinmeyen parça")
        sanatci = "" if reklam else v["sanatci"]
        self._baslik_txt = baslik
        self._sanatci_txt = sanatci
        self._yazilari_yaz()

        self.oynuyor = v["oynuyor"]
        self.kapak_buyuk.durum_ayarla(self.oynuyor, self.ayar["anim_ekolayzir"])
        self.sure = v.get("sure")
        if v.get("pozisyon") is not None:
            self.poz = v["pozisyon"]
            self.poz_zaman = time.monotonic()
        self.oynat.tur_ayarla("duraklat" if self.oynuyor else "oynat")
        self.konum_cubugu.setEnabled(bool(self.sure))
        self.sure_sag.setText(sure_yaz(self.sure))

        if self.toast_hak > 0:
            self.toast_hak -= 1
            if self.oynuyor and (self.kapak_pix is not None or self.toast_hak == 0):
                self.toast_hak = 0
                self.toast_goster()

    def ilerleme_guncelle(self):
        if self.sure and not self.konum_cubugu.isSliderDown():
            poz = self.poz + ((time.monotonic() - self.poz_zaman) if self.oynuyor else 0)
            poz = min(poz, self.sure)
            self.konum_cubugu.blockSignals(True)
            self.konum_cubugu.setValue(int(poz / self.sure * 1000))
            self.konum_cubugu.blockSignals(False)
            self.sure_sol.setText(sure_yaz(poz))
        elif not self.sure:
            self.sure_sol.setText("0:00")
        self.ses_yenile()

    def konum_degisti(self, deger):
        if self.konum_cubugu.isSliderDown() and self.sure:
            self.sure_sol.setText(sure_yaz(deger / 1000 * self.sure))

    def konum_birakildi(self):
        if not self.sure:
            return
        saniye = self.konum_cubugu.value() / 1000 * self.sure
        self.medya.komut("konum", saniye)
        self.poz = saniye
        self.poz_zaman = time.monotonic()

    # ------------------------------------------------------------ ses ve sistem bilgisi
    def ses_yenile(self):
        if not self.ses.kullanilabilir or self.ses_cubugu.isSliderDown():
            return
        deger = self.ses.oku()
        if deger is not None:
            self.ses_cubugu.blockSignals(True)
            self.ses_cubugu.setValue(deger)
            self.ses_cubugu.blockSignals(False)

    def ses_degisti(self, deger):
        self.ses.ayarla(deger)

    def _stat_yaz(self, cpu, ram):
        def bicim(ad, deger):
            sayi = "–" if deger is None else f"{deger:.0f}"
            return (f"<span style='color:#8e8e93'>{ad}</span>&nbsp;&nbsp;"
                    f"<span style='color:#f5f5f7; font-weight:600'>%{sayi}</span>")
        self.cpu_lbl.setText(bicim("İşlemci", cpu))
        self.ram_lbl.setText(bicim("RAM", ram))

    def sistem_guncelle(self):
        if self.durum != "tam":
            return
        v = self.izleyici.oku(self.ayar["cpu_goster"], self.ayar["ram_goster"])
        self._stat_yaz(v.get("cpu"), v.get("ram"))

    # ------------------------------------------------------------ ayarlar
    def _yazilari_yaz(self):
        genislik = 220 if self.dikey else 240
        self._yaz(self.baslik, self._baslik_txt, genislik)
        self._yaz(self.sanatci, self._sanatci_txt, genislik)
        self._yaz(self.toast_baslik, self._baslik_txt, 190)
        self._yaz(self.toast_sanatci, self._sanatci_txt, 190)

    def _tam_boyutla(self):
        """Kapsül yan kenardaysa panel dar ve uzun olur (kapak üstte, her şey alt alta)."""
        yan = self.dikey
        self.tam_gen = YAN_GENISLIK if yan else TAM_GENISLIK
        self.ust_duzen.setDirection(QBoxLayout.TopToBottom if yan else QBoxLayout.LeftToRight)
        self.ust_duzen.setSpacing(12 if yan else 16)
        self.ust_duzen.setAlignment(self.kapak_buyuk, Qt.AlignHCenter if yan else Qt.AlignLeft)
        self.kapak_buyuk.boyut_ayarla(180 if yan else 100, 24 if yan else 14)
        hiza = Qt.AlignHCenter if yan else Qt.AlignLeft
        self.baslik.setAlignment(hiza | Qt.AlignVCenter)
        self.sanatci.setAlignment(hiza | Qt.AlignVCenter)
        self._yazilari_yaz()
        # sağ üstteki düğmeler kapağın üstüne binmesin
        self.ust_bosluk.setVisible(yan or not self.ayar["muzik_goster"])

        yerlesim = self.tam.layout()
        # İç içe düzenlerin önbelleği hemen sıfırlansın; yoksa yükseklik bir adım geriden gelir
        for alt in [yerlesim] + self.tam.findChildren(QLayout):
            alt.invalidate()
        self.muzik_blok.updateGeometry()
        QCoreApplication.sendPostedEvents(None, QEvent.LayoutRequest)
        yerlesim.activate()
        self.tam_yuk = max(yerlesim.sizeHint().height(), 80)
        self.tam.setFixedSize(self.tam_gen, self.tam_yuk)
        self.kapat_dugme.move(self.tam_gen - 20 - 24, 14)
        self.ayar_dugme.move(self.tam_gen - 20 - 24 - 30, 14)
        self.kapat_dugme.raise_()
        self.ayar_dugme.raise_()

    def ayarlari_uygula(self):
        a = self.ayar
        self.kapsul_renk = koyu_tut(a["kapsul_rengi"])
        self.panel_renk = koyu_tut(a["panel_rengi"])
        IkonDugme.animasyon_acik = a["anim_dugme"]
        self.kapak_buyuk.durum_ayarla(self.oynuyor, a["anim_ekolayzir"])
        self.update()
        if self.oyun_modu:
            self._oyun_modundan_cik()
        stat = a["cpu_goster"] or a["ram_goster"]
        self.muzik_blok.setVisible(a["muzik_goster"])
        self.cpu_lbl.setVisible(a["cpu_goster"])
        self.ram_lbl.setVisible(a["ram_goster"])
        self.stat_blok.setVisible(stat)
        self.bos_lbl.setVisible(not a["muzik_goster"] and not stat)
        self.ses_blok.setVisible(self.ses.kullanilabilir)

        self._tam_boyutla()

        if self.zamanlayici.isActive():
            self.zamanlayici.start(a["yenileme_saniyesi"] * 1000)
        self._anim.stop()
        self.setGeometry(self.hedef_rect(*self._boyut(self.durum)))

    def ayarlari_ac(self):
        self.ayar_acik = True
        kabul = False
        pencere = AyarPenceresi(self.ayar)
        try:
            kabul = pencere.exec() == QDialog.Accepted
        finally:
            self.ayar_acik = False
        if kabul:
            self.ayar = pencere.yeni_ayar()
            config.kaydet(self.ayar)
            baslangic.ayarla(self.ayar["otomatik_baslat"])
            self._konum_yukle()
            self.ayarlari_uygula()
            self.kapat()
            if pencere.eylem == "sil":
                self.silme_modu()
            elif pencere.eylem == "uyku":
                self.uyku_ac()
            elif pencere.tasima_istendi:
                self.tasima_baslat()
            return
        self.kapat()

    def menu_goster(self, pos):
        menu = QMenu(self)
        if self.tasima_modu:
            menu.addAction("Hareket modunu bitir", self.tasima_bitir)
        menu.addAction("Ayarlar", self.ayarlari_ac)
        menu.addAction("Uyku modu", self.uyku_ac)
        menu.addAction("Kapat", lambda: QApplication.instance().quit())
        menu.exec(self.mapToGlobal(pos))


SUNUCU_ADI = "KapsulTekKopya"


def tek_kopya_sunucusu():
    """Zaten çalışan kopya varsa ona 'uyan' der ve None döner."""
    soket = QLocalSocket()
    soket.connectToServer(SUNUCU_ADI)
    if soket.waitForConnected(200):
        soket.write(b"uyan")
        soket.waitForBytesWritten(200)
        soket.disconnectFromServer()
        return None
    QLocalServer.removeServer(SUNUCU_ADI)
    sunucu = QLocalServer()
    return sunucu if sunucu.listen(SUNUCU_ADI) else None


def _baglanti(sunucu, kapsul):
    soket = sunucu.nextPendingConnection()
    if soket is None:
        return
    soket.waitForReadyRead(200)
    veri = bytes(soket.readAll()).decode(errors="ignore")
    if "uyan" in veri:
        kapsul.uyku_kapat()
    soket.disconnectFromServer()


def main():
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)   # gizliyken veya uykudayken kapanmasın
    sunucu = tek_kopya_sunucusu()
    if sunucu is None:
        sys.exit(0)
    kapsul = Kapsul()
    baslangic.ayarla(kapsul.ayar["otomatik_baslat"])
    sunucu.newConnection.connect(lambda: _baglanti(sunucu, kapsul))
    app.aboutToQuit.connect(kapsul.kapanis)
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
