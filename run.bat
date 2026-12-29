@echo off
REM ==========================================================================
REM  SLSL two-way communication system - one-click setup and start (Windows)
REM
REM    run.bat            set up (first time), train if needed, start the app
REM    run.bat train      force: prepare dataset + train again
REM    run.bat eval       run the RAG evaluation
REM    run.bat legacy     start the older prototype (prototype\app_all.py, /teach) on :8001
REM ==========================================================================
setlocal
cd /d "%~dp0"
chcp 65001 >nul
set PYTHONIOENCODING=utf-8
set GLOG_minloglevel=2

REM The project folder name contains a non-ASCII dash, which breaks
REM "python -m venv" inside it. The virtual environment therefore lives in
REM %USERPROFILE%\.venvs\slsl (override with SLSL_VENV).
if "%SLSL_VENV%"=="" set SLSL_VENV=%USERPROFILE%\.venvs\slsl
set PY=%SLSL_VENV%\Scripts\python.exe

if not exist "%PY%" (
  echo [1/5] Creating virtual environment in %SLSL_VENV% ...
  python -m venv "%SLSL_VENV%" || goto :err
)
echo [2/5] Installing / checking dependencies ...
"%PY%" -m pip install --disable-pip-version-check -q -r requirements.txt || goto :err

if not exist .env (
  copy .env.example .env >nul
  echo Created .env from .env.example - set DATASET_PATH in it if your dataset is elsewhere.
)

if /i "%1"=="legacy" (
  pushd prototype
  "%PY%" -m uvicorn app_all:app --host 0.0.0.0 --port 8001
  popd
  goto :end
)
if /i "%1"=="eval" (
  "%PY%" -m slsl.rag.evaluate
  goto :end
)

if /i "%1"=="train" goto :train
if not exist artifacts\models\slsl_recognizer.joblib goto :train
goto :start

:train
echo [3/5] Checking the dataset and selected classes ...
"%PY%" -m scripts.inspect_dataset --select || goto :nodata
echo [4/5] Extracting landmarks + copying sign videos (about 15-30 min the first time) ...
"%PY%" -m scripts.prepare_dataset || goto :err
echo [5/5] Training and evaluating the recognition model ...
"%PY%" -m scripts.train_selected || goto :err

:start
echo.
echo Starting the app:  http://localhost:8000/app
echo (from a phone on the same Wi-Fi: http://^<this PC's IP^>:8000/app - camera needs HTTPS or localhost)
"%PY%" -m uvicorn main:app --host 0.0.0.0 --port 8000
goto :end

:nodata
echo.
echo The SSL400 dataset was not found. Download it from
echo   https://www.kaggle.com/datasets/yohanabhishek/ssl400-dynamic-sri-lankan-sign-language-dataset
echo extract "Dataset - Original" to a folder WITHOUT special characters
echo (for example D:\SLSL-Data\SSL400) and set DATASET_PATH in .env.
goto :err

:err
echo.
echo Something went wrong - read the messages above.
pause
exit /b 1

:end
endlocal
