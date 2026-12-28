@echo off
cd /d "%~dp0"
pip install -r requirements.txt || goto :err
if not exist hand_landmarker.task (echo hand_landmarker.task file eka me folder ekata danna & goto :err)
python extract_landmarks.py || goto :err
python train.py || goto :err
python -m uvicorn app:app --host 0.0.0.0 --port 8000
:err
pause
