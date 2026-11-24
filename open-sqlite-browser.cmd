@echo off
rem ============================================================
rem  SQLite Browser launcher (kept pure ASCII on purpose)
rem  Double-click to start the local server and open the viewer
rem  in a standalone Edge/Chrome app window.
rem
rem  Extra arguments are passed through, e.g.
rem     --db "D:\data\my.db"      open another database
rem     --write                   start in read-write mode
rem     --browser chrome --tab    use a normal browser tab
rem ============================================================
setlocal
set "HERE=%~dp0"
set "APP=%HERE%sqlite_viewer.py"
if not exist "%APP%" set "APP=C:\Users\Administrator\WorkBuddy AI\spaces\2026_11_19_23-12-32\sqlite_viewer.py"
if not exist "%APP%" (
    echo [ERROR] sqlite_viewer.py not found next to this file.
    pause
    exit /b 1
)

set "PYW="
for /f "delims=" %%I in ('where pythonw 2^>nul') do (
    if not defined PYW set "PYW=%%I"
)
if not defined PYW (
    for /d %%D in ("%USERPROFILE%\.workbuddy-ai\binaries\python\versions\*") do (
        if exist "%%D\pythonw.exe" set "PYW=%%D\pythonw.exe"
    )
)
if not defined PYW (
    echo [ERROR] pythonw.exe not found. Install Python 3.9+ first.
    pause
    exit /b 1
)

start "" "%PYW%" "%APP%" %*
exit /b 0
