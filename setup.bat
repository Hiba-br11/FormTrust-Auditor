@echo off
REM FormTrust Auditor - Quick Setup Script (Windows)
REM Author: Omar
REM Date: 2026-12-10

echo === FormTrust Auditor - Setup ===
echo.

REM Check Python version
echo Checking Python version...
python --version
if %errorlevel% neq 0 (
    echo ERROR: Python not found. Please install Python 3.8+
    exit /b 1
)
echo.

REM Create necessary directories
echo Creating directories...
if not exist logs mkdir logs
if not exist models mkdir models
if not exist data\synthetic mkdir data\synthetic
if not exist data\test mkdir data\test
if not exist scripts\data mkdir scripts\data
if not exist scripts\ml mkdir scripts\ml
if not exist scripts\evaluation mkdir scripts\evaluation
if not exist notebooks mkdir notebooks
if not exist config mkdir config
if not exist results\reports mkdir results\reports
if not exist results\outputs mkdir results\outputs
if not exist docs mkdir docs
echo ✓ Directories created
echo.

REM Install data generation dependencies
echo Installing data generation dependencies...
pip install -r requirements-data.txt
echo ✓ Data generation dependencies installed
echo.

REM Install ML dependencies
echo Installing ML dependencies...
pip install -r requirements-ml.txt
echo ✓ ML dependencies installed
echo.

REM Verify installation
echo Verifying installations...
python -c "import pandas; import numpy; import lightgbm; import shap; import faker; print('✓ All key modules imported successfully')"
if %errorlevel% neq 0 (
    echo ERROR: Some modules failed to import
    exit /b 1
)
echo.

REM Create initial log file
type nul > logs\feature_engineering.log
type nul > logs\lightgbm_training.log
echo ✓ Log files created
echo.

echo === Setup Complete! ===
echo.
echo Quick Start:
echo   1. Generate synthetic data:     python scripts\data\generate_synthetic_data.py --sample-only
echo   2. Extract features:            python scripts\ml\feature_engineering.py --input data\synthetic\synthetic_dataset.csv
echo   3. Train model:                 python scripts\ml\train_lightgbm.py
echo   4. Check documentation:         type docs\README.md
echo   5. Check ML docs:               type scripts\ml\README.md
echo.
echo For more details, see: docs\README.md

pause
