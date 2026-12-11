# FormTrust Auditor - Data Generation & ML Components

## Project Structure

```
FormTrust/
├── Cahier des charges — P05 FormTrust Auditor.docx  (contract document)
├── FormTrust_Auditor_Repartition_taches.pdf        (task breakdown)
├── docs/                                           # Project documentation
├── models/                                         # Trained models and artifacts
├── data/                                           # Datasets
│   ├── synthetic/                                 # Generated synthetic data
│   └── test/                                      # Test dataset (500 lines)
├── scripts/                                        # Executeable scripts
│   ├── data/                                      # Data generation scripts
│   ├── ml/                                        # ML training and feature scripts
│   └── evaluation/                                # Evaluation scripts
├── notebooks/                                      # Jupyter notebooks for analysis
├── config/                                        # Configuration files
├── results/                                        # Results, reports, outputs
│   ├── reports/                                   # PDF reports
│   └── outputs/                                   # Model outputs, test runs
└── logs/                                          # Application logs
```

## Your Tasks (Omar)

### Phase 1: Synthetic Data Generation
- [ ] Install required libraries (Faker, pandas, numpy)
- [ ] Create synthetic dataset generator script
- [ ] Implement duplicate injection (typos, name reversals, email aliases)
- [ ] Implement bot submission injection
- [ ] Generate 50-line example dataset (shared with team)
- [ ] Generate complete training dataset

### Phase 2: Feature Engineering
- [ ] Define features for model:
  - Identity similarity features (name/email/phone)
  - Validity features (domain, MX records, phone format)
  - Text features (entropy, repeated chars, language)
  - Behavioral features (fill time, IP frequency)
- [ ] Create feature extraction script
- [ ] Save features to file

### Phase 3: ML Model Development
- [ ] Train LightGBM classifier on labeled synthetic data
- [ ] Implement SHAP explanations for interpretability
- [ ] Output model predictions in required JSON format:
  ```json
  {
    "id": "001",
    "score": 85,
    "reasons": ["email jetable", "92% similaire au doublon #1043", "entropie faible"]
  }
  ```
- [ ] Generate predictions on test dataset (500 lines from Eya)

### Phase 4: Evaluation
- [ ] Calculate Precision@20, Recall@100, PR-AUC, F1
- [ ] Compare with rule-based baseline
- [ ] Generate evaluation report (PDF)

## Common Requirements (Shared with Team)

### Input Format (CSV):
```
id, nom, email, telephone, adresse, date, ip, user_agent, duree_saisie_s, message
```

### Output Format (JSON):
```json
{
  "id": "001",
  "score": 0-100,
  "reasons": ["phrase 1", "phrase 2", "phrase 3"]
}
```

### Shared Example Data:
- [ ] 50-line example CSV file
- [ ] Expected JSON output for the example

## Install Dependencies

```bash
pip install -r requirements-data.txt
pip install -r requirements-ml.txt
```

## Usage

```bash
# Generate synthetic data
python scripts/data/generate_synthetic_data.py

# Extract features
python scripts/ml/feature_engineering.py

# Train model
python scripts/ml/train_lightgbm.py

# Generate predictions
python scripts/ml/generate_predictions.py

# Evaluate model
python scripts/evaluation/evaluate.py
```
