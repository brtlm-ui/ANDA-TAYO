@echo off
REM ===================================================================
REM  Anda Tayo - one-time setup (double-click this file)
REM  Needs: Python (added to PATH) and XAMPP with MySQL STARTED.
REM  It is safe to run again; it skips anything already done.
REM ===================================================================
setlocal
cd /d "%~dp0"
if exist "%~dp0email_config.bat" call "%~dp0email_config.bat"
if defined EMAIL_HOST_USER if /i "%DEFAULT_FROM_EMAIL%"=="%EMAIL_HOST_USER%" set "DEFAULT_FROM_EMAIL=Anda Tayo <%EMAIL_HOST_USER%>"
echo.
echo ===== Anda Tayo setup =====
echo.

REM --- 1. Python --------------------------------------------------------
where python >nul 2>nul
if errorlevel 1 (
    echo [X] Python was not found. Install Python and tick "Add python.exe to PATH".
    goto :fail
)

REM --- 2. XAMPP MySQL ---------------------------------------------------
set "MYSQL=C:\xampp\mysql\bin\mysql.exe"
if not exist "%MYSQL%" (
    echo [X] XAMPP MySQL not found at %MYSQL%
    echo     If XAMPP is installed somewhere else, edit the MYSQL line in setup.bat.
    goto :fail
)
"%MYSQL%" -u root -e "SELECT 1" >nul 2>nul
if errorlevel 1 (
    echo [X] MySQL is not running. Open the XAMPP Control Panel, click Start next to MySQL,
    echo     then run setup.bat again.
    goto :fail
)
echo [1/5] Creating database andatayo_db (if it does not exist yet)...
"%MYSQL%" -u root -e "CREATE DATABASE IF NOT EXISTS andatayo_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
if errorlevel 1 goto :fail

REM --- 3. Virtual environment + packages ------------------------------
if not exist "venv\Scripts\python.exe" (
    echo [2/5] Creating the virtual environment ^(venv^)...
    python -m venv venv
    if errorlevel 1 goto :fail
) else (
    echo [2/5] Virtual environment already exists.
)
call "venv\Scripts\activate.bat"
echo [3/5] Installing packages (Django, mysqlclient, Pillow)...
python -m pip install --quiet --upgrade pip
python -m pip install --quiet -r requirements.txt
if errorlevel 1 goto :fail

REM --- 4. Database tables + demo data ----------------------------------
cd AndaTayo
echo [4/5] Creating the tables (migrate)...
python manage.py migrate
if errorlevel 1 goto :fail
echo [5/5] Loading demo spots and photos...
python manage.py seed_demo
if errorlevel 1 goto :fail
python manage.py seed_accounts
if errorlevel 1 goto :fail

REM --- Optional SMTP email configuration ------------------------------
echo.
set "CONFIGURE_EMAIL=n"
set /p "CONFIGURE_EMAIL=Configure SMTP email now? (y/n): "
if /i "%CONFIGURE_EMAIL%"=="y" (
    call :configure_email
    if errorlevel 2 goto :fail
    if errorlevel 1 goto :email_config_skipped
    call "%~dp0email_config.bat"
)
:email_config_skipped

REM --- 5. Admin account (optional) ------------------------------------
echo.
set "MAKEADMIN=n"
set /p "MAKEADMIN=Create an admin login now? (y/n): "
if /i "%MAKEADMIN%"=="y" python manage.py createsuperuser

echo.
echo ===== Setup done! =====
echo Next time, just double-click run.bat
echo Starting the site at http://127.0.0.1:8000/   (press Ctrl+C to stop)
echo.
python manage.py runserver
goto :eof

:fail
echo.
echo Setup stopped. Fix the problem above and run setup.bat again.
pause
exit /b 1

