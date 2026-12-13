@echo off
setlocal
cd /d "%~dp0"

set "PY="
where python >nul 2>&1 && python -c "import sys" >nul 2>&1 && set "PY=python"
if "%PY%"=="" (
    where py >nul 2>&1 && py -3 -c "import sys" >nul 2>&1 && set "PY=py -3"
)

if "%PY%"=="" (
    echo [HATA] Bilgisayarinizda Python bulunamadi.
    echo Lutfen https://www.python.org/downloads/ adresinden Python 3.10 veya uzeri kurun.
    echo Kurulum sirasinda "Add Python to PATH" kutusunu isaretlemeyi unutmayin.
    pause
    exit /b 1
)

echo [1/3] Sanal ortam (venv) olusturuluyor...
%PY% -m venv venv
if errorlevel 1 (
    echo [HATA] Sanal ortam olusturulamadi.
    pause
    exit /b 1
)

echo [2/3] Paket yoneticisi guncelleniyor...
venv\Scripts\python.exe -m pip install --upgrade pip

echo [3/3] Gerekli kutuphaneler kuruluyor (biraz surebilir)...
venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 (
    echo [HATA] Kutuphaneler kurulurken bir sorun olustu. Internet baglantinizi kontrol edin.
    pause
    exit /b 1
)

echo.
echo Kurulum basariyla tamamlandi!
echo Uygulamayi baslatmak icin "baslat.vbs" dosyasina cift tiklayabilirsiniz.
pause
