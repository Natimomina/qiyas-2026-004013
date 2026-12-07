@echo off
REM Run this once from an Anaconda Prompt, inside the project folder.
REM The script stops at the first error so a failure is never hidden by a "finished" message.
call conda create -n cpi-sa python=3.12 -y
if errorlevel 1 goto :fail
call conda activate cpi-sa
if errorlevel 1 goto :fail
python -m pip install --upgrade pip
if errorlevel 1 goto :fail
python -m pip install -r requirements.txt
if errorlevel 1 goto :fail
python -m pip install -e .
if errorlevel 1 goto :fail
python -m cpi_sa.pipeline run --reset
if errorlevel 1 goto :fail
python -m pytest -q
if errorlevel 1 goto :fail
echo.
echo Setup finished successfully. Start the app with run_app.bat
exit /b 0
:fail
echo.
echo SETUP FAILED at the step above. Copy the error text and send it for help.
exit /b 1
