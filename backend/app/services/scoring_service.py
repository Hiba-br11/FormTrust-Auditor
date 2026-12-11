"""Combine the deterministic rule baseline and optional ML score."""
from typing import Any

from app.services.model_service import model_service
from app.services.rules import score_submission


def score_row(row: dict[str, Any], rule_context: dict[str, Any], feature_context: dict[str, Any] | None = None) -> dict[str, Any]:
    rule_score, rule_reasons, normalized = score_submission(row, rule_context)
    model_score, model_reasons, model_version = model_service.predict(row, feature_context)
    if model_score is None:
        return {"score": rule_score, "reasons": rule_reasons, "rule_score": rule_score,
                "model_score": None, "score_source": "rules", "model_version": None, "normalized": normalized}
    # Hybrid ranking favors the learned model while retaining the rule baseline.
    score = round(0.6 * model_score + 0.4 * rule_score)
    reasons = []
    for reason in model_reasons + rule_reasons:
        if reason not in reasons:
            reasons.append(reason)
    return {"score": max(0, min(100, score)), "reasons": reasons[:3], "rule_score": rule_score,
            "model_score": model_score, "score_source": "hybrid", "model_version": model_version,
            "normalized": normalized}
