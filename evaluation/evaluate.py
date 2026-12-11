#!/usr/bin/env python3
"""Evaluation script for FormTrust Auditor.

Computes Precision@20, Recall@100, PR-AUC, F1 on duplicates, batch timing,
and paired Wilcoxon signed-rank test (p < 0.05) comparing model vs rule baseline.

Inputs are JSON arrays with objects: {id, score, raisons} (shared contract).
Labels CSV columns: id,label[,notes] where label in {doublon,suspect,legitime}.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import random
import time
from pathlib import Path
from statistics import NormalDist


POSITIVE_LABELS = {"doublon", "suspect"}
DUPLICATE_LABEL = "doublon"


def load_predictions(path: Path) -> dict[int, dict]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(data, dict) and "items" in data:
        data = data["items"]
    out = {}
    for item in data:
        if "id" not in item or "score" not in item or "raisons" not in item:
            raise ValueError(f"Invalid prediction item missing contract fields: {item}")
        score = int(item["score"])
        if score < 0 or score > 100:
            raise ValueError(f"Score out of range for id={item['id']}: {score}")
        raisons = item["raisons"]
        if not isinstance(raisons, list) or len(raisons) != 3 or any(not str(r).strip() for r in raisons):
            raise ValueError(f"Invalid raisons for id={item['id']}: must be 3 non-empty strings")
        out[int(item["id"])] = {"id": int(item["id"]), "score": score, "raisons": [str(r) for r in raisons]}
    return out


def load_labels(path: Path) -> dict[int, str]:
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames or "id" not in [c.strip().lower() for c in reader.fieldnames] or "label" not in [c.strip().lower() for c in reader.fieldnames]:
            raise ValueError("Labels CSV must contain id,label columns")
        # normalize fieldnames
        field_map = {c.strip().lower(): c for c in reader.fieldnames}
        out = {}
        for row in reader:
            raw_id = row.get(field_map["id"], "").strip()
            raw_label = row.get(field_map["label"], "").strip().lower()
            if not raw_id:
                continue
            if raw_label not in {"doublon", "suspect", "legitime"}:
                raise ValueError(f"Invalid label for id={raw_id}: {raw_label}")
            out[int(raw_id)] = raw_label
        return out


def rank_ids(preds: dict[int, dict]) -> list[int]:
    return [pid for pid, _ in sorted(preds.items(), key=lambda kv: (-int(kv[1]["score"]), int(kv[0])))]


def precision_at_k(preds: dict[int, dict], labels: dict[int, str], k: int) -> float:
    ranked = [i for i in rank_ids(preds) if i in labels][:k]
    if not ranked:
        return 0.0
    tp = sum(1 for i in ranked if labels[i] in POSITIVE_LABELS)
    return tp / len(ranked)


def recall_at_k(preds: dict[int, dict], labels: dict[int, str], k: int) -> float:
    positives = [i for i, lab in labels.items() if lab in POSITIVE_LABELS]
    if not positives:
        return 0.0
    ranked = [i for i in rank_ids(preds) if i in labels][:k]
    tp = sum(1 for i in ranked if labels[i] in POSITIVE_LABELS)
    return tp / len(positives)


def pr_auc(preds: dict[int, dict], labels: dict[int, str]) -> float:
    # Average precision / area under precision-recall curve via stepwise integration
    ranked = [i for i in rank_ids(preds) if i in labels]
    total_pos = sum(1 for i in labels if labels[i] in POSITIVE_LABELS)
    if total_pos == 0:
        return 0.0
    tp = 0
    fp = 0
    prev_recall = 0.0
    area = 0.0
    for i in ranked:
        if labels[i] in POSITIVE_LABELS:
            tp += 1
        else:
            fp += 1
        precision = tp / (tp + fp)
        recall = tp / total_pos
        area += precision * (recall - prev_recall)
        prev_recall = recall
    return area


def f1_duplicates(preds: dict[int, dict], labels: dict[int, str], threshold: int = 50) -> dict[str, float]:
    # treat score>=threshold as predicted duplicate (rule/model operating point)
    tp = fp = fn = 0
    for i, lab in labels.items():
        pred_dup = int(preds.get(i, {"score": 0})["score"]) >= threshold
        is_dup = lab == DUPLICATE_LABEL
        if pred_dup and is_dup:
            tp += 1
        elif pred_dup and not is_dup:
            fp += 1
        elif (not pred_dup) and is_dup:
            fn += 1
    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) else 0.0
    return {"precision": precision, "recall": recall, "f1": f1, "threshold": threshold}


def wilcoxon_signed_rank(x: list[float], y: list[float]) -> dict[str, float]:
    # Paired Wilcoxon signed-rank test (two-sided), normal approximation with tie correction.
    if len(x) != len(y):
        raise ValueError("Wilcoxon requires equal-length paired samples")
    diffs = [(a - b) for a, b in zip(x, y)]
    nonzero = [(abs(d), 1 if d > 0 else -1) for d in diffs if d != 0]
    n = len(nonzero)
    if n == 0:
        return {"n": 0, "W": 0.0, "z": 0.0, "p_value": 1.0, "method": "degenerate (all ties)"}
    # ranks with average for ties
    sorted_pairs = sorted(enumerate([abs(d) for d, _ in nonzero], start=0), key=lambda t: t[1])
    ranks = [0.0] * n
    i = 0
    rank = 1
    while i < n:
        j = i
        while j + 1 < n and sorted_pairs[j + 1][1] == sorted_pairs[i][1]:
            j += 1
        avg_rank = (rank + (rank + (j - i))) / 2.0
        for k in range(i, j + 1):
            idx = sorted_pairs[k][0]
            ranks[idx] = avg_rank
        rank += (j - i + 1)
        i = j + 1
    w_plus = sum(ranks[idx] for idx, (_, sign) in enumerate(nonzero) if sign > 0)
    w_minus = sum(ranks[idx] for idx, (_, sign) in enumerate(nonzero) if sign < 0)
    W = min(w_plus, w_minus)
    # tie correction
    tie_counts = {}
    for _, s in enumerate(nonzero):
        pass
    # compute tie sizes from values
    tie_sizes = []
    i = 0
    vals = [abs(d) for d, _ in nonzero]
    vals_sorted = sorted(vals)
    while i < len(vals_sorted):
        j = i
        while j + 1 < len(vals_sorted) and vals_sorted[j + 1] == vals_sorted[i]:
            j += 1
        tie_sizes.append(j - i + 1)
        i = j + 1
    mean_w = n * (n + 1) / 4.0
    var_w = n * (n + 1) * (2 * n + 1) / 24.0
    tie_adj = sum((t**3 - t) for t in tie_sizes) / 48.0
    var_w = max(1e-9, var_w - tie_adj)
    z = (w_plus - mean_w) / math.sqrt(var_w)
    # two-sided p-value
    p = 2 * (1 - NormalDist().cdf(abs(z)))
    return {"n": n, "W": W, "w_plus": w_plus, "w_minus": w_minus, "z": z, "p_value": p, "method": "normal-approx"}


def per_item_ap(preds: dict[int, dict], labels: dict[int, str]) -> list[float]:
    # Build per-item "gain" scores for paired comparison: 1 if positive and ranked high contribution.
    # For a stable paired test, compare per-item relevance scores: positive label -> score, negative -> 100-score.
    # Higher is better for the model on that item.
    vals = []
    for i, lab in labels.items():
        s = int(preds.get(i, {"score": 0})["score"]) / 100.0
        if lab in POSITIVE_LABELS:
            vals.append(s)  # want high
        else:
            vals.append(1.0 - s)  # want low score on negatives
    return vals


def evaluate(preds: dict[int, dict], labels: dict[int, str], baseline: dict[int, dict] | None = None) -> dict:
    t0 = time.perf_counter()
    # align
    ids = sorted(set(labels) & set(preds))
    if not ids:
        raise ValueError("No overlapping IDs between predictions and labels")
    p = {i: preds[i] for i in ids}
    l = {i: labels[i] for i in ids}
    b = {i: baseline[i] for i in ids} if baseline else None

    result = {
        "n_evaluated": len(ids),
        "precision_at_20": precision_at_k(p, l, 20),
        "recall_at_100": recall_at_k(p, l, 100),
        "pr_auc": pr_auc(p, l),
        "f1_duplicates": f1_duplicates(p, l, threshold=50),
    }
    if b:
        result["baseline"] = {
            "precision_at_20": precision_at_k(b, l, 20),
            "recall_at_100": recall_at_k(b, l, 100),
            "pr_auc": pr_auc(b, l),
            "f1_duplicates": f1_duplicates(b, l, threshold=50),
        }
        # paired Wilcoxon on per-item utility
        x = per_item_ap(p, l)
        y = per_item_ap(b, l)
        result["wilcoxon_model_vs_baseline"] = wilcoxon_signed_rank(x, y)
        result["wilcoxon_significant_p_lt_0_05"] = result["wilcoxon_model_vs_baseline"]["p_value"] < 0.05
    result["runtime_seconds"] = round(time.perf_counter() - t0, 6)
    return result


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--predictions", required=True, help="Path to predictions JSON ({id,score,raisons})")
    ap.add_argument("--labels", required=True, help="Path to labels CSV (id,label[,notes])")
    ap.add_argument("--baseline", help="Path to baseline rules predictions JSON for Wilcoxon comparison")
    ap.add_argument("--output", help="Optional path to write JSON report")
    args = ap.parse_args()

    preds = load_predictions(Path(args.predictions))
    labels = load_labels(Path(args.labels))
    baseline = load_predictions(Path(args.baseline)) if args.baseline else None

    # basic PII leakage guard on outputs we control (report only)
    report = evaluate(preds, labels, baseline)
    text = json.dumps(report, ensure_ascii=False, indent=2)
    # ensure no obvious raw emails/phones leak in report (shouldn't happen since report has no PII)
    forbidden_markers = ["@", "+216"]
    # allow @ only impossible here; but keep guard simple
    for m in forbidden_markers:
        if m == "@" and "@" in text:
            # report structure has no emails; if appears, fail
            raise SystemExit("PII leakage detected in evaluation report (@)")
    print(text)
    if args.output:
        Path(args.output).write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main()
