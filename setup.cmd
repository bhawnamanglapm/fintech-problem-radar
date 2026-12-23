@echo off
cd /d "%~dp0"
echo [1/3] Python packages
if not exist backend\.venv py -3.12 -m venv backend\.venv || goto :fail
backend\.venv\Scripts\python.exe -m pip install -r backend\requirements-dev.txt || goto :fail
echo [2/3] Frontend packages
pushd frontend
call yarn install --frozen-lockfile || goto :fail
popd
echo [3/3] Settings file
if not exist backend\.env copy backend\.env.example backend\.env
echo.
echo Setup finished. Now fill in backend\.env
exit /b 0
:fail
echo.
echo Setup stopped. Read the error above.
exit /b 1
