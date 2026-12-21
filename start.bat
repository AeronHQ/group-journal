@echo off
setlocal
pushd "%~dp0"
chcp 65001 >nul
where py >nul 2>nul
if errorlevel 1 goto direct
py -3 -X utf8 desktop.py
goto end
:direct
python -X utf8 desktop.py
:end
if errorlevel 1 pause
popd
