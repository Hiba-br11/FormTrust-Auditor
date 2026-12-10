#!/usr/bin/env python3
"""Evaluate the hierarchical FormTrust model on a labeled feature matrix."""
import argparse
import json
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.metrics import (
    accuracy_score, average_precision_score, classification_report,
    f1_score, precision_score, recall_score,
)


def precision_at_k(scores, labels, k=20):
    k = min(k, len(scores))
    order = np.argsort(-scores)[:k]
    return float(np.asarray(labels)[order].mean()) if k else 0.0


def recall_at_k(scores, labels, k=100):
    labels = np.asarray(labels)
    positives = labels.sum()
    if positives == 0:
        return 0.0
    order = np.argsort(-scores)[:min(k, len(scores))]
    return float(labels[order].sum() / positives)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--features', default='data/synthetic/feature_matrix.csv')
    parser.add_argument('--predictions', default='results/outputs/predictions_subset.json')
    parser.add_argument('--output', default='results/outputs/evaluation_metrics.json')
    args = parser.parse_args()

    features = pd.read_csv(args.features, encoding='utf-8-sig')
    predictions = pd.read_json(args.predictions)
    predictions['id'] = predictions['id'].astype(str)
    features['id'] = features['id'].astype(str)
    merged = features[['id', 'label']].merge(predictions, on='id', how='inner')
    if merged.empty:
        raise ValueError('No prediction IDs matched the labeled feature matrix')

    actual_suspicious = (merged['label'] != 'legitimate').astype(int).to_numpy()
    predicted_suspicious = (merged['prediction'] == 'suspicious').astype(int).to_numpy()
    scores = merged['score'].to_numpy() / 100.0
    metrics = {
        'samples_evaluated': int(len(merged)),
        'binary': {
            'accuracy': float(accuracy_score(actual_suspicious, predicted_suspicious)),
            'precision': float(precision_score(actual_suspicious, predicted_suspicious, zero_division=0)),
            'recall': float(recall_score(actual_suspicious, predicted_suspicious, zero_division=0)),
            'f1': float(f1_score(actual_suspicious, predicted_suspicious, zero_division=0)),
            'pr_auc': float(average_precision_score(actual_suspicious, scores)),
            'precision_at_20': precision_at_k(scores, actual_suspicious, 20),
            'recall_at_100': recall_at_k(scores, actual_suspicious, 100),
            'report': classification_report(actual_suspicious, predicted_suspicious, output_dict=True, zero_division=0),
        },
        'reason_distribution': merged.loc[merged['prediction'] == 'suspicious', 'reason'].value_counts().to_dict(),
        'explanation_coverage': float((merged['reasons'].fillna('[]') != '[]').mean()),
    }
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(metrics, indent=2, ensure_ascii=False), encoding='utf-8')
    print(json.dumps(metrics['binary'], indent=2))
    print(f'[OK] Evaluation saved to: {output}')


if __name__ == '__main__':
    main()
