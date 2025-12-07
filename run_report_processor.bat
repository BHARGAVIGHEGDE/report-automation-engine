@echo off
echo Checking if Python is installed...

python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed!
    echo Please install Python from https://www.python.org/downloads/
    pause
    exit /b 1
)

python --version
echo Python is installed!
echo.

echo Checking packages availability...
pip --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: pip is not available
    echo.
    echo Running fast package installation...
    call install_packages_fast.bat
    echo.
    echo Checking packages again after installation...
    pip --version >nul 2>&1
    if errorlevel 1 (
        echo ERROR: pip still not available after installation
        pause
        exit /b 1
    )
)

echo.
echo Testing if required modules are installed...
python -c "import pyodbc, pandas" >nul 2>&1
if errorlevel 1 (
    echo.
    echo Required modules are missing. Running fast installation...
    call install_packages_fast.bat
    echo.
    echo Testing modules again...
    python -c "import pyodbc, pandas" >nul 2>&1
    if errorlevel 1 (
        echo ERROR: Required modules still not available after installation
        pause
        exit /b 1
    )
)

echo.
echo All required packages are available!
echo.

echo Running installation test...
call test_installation.py


python main.py

if errorlevel 1 (
    echo.
    echo Application encountered an error
    echo Check the log file 'report_processor.log' for details
    pause
)
