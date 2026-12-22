@echo off
if not defined ENGLISH_CARD_HIDDEN (
  setlocal
  set ENGLISH_CARD_HIDDEN=1
  pushd "%~dp0"
  start "" pythonw.exe -c "import subprocess,sys; subprocess.Popen(['cmd.exe','/d','/c',*sys.argv[1:]],creationflags=subprocess.CREATE_NO_WINDOW,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)" "%~nx0" %*
  popd
  exit /b
)
cd /d "%~dp0"
python start_services.py
exit /b %errorlevel%
