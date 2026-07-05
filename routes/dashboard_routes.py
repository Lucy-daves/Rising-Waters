"""
routes/dashboard_routes.py
---------------------------
Phase 4/6: Main dashboard — stats cards, recent predictions, navigation hub.
"""

from flask import Blueprint, render_template, redirect, url_for
from flask_login import login_required, current_user

from services.prediction_service import PredictionService

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/")
@login_required
def index():
    stats = PredictionService.get_dashboard_stats(current_user.user_id)
    return render_template("dashboard.html", stats=stats)


@dashboard_bp.route("/home")
def home_redirect():
    return redirect(url_for("dashboard.index"))
