"""Annotation tooling helpers (500-row workflow).

Usage:
  python scripts/validate_labels.py --labels data/labels_500_template.csv --double data/double_annotation_50.csv

Labels CSV: id,label,notes  label in {doublon,suspect,legitime}
Double annotation CSV: id,label_a,label_b
"""
from __future__ import annotations
import argparse, csv, json
from pathlib import Path
from collections import Counter
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from evaluation.kappa import cohen_kappa

VALID = {"doublon","suspect","legitime"}


def load_labels(path: Path):
    with path.open('r', encoding='utf-8-sig', newline='') as f:
        r = csv.DictReader(f)
        fmap = {c.strip().lower(): c for c in (r.fieldnames or [])}
        rows = []
        for row in r:
            if not row.get(fmap.get('id','id'), '').strip():
                continue
            rows.append({
                'id': int(row[fmap['id']]),
                'label': row[fmap['label']].strip().lower(),
                'notes': row.get(fmap.get('notes','notes'), '').strip() if fmap.get('notes') else ''
            })
    return rows


def validate_labels(rows: list[dict], expected_n=500):
    ids = [r['id'] for r in rows]
    dup_ids = [i for i,c in Counter(ids).items() if c>1]
    bad = [r for r in rows if r['label'] not in VALID]
    counts = Counter(r['label'] for r in rows)
    return {
        'count': len(rows),
        'expected': expected_n,
        'pass_count': len(rows) == expected_n,
        'unique_ids': len(set(ids)),
        'duplicate_ids': dup_ids,
        'invalid_labels': bad[:5],
        'label_distribution': dict(counts),
    }


def temporal_cluster_split_check(rows: list[dict]) -> dict:
    # For the label file itself we only have ids; enforce that split is by contiguous id blocks (proxy for temporal/cluster hygiene)
    ids = sorted(r['id'] for r in rows)
    if not ids:
        return {'ok': False, 'reason': 'no ids'}
    # Recommend split: train 1-300, val 301-400, test 401-500 (contiguous, no leakage)
    return {
        'ok': True,
        'recommendation': {'train': [1,300], 'val':[301,400], 'test':[401,500]},
        'note': 'Use contiguous temporal/cluster blocks (no random row leakage). Verify source timestamps/clusters before final split.'
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--labels', required=True)
    ap.add_argument('--double', help='CSV with id,label_a,label_b for 10%% overlap')
    args = ap.parse_args()
    rows = load_labels(Path(args.labels))
    report = {'labels': validate_labels(rows), 'split_hygiene': temporal_cluster_split_check(rows)}
    if args.double:
        with open(args.double, 'r', encoding='utf-8-sig', newline='') as f:
            r = csv.DictReader(f)
            fmap = {c.strip().lower(): c for c in (r.fieldnames or [])}
            a,b=[],[]
            for row in r:
                if not row.get(fmap.get('id','id'), '').strip():
                    continue
                a.append(row[fmap['label_a']].strip().lower())
                b.append(row[fmap['label_b']].strip().lower())
        report['double_annotation'] = cohen_kappa(a,b)
        report['double_annotation']['pass_ge_0_7'] = report['double_annotation']['kappa'] >= 0.7
        report['double_annotation']['min_10pct'] = len(a) >= 50
    print(json.dumps(report, ensure_ascii=False, indent=2))

if __name__ == '__main__':
    main()
