@echo off
setlocal
cd /d "%~dp0" || exit /b 1
call :run %*
if errorlevel 1 (
  if "%~1"=="" pause
  exit /b 1
)
exit /b 0

:run
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" -I launch.py %*
  exit /b
)
for %%V in (3.12 3.11) do (
  py -%%V -I -c "import venv,ensurepip" >nul 2>&1
  if not errorlevel 1 (
    py -%%V -I launch.py %*
    exit /b
  )
)
set "bundled=%USERPROFILE%\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
if exist "%bundled%" (
  "%bundled%" -I launch.py %*
  exit /b
)
echo Install 64-bit Python 3.12 with the Python launcher, then run Start.cmd again.
echo Codex can help with setup. See README.md.
echo Instala Python 3.12 de 64 bits con el lanzador de Python y vuelve a abrir Start.cmd. Consulta LEEME.md.
exit /b 1
