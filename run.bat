@echo off
REM Run FreeConverter directly from source (no build needed) for quick testing.
setlocal
if not exist run-venv\Scripts\activate.bat (
    echo First run: setting up a local environment...
    python -m venv run-venv
    call run-venv\Scripts\activate.bat
    pip install -r requirements.txt
) else (
    call run-venv\Scripts\activate.bat
)
python app.py
