@echo off
setlocal EnableExtensions DisableDelayedExpansion
cd /d "%SystemRoot%\System32" || exit /b 1
set "MF_ROOT=%LOCALAPPDATA%\MusicFactory\1.1.0"
set "PYTHONUTF8=1"
set "MF_TEST="
if /i "%~1"=="--test" (
  set "MF_TEST=1"
  set "MF_ROOT=%~dp0.install-test\1.1.0"
)
set "PS=%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe"
if not defined MF_LANG (
  set "MF_LANG=en"
  "%PS%" -NoProfile -NonInteractive -Command "if ([Globalization.CultureInfo]::CurrentUICulture.TwoLetterISOLanguageName -eq 'es'){exit 0}else{exit 1}"
  if not errorlevel 1 set "MF_LANG=es"
)
if /i "%MF_LANG%"=="es" chcp 65001 >nul
if /i "%MF_LANG%"=="es" (echo Music Factory 1.1.0 - Instalación en Windows) else (echo Music Factory 1.1.0 - Windows setup)
if /i "%MF_LANG%"=="es" (echo Instalando en "%MF_ROOT%") else (echo Installing in "%MF_ROOT%")
if exist "%MF_ROOT%\.installed" goto launch
if exist "%MF_ROOT%\launch.py" goto python
if /i "%MF_LANG%"=="es" (echo Descargando el estudio y comprobando la huella SHA-256...) else (echo Downloading the studio and checking its SHA-256 digest...)
"%PS%" -NoProfile -NonInteractive -Command ^
  "$ErrorActionPreference='Stop'; $ProgressPreference='SilentlyContinue';" ^
  "$root=$env:MF_ROOT; if(Test-Path -LiteralPath $root){throw 'Destination already exists. No files replaced. La carpeta ya existe.'};" ^
  "$stage=Join-Path (Split-Path $root) ([guid]::NewGuid().ToString());" ^
  "New-Item -ItemType Directory -Path $stage -Force | Out-Null; $zip=Join-Path $stage 'studio.zip';" ^
  "try { [Net.ServicePointManager]::SecurityProtocol=[Net.SecurityProtocolType]::Tls12;" ^
  "Invoke-WebRequest -UseBasicParsing -Uri 'https://github.com/vialino/musicfactory/releases/download/v1.1.0/MusicFactory-1.1.0.zip' -OutFile $zip -TimeoutSec 180;" ^
  "if ([BitConverter]::ToString([Security.Cryptography.SHA256]::Create().ComputeHash([IO.File]::ReadAllBytes($zip))).Replace('-','') -ne '8AF9A4AB0CF5E4FDCD177A377DCEF11D80FE664C8331B07E4384A6442BAE6F27'){throw 'Invalid download. Stopping. Descarga no válida.'};" ^
  "Add-Type -AssemblyName System.IO.Compression.FileSystem; [IO.Compression.ZipFile]::ExtractToDirectory($zip,$stage);" ^
  "[IO.Directory]::Move((Join-Path $stage 'musicfactory-main'),$root)" ^
  "} finally {if(Test-Path -LiteralPath $zip){Remove-Item -LiteralPath $zip}; if(-not (Get-ChildItem -LiteralPath $stage -Force)){[IO.Directory]::Delete($stage)}}"
if errorlevel 1 goto failed
:python
if /i "%MF_LANG%"=="es" (echo Comprobando Python y las dependencias locales...) else (echo Checking Python and local dependencies...)
set "MF_PY=%MF_ROOT%\.venv\Scripts\python.exe"
if exist "%MF_PY%" goto setup
set "MF_PY=%USERPROFILE%\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
if exist "%MF_PY%" (
  "%MF_PY%" -I -c "import sys,venv,ensurepip;sys.exit(sys.version_info[:2] not in [(3,11),(3,12)])"
  if not errorlevel 1 goto setup
)
for %%V in (312 311) do (
  if exist "%LOCALAPPDATA%\Programs\Python\Python%%V\python.exe" (
    set "MF_PY=%LOCALAPPDATA%\Programs\Python\Python%%V\python.exe"
    goto setup
  )
)
for %%V in (3.12 3.11) do (
  py -%%V -I -c "import venv,ensurepip" >nul 2>&1
  if not errorlevel 1 (
    call "%MF_ROOT%\Start.cmd" --setup
    goto checked
  )
)
if defined MF_TEST goto failed
if /i "%MF_LANG%"=="es" (echo Instalando Python 3.12 para tu cuenta de Windows con WinGet...) else (echo Installing Python 3.12 for your Windows account using WinGet...)
winget install --id Python.Python.3.12 --exact --scope user --source winget
if errorlevel 1 goto failed
set "MF_PY=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
:setup
"%MF_PY%" -X utf8 -I "%MF_ROOT%\launch.py" --setup
:checked
if errorlevel 3 goto failed
if errorlevel 2 goto basic
if errorlevel 1 goto failed
goto ready
:basic
if /i "%MF_LANG%"=="es" (echo No se pudieron instalar los sonidos opcionales. Comprobando el modo básico con la guitarra incluida.) else (echo Optional sounds failed. Checking basic mode with the bundled guitar.)
"%MF_ROOT%\.venv\Scripts\python.exe" -X utf8 -I "%MF_ROOT%\launch.py" --setup --basic
if errorlevel 1 goto failed
goto launch
:ready
echo 1.1.0>"%MF_ROOT%\.installed"
:launch
if defined MF_TEST goto verify
cd /d "%MF_ROOT%" || goto failed
"%PS%" -NoProfile -NonInteractive -Command "$link=Join-Path ([Environment]::GetFolderPath('Programs')) 'Music Factory 1.1.0.lnk'; if(-not (Test-Path -LiteralPath $link)){ $s=(New-Object -ComObject WScript.Shell).CreateShortcut($link); $s.TargetPath=Join-Path $env:MF_ROOT 'Start.cmd'; $s.WorkingDirectory=$env:MF_ROOT; $s.Save() }"
if errorlevel 1 echo Could not create the Start menu shortcut. Use Start.cmd in the installation folder. Abre Start.cmd desde la carpeta de instalación.
where.exe codex >nul 2>&1
if not errorlevel 1 call codex app "%MF_ROOT%"
if /i "%MF_LANG%"=="es" (echo Mantén esta ventana abierta mientras usas el estudio.) else (echo Keep this window open while making music.)
".venv\Scripts\python.exe" server.py
if errorlevel 1 goto failed
exit /b 0
:failed
if /i "%MF_LANG%"=="es" (echo Error al instalar o iniciar. Revisa el mensaje anterior y vuelve a intentarlo. Tus proyectos se conservan.) else (echo Setup or launch failed. Check the message above and retry. Existing projects are preserved.)
if not defined MF_TEST pause
exit /b 1
:verify
cd /d "%MF_ROOT%" || exit /b 1
".venv\Scripts\python.exe" -c "import server, compose; print(server.PARTS)"
exit /b %errorlevel%
