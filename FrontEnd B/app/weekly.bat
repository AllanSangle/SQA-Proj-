
@echo off
setlocal EnableDelayedExpansion

cd /d "%~dp0"
@REM  in terminal: compile frontend: g++ -o distribution-system *.cpp
@REM  Then enter: ./weekly.bat
set "WEEKLY_OUTPUT=weekly_output"

@REM delete previous weekly outputs
if exist "%WEEKLY_OUTPUT%" rmdir /s /q "%WEEKLY_OUTPUT%"

@REM create weekly output folder
mkdir "%WEEKLY_OUTPUT%"

@REM  saves copies of the input data files
copy /y "%ACCOUNTS_FILE%" "%OUTPUT_ACCOUNTS_FILE%" >nul
copy /y "%GAMES_FILE%" "%OUTPUT_GAMES_FILE%" >nul
copy /y "%GAMECOLLECTION_FILE%" "%OUTPUT_GAMECOLLECTION_FILE%" >nul

@REM runs it for five days of sessions
for %%D in (1 2 3 4 5) do (
    call :RunDay %%D

    if errorlevel 1 (
        echo ERROR: Sessions for day %%D failed to be processed
        exit /b 1
    )
)

echo.
echo Updated data for the weekly sessions
echo.
echo Output folder location: %WEEKLY_OUTPUT%

exit /b 0

@REM  allows for running multiple daily scripts using data from the previous day
:RunDay
set "DAY=%~1"
set "DAY_OUTPUT=%WEEKLY_OUTPUT%\day!DAY!"
set "SESSION_FOLDER=sessions\day!DAY!"

echo.
echo Day !DAY!
echo.

@REM create folder for the daily output of that day of the week
mkdir "!DAY_OUTPUT!"

@REM uses the input data files from the correct day (original data for first day, then the previous day for the rest)
if "!DAY!"=="1" (
    set "INPUT_ACCOUNTS=currentaccounts.txt"
    set "INPUT_GAMES=availablegames.txt"
    set "INPUT_COLLECTION=gamescollection.txt"
) else (
    set /a PREVIOUS_DAY=!DAY!-1
    set "INPUT_ACCOUNTS=%WEEKLY_OUTPUT%\day!PREVIOUS_DAY!\currentaccounts.txt"
    set "INPUT_GAMES=%WEEKLY_OUTPUT%\day!PREVIOUS_DAY!\availablegames.txt"
    set "INPUT_COLLECTION=%WEEKLY_OUTPUT%\day!PREVIOUS_DAY!\gamescollection.txt"
)

@REM run daily scripy
call daily.bat "!INPUT_ACCOUNTS!" "!INPUT_GAMES!" "!INPUT_COLLECTION!" "!SESSION_FOLDER!" "!DAY_OUTPUT!"

if errorlevel 1 exit /b 1

echo Day !DAY! complete

exit /b 0
