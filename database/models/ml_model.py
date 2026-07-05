"""
database/models/ml_model.py
----------------------------
ML_Model table, per the ER diagram:

    ML_Model(ModelID [PK], ModelName, AlgorithmType, Accuracy, ModelFile)

Stores metadata about every trained candidate model (Decision Tree, Random
Forest, KNN, XGBoost). Exactly one row is flagged `is_active` at a time —
this is the model currently loaded by the prediction service. Keeping all
candidates (not just the winner) preserves the model-comparison history
that the admin dashboard needs to display (accuracy/precision/recall/F1
per algorithm).
"""

from datetime import datetime, timezone
import enum

from database import db


class AlgorithmTypeEnum(str, enum.Enum):
    DECISION_TREE = "Decision Tree"
    RANDOM_FOREST = "Random Forest"
    KNN = "K-Nearest Neighbors"
    XGBOOST = "XGBoost"


class MLModel(db.Model):
    __tablename__ = "ml_model"

    model_id = db.Column("ModelID", db.Integer, primary_key=True, autoincrement=True)
    model_name = db.Column("ModelName", db.String(120), nullable=False)
    algorithm_type = db.Column("AlgorithmType", db.String(60), nullable=False)
    accuracy = db.Column("Accuracy", db.Float, nullable=False)
    precision = db.Column("Precision", db.Float, nullable=True)
    recall = db.Column("Recall", db.Float, nullable=True)
    f1_score = db.Column("F1Score", db.Float, nullable=True)
    model_file = db.Column("ModelFile", db.String(255), nullable=False)

    is_active = db.Column("IsActive", db.Boolean, nullable=False, default=False, index=True)
    trained_at = db.Column(
        "TrainedAt", db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )

    # --- Relationships ---
    predictions = db.relationship(
        "PredictionResult", back_populates="ml_model", lazy="dynamic"
    )

    def to_dict(self):
        return {
            "model_id": self.model_id,
            "model_name": self.model_name,
            "algorithm_type": self.algorithm_type,
            "accuracy": self.accuracy,
            "precision": self.precision,
            "recall": self.recall,
            "f1_score": self.f1_score,
            "model_file": self.model_file,
            "is_active": self.is_active,
            "trained_at": self.trained_at.isoformat() if self.trained_at else None,
        }

    def __repr__(self):
        return f"<MLModel id={self.model_id} name={self.model_name!r} active={self.is_active}>"
