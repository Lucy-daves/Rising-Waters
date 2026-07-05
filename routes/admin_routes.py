"""
routes/admin_routes.py
------------------------
Phase 7: Admin dashboard — manage users, view all prediction logs,
view model accuracy comparison, delete predictions.
"""

from functools import wraps
from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user

from database import db
from database.models import User, PredictionResult, MLModel, FloodInputData

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


def admin_required(view_func):
    @wraps(view_func)
    def wrapped(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_admin:
            flash("Admin access required.", "danger")
            return redirect(url_for("dashboard.index"))
        return view_func(*args, **kwargs)
    return wrapped


@admin_bp.route("/")
@login_required
@admin_required
def index():
    total_users = User.query.count()
    total_predictions = PredictionResult.query.count()
    models = MLModel.query.order_by(MLModel.accuracy.desc()).all()
    recent_predictions = (
        PredictionResult.query.order_by(PredictionResult.prediction_date.desc()).limit(10).all()
    )
    return render_template(
        "admin.html",
        total_users=total_users,
        total_predictions=total_predictions,
        models=models,
        recent_predictions=recent_predictions,
    )


@admin_bp.route("/users")
@login_required
@admin_required
def manage_users():
    users = User.query.order_by(User.created_at.desc()).all()
    return render_template("admin.html", users=users, view="users")


@admin_bp.route("/users/<int:user_id>/toggle-active", methods=["POST"])
@login_required
@admin_required
def toggle_user_active(user_id):
    user = User.query.get_or_404(user_id)
    if user.user_id == current_user.user_id:
        flash("You can't deactivate your own account.", "warning")
    else:
        user.is_active_flag = not user.is_active_flag
        db.session.commit()
        flash(f"{user.name}'s account has been {'activated' if user.is_active_flag else 'deactivated'}.", "success")
    return redirect(url_for("admin.manage_users"))


@admin_bp.route("/predictions/<int:prediction_id>/delete", methods=["POST"])
@login_required
@admin_required
def delete_prediction(prediction_id):
    prediction = PredictionResult.query.get_or_404(prediction_id)
    input_data = prediction.input_data
    db.session.delete(prediction)
    if input_data:
        db.session.delete(input_data)
    db.session.commit()
    flash("Prediction deleted.", "success")
    return redirect(url_for("admin.index"))
