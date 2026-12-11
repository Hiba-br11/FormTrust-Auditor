import math

def cohen_kappa(labels_a: list[str], labels_b: list[str]) -> dict:
    if len(labels_a) != len(labels_b):
        raise ValueError("Label lists must have same length")
    n = len(labels_a)
    if n == 0:
        return {"n": 0, "kappa": 1.0}
    categories = sorted(set(labels_a) | set(labels_b))
    po = sum(1 for a, b in zip(labels_a, labels_b) if a == b) / n
    pe = 0.0
    for c in categories:
        pa = sum(1 for a in labels_a if a == c) / n
        pb = sum(1 for b in labels_b if b == c) / n
        pe += pa * pb
    if math.isclose(1 - pe, 0.0):
        kappa = 1.0
    else:
        kappa = (po - pe) / (1 - pe)
    return {"n": n, "po": po, "pe": pe, "kappa": kappa, "pass_ge_0_7": kappa >= 0.7}
