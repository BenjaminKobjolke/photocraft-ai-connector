@echo off
REM Runs the command in the caller's folder, so relative paths work from anywhere.
uv run --project "%~dp0." photocraft-connector %*
exit /b %ERRORLEVEL%
