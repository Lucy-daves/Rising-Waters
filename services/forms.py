"""
services/forms.py
------------------
Flask-WTF form definitions. Centralized here (rather than inline in
routes) so validation rules are easy to audit and reuse.
"""

from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, FloatField, IntegerField, SelectField, SubmitField
from wtforms.validators import DataRequired, Email, Length, EqualTo, NumberRange


class RegisterForm(FlaskForm):
    name = StringField("Full Name", validators=[DataRequired(), Length(min=2, max=120)])
    email = StringField("Email", validators=[DataRequired(), Email(), Length(max=150)])
    password = PasswordField("Password", validators=[DataRequired(), Length(min=8, message="Password must be at least 8 characters.")])
    confirm_password = PasswordField(
        "Confirm Password",
        validators=[DataRequired(), EqualTo("password", message="Passwords must match.")],
    )
    submit = SubmitField("Create Account")


class LoginForm(FlaskForm):
    email = StringField("Email", validators=[DataRequired(), Email()])
    password = PasswordField("Password", validators=[DataRequired()])
    submit = SubmitField("Log In")


class PredictionForm(FlaskForm):
    """
    Collects the location/environmental inputs the trained pipeline needs.
    Field choices for categorical inputs mirror the categories observed in
    the training dataset (ml/dataset/flood_dataset.csv).
    """

    # --- Terrain & location ---
    elevation_m = FloatField(
        "Elevation (m)", validators=[DataRequired(), NumberRange(min=0, max=3000)]
    )
    distance_to_river_m = FloatField(
        "Distance to Nearest River (m)", validators=[DataRequired(), NumberRange(min=0, max=50000)]
    )
    landcover = SelectField(
        "Land Cover",
        choices=[(c, c) for c in ["Wetland", "Agriculture", "Forest", "Urban", "Plantation", "Bare Soil", "Scrub"]],
        validators=[DataRequired()],
    )
    soil_type = SelectField(
        "Soil Type",
        choices=[(c, c) for c in ["Loamy", "Clay", "Silty", "Sandy", "Peaty"]],
        validators=[DataRequired()],
    )

    # --- Rainfall & drainage ---
    rainfall_7d_mm = FloatField(
        "Rainfall — Last 7 Days (mm)", validators=[DataRequired(), NumberRange(min=0, max=1000)]
    )
    monthly_rainfall_mm = FloatField(
        "Rainfall — This Month (mm)", validators=[DataRequired(), NumberRange(min=0, max=2000)]
    )
    drainage_index = FloatField(
        "Drainage Index (0 = poor, 1 = excellent)", validators=[DataRequired(), NumberRange(min=0, max=1)]
    )
    water_presence_flag = SelectField(
        "Standing Water Currently Visible Nearby?",
        choices=[("Likely", "Likely"), ("Unlikely", "Unlikely")],
        validators=[DataRequired()],
    )

    # --- Vegetation / satellite indices ---
    ndvi = FloatField(
        "NDVI — Vegetation Index (-1 to 1)", validators=[DataRequired(), NumberRange(min=-1, max=1)]
    )
    ndwi = FloatField(
        "NDWI — Water Index (-1 to 1)", validators=[DataRequired(), NumberRange(min=-1, max=1)]
    )

    # --- Population & land use ---
    population_density_per_km2 = FloatField(
        "Population Density (people / km²)", validators=[DataRequired(), NumberRange(min=0, max=20000)]
    )
    built_up_percent = FloatField(
        "Built-Up Area (%)", validators=[DataRequired(), NumberRange(min=0, max=100)]
    )
    urban_rural = SelectField(
        "Area Type",
        choices=[("Urban", "Urban"), ("Rural", "Rural")],
        validators=[DataRequired()],
    )

    # --- Infrastructure & access ---
    historical_flood_count = IntegerField(
        "Past Floods at This Location (count)", validators=[DataRequired(), NumberRange(min=0, max=20)]
    )
    infrastructure_score = FloatField(
        "Infrastructure Score (0-100)", validators=[DataRequired(), NumberRange(min=0, max=100)]
    )
    water_supply = SelectField(
        "Primary Water Supply",
        choices=[(c, c) for c in ["Municipal", "Well", "Surface water", "Rainwater harvesting", "Tube-well"]],
        validators=[DataRequired()],
    )
    electricity = SelectField(
        "Electricity Access",
        choices=[("Grid", "Grid"), ("Mixed", "Mixed"), ("Off-grid (solar)", "Off-grid (solar)"), ("Unknown", "Unknown / Not sure")],
        validators=[DataRequired()],
    )
    road_quality = SelectField(
        "Road Quality",
        choices=[(c, c) for c in ["Good (paved)", "Fair", "Poor (unpaved)", "No road access"]],
        validators=[DataRequired()],
    )
    nearest_hospital_km = FloatField(
        "Distance to Nearest Hospital (km)", validators=[DataRequired(), NumberRange(min=0, max=200)]
    )
    nearest_evac_km = FloatField(
        "Distance to Nearest Evacuation Point (km)", validators=[DataRequired(), NumberRange(min=0, max=200)]
    )

    submit = SubmitField("Predict")
