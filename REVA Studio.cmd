@echo off
cd /d "%~dp0"
call "%~dp0reva.cmd" studio open --browser
if errorlevel 1 pause
