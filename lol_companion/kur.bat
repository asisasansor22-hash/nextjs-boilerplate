@echo off
cd /d "%~dp0"
set "PY="
py -3 -c "import sys; sys.exit(sys.version_info < (3, 12))" >nul 2>&1 && set "PY=py -3"
if not defined PY python -c "import sys; sys.exit(sys.version_info < (3, 12))" >nul 2>&1 && set "PY=python"
if not defined PY (
  echo Python 3.12 veya ustu bulunamadi. https://www.python.org/downloads/ adresinden kurun.
  if not defined CI pause
  exit /b 1
)
if not exist ".venv\Scripts\python.exe" %PY% -m venv .venv || goto :hata
".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto :hata
echo.
echo Kurulum tamam. baslat.bat ile acin.
if not defined CI pause
exit /b 0
:hata
echo Kurulum basarisiz. Yukaridaki hata iletisine bakin.
if not defined CI pause
exit /b 1
