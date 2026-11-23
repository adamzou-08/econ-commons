@echo off
setlocal
rem Keep the hook input available for the selected Python process.
cd /d "%~dp0.." || goto unavailable
set "probe=import sys; sys.exit(not sys.version_info >= (3, 9))"
python3 -c "%probe%" <nul >nul 2>nul
if "%errorlevel%"=="0" (
    set "max_python=python3"
    goto run
)
python -c "%probe%" <nul >nul 2>nul
if "%errorlevel%"=="0" (
    set "max_python=python"
    goto run
)
py -3 -c "%probe%" <nul >nul 2>nul
if "%errorlevel%"=="0" (
    set "max_python=py -3"
    goto run
)
goto unavailable

:run
if "%~1"=="allow" (
    %max_python% -X utf8 -m tutormax hook %2 %3 %4 2>nul
    exit /b 0
)
%max_python% -X utf8 -m tutormax hook %2 %3 %4
if "%errorlevel%"=="0" exit /b 0
if "%errorlevel%"=="2" exit /b 2

:unavailable
if not "%~1"=="block" exit /b 0
>&2 echo Max could not run the privacy check. Check Python 3.9+ and run doctor.
exit /b 2
