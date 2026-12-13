# Kapsül

Windows 10 ve Windows 11 için ekranın üst kenarında veya yan kenarlarında duran, medya kontrolleri, sistem sesi ayarı ve anlık CPU/RAM takibi sunan hafif, özelleştirilebilir bir kapsül arayüzü.

## Özellikler

- **Dinamik Kapsül Tasarımı:** Boştayken küçük ve sade bir kapsül olarak durur; tıklayınca genişleyip medya ve sistem paneline dönüşür.
- **Kenarlara Yapışma:** Taşıma moduyla ekranın üst, alt, sol veya sağ kenarına yerleştirilebilir; yan kenarlara bırakıldığında dikey görünüme geçer.
- **Medya Kontrolü:** Windows medya oturumlarını (Spotify vb.) okur; oynat/duraklat, önceki/sonraki parça, ilerleme çubuğundan sarma ve Spotify reklam algılama özellikleri sunar.
- **Şarkı Bildirimi:** Yeni bir parça başladığında albüm kapağı ve parça adıyla kısa süreli şık bir bildirim gösterir.
- **Ses ve Sistem Takibi:** Windows ana ses seviyesini doğrudan ayarlama, anlık CPU ve RAM yüzdelerini görüntüleme.
- **Özelleştirme & Animasyonlar:** Albüm kapağından otomatik panel rengi alma, kapsül/panel/ayar penceresi renk seçimi, yaylı açılma, kapak geçişi, mini ekolayzır ve düğme efektleri.
- **Oyun / Tam Ekran Koruması:** Oyun veya tam ekran video izlerken kapsülü otomatik gizleme ya da tıklamaları altındaki uygulamaya geçirme.
- **Uyku Modu & Otomatik Başlatma:** Sistem tepsisinden uyandırılabilen uyku modu ve isteğe bağlı Windows ile otomatik başlatma (ayarlardaki *Silme modu* ile tüm başlangıç kayıtlarını tek tıkla temizleme).

## Gereksinimler

- Windows 10 veya Windows 11
- Python 3.10 veya üzeri (`pythonw.exe` dahil standart Python kurulumu)

## Kurulum ve Çalıştırma

### 1. Tek Tıkla Kurulum (Önerilen)

1. Sağ üstten **Code → Download ZIP** butonuna tıklayıp dosyayı indirin ve bir klasöre çıkarın.
2. Klasörün içindeki **`kur.bat`** dosyasına çift tıklayın. *(Sanal ortamı oluşturur ve gerekli kütüphaneleri otomatik kurar.)*
3. Kurulum bittikten sonra **`baslat.vbs`** dosyasına çift tıklayarak Kapsül'ü arka planda (konsol penceresi olmadan) başlatın.

### 2. Manuel Kurulum (Terminal)

```bash
git clone https://github.com/emreswq7-bit/kapsul.git
cd kapsul
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

## Kullanım İpuçları

- Kapsüle **sol tıklayarak** kontrol panelini açıp kapatabilirsiniz.
- Kapsüle **sağ tıklayarak** *Ayarlar*, *Uyku modu* ve *Kapat* seçeneklerine ulaşabilirsiniz.
- Konumunu değiştirmek için **Ayarlar → Özelleştirme → Hareket ettirme modu**nu açıp kaydedin, kapsülü istediğiniz kenara sürükleyin ve bitirmek için üzerindeki tik işaretine tıklayın.

## Gizlilik ve Şeffaflık

- Tüm kaynak kod açıktır; uygulama internete hiçbir veri göndermez ve yalnızca yerel Windows API'lerini (`winsdk` / `winrt`, `pycaw`, `psutil`, `PySide6`) kullanır.
- *Windows ile başlat* seçeneği aktifken `HKEY_CURRENT_USER\Software\Microsoft\Windows\CurrentVersion\Run` altına yalnızca `Kapsul` başlatma girdisi ekler; ayarlardaki **Silme modu** ile tüm kayıtlar kaldırılabilir.

## İletişim ve Bağlantılar

- Sosyal medya hesaplarım, videolarım ve diğer bağlantılarım: [worp.me/syroxx](https://worp.me/syroxx)

## Lisans

Bu proje [MIT Lisansı](LICENSE) ile lisanslanmıştır.
