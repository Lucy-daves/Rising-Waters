"""
services/prediction_service.py
-------------------------------
Business logic layer between routes and (database + ML). Routes stay thin
(HTTP concerns only); this module owns the actual workflow:

    validate -> persist input -> load model -> predict -> store -> return result
"""

from database import db
from database.models import FloodInputData, PredictionResult, MLModel
from ml.predict import predict_flood

# Fields expected in form_data, matching FloodInputData.FEATURE_FIELDS.
_FEATURE_FIELDS = FloodInputData.FEATURE_FIELDS


class PredictionService:

    @staticmethod
    def get_active_model():
        model = MLModel.query.filter_by(is_active=True).first()

        print("=" * 50)
        print("ACTIVE MODEL:", model)
        if model:
            print(model.to_dict())
        print("=" * 50)

        if model is None:
            raise RuntimeError(
                "No active ML model found. Run `python -m ml.train_model` and seed the ML_Model table."
            )

        return model

    @staticmethod
    def submit_prediction(user_id: int, form_data: dict) -> PredictionResult:
        """
        form_data keys: every field in FloodInputData.FEATURE_FIELDS
        (already validated/coerced by the route's WTForms form).
        """
        flood_input = FloodInputData(
            user_id=user_id,
            **{field: form_data[field] for field in _FEATURE_FIELDS},
        )
        db.session.add(flood_input)
        db.session.flush()  # assigns flood_input.input_id without committing yet

        result = predict_flood(flood_input.to_feature_dict())
        active_model = PredictionService.get_active_model()

        prediction = PredictionResult(
            data_id=flood_input.input_id,
            model_id=active_model.model_id,
            flood_result=result["flood"],
            flood_probability=result["probability"],
        )

        db.session.add(prediction)
        db.session.commit()

        return prediction

    @staticmethod
    def get_user_history(user_id: int, page: int = 1, per_page: int = 10):
        return (
            PredictionResult.query
            .join(FloodInputData)
            .filter(FloodInputData.user_id == user_id)
            .order_by(PredictionResult.prediction_date.desc())
            .paginate(page=page, per_page=per_page, error_out=False)
        )

    @staticmethod
    def get_dashboard_stats(user_id: int) -> dict:
        history = (
            PredictionResult.query
            .join(FloodInputData)
            .filter(FloodInputData.user_id == user_id)
            .all()
        )

        total = len(history)
        flood_count = sum(1 for p in history if p.flood_result)

        return {
            "total_predictions": total,
            "flood_predictions": flood_count,
            "no_flood_predictions": total - flood_count,
            "flood_rate": round(flood_count / total, 3) if total else 0,
            "recent": sorted(
                history,
                key=lambda p: p.prediction_date,
                reverse=True
            )[:5],
        }