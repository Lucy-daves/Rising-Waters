"""
seed_models.py
--------------
Populates the ML_Model table from ml/saved_models/metadata.json (produced
by `python -m ml.train_model`). Run once after training, and again any
time you retrain. Marks the winning algorithm as `is_active=True` and
deactivates any previous active model.

Usage:
    python seed_models.py
"""

import json
import os
from app import create_app
from database import db
from database.models import MLModel

METADATA_PATH = os.path.join("ml", "saved_models", "metadata.json")


def seed():
    with open(METADATA_PATH) as f:
        metadata = json.load(f)

    best_name = metadata["best_model"]

    app = create_app()
    with app.app_context():
        # Deactivate any currently active model
        MLModel.query.update({MLModel.is_active: False})

        for name, m in metadata["metrics"].items():
            existing = MLModel.query.filter_by(model_name=f"{name} v1").first()
            if existing:
                model_row = existing
            else:
                model_row = MLModel(model_name=f"{name} v1", model_file="model.pkl")
                db.session.add(model_row)

            model_row.algorithm_type = name
            model_row.accuracy = m["accuracy"]
            model_row.precision = m["precision"]
            model_row.recall = m["recall"]
            model_row.f1_score = m["f1_score"]
            model_row.is_active = (name == best_name)

        db.session.commit()
        print(f"Seeded {len(metadata['metrics'])} model rows. Active model: {best_name}")


if __name__ == "__main__":
    seed()
