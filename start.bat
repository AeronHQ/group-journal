@echo off
chcp 65001 >nul
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 goto usepython
py -3 main.py
goto finish
:usepython
where python >nul 2>nul
if errorlevel 1 goto missing
python main.py
goto finish
:missing
echo Для запуска установите Python 3 с сайта python.org.
:finish
pause
