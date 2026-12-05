@echo off
setlocal
set "PYTHONPATH=%~dp0..\src;%PYTHONPATH%"
if defined CLAUDE_PLUGIN_DATA if exist "%CLAUDE_PLUGIN_DATA%\site-packages" set "PYTHONPATH=%CLAUDE_PLUGIN_DATA%\site-packages;%PYTHONPATH%"
set "BOOKKEEPING_TEMPLATES_DIR=%~dp0..\skills\books-onboard\templates"
if defined SLASHBOOKS_PYTHON (
  "%SLASHBOOKS_PYTHON%" -c "import sys; sys.exit(sys.version_info < (3, 11))" >nul 2>&1
  if errorlevel 1 goto :bad_slashbooks_python
  "%SLASHBOOKS_PYTHON%" -m bookkeeping.cli %*
  exit /b
)
set "SLASHBOOKS_VENV_PYTHON=%USERPROFILE%\.slashbooks\venv\Scripts\python.exe"
if exist "%SLASHBOOKS_VENV_PYTHON%" (
  "%SLASHBOOKS_VENV_PYTHON%" -c "import sys; sys.exit(sys.version_info < (3, 11))" >nul 2>&1
  if not errorlevel 1 (
    "%SLASHBOOKS_VENV_PYTHON%" -m bookkeeping.cli %*
    exit /b
  )
)
py -3 -c "import sys; sys.exit(sys.version_info < (3, 11))" >nul 2>&1
if not errorlevel 1 (
  py -3 -m bookkeeping.cli %*
  exit /b
)
python -c "import sys; sys.exit(sys.version_info < (3, 11))" >nul 2>&1
if not errorlevel 1 (
  python -m bookkeeping.cli %*
  exit /b
)
python3 -c "import sys; sys.exit(sys.version_info < (3, 11))" >nul 2>&1
if not errorlevel 1 (
  python3 -m bookkeeping.cli %*
  exit /b
)
echo Slashbooks needs Python 3.11 or newer. Install Python, then restart your agent. >&2
exit /b 1

rem Exit from top level: `exit /b 1` inside a parenthesized block reached `cmd /c` as 0.
:bad_slashbooks_python
echo SLASHBOOKS_PYTHON does not point to a working Python 3.11 or newer. >&2
exit /b 1
