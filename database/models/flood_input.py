"""
database/models/flood_input.py
-------------------------------
FloodInputData table — replaces the old Weather_Data table now that the
model is trained on location/environmental flood-risk features rather
than weather-station readings:

    FloodInputData(InputID [PK], UserID [FK -> Users],
                    <13 numeric features>, <7 categorical features>)

Represents one submitted set of location parameters that a prediction was
(or will be) generated from. Each row belongs to exactly one user and can
have at most one associated Prediction_Result (one prediction per
submission, consistent with the application flow).

Feature list is intentionally kept in lockstep with
ml.preprocessing.NUMERIC_FEATURES / CATEGORICAL_FEATURES — see that module
for the rationale behind which raw dataset columns were kept vs excluded.
"""

from datetime import datetime, timezone

from database import db


class FloodInputData(db.Model):
    __tablename__ = "flood_input_data"

    input_id = db.Column("InputID", db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(
        "UserID", db.Integer, db.ForeignKey("users.UserID", ondelete="CASCADE"), nullable=False, index=True
    )

    # --- Numeric features ---
    elevation_m = db.Column("ElevationM", db.Float, nullable=False)
    distance_to_river_m = db.Column("DistanceToRiverM", db.Float, nullable=False)
    population_density_per_km2 = db.Column("PopulationDensityPerKm2", db.Float, nullable=False)
    built_up_percent = db.Column("BuiltUpPercent", db.Float, nullable=False)
    rainfall_7d_mm = db.Column("Rainfall7dMm", db.Float, nullable=False)
    monthly_rainfall_mm = db.Column("MonthlyRainfallMm", db.Float, nullable=False)
    drainage_index = db.Column("DrainageIndex", db.Float, nullable=False)
    ndvi = db.Column("Ndvi", db.Float, nullable=False)
    ndwi = db.Column("Ndwi", db.Float, nullable=False)
    historical_flood_count = db.Column("HistoricalFloodCount", db.Integer, nullable=False)
    infrastructure_score = db.Column("InfrastructureScore", db.Float, nullable=False)
    nearest_hospital_km = db.Column("NearestHospitalKm", db.Float, nullable=False)
    nearest_evac_km = db.Column("NearestEvacKm", db.Float, nullable=False)

    # --- Categorical features ---
    landcover = db.Column("Landcover", db.String(40), nullable=False)
    soil_type = db.Column("SoilType", db.String(40), nullable=False)
    water_supply = db.Column("WaterSupply", db.String(40), nullable=False)
    electricity = db.Column("Electricity", db.String(40), nullable=False)
    road_quality = db.Column("RoadQuality", db.String(40), nullable=False)
    urban_rural = db.Column("UrbanRural", db.String(20), nullable=False)
    water_presence_flag = db.Column("WaterPresenceFlag", db.String(20), nullable=False)

    submitted_at = db.Column(
        "SubmittedAt", db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )

    # --- Relationships ---
    user = db.relationship("User", back_populates="flood_inputs")
    prediction = db.relationship(
        "PredictionResult",
        back_populates="input_data",
        uselist=False,
        cascade="all, delete-orphan",
    )

    #: Order matches ml.preprocessing.NUMERIC_FEATURES + CATEGORICAL_FEATURES
    FEATURE_FIELDS = [
        "elevation_m", "distance_to_river_m", "population_density_per_km2",
        "built_up_percent", "rainfall_7d_mm", "monthly_rainfall_mm",
        "drainage_index", "ndvi", "ndwi", "historical_flood_count",
        "infrastructure_score", "nearest_hospital_km", "nearest_evac_km",
        "landcover", "soil_type", "water_supply", "electricity",
        "road_quality", "urban_rural", "water_presence_flag",
    ]

    def to_feature_dict(self):
        """Return the raw feature values in the format the ML pipeline expects."""
        return {field: getattr(self, field) for field in self.FEATURE_FIELDS}

    def to_dict(self):
        return {
            "input_id": self.input_id,
            "user_id": self.user_id,
            **self.to_feature_dict(),
            "submitted_at": self.submitted_at.isoformat() if self.submitted_at else None,
        }

    def __repr__(self):
        return f"<FloodInputData id={self.input_id} user_id={self.user_id}>"
