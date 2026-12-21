@echo off
cd /d "%~dp0"
set "PY=python"
where py >nul 2>nul && set "PY=py -3"
if not exist ".venv-win\Scripts\python.exe" (
  %PY% -m venv .venv-win
  if errorlevel 1 goto nopython
)
".venv-win\Scripts\python.exe" -m pip install -q --disable-pip-version-check -r requirements.txt
if errorlevel 1 goto failed
".venv-win\Scripts\python.exe" app.py
if errorlevel 1 goto failed
goto :eof
:nopython
echo No se pudo crear el entorno. Instala Python 3.10 o posterior, de 64 bits, desde python.org.
pause
exit /b 1
:failed
echo La demo se detuvo con un error. Lee el mensaje de arriba y el README.
pause
exit /b 1
