"""
database/models package
------------------------
Importing every model module here ensures SQLAlchemy's metadata is fully
populated before `db.create_all()` / Flask-Migrate autogenerate runs —
regardless of which part of the app happens to import `database.models`
first.
"""

from database.models.user import User, RoleEnum
from database.models.flood_input import FloodInputData
from database.models.ml_model import MLModel, AlgorithmTypeEnum
from database.models.prediction_result import PredictionResult

__all__ = [
    "User",
    "RoleEnum",
    "FloodInputData",
    "MLModel",
    "AlgorithmTypeEnum",
    "PredictionResult",
]