:configure_email
echo.
echo Enter your SMTP provider settings. Use an app password, not your usual account password.
echo The password will be visible while you type it.
if not defined EMAIL_HOST set "EMAIL_HOST=smtp.gmail.com"
set /p "EMAIL_HOST=SMTP host [%EMAIL_HOST%]: "
if not defined EMAIL_PORT set "EMAIL_PORT=587"
set /p "EMAIL_PORT=SMTP port [%EMAIL_PORT%]: "
if defined EMAIL_HOST_USER (
    set /p "EMAIL_HOST_USER=SMTP username/email [%EMAIL_HOST_USER%]: "
) else (
    set /p "EMAIL_HOST_USER=SMTP username/email: "
)
if not defined EMAIL_HOST_USER (
    echo No Gmail address entered. Keeping console email for this first setup.
    exit /b 1
)
if defined EMAIL_HOST_PASSWORD (
    set /p "EMAIL_HOST_PASSWORD=SMTP app password [saved; press Enter to keep]: "
) else (
    set /p "EMAIL_HOST_PASSWORD=SMTP app password: "
)
if not defined EMAIL_HOST_PASSWORD (
    echo No app password entered. Keeping console email for this first setup.
    exit /b 1
)
if not defined DEFAULT_FROM_EMAIL set "DEFAULT_FROM_EMAIL=Anda Tayo <%EMAIL_HOST_USER%>"
if /i "%DEFAULT_FROM_EMAIL%"=="%EMAIL_HOST_USER%" set "DEFAULT_FROM_EMAIL=Anda Tayo <%EMAIL_HOST_USER%>"
set /p "DEFAULT_FROM_EMAIL=From address [%DEFAULT_FROM_EMAIL%]: "
set "EMAIL_SECURITY=TLS"
if /i "%EMAIL_USE_SSL%"=="True" set "EMAIL_SECURITY=SSL"
set /p "EMAIL_SECURITY=Connection security, TLS or SSL [%EMAIL_SECURITY%]: "

set "EMAIL_USE_TLS=True"
set "EMAIL_USE_SSL=False"
if /i "%EMAIL_SECURITY%"=="SSL" (
    set "EMAIL_USE_TLS=False"
    set "EMAIL_USE_SSL=True"
)

set "EMAIL_CONFIG_TMP=%~dp0email_config.tmp"
if exist "%EMAIL_CONFIG_TMP%" del /q "%EMAIL_CONFIG_TMP%" >nul 2>nul
> "%EMAIL_CONFIG_TMP%" echo @echo off
>> "%EMAIL_CONFIG_TMP%" echo set "EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend"
>> "%EMAIL_CONFIG_TMP%" echo set "EMAIL_HOST=%EMAIL_HOST%"
>> "%EMAIL_CONFIG_TMP%" echo set "EMAIL_PORT=%EMAIL_PORT%"
>> "%EMAIL_CONFIG_TMP%" echo set "EMAIL_HOST_USER=%EMAIL_HOST_USER%"
>> "%EMAIL_CONFIG_TMP%" echo set "EMAIL_HOST_PASSWORD=%EMAIL_HOST_PASSWORD%"
>> "%EMAIL_CONFIG_TMP%" echo set "EMAIL_USE_TLS=%EMAIL_USE_TLS%"
>> "%EMAIL_CONFIG_TMP%" echo set "EMAIL_USE_SSL=%EMAIL_USE_SSL%"
>> "%EMAIL_CONFIG_TMP%" echo set "DEFAULT_FROM_EMAIL=%DEFAULT_FROM_EMAIL%"
if not exist "%EMAIL_CONFIG_TMP%" goto :email_config_save_failed
move /y "%EMAIL_CONFIG_TMP%" "%~dp0email_config.bat" >nul
if errorlevel 1 goto :email_config_save_failed
echo SMTP settings saved locally in email_config.bat.
exit /b 0

:email_config_save_failed
echo [X] Could not save email_config.bat in the project folder. Check folder permissions and try again.
exit /b 2
