@echo off
setlocal EnableExtensions

REM Operator convenience launcher for DME API + /demo in Windows Anaconda Prompt / CMD.
REM Security policy:
REM - Requires DME_API_KEY in the environment (never printed or hardcoded).
REM - Binds loopback only (127.0.0.1, localhost, or ::1); does not relax remote HTTP/TLS policy.

if "%DME_API_KEY%"=="" (
  echo Set DME_API_KEY in the environment before launching DME. 1>&2
  exit /b 2
)

if "%DME_CONDA_ENV%"=="" set "DME_CONDA_ENV=DME"
if "%DME_HOST%"=="" set "DME_HOST=127.0.0.1"
if "%DME_PORT%"=="" set "DME_PORT=9012"

set "LOOPBACK_OK=0"
if /i "%DME_HOST%"=="127.0.0.1" set "LOOPBACK_OK=1"
if /i "%DME_HOST%"=="localhost" set "LOOPBACK_OK=1"
if /i "%DME_HOST%"=="::1" set "LOOPBACK_OK=1"
if "%LOOPBACK_OK%"=="0" (
  echo Refusing non-loopback DME_HOST "%DME_HOST%". Use 127.0.0.1, localhost, or ::1. 1>&2
  exit /b 2
)

where conda >nul 2>&1
if errorlevel 1 (
  echo Conda executable not found in PATH. Run from Anaconda Prompt or add conda to PATH. 1>&2
  exit /b 127
)

conda run --no-capture-output -n "%DME_CONDA_ENV%" python -m uvicorn dme.api:app --host "%DME_HOST%" --port "%DME_PORT%"
exit /b %ERRORLEVEL%
