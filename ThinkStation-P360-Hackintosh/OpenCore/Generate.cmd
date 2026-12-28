@echo off
setlocal
pushd "%~dp0" || exit /b 1
echo P360 - Read README.md first. Keep Local-P360 private.
py -3 -I -B -X utf8 prepare.py
set "result=%ERRORLEVEL%"
popd
pause
exit /b %result%
