# Data Generation & ML Component - Omar's Task

This directory contains scripts for generating synthetic data, feature engineering, and training the AI model with explanations.

## Overview

Your tasks (Omar) are implemented in the following scripts:

1. **`data/generate_synthetic_data.py`** - Synthetic data generation
2. **`ml/feature_engineering.py`** - Feature extraction
3. **`ml/train_lightgbm.py`** - Model training with SHAP explanations

## Scripts

### 1. Data Generation (`generate_synthetic_data.py`)

**Purpose:** Generates labeled synthetic dataset with legitimate users, near-duplicates, and bot submissions.

**Usage:**
```bash
# Generate only 50-line sample (shared with team)
python scripts/data/generate_synthetic_data.py --sample-only

# Generate complete dataset
python scripts/data/generate_synthetic_data.py \
    --n-intact 50 \
    --n-duplicates 10 \
    --n-bots 5

# Custom output
python scripts/data/generate_synthetic_data.py \
    --n-intact 100 \
    --n-duplicates 20 \
    --n-bots 10 \
    --output-dir data/synthetic
```

**Output:**
- `data/synthetic/synthetic_dataset.csv` - Full dataset
- `data/synthetic/sample_50.csv` - 50-line sample (shared)
- `data/synthetic/duplicate_ids.json` - List of duplicate IDs for reference

**Data Columns:**
```
id, nom, email, telephone, adresse, date, ip, user_agent, duree_saisie_s, message, label
```

---

### 2. Feature Engineering (`feature_engineering.py`)

**Purpose:** Extracts meaningful features from submissions for ML model.

**Usage:**
```bash
# Extract features from synthetic dataset
python scripts/ml/feature_engineering.py \
    --input data/synthetic/synthetic_dataset.csv \
    --output data/synthetic/feature_matrix.csv \
    --duplicate-ids data/synthetic/duplicate_ids.json

# Preview features without saving
python scripts/ml/feature_engineering.py \
    --input data/synthetic/synthetic_dataset.csv \
    --preview
```

**Feature Categories:**

#### Validity Features
- `email_valid_format` - Valid email regex match
- `email_junk` - Email in junk/temp domain list
- `phone_valid_format` - French phone format
- `postcode_valid` - Valid postal code

#### Text Features
- `entropy_nom` - Shannon entropy of name
- `entropy_email` - Shannon entropy of email
- `entropy_message` - Shannon entropy of message
- `repeated_chars_nom` - Ratio of repeated characters
- `repeated_chars_email` - Ratio of repeated characters
- `repeated_chars_message` - Ratio of repeated characters

#### Behavioral Features
- `fill_time_fast` - Filled in < 3 seconds
- `fill_time_very_fast` - Filled in < 5 seconds

#### Duplicate Features (Optimized)
- `duplicate_count_email` - Number of duplicate emails
- `duplicate_count_total` - Total duplicate count (includes postcode)
- `is_duplicate` - Label (1=duplicate, 0=not)

**Note:** Some duplicate features use placeholder values for single-row computation. In production, you would join with the full dataset to get accurate counts.

---

### 3. Model Training (`train_lightgbm.py`)

**Purpose:** Trains LightGBM classifier, generates predictions in required JSON format.

**Usage:**
```bash
# Full training pipeline
python scripts/ml/train_lightgbm.py \
    --features data/synthetic/feature_matrix.csv \
    --duplicate-ids data/synthetic/duplicate_ids.json \
    --top-n 20 \
    --output-model-dir models

# Evaluate only (after model is trained)
python scripts/ml/train_lightgbm.py \
    --features data/synthetic/feature_matrix.csv \
    --test-only
```

**Output Files:**
- `models/formtrust_lgbm_model.txt` - Trained model
- `models/feature_list.json` - List of features used
- `models/training_params.json` - Training statistics
- `models/feature_importance.csv` - Feature importance ranking
- `results/outputs/predictions_subset.json` - Top 20 predictions in JSON format
- `results/outputs/shap_values.csv` - SHAP values for interpretability

**Required Output Format** (for integration with Eya):
```json
{
  "id": "001",
  "score": 85.5,
  "reasons": ["email jetable détecté", "tentative rapide suspecte", "identifiants multiples"]
}
```

**Explanation System:**
The model generates 3 short phrases explaining each prediction:
- Based on top 5 most important features
- Checks specific conditions (junk email, fast fill time, low entropy, repeated text, etc.)
- Fallback to generic reasons if no specific patterns detected
- Format in French (matching the application specification)

---

## Complete Workflow

```bash
# Step 1: Generate synthetic training data
python scripts/data/generate_synthetic_data.py --sample-only

# Step 2: Extract features
python scripts/ml/feature_engineering.py \
    --input data/synthetic/synthetic_dataset.csv \
    --output data/synthetic/feature_matrix.csv

# Step 3: Train model
python scripts/ml/train_lightgbm.py \
    --features data/synthetic/feature_matrix.csv \
    --top-n 20

# Step 4: Evaluate model
python scripts/ml/train_lightgbm.py \
    --features data/synthetic/feature_matrix.csv \
    --test-only
```

---

## Integration Points (Omar ↔ Eya ↔ Hiba)

### Common Requirements

**Input Format** (CSV):
```csv
id, nom, email, telephone, adresse, date, ip, user_agent, duree_saisie_s, message
```

**Output Format** (JSON):
```json
{
  "id": "001",
  "score": 0-100,
  "reasons": ["phrase 1", "phrase 2", "phrase 3"]
}
```

### Shared Deliverables (Day 1 Contract - Half to 3 days)

1. **50-line example dataset** - `data/synthetic/sample_50.csv`
2. **Expected JSON output** for the example dataset
3. **CSV column specifications** (already included)
4. **API route specifications** (need clarification)
5. **JSON response example** (need to finalize with team)

### Next Steps with Team

- **Eya (Backend + Rules)**: Creates the API and generates 500-line test dataset
- **Hiba (Frontend)**: Builds the React interface that consumes your JSON output
- **You (ML)**: Provide trained model + JSON prediction format + evaluation report

---

## Model Performance Targets

From `Cahier des charges`:
- **Precision@20** (your metric to be validated by Eya's evaluation script): ≥ 0.80
- **Gain vs rules**: ≥ +15 percentage points over rule-based baseline
- **Explanations useful**: ≥ 80% of alerts
- **Scoring time**: < 2s for 1,000 submissions

---

## Dependencies

Install required packages:
```bash
pip install -r ../requirements-data.txt
pip install -r ../requirements-ml.txt
```

or install all:
```bash
pip install pandas numpy faker lightgbm scikit-learn rapidfuzz sentence-transformers shap scipy optuna tqdm colorlog
```

---

## Troubleshooting

**Issue:** "Feature not found" errors when loading model
- **Solution:** Ensure `feature_list.json` matches the features used at training time

**Issue:** Low model performance
- **Solution:** Increase training samples, check feature importance, adjust threshold

**Issue:** SHAP calculation too slow
- **Solution:** Reduce sample size in `generate_shap_explanations()` method (line ~267)

---

## Contact

Omar - ML & Data Generation Component
FormTrust Auditor Project - Data Quality Module
