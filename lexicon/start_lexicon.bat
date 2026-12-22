@echo off
if not defined ENGLISH_CARD_HIDDEN (
  setlocal
  set ENGLISH_CARD_HIDDEN=1
  pushd "%~dp0"
  start "" pythonw.exe -c "import subprocess,sys; subprocess.Popen(['cmd.exe','/d','/c',*sys.argv[1:]],creationflags=subprocess.CREATE_NO_WINDOW,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)" "%~nx0" %*
  popd
  exit /b
)
rem Starts the lexicon admin: API (8770), workers, and admin UI (5173).
rem First time: see README.md (PostgreSQL, .env, migration, npm install).
rem Workers run in lanes so network, model and picture work overlap: four
rem text workers and three picture labellers share the model server's four
rem slots (tagger\start_tagger.bat); two download pictures from Wikimedia.
rem run_worker.bat / run_api.bat restart a worker / the API when backend code changes (#285, #335).
rem Worker, API and UI output goes to lexicon\logs (card #992): the windows only show the log path.
cd /d "%~dp0"
if not exist logs mkdir logs
python -m alembic upgrade head >> logs\startup.log 2>&1 || goto :error
call run_api.bat
start /b "lexicon text 1" cmd /d /c worker\run_worker.bat text
start /b "lexicon text 2" cmd /d /c worker\run_worker.bat text
start /b "lexicon text 3" cmd /d /c worker\run_worker.bat text
start /b "lexicon text 4" cmd /d /c worker\run_worker.bat text
start /b "lexicon images 1" cmd /d /c worker\run_worker.bat images
start /b "lexicon images 2" cmd /d /c worker\run_worker.bat images
start /b "lexicon picture labels 1" cmd /d /c worker\run_worker.bat tags
start /b "lexicon picture labels 2" cmd /d /c worker\run_worker.bat tags
start /b "lexicon picture labels 3" cmd /d /c worker\run_worker.bat tags
start /b "lexicon UI" cmd /d /c "npm --prefix frontend run dev >> logs\ui.log 2>&1"
exit /b 0
:error
echo Migration failed. >> logs\startup.log
exit /b 1
