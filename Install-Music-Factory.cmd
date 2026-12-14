@echo off
setlocal EnableExtensions DisableDelayedExpansion
cd /d "%SystemRoot%\System32" || exit /b 1
set "MF_ROOT=%LOCALAPPDATA%\MusicFactory\1.0.0"
set "MF_TEST="
if /i "%~1"=="--test" (
  set "MF_TEST=1"
  set "MF_ROOT=%~dp0.install-test\1.0.0"
)
set "PS=%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe"
echo Music Factory 1.0.0 - Windows setup
echo Installing in "%MF_ROOT%"
if exist "%MF_ROOT%\.installed" goto launch
if exist "%MF_ROOT%\launch.py" goto python
echo Downloading the studio and checking its SHA-256 digest...
"%PS%" -NoProfile -NonInteractive -Command ^
  "$ErrorActionPreference='Stop'; $ProgressPreference='SilentlyContinue';" ^
  "$root=$env:MF_ROOT; if(Test-Path -LiteralPath $root){throw 'Destination already exists. No files replaced.'};" ^
  "$stage=Join-Path (Split-Path $root) ([guid]::NewGuid().ToString());" ^
  "New-Item -ItemType Directory -Path $stage -Force | Out-Null; $zip=Join-Path $stage 'studio.zip';" ^
  "try { [Net.ServicePointManager]::SecurityProtocol=[Net.SecurityProtocolType]::Tls12;" ^
  "Invoke-WebRequest -UseBasicParsing -Uri 'https://github.com/vialino/musicfactory/releases/download/v1.0.0/MusicFactory-1.0.0.zip' -OutFile $zip -TimeoutSec 180;" ^
  "if ([BitConverter]::ToString([Security.Cryptography.SHA256]::Create().ComputeHash([IO.File]::ReadAllBytes($zip))).Replace('-','') -ne '342235E6E93FE12046099E653530BB4B368C27291CC335693F67F27FD7A088C9'){throw 'Invalid download. Stopping.'};" ^
  "Add-Type -AssemblyName System.IO.Compression.FileSystem; [IO.Compression.ZipFile]::ExtractToDirectory($zip,$stage);" ^
  "[IO.Directory]::Move((Join-Path $stage 'musicfactory-main'),$root)" ^
  "} finally {if(Test-Path -LiteralPath $zip){Remove-Item -LiteralPath $zip}; if(-not (Get-ChildItem -LiteralPath $stage -Force)){[IO.Directory]::Delete($stage)}}"
if errorlevel 1 goto failed
:python
echo Checking Python and local dependencies...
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
echo Installing Python 3.12 for your Windows account using WinGet...
winget install --id Python.Python.3.12 --exact --scope user --source winget
if errorlevel 1 goto failed
set "MF_PY=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
:setup
"%MF_PY%" -I "%MF_ROOT%\launch.py" --setup
:checked
if errorlevel 3 goto failed
if errorlevel 2 goto basic
if errorlevel 1 goto failed
goto ready
:basic
echo Optional sounds failed. Checking basic mode with the bundled guitar.
"%MF_ROOT%\.venv\Scripts\python.exe" -I "%MF_ROOT%\launch.py" --setup --basic
if errorlevel 1 goto failed
goto launch
:ready
echo 1.0.0>"%MF_ROOT%\.installed"
:launch
if defined MF_TEST goto verify
cd /d "%MF_ROOT%" || goto failed
"%PS%" -NoProfile -NonInteractive -Command "$link=Join-Path ([Environment]::GetFolderPath('Programs')) 'Music Factory 1.0.0.lnk'; if(-not (Test-Path -LiteralPath $link)){ $s=(New-Object -ComObject WScript.Shell).CreateShortcut($link); $s.TargetPath=Join-Path $env:MF_ROOT 'Start.cmd'; $s.WorkingDirectory=$env:MF_ROOT; $s.Save() }"
if errorlevel 1 echo Could not create the Start menu shortcut. Use Start.cmd in the installation folder.
where.exe codex >nul 2>&1
if not errorlevel 1 call codex app "%MF_ROOT%"
echo Keep this window open while making music.
".venv\Scripts\python.exe" server.py
if errorlevel 1 goto failed
exit /b 0
:failed
echo Setup or launch failed. Check the message above and retry. Existing projects are preserved.
if not defined MF_TEST pause
exit /b 1
:verify
cd /d "%MF_ROOT%" || exit /b 1
".venv\Scripts\python.exe" -c "import server, compose; print(server.PARTS)"
exit /b %errorlevel%
