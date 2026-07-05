"""
database/models/prediction_result.py
-------------------------------------
Prediction_Result table, per the ER diagram:

    Prediction_Result(PredictionID [PK], InputID [FK -> FloodInputData],
                       ModelID [FK -> ML_Model], FloodResult,
                       FloodProbability, PredictionDate)

Each row is the outcome of running one FloodInputData submission through
one ML_Model. The "user who generated it" (a stated requirement) is
reachable via `input_data.user` without denormalizing a redundant
UserID column onto this table.
"""

from datetime import datetime, timezone

from database import db


class PredictionResult(db.Model):
    __tablename__ = "prediction_result"

    prediction_id = db.Column("PredictionID", db.Integer, primary_key=True, autoincrement=True)
    data_id = db.Column(
        "InputID",
        db.Integer,
        db.ForeignKey("flood_input_data.InputID", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    model_id = db.Column(
        "ModelID",
        db.Integer,
        db.ForeignKey("ml_model.ModelID", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    flood_result = db.Column("FloodResult", db.Boolean, nullable=False)
    flood_probability = db.Column("FloodProbability", db.Float, nullable=False)
    prediction_date = db.Column(
        "PredictionDate", db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )

    # --- Relationships ---
    input_data = db.relationship("FloodInputData", back_populates="prediction")
    ml_model = db.relationship("MLModel", back_populates="predictions")

    @property
    def user(self):
        """Convenience passthrough: the user who generated this prediction."""
        return self.input_data.user if self.input_data else None

    @property
    def label(self):
        return "Flood" if self.flood_result else "No Flood"

    def to_dict(self):
        return {
            "prediction_id": self.prediction_id,
            "input_id": self.data_id,
            "model_id": self.model_id,
            "flood_result": self.flood_result,
            "label": self.label,
            "flood_probability": round(self.flood_probability, 4),
            "prediction_date": self.prediction_date.isoformat() if self.prediction_date else None,
            "input_values": self.input_data.to_feature_dict() if self.input_data else None,
            "user_id": self.user.user_id if self.user else None,
            "user_name": self.user.name if self.user else None,
            "model_name": self.ml_model.model_name if self.ml_model else None,
        }

    def __repr__(self):
        return f"<PredictionResult id={self.prediction_id} result={self.label}>"
