@echo off
setlocal
echo ========================================
echo  PhotoCraft AI Connector - Run Integration Tests
echo ========================================
echo.

:: Check if uv is installed
where uv >nul 2>nul
if %ERRORLEVEL% neq 0 (
    echo ERROR: uv is not installed or not in PATH
    echo Please install uv first: https://docs.astral.sh/uv/getting-started/installation/
    exit /b 1
)

echo Running integration tests...
echo.
if /i "%~1"=="--watcher" set "TICKETS_WATCHER_COMMAND_RUN=1"
set "PYTEST_TIMEOUT_ARG="
if "%TICKETS_WATCHER_COMMAND_RUN%"=="1" set "PYTEST_TIMEOUT_ARG= --timeout=120"
uv run pytest -v tests/integration -v%PYTEST_TIMEOUT_ARG%
set TESTRESULT=%ERRORLEVEL%
if %TESTRESULT% neq 0 (
    echo.
    echo ========================================
    echo  Some tests failed!
    echo ========================================
) else (
    echo.
    echo ========================================
    echo  All tests passed!
    echo ========================================
)
echo.
exit /b %TESTRESULT%
