@echo off
cd /d "%~dp0"
python main.py
if %errorlevel% neq 0 (
    echo.
    echo [错误] 程序异常退出，错误码: %errorlevel%
    echo 请检查 scheduler_sent.log 和 CRASH_REPORT.txt
    echo 确保已安装依赖: pip install -r requirements.txt
    pause
)
