@echo off
setlocal EnableExtensions
chcp 65001 >nul
cd /d "%~dp0"

echo.
echo ============================================================
echo   MEDIA DOWNLOADER 3.0 - GERADOR DO EXECUTAVEL WINDOWS
echo ============================================================
echo.

where python >nul 2>nul
if errorlevel 1 (
  echo ERRO: Python nao foi encontrado.
  echo Instale Python 3.11 ou superior em https://www.python.org/downloads/
  echo Marque a opcao para adicionar Python ao PATH durante a instalacao.
  pause
  exit /b 1
)

if not exist ".venv-build\Scripts\python.exe" (
  echo [1/5] Criando ambiente isolado de compilacao...
  python -m venv .venv-build
  if errorlevel 1 goto :failed
)
set "PY=.venv-build\Scripts\python.exe"

echo [2/5] Instalando yt-dlp, PyInstaller e Pillow...
"%PY%" -m pip install --upgrade pip
if errorlevel 1 goto :failed
"%PY%" -m pip install --upgrade yt-dlp pyinstaller pillow
if errorlevel 1 goto :failed

if not exist "vendor\ffmpeg\bin\ffmpeg.exe" (
  echo [3/5] Baixando FFmpeg Essentials para Windows...
  if not exist "vendor\ffmpeg\bin" mkdir "vendor\ffmpeg\bin"
  powershell -NoProfile -ExecutionPolicy Bypass -Command "$ErrorActionPreference='Stop'; $zip=Join-Path $env:TEMP 'media-downloader-ffmpeg.zip'; $dst=Join-Path $env:TEMP 'media-downloader-ffmpeg'; Invoke-WebRequest -Uri 'https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip' -OutFile $zip; if (Test-Path $dst) { Remove-Item $dst -Recurse -Force }; Expand-Archive -LiteralPath $zip -DestinationPath $dst -Force; $ff=Get-ChildItem -Path $dst -Filter ffmpeg.exe -Recurse | Select-Object -First 1; if (-not $ff) { throw 'ffmpeg.exe nao encontrado no pacote' }; $fp=Join-Path $ff.DirectoryName 'ffprobe.exe'; if (-not (Test-Path $fp)) { throw 'ffprobe.exe nao encontrado no pacote' }; Copy-Item $ff.FullName 'vendor\ffmpeg\bin\ffmpeg.exe' -Force; Copy-Item $fp 'vendor\ffmpeg\bin\ffprobe.exe' -Force; Remove-Item $zip -Force; Remove-Item $dst -Recurse -Force"
  if errorlevel 1 goto :failed
) else (
  echo [3/5] FFmpeg ja esta presente; pulando download.
)

if not exist "vendor\ffmpeg\bin\ffprobe.exe" (
  echo ERRO: ffprobe.exe nao foi encontrado.
  goto :failed
)

echo [4/5] Criando icone do aplicativo...
"%PY%" make_icon.py
if errorlevel 1 goto :failed

echo [5/5] Compilando executavel independente...
"%PY%" -m PyInstaller --noconfirm --clean --onefile --windowed --name MediaDownloader --icon app_icon.ico --collect-all yt_dlp --add-binary "vendor\ffmpeg\bin\ffmpeg.exe;." --add-binary "vendor\ffmpeg\bin\ffprobe.exe;." media_downloader_v3.py
if errorlevel 1 goto :failed

echo.
echo ============================================================
echo   CONCLUIDO!
echo   Executavel: dist\MediaDownloader.exe
echo ============================================================
echo.
echo Copie o arquivo MediaDownloader.exe para a pasta desejada.
echo Ele ja inclui Python, yt-dlp e FFmpeg; o computador de destino
echo O computador de destino nao precisa ter esses componentes instalados.
echo.
pause
exit /b 0

:failed
echo.
echo A compilacao encontrou um erro. Leia as mensagens acima.
echo Verifique a conexao com a internet e tente novamente.
pause
exit /b 1
