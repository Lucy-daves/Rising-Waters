"""
ml/predict.py
-------------
Loads the persisted model.pkl (a full sklearn Pipeline that already
includes imputation, scaling, and one-hot encoding) and runs a single
prediction from raw location/environmental inputs. This module knows
nothing about Flask, SQLAlchemy, or HTTP — it's independently testable and
reusable (e.g. from a CLI or batch job).
"""

import os
import json
import joblib
import pandas as pd

from ml.preprocessing import NUMERIC_FEATURES, CATEGORICAL_FEATURES

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SAVED_MODELS_DIR = os.path.join(BASE_DIR, "saved_models")
MODEL_PATH = os.path.join(SAVED_MODELS_DIR, "model.pkl")
METADATA_PATH = os.path.join(SAVED_MODELS_DIR, "metadata.json")

REQUIRED_FIELDS = NUMERIC_FEATURES + CATEGORICAL_FEATURES


class FloodPredictor:
    """Lazily loads the pipeline once and reuses it across requests."""

    _instance = None

    def __init__(self):
        if not os.path.exists(MODEL_PATH):
            raise FileNotFoundError(
                "model.pkl not found. Run `python -m ml.train_model` first."
            )
        self.pipeline = joblib.load(MODEL_PATH)
        with open(METADATA_PATH) as f:
            self.metadata = json.load(f)

    @classmethod
    def get_instance(cls) -> "FloodPredictor":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def predict(self, raw_input: dict) -> dict:
        """
        raw_input keys required: every column in NUMERIC_FEATURES and
        CATEGORICAL_FEATURES (see ml/preprocessing.py).

        Returns: {"flood": bool, "probability": float, "label": str, "model_used": str}
        """
        missing = [k for k in REQUIRED_FIELDS if k not in raw_input]
        if missing:
            raise ValueError(f"Missing required input fields: {missing}")

        X = pd.DataFrame([{col: raw_input[col] for col in REQUIRED_FIELDS}])
        proba = float(self.pipeline.predict_proba(X)[0, 1])
        flood = proba >= 0.5

        return {
            "flood": bool(flood),
            "probability": round(proba, 4),
            "label": "Flood" if flood else "No Flood",
            "model_used": self.metadata["best_model"],
        }


def predict_flood(raw_input: dict) -> dict:
    """Convenience module-level function used by the Flask service layer."""
    return FloodPredictor.get_instance().predict(raw_input)


if __name__ == "__main__":
    sample = {
        "elevation_m": 45,
        "distance_to_river_m": 250,
        "population_density_per_km2": 1200,
        "built_up_percent": 40,
        "rainfall_7d_mm": 180,
        "monthly_rainfall_mm": 320,
        "drainage_index": 0.25,
        "ndvi": 0.1,
        "ndwi": 0.3,
        "historical_flood_count": 2,
        "infrastructure_score": 35,
        "nearest_hospital_km": 5,
        "nearest_evac_km": 3,
        "landcover": "Wetland",
        "soil_type": "Clay",
        "water_supply": "Municipal",
        "electricity": "Grid",
        "road_quality": "Fair",
        "urban_rural": "Urban",
        "water_presence_flag": "Likely",
    }
    print(predict_flood(sample))
