"""
routes/prediction_routes.py
-----------------------------
Prediction submission, result display, and history.
"""

from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user

from services.prediction_service import PredictionService
from services.forms import PredictionForm
from database.models import FloodInputData, PredictionResult

prediction_bp = Blueprint("prediction", __name__)


@prediction_bp.route("/predict", methods=["GET", "POST"])
@login_required
def predict():
    form = PredictionForm()

    if form.validate_on_submit():
        try:
            print("=" * 60)
            print("Prediction request received")

            # Check active model BEFORE predicting
            active = PredictionService.get_active_model()
            print("Active model:", active)

            form_data = {
                field: getattr(form, field).data
                for field in FloodInputData.FEATURE_FIELDS
            }

            prediction = PredictionService.submit_prediction(
                current_user.user_id,
                form_data,
            )

            return redirect(
                url_for(
                    "prediction.result",
                    prediction_id=prediction.prediction_id,
                )
            )

        except Exception as e:
            print("ERROR:", e)
            import traceback
            traceback.print_exc()
            flash(str(e), "danger")

    return render_template("predict.html", form=form)


@prediction_bp.route("/result/<int:prediction_id>")
@login_required
def result(prediction_id):
    prediction = PredictionResult.query.get_or_404(prediction_id)

    if (
        prediction.user.user_id != current_user.user_id
        and not current_user.is_admin
    ):
        flash("You don't have permission to view that prediction.", "danger")
        return redirect(url_for("dashboard.index"))

    return render_template("result.html", prediction=prediction)


@prediction_bp.route("/history")
@login_required
def history():
    page = request.args.get("page", 1, type=int)

    pagination = PredictionService.get_user_history(
        current_user.user_id,
        page=page,
    )

    return render_template(
        "history.html",
        pagination=pagination,
    )