import joblib
from pathlib import Path
from ..config import DATA_DIR

_MODEL_PATH = DATA_DIR / "classifier.joblib"
_model = None


def _get_model():
    global _model
    if _model is None:
        if not _MODEL_PATH.exists():
            raise FileNotFoundError(
                "Classifier model not found. Run: python -m app.ai.train_classifier"
            )
        _model = joblib.load(_MODEL_PATH)
    return _model


def classify_text(text: str):
    """Returns (predicted_category, confidence 0-1)."""
    if not text or not text.strip():
        return "Uncategorized", 0.0

    model = _get_model()
    proba = model.predict_proba([text])[0]
    classes = model.classes_
    best_idx = proba.argmax()
    return classes[best_idx], float(proba[best_idx])
