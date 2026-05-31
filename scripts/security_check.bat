@echo off
REM Security analysis script for UEBA system (Windows)

echo === UEBA Security Analysis ===
echo.

REM Run Bandit SAST
echo Running Bandit (SAST)...
python -m bandit -r src/ -f screen
echo.

REM Run Safety check
echo Running Safety (dependency check)...
python -m safety check
echo.

echo === Security Analysis Complete ===
