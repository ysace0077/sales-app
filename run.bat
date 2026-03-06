@echo off
set CONDA_PATH=C:\Users\3vict\anaconda3
call "%CONDA_PATH%\Scripts\activate.bat" "%CONDA_PATH%"
pip install fastapi uvicorn openpyxl pandas psycopg2-binary -q
cd /d "%~dp0"
python upload_excel.py
if %errorlevel% neq 0 pause & exit /b 1
start /b cmd /c "timeout /t 3 >nul && start http://localhost:8000"
python server.py
pause
