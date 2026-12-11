"""Optional LightGBM inference service. Rules remain the safe fallback."""
import json
from pathlib import Path
from typing import Any

from app.services.feature_service import FEATURE_NAMES, extract_features

try:
    import lightgbm as lgb
except ImportError:  # backend can run without the optional ML dependency
    lgb = None


class ModelService:
    def __init__(self, model_dir: str | Path | None = None):
        # Resolve models both from the repository root (local) and /app (Docker).
        if model_dir:
            self.model_dir = Path(model_dir)
        else:
            source = Path(__file__).resolve()
            candidates = [source.parents[2] / "models", source.parents[3] / "models"]
            self.model_dir = next((path for path in candidates if path.exists()), candidates[0])
        self.model = None
        self.version = "model-unavailable"
        self.feature_names = FEATURE_NAMES
        feature_path = self.model_dir / "feature_list.json"
        if feature_path.exists():
            try:
                self.feature_names = json.loads(feature_path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                pass
        model_path = self.model_dir / "formtrust_binary_model.txt"
        if lgb is not None and model_path.exists():
            try:
                # LightGBM's ``tree_sizes`` are byte offsets.  Git's automatic
                # CRLF conversion changes those offsets and makes the artifact
                # unloadable, so reject converted text before native loading.
                raw_model = model_path.read_bytes()
                if b"\\r\\n" in raw_model or b"\\r" in raw_model:
                    raise ValueError("LightGBM model must use LF line endings")
                self.model = lgb.Booster(model_file=str(model_path))
                self.version = "lightgbm-binary-v1"
            except Exception:
                self.model = None

    @property
    def available(self) -> bool:
        return self.model is not None

    def predict(self, row: dict[str, Any], context: dict[str, Any] | None = None) -> tuple[int | None, list[str], str]:
        if not self.model:
            return None, [], self.version
        values = extract_features(row, context)
        vector = [[float(values.get(name, 0.0)) for name in self.feature_names]]
        probability = float(self.model.predict(vector)[0])
        score = max(0, min(100, round(probability * 100)))
        reasons = []
        if values.get("email_junk"): reasons.append("Email jetable détecté")
        if values.get("duplicate_count_total", 0) > 0: reasons.append("Identifiants similaires détectés")
        if values.get("fill_time_very_fast"): reasons.append("Remplissage très rapide")
        if values.get("phone_valid_format") == 0: reasons.append("Téléphone invalide")
        if not reasons: reasons.append("Signaux comportementaux analysés par le modèle")
        return score, reasons[:3], self.version


model_service = ModelService()
