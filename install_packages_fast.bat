@echo off
echo Checking Python installation...
python --version >nul 2>&1
IF ERRORLEVEL 1 (
    echo  Python not found. Please install Python and try again.
    pause
    exit /b
)

echo.
echo Checking pip installation...
python -m pip --version >nul 2>&1
IF ERRORLEVEL 1 (
    echo   pip not found. Installing pip...
    curl -sS https://bootstrap.pypa.io/get-pip.py -o get-pip.py
    python get-pip.py
    del get-pip.py
)

echo.
echo Stopping any stuck installations...
taskkill /f /im python.exe >nul 2>&1

echo.
echo Installing packages with faster method...
echo.

echo Step 1: Upgrading pip...
python -m pip install --upgrade pip

echo.
echo Step 2: Installing core database packages...
python -m pip install "pyodbc>=4.0.39"

echo.
echo Step 3: Installing data processing packages...
python -m pip install "pandas>=1.5.0"

echo.
echo Step 4: Installing email service packages...
python -m pip install "sendgrid>=6.12.5"

echo.
echo Step 5: Installing SSL and HTTP packages...
python -m pip install "urllib3>=1.26.0"
python -m pip install "certifi>=2023.0.0"
python -m pip install "requests>=2.28.0"

echo.
echo Step 6: Installing additional dependencies...
python -m pip install "charset-normalizer>=2.0.0"
python -m pip install "idna>=2.5"

echo.
echo Step 7: Verifying installation...
python -c "import pyodbc; print(' pyodbc installed successfully')"
python -c "import pandas; print(' pandas installed successfully')"
python -c "import sendgrid; print(' sendgrid installed successfully')"
python -c "import urllib3; print(' urllib3 installed successfully')"
python -c "import certifi; print(' certifi installed successfully')"
python -c "import requests; print(' requests installed successfully')"

echo.
echo Step 8: Testing SendGrid email components...
python -c "from sendgrid.helpers.mail import Mail, Attachment, FileContent, FileName, FileType, Disposition; print('✓ SendGrid email components ready')"
pause
