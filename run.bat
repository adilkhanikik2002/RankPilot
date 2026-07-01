@echo off
title RankPilot SEO Platform Launcher
echo ===================================================
echo 🚀 Launching RankPilot SEO Platform Setup
echo ===================================================
echo.

:: 1. Check Python Installation
where python >nul 2>nul
if %errorlevel% neq 0 (
    echo ❌ ERROR: Python is not installed or not in your PATH.
    echo Please install Python (v3.9 - v3.11 recommended) and check "Add to PATH".
    echo.
    pause
    exit /b
)

:: 2. Setup Virtual Environment
if not exist .venv (
    echo 📦 Virtual environment not found. Creating '.venv'...
    python -m venv .venv
    if %errorlevel% neq 0 (
        echo ❌ ERROR: Failed to create virtual environment.
        pause
        exit /b
    )
    echo ✅ Virtual environment successfully created.
)

:: 3. Activate Virtual Environment
echo 🔌 Activating virtual environment...
call .venv\Scripts\activate
if %errorlevel% neq 0 (
    echo ❌ ERROR: Failed to activate virtual environment.
    pause
    exit /b
)
echo.

:: 4. Install dependencies
echo 📥 Checking and installing system dependencies...
python -m pip install --upgrade pip
pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo ❌ ERROR: Failed to install pip dependencies.
    pause
    exit /b
)
echo ✅ All dependencies are up to date.
echo.

:: 5. Pre-download NLTK resources
echo 🧠 Downloading NLP linguistic databases...
python -c "import nltk; [nltk.download(res, quiet=True) for res in ['punkt', 'stopwords', 'wordnet', 'averaged_perceptron_tagger', 'punkt_tab']]"
if %errorlevel% neq 0 (
    echo ⚠️ WARNING: Failed to download some NLTK databases.
    echo RankPilot will attempt to download them automatically on startup.
) else (
    echo ✅ All NLTK linguistic databases downloaded.
)
echo.

:: 6. Launch Streamlit
echo 🖥️ Booting up RankPilot Dashboard server...
echo.
streamlit run app.py
echo.
pause
