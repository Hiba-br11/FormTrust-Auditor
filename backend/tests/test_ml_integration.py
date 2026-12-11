from pathlib import Path

from app.services.feature_service import FEATURE_NAMES, extract_features
from app.services.model_service import ModelService
from app.services import scoring_service


def test_production_features_match_saved_model_contract():
    feature_path = Path(__file__).resolve().parents[2] / "models" / "feature_list.json"
    saved_features = __import__("json").loads(feature_path.read_text(encoding="utf-8"))
    row = {
        "nom": "Jean Dupont",
        "email": "jean.dupont@example.com",
        "telephone": "+21620123456",
        "adresse": "10 rue Test, 1000 Tunis",
        "message": "Bonjour",
        "duree_saisie_s": 10,
    }
    features = extract_features(row)
    assert FEATURE_NAMES == saved_features
    assert list(features) == saved_features
    assert all(isinstance(value, float) for value in features.values())


def test_model_service_falls_back_when_artifact_is_unavailable(tmp_path):
    service = ModelService(tmp_path)
    score, reasons, version = service.predict({"email": "user@example.com"})
    assert not service.available
    assert score is None
    assert reasons == []
    assert version == "model-unavailable"


def test_scoring_service_keeps_rules_when_model_is_unavailable(monkeypatch):
    class UnavailableModel:
        def predict(self, row, context=None):
            return None, [], "model-unavailable"

    monkeypatch.setattr(scoring_service, "model_service", UnavailableModel())
    result = scoring_service.score_row(
        {"email": "x@yopmail.com", "telephone": "000", "duree_saisie_s": 1, "ip": "1.1.1.1"},
        {"seen_emails": {}, "ip_windows": {}, "ip_counts": {}},
    )
    assert result["score_source"] == "rules"
    assert result["rule_score"] == 75
    assert result["model_score"] is None
    assert len(result["reasons"]) == 3


def test_scoring_service_combines_model_and_rules(monkeypatch):
    class FixedModel:
        def predict(self, row, context=None):
            return 80, ["Signal ML"], "lightgbm-test"

    monkeypatch.setattr(scoring_service, "model_service", FixedModel())
    result = scoring_service.score_row(
        {"email": "user@example.com", "telephone": "+21620123456", "duree_saisie_s": 10},
        {"seen_emails": {}, "ip_windows": {}, "ip_counts": {}},
    )
    assert result["score_source"] == "hybrid"
    assert result["model_score"] == 80
    assert result["model_version"] == "lightgbm-test"
    assert 0 <= result["score"] <= 100
    assert "Signal ML" in result["reasons"]
