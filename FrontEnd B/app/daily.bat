@echo off
setlocal
@REM  compile frontend before running: g++ -o distribution-system *.cpp
@REM ./daily.bat currentaccounts.txt availablegames.txt gamescollection.txt sessions/day1 daily_output/day1

@REM  changes current working directory to the folder the script is located in
cd /d "%~dp0"

@REM  Informs user on how to run script if they don't use the correct amount of args
if "%~5"=="" (
    echo Enter: ./daily.bat currentaccounts.txt availablegames.txt gamescollection.txt sessions/day1 daily_output/day1
    exit /b 1
)

@REM  sets the files and folders based on the user's inputted args
set "ACCOUNTS_FILE=%~1"
set "GAMES_FILE=%~2"
set "GAMECOLLECTION_FILE=%~3"
set "SESSION_INPUT_FOLDER=%~4"
set "OUTPUT_FOLDER=%~5"

if not exist "%OUTPUT_FOLDER%" mkdir "%OUTPUT_FOLDER%"

@REM saves copies of the input data files
set "OUTPUT_ACCOUNTS_FILE=%OUTPUT_FOLDER%\currentaccounts.txt"
set "OUTPUT_GAMES_FILE=%OUTPUT_FOLDER%\availablegames.txt"
set "OUTPUT_GAMECOLLECTION_FILE=%OUTPUT_FOLDER%\gamescollection.txt"

@REM copies input data files into the output folder
copy /y "%ACCOUNTS_FILE%" "%OUTPUT_ACCOUNTS_FILE%" >nul
copy /y "%GAMES_FILE%" "%OUTPUT_GAMES_FILE%" >nul
copy /y "%GAMECOLLECTION_FILE%" "%OUTPUT_GAMECOLLECTION_FILE%" >nul

@REM  sets the merged daily transaction file and deletes previous ones
set "MERGED_DAILY_TRANSACTION_FILE=%OUTPUT_FOLDER%\MergedDailyTransactions.atf"
if exist "%MERGED_DAILY_TRANSACTION_FILE%" del "%MERGED_DAILY_TRANSACTION_FILE%"

echo.
echo Running Frontend For Daily Sessions...
echo.

@REM  goes through each .in file (session input files) in the folder that contains the sessions
for %%F in ("%SESSION_INPUT_FOLDER%\*.in") do (
    @REM  checks if files exist to prevent errors
    if exist "%%~fF" (
        @REM  runs the frontend using the session files as input, which will then create a transaction file
        call :RunSession "%%~fF"

        @REM  informs user of an error
        if errorlevel 1 (
            echo ERROR: Failed Frontend Session
            exit /b 1
        )
    )
)

echo.
echo Daily FrontEnd Sessions Complete

@REM  adds the final 00 ending transaction to the merged daily transaction file
echo 00>>"%MERGED_DAILY_TRANSACTION_FILE%"

echo Merged Daily Transaction File Has Been Made
echo.

@REM  runs the backend using the merged daily transaction file as input
python backend.py "%OUTPUT_ACCOUNTS_FILE%" "%OUTPUT_GAMES_FILE%" "%OUTPUT_GAMECOLLECTION_FILE%" "%MERGED_DAILY_TRANSACTION_FILE%"

@REM  informs user of an error
if errorlevel 1 (
    echo ERROR: Backend Failure
    exit /b 1
)

@REM  informs user of the backend successfully applying the merged daily transaction changes to the input data files
echo.
echo Backend Updated Data Based On Merged Transactrions Daily Sessions
echo.
echo Updated data files located in: %OUTPUT_FOLDER%

exit /b 0


@REM  handles running a frontend session and merges daily transactions
:RunSession
set "USER_INPUT_FILE=%~1"
set "SESSION=%~n1"
set "TRANSACTION_FILE=%OUTPUT_FOLDER%\%SESSION%_transactions.atf"

echo Current Session: %SESSION%

@REM  delete previous trnasaction files
if exist "%TRANSACTION_FILE%" del "%TRANSACTION_FILE%"

@REM  runs the frontend, and uses the session input as user input
distribution-system.exe "%OUTPUT_ACCOUNTS_FILE%" "%OUTPUT_GAMES_FILE%" "%OUTPUT_GAMECOLLECTION_FILE%" "%TRANSACTION_FILE%" < "%USER_INPUT_FILE%"

@REM  informs user of a failure for a specific session
if errorlevel 1 (
    echo ERROR: %SESSION% Failure
    exit /b 1
)

@REM  adds a transaction to the merged daily transaction file
type "%TRANSACTION_FILE%" >> "%MERGED_DAILY_TRANSACTION_FILE%"

exit /b 0