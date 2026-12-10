#!/bin/bash
# FormTrust Auditor - Quick Setup Script
# Author: Omar
# Date: 2026-12-10

echo "=== FormTrust Auditor - Setup ==="
echo ""

# Check Python version
echo "Checking Python version..."
python --version || python3 --version
echo ""

# Create necessary directories
echo "Creating directories..."
mkdir -p logs models data/{synthetic,test} scripts/{data,ml,evaluation} notebooks config results/{reports,outputs} docs
echo "✓ Directories created"
echo ""

# Install data generation dependencies
echo "Installing data generation dependencies..."
pip install -r requirements-data.txt -q
echo "✓ Data generation dependencies installed"
echo ""

# Install ML dependencies
echo "Installing ML dependencies..."
pip install -r requirements-ml.txt -q
echo "✓ ML dependencies installed"
echo ""

# Verify installation
echo "Verifying installations..."
python -c "import pandas; import numpy; import lightgbm; import shap; import faker; print('✓ All key modules imported successfully')"
echo ""

# Create initial log file
touch logs/feature_engineering.log
touch logs/lightgbm_training.log
echo "✓ Log files created"
echo ""

echo "=== Setup Complete! ==="
echo ""
echo "Quick Start:"
echo "  1. Generate synthetic data:     python scripts/data/generate_synthetic_data.py --sample-only"
echo "  2. Extract features:            python scripts/ml/feature_engineering.py --input data/synthetic/synthetic_dataset.csv"
echo "  3. Train model:                 python scripts/ml/train_lightgbm.py"
echo "  4. Check documentation:         cat docs/README.md"
echo "  5. Check ML docs:               cat scripts/ml/README.md"
echo ""
echo "For more details, see: docs/README.md"
