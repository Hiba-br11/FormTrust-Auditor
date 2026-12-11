#!/usr/bin/env python3
"""
FormTrust Auditor - LightGBM Model Training
==========================================

Trains a LightGBM classifier on extracted features with SHAP-based explanations.
Returns predictions in the required format:
{
  "id": "001",
  "score": 85,
  "reasons": ["email jetable", "92% similaire au doublon #1043", "entropie faible"]
}

Author: Omar
Date: 2026-12-10
"""

import pandas as pd
import numpy as np
import lightgbm as lgb
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.metrics import precision_score, recall_score, f1_score, classification_report, accuracy_score, average_precision_score
import shap
import json
import logging
import warnings
from pathlib import Path
from tqdm import tqdm
import argparse
import gc

# Suppress warnings
warnings.filterwarnings('ignore')

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/lightgbm_training.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)


class LightGBMModelTrainer:
    """Train and evaluate LightGBM model with SHAP explanations."""

    def __init__(self, feature_file, duplicate_ids_path=None):
        """
        Initialize trainer.

        Args:
            feature_file: Path to feature matrix CSV
            duplicate_ids_path: Path to duplicate IDs JSON file (for explanation generation)
        """
        self.feature_file = Path(feature_file)
        self.duplicate_ids_path = duplicate_ids_path
        self.duplicate_ids = set()

        if duplicate_ids_path:
            with open(duplicate_ids_path, 'r', encoding='utf-8') as f:
                self.duplicate_ids = {str(value) for value in json.load(f)}
            logger.info(f"Loaded duplicate IDs: {len(self.duplicate_ids)}")

        logger.info(f"Loading feature matrix: {self.feature_file}")

        # Load feature matrix
        self.df_features = pd.read_csv(self.feature_file, encoding='utf-8-sig')
        logger.info(f"Feature matrix shape: {self.df_features.shape}")

        # Hierarchical targets: first suspicious vs legitimate, then the
        # suspicious reason (duplicate, bot, or fake_data).
        self.ids = self.df_features['id'].astype(str) if 'id' in self.df_features else self.df_features.index.astype(str)
        self.X = self.df_features.drop(columns=['label', 'id'], errors='ignore')
        self.raw_labels = self.df_features['label'].astype(str)
        self.y_binary = (self.raw_labels != 'legitimate').astype(int)
        self.reason_names = sorted(self.raw_labels[self.raw_labels != 'legitimate'].unique())
        self.reason_to_index = {name: index for index, name in enumerate(self.reason_names)}
        self.index_to_reason = {index: name for name, index in self.reason_to_index.items()}
        self.y_reason = self.raw_labels.map(self.reason_to_index)

        logger.info(f"Feature columns: {list(self.X.columns)}")
        logger.info("Binary classes: {0: legitimate, 1: suspicious}")
        logger.info(f"Suspicious reason classes: {self.index_to_reason}")
        logger.info(f"Label distribution: {self.raw_labels.value_counts().to_dict()}")

    def prepare_data(self, test_size=0.15, val_size=0.15, random_state=42):
        """
        Prepare train/val/test split.

        Args:
            test_size: Size of test set
            val_size: Size of validation set (relative to train)
            random_state: Random seed
        """
        logger.info(f"\n=== Data Split ===")
        logger.info(f"Total samples: {len(self.X)}")

        # First split: separate out test set
        indices = np.arange(len(self.X))
        # Keep related near-duplicate records together to prevent identity
        # leakage between train and test. The synthetic generator uses IDs
        # 1..N for bases and +1000 for their duplicate variants.
        duplicate_id_set = {str(value) for value in self.duplicate_ids}
        groups = self.ids.map(
            lambda value: int(value) - 1000
            if str(value) in duplicate_id_set and int(value) >= 1000
            else int(value)
        ).to_numpy()
        unique_groups = np.unique(groups)
        group_binary = np.array([self.y_binary.iloc[np.where(groups == group)[0][0]] for group in unique_groups])
        train_groups, test_groups = train_test_split(
            unique_groups, test_size=test_size, random_state=random_state, stratify=group_binary
        )
        train_val_idx = np.where(np.isin(groups, train_groups))[0]
        test_idx = np.where(np.isin(groups, test_groups))[0]
        X_train_val, X_test = self.X.iloc[train_val_idx], self.X.iloc[test_idx]
        y_binary_train_val, y_binary_test = self.y_binary.iloc[train_val_idx], self.y_binary.iloc[test_idx]
        y_reason_train_val, y_reason_test = self.y_reason.iloc[train_val_idx], self.y_reason.iloc[test_idx]
        logger.info(f"Test set: {len(X_test)} samples ({test_size*100:.1f}%)")

        # Second split: separate train and validation from train_val
        val_size_actual = val_size / (1 - test_size)
        train_val_groups = groups[train_val_idx]
        unique_train_groups = np.unique(train_val_groups)
        group_binary_train = np.array([y_binary_train_val.iloc[np.where(train_val_groups == group)[0][0]] for group in unique_train_groups])
        train_groups, val_groups = train_test_split(
            unique_train_groups, test_size=val_size_actual,
            random_state=random_state, stratify=group_binary_train
        )
        train_rel = np.where(np.isin(train_val_groups, train_groups))[0]
        val_rel = np.where(np.isin(train_val_groups, val_groups))[0]
        X_train, X_val = X_train_val.iloc[train_rel], X_train_val.iloc[val_rel]
        y_binary_train, y_binary_val = y_binary_train_val.iloc[train_rel], y_binary_train_val.iloc[val_rel]
        y_reason_train, y_reason_val = y_reason_train_val.iloc[train_rel], y_reason_train_val.iloc[val_rel]
        logger.info(f"Training set: {len(X_train)} samples")
        logger.info(f"Validation set: {len(X_val)} samples")

        self.X_train, self.X_val, self.X_test = X_train, X_val, X_test
        self.test_ids = self.ids.iloc[test_idx].to_numpy()
        self.y_binary_train, self.y_binary_val, self.y_binary_test = y_binary_train, y_binary_val, y_binary_test
        self.y_reason_train, self.y_reason_val, self.y_reason_test = y_reason_train, y_reason_val, y_reason_test

        return {
            'train': (X_train, y_binary_train),
            'val': (X_val, y_binary_val),
            'test': (X_test, y_binary_test)
        }

    def train_model(self, params=None):
        """
        Train LightGBM model.

        Args:
            params: LightGBM training parameters
        """
        logger.info("\n=== Training LightGBM Model ===")

        if params is None:
            params = {
                'objective': 'binary',
                'metric': 'binary_logloss',
                'boosting_type': 'gbdt',
                'num_leaves': 31,
                'learning_rate': 0.05,
                'feature_fraction': 0.8,
                'bagging_fraction': 0.8,
                'bagging_freq': 5,
                'verbose': -1,
                'random_state': 42
            }

        # Create LightGBM datasets
        train_data = lgb.Dataset(self.X_train, label=self.y_binary_train, feature_name=list(self.X.columns))
        valid_data = lgb.Dataset(self.X_val, label=self.y_binary_val, reference=train_data, feature_name=list(self.X.columns))

        # Train model
        logger.info("Training...")
        callbacks = [
            lgb.log_evaluation(period=50),
            lgb.early_stopping(stopping_rounds=100, verbose=False)
        ]

        self.binary_model = lgb.train(
            params, train_data, num_boost_round=1000,
            valid_sets=[train_data, valid_data], callbacks=callbacks
        )

        # Second stage: classify only suspicious submissions by reason.
        suspicious_train = self.y_binary_train == 1
        suspicious_val = self.y_binary_val == 1
        reason_params = dict(params)
        reason_params.update({
            'objective': 'multiclass',
            'num_class': len(self.reason_names),
            'metric': 'multi_logloss'
        })
        reason_train = lgb.Dataset(
            self.X_train.loc[suspicious_train], self.y_reason_train.loc[suspicious_train],
            feature_name=list(self.X.columns)
        )
        reason_valid = lgb.Dataset(
            self.X_val.loc[suspicious_val], self.y_reason_val.loc[suspicious_val],
            reference=reason_train, feature_name=list(self.X.columns)
        )
        self.reason_model = lgb.train(
            reason_params, reason_train, num_boost_round=1000,
            valid_sets=[reason_train, reason_valid], callbacks=callbacks
        )
        self.model = self.binary_model
        logger.info("[OK] Binary suspicious model and suspicious-reason model trained")

        # Feature importance
        importance = self.model.feature_importance()
        feature_importance_df = pd.DataFrame({
            'feature': self.X.columns,
            'importance': importance
        }).sort_values('importance', ascending=False)

        logger.info(f"\n=== Top 10 Important Features ===")
        for _, row in feature_importance_df.head(10).iterrows():
            logger.info(f"  {row['feature']}: {row['importance']:.2f}")

        # Save feature importance
        importance_path = Path('models/feature_importance.csv')
        importance_path.parent.mkdir(parents=True, exist_ok=True)
        feature_importance_df.to_csv(importance_path, index=False, encoding='utf-8-sig')
        logger.info(f"[OK] Feature importance saved to: {importance_path}")

        return self.model, feature_importance_df

    def evaluate_model(self):
        """Evaluate model on validation and test sets."""
        logger.info("\n=== Model Evaluation ===")

        val_proba = np.asarray(self.binary_model.predict(self.X_val))
        test_proba = np.asarray(self.binary_model.predict(self.X_test))
        val_pred = (val_proba >= 0.5).astype(int)
        test_pred = (test_proba >= 0.5).astype(int)
        metrics = {
            'validation': {'accuracy': accuracy_score(self.y_binary_val, val_pred),
                           'precision': precision_score(self.y_binary_val, val_pred, zero_division=0),
                           'recall': recall_score(self.y_binary_val, val_pred, zero_division=0),
                           'f1': f1_score(self.y_binary_val, val_pred, zero_division=0),
                           'pr_auc': average_precision_score(self.y_binary_val, val_proba)},
            'test': {'accuracy': accuracy_score(self.y_binary_test, test_pred),
                     'precision': precision_score(self.y_binary_test, test_pred, zero_division=0),
                     'recall': recall_score(self.y_binary_test, test_pred, zero_division=0),
                     'f1': f1_score(self.y_binary_test, test_pred, zero_division=0),
                     'pr_auc': average_precision_score(self.y_binary_test, test_proba)}
        }

        logger.info("Validation Set:")
        for metric, value in metrics['validation'].items():
            logger.info(f"  {metric.upper()}: {value:.4f}")

        logger.info("\nTest Set:")
        for metric, value in metrics['test'].items():
            logger.info(f"  {metric.upper()}: {value:.4f}")

        logger.info("\nDetailed Report:")
        logger.info(classification_report(
            self.y_binary_test, test_pred,
            target_names=['legitimate', 'suspicious'], zero_division=0
        ))
        suspicious_test = self.y_binary_test == 1
        if suspicious_test.any():
            reason_proba = np.asarray(self.reason_model.predict(self.X_test.loc[suspicious_test]))
            reason_pred = reason_proba.argmax(axis=1)
            logger.info(classification_report(
                self.y_reason_test.loc[suspicious_test], reason_pred,
                labels=list(self.index_to_reason.keys()),
                target_names=list(self.index_to_reason.values()), zero_division=0
            ))

        return metrics

    def generate_predictions_json(self, output_file="results/outputs/predictions_subset.json",
                               n_top=20, threshold=0.5):
        """
        Generate predictions in the required JSON format.

        Args:
            output_file: Output JSON file path
            n_top: Number of top predictions to include
            threshold: Probability threshold for labeling as suspicious
        """
        logger.info(f"\n=== Generating Predictions in JSON Format ===")

        suspicious_probability = np.asarray(self.binary_model.predict(self.X_test))
        suspicious_mask = suspicious_probability >= threshold
        reason_labels = np.full(len(self.X_test), 'legitimate', dtype=object)
        reason_probabilities = np.ones(len(self.X_test))
        if suspicious_mask.any():
            reason_proba = np.asarray(self.reason_model.predict(self.X_test.loc[suspicious_mask]))
            reason_indices = reason_proba.argmax(axis=1)
            reason_labels[suspicious_mask] = [self.index_to_reason[i] for i in reason_indices]
            reason_probabilities[suspicious_mask] = reason_proba.max(axis=1)

        self.df_predictions = pd.DataFrame({
            'id': self.test_ids,
            'prediction': np.where(suspicious_mask, 'suspicious', 'legitimate'),
            'reason': reason_labels,
            'suspicious_probability': suspicious_probability,
            'reason_probability': reason_probabilities,
            **self.X_test
        })

        # Load original data to get labels and add reasons
        if self.duplicate_ids_path:
            # Merge with original data to get explanations
            # In a real scenario, this would join with the original CSV
            pass

        # Define reasons system
        import re

        def generate_reasons(row, threshold=threshold):
            """Generate 3 short explanation phrases."""
            reasons = []

            # Get important features for this prediction
            feature_importance = list(zip(
                self.model.feature_importance(),
                self.X.columns
            ))
            feature_importance.sort(reverse=True, key=lambda x: x[0])
            top_features = [f[1] for f in feature_importance[:5]]

            if row['prediction'] == 'legitimate':
                return ["soumission classée légitime", "aucune anomalie majeure détectée"]

            reason = row['reason']
            if reason == 'duplicate':
                reasons.append("profil potentiellement dupliqué")
                if row.get('duplicate_count_total', 0) > 0:
                    reasons.append("identifiants similaires trouvés")
            elif reason == 'bot':
                if row.get('fill_time_very_fast', 0) == 1:
                    reasons.append("remplissage du formulaire très rapide")
                reasons.append("comportement automatisé potentiel")
            elif reason == 'fake_data':
                if row.get('email_valid_format', 1) == 0:
                    reasons.append("format d email invalide")
                if row.get('phone_valid_format', 1) == 0:
                    reasons.append("numéro de téléphone invalide")
                reasons.append("données de formulaire incohérentes")

            if not reasons:
                reasons.append(f"activité suspecte ({row['suspicious_probability']:.1%})")
            return reasons[:3]

            return reasons[:3]

        # Generate reasons
        logger.info("Generating explanation phrases...")
        self.df_predictions['reasons'] = self.df_predictions.apply(
            lambda row: generate_reasons(row, threshold),
            axis=1
        )

        # Calculate risk score (0-100)
        self.df_predictions['score'] = (self.df_predictions['suspicious_probability'] * 100).round(1)

        # Sort by score (descending)
        self.df_predictions = self.df_predictions.sort_values('score', ascending=False)

        # Take top N predictions
        self.df_predictions_top = self.df_predictions.head(n_top).copy()

        # Drop internal features, keep only required outputs
        output_df = self.df_predictions_top[['id', 'prediction', 'reason', 'score', 'reasons']].copy()
        output_df['reasons'] = output_df['reasons'].apply(lambda x: json.dumps(x))

        # Save as JSON
        output_path = Path(output_file)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_df.to_json(output_file, orient='records', indent=2, force_ascii=False)
        logger.info(f"[OK] Predictions saved to: {output_file}")
        logger.info(f"\nSample output (first 3 records):")
        print(json.dumps(output_df.head(3).to_dict(orient='records'), indent=2, ensure_ascii=False))

        return output_df

    def generate_shap_explanations(self, output_file="results/outputs/shap_values.csv"):
        """
        Generate SHAP explanations for interpretability.

        Args:
            output_file: Output CSV file path for SHAP values
        """
        logger.info("\n=== Generating SHAP Explanations ===")

        # Create explainer
        logger.info("Initializing SHAP explainer (this may take time)...")

        # Use TreeExplainer for LightGBM (fast)
        explainer = shap.TreeExplainer(self.model)

        # Calculate SHAP values for a sample of data
        sample_size = min(500, len(self.X_test))
        logger.info(f"Calculating SHAP values for {sample_size} samples...")

        shap_values = explainer.shap_values(self.X_test.iloc[:sample_size])

        # Convert SHAP values to DataFrame
        column_names = list(self.X.columns)
        shap_df = pd.DataFrame(shap_values, columns=column_names)

        # Save SHAP values
        shap_path = Path(output_file)
        shap_path.parent.mkdir(parents=True, exist_ok=True)
        shap_df.to_csv(shap_path, index=False, encoding='utf-8-sig')
        logger.info(f"[OK] SHAP values saved to: {shap_path}")

        # Calculate average absolute SHAP values
        mean_shap = pd.DataFrame({
            'feature': column_names,
            'mean_abs_shap': np.abs(shap_values).mean(axis=0)
        }).sort_values('mean_abs_shap', ascending=False)

        logger.info(f"\n=== Average Top 10 Features by SHAP Importance ===")
        for _, row in mean_shap.head(10).iterrows():
            logger.info(f"  {row['feature']}: {row['mean_abs_shap']:.4f}")

        return shap_df, mean_shap

    def save_model(self, output_dir="models"):
        """Save trained model."""
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)

        # Save both stages separately.
        binary_path = output_path / "formtrust_binary_model.txt"
        reason_path = output_path / "formtrust_reason_model.txt"
        self.binary_model.save_model(str(binary_path))
        self.reason_model.save_model(str(reason_path))
        logger.info(f"[OK] Models saved to: {binary_path}, {reason_path}")

        # Save feature list
        feature_list_path = output_path / "feature_list.json"
        with open(feature_list_path, 'w', encoding='utf-8') as f:
            json.dump(list(self.X.columns), f, indent=2)
        logger.info(f"[OK] Feature list saved to: {feature_list_path}")

        # Save training parameters
        params_path = output_path / "training_params.json"
        with open(params_path, 'w', encoding='utf-8') as f:
            json.dump({
                'binary_num_rounds': int(self.binary_model.best_iteration),
                'reason_num_rounds': int(self.reason_model.best_iteration),
                'train_samples': len(self.X_train),
                'val_samples': len(self.X_val),
                'test_samples': len(self.X_test),
                'reason_classes': self.reason_names,
                'val_precision': self.metrics.get('validation', {}).get('precision', None),
                'test_precision': self.metrics.get('test', {}).get('precision', None)
            }, f, indent=2)
        logger.info(f"[OK] Training params saved to: {params_path}")

    def run_full_pipeline(self):
        """Run the complete training pipeline."""
        logger.info("Starting full ML training pipeline...")

        # 1. Prepare data
        data_splits = self.prepare_data()

        # 2. Train model
        model, feature_importance = self.train_model()

        # 3. Evaluate model
        metrics = self.evaluate_model()
        self.metrics = metrics

        # 4. Generate predictions (JSON format)
        predictions = self.generate_predictions_json(n_top=20, threshold=0.5)

        # 5. Generate SHAP explanations
        shap_df, mean_shap = self.generate_shap_explanations()

        # 6. Save model
        self.save_model()

        logger.info("[OK] Full pipeline completed successfully!")

        return {
            'model': model,
            'metrics': metrics,
            'feature_importance': feature_importance,
            'shap_values': shap_df,
            'predictions': predictions
        }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='Train LightGBM model with explanations')
    parser.add_argument('--features', type=str, default='data/synthetic/feature_matrix.csv',
                       help='Feature matrix CSV file')
    parser.add_argument('--duplicate-ids', type=str, default='data/synthetic/duplicate_ids.json',
                       help='Path to duplicate IDs JSON file')
    parser.add_argument('--output-model-dir', type=str, default='models',
                       help='Directory for saving model')
    parser.add_argument('--top-n', type=int, default=20,
                       help='Number of top predictions to include in JSON output')
    parser.add_argument('--test-only', action='store_true',
                       help='Only evaluate loaded model (for evaluation later)')
    args = parser.parse_args()

    # Initialize trainer
    trainer = LightGBMModelTrainer(
        feature_file=args.features,
        duplicate_ids_path=args.duplicate_ids
    )

    if args.test_only:
        # Load and evaluate only
        trainer.train_model()
        trainer.evaluate_model()
        predictions = trainer.generate_predictions_json(args.output_model_dir + '/predictions.json')
    else:
        # Run full pipeline
        results = trainer.run_full_pipeline()

    logger.info(f"\n[OK] Model training and evaluation completed!")
