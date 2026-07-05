"""
ml/preprocessing.py
--------------------
Dataset loading, cleaning, and preprocessing pipeline construction for the
Rising Waters flood-risk dataset.

The raw dataset (`ml/dataset/flood_dataset.csv`) is location-level flood
risk data (elevation, drainage, land cover, rainfall, infrastructure,
etc.), not weather-station readings. Two columns are deliberately EXCLUDED
from the feature set even though they're numeric and correlated with the
target:

    - flood_risk_score      (a pre-computed risk score — almost certainly
                              derived FROM the outcome we're trying to
                              predict, i.e. target leakage)
    - inundation_area_sqm   (only known AFTER a flood has occurred — also
                              leakage, since it can't be observed in advance)

Identifier / bookkeeping columns (record_id, place_name, latitude,
longitude, district, generation_date, is_synthetic) and columns unrelated
to flood risk itself (is_good_to_live, reason_not_good_to_live) are also
excluded — they either aren't meaningful predictive signal for a general
user, or don't exist at prediction time.

Usage:
    python -m ml.preprocessing
Produces:
    ml/saved_models/eda/*.png   (correlation heatmap, boxplots, histograms, etc.)
Importable:
    load_clean_dataset() -> (X, y) ready to feed into a train/test split
    build_preprocessor() -> an (unfitted) sklearn ColumnTransformer
"""

import os
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")  # headless — safe for server-side generation
import matplotlib.pyplot as plt
import seaborn as sns

from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.model_selection import train_test_split

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATASET_PATH = os.path.join(BASE_DIR, "dataset", "flood_dataset.csv")
EDA_DIR = os.path.join(BASE_DIR, "saved_models", "eda")

# --- Feature schema -------------------------------------------------------
# Numeric, real-valued location/environmental features.
NUMERIC_FEATURES = [
    "elevation_m",
    "distance_to_river_m",
    "population_density_per_km2",
    "built_up_percent",
    "rainfall_7d_mm",
    "monthly_rainfall_mm",
    "drainage_index",
    "ndvi",
    "ndwi",
    "historical_flood_count",
    "infrastructure_score",
    "nearest_hospital_km",
    "nearest_evac_km",
]

# Categorical features.
CATEGORICAL_FEATURES = [
    "landcover",
    "soil_type",
    "water_supply",
    "electricity",
    "road_quality",
    "urban_rural",
    "water_presence_flag",
]

FEATURE_COLUMNS = NUMERIC_FEATURES + CATEGORICAL_FEATURES
TARGET_COLUMN = "flood_occurrence_current_event"

# Columns present in the raw CSV that are never used as model input.
EXCLUDED_COLUMNS = [
    "record_id", "place_name", "latitude", "longitude", "district",
    "generation_date", "is_synthetic", "is_good_to_live",
    "reason_not_good_to_live", "flood_risk_score", "inundation_area_sqm",
]

sns.set_theme(style="whitegrid", palette="Blues_d")


def load_raw_dataset(path: str = DATASET_PATH) -> pd.DataFrame:
    if not os.path.exists(path):
        raise FileNotFoundError(
            f"No dataset found at {path}. Place flood_dataset.csv in ml/dataset/."
        )
    return pd.read_csv(path)


def load_clean_dataset(path: str = DATASET_PATH):
    """
    Loads the raw CSV, keeps only the columns we actually use, encodes the
    target as 0/1, and fills categorical nulls with an explicit 'Unknown'
    category (so missingness itself stays informative rather than being
    silently dropped or imputed with a possibly-wrong mode).

    Returns (X, y) — X still holds raw (unscaled/un-encoded) feature
    values; that transformation happens inside the sklearn Pipeline built
    by build_preprocessor(), fitted only on the training split to avoid
    leaking test-set statistics.
    """
    df = load_raw_dataset(path)

    missing_cols = [c for c in FEATURE_COLUMNS + [TARGET_COLUMN] if c not in df.columns]
    if missing_cols:
        raise ValueError(f"Dataset is missing expected columns: {missing_cols}")

    for col in CATEGORICAL_FEATURES:
        df[col] = df[col].fillna("Unknown")

    X = df[FEATURE_COLUMNS].copy()
    y = (df[TARGET_COLUMN].astype(str).str.strip().str.lower() == "yes").astype(int)

    return X, y


def build_preprocessor() -> ColumnTransformer:
    """
    Unfitted ColumnTransformer: median-imputes + scales numeric features,
    most-frequent-imputes + one-hot-encodes categorical features. Meant to
    be the first step of a full sklearn Pipeline together with a
    classifier, so it's fit exclusively on training data and persisted
    alongside the model (no separate scaler.pkl to keep in sync).
    """
    numeric_pipeline = Pipeline(steps=[
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler()),
    ])
    categorical_pipeline = Pipeline(steps=[
        ("imputer", SimpleImputer(strategy="most_frequent")),
        ("onehot", OneHotEncoder(handle_unknown="ignore")),
    ])
    return ColumnTransformer(transformers=[
        ("num", numeric_pipeline, NUMERIC_FEATURES),
        ("cat", categorical_pipeline, CATEGORICAL_FEATURES),
    ])


def train_test_split_data(test_size: float = 0.2, random_state: int = 42):
    X, y = load_clean_dataset()
    return train_test_split(X, y, test_size=test_size, random_state=random_state, stratify=y)


def run_eda(out_dir: str = EDA_DIR) -> None:
    os.makedirs(out_dir, exist_ok=True)
    X, y = load_clean_dataset()
    df = X.copy()
    df[TARGET_COLUMN] = y

    # Correlation heatmap (numeric features + target)
    plt.figure(figsize=(9, 7))
    corr = df[NUMERIC_FEATURES + [TARGET_COLUMN]].corr()
    sns.heatmap(corr, annot=True, fmt=".2f", cmap="Blues")
    plt.title("Feature Correlation Heatmap")
    plt.tight_layout()
    plt.savefig(os.path.join(out_dir, "correlation_heatmap.png"), dpi=120)
    plt.close()

    # Boxplots
    fig, axes = plt.subplots(2, 7, figsize=(28, 8))
    for ax, col in zip(axes.flat, NUMERIC_FEATURES):
        sns.boxplot(y=df[col], ax=ax, color="#2E75B6")
        ax.set_title(col, fontsize=9)
    for ax in axes.flat[len(NUMERIC_FEATURES):]:
        ax.axis("off")
    plt.tight_layout()
    plt.savefig(os.path.join(out_dir, "boxplots.png"), dpi=120)
    plt.close()

    # Histograms / distributions
    fig, axes = plt.subplots(2, 7, figsize=(28, 8))
    for ax, col in zip(axes.flat, NUMERIC_FEATURES):
        sns.histplot(df[col], kde=True, ax=ax, color="#1B4F72")
        ax.set_title(col, fontsize=9)
    for ax in axes.flat[len(NUMERIC_FEATURES):]:
        ax.axis("off")
    plt.tight_layout()
    plt.savefig(os.path.join(out_dir, "distributions.png"), dpi=120)
    plt.close()

    # Class balance
    plt.figure(figsize=(4, 4))
    y.value_counts().sort_index().plot(kind="bar", color=["#1B4F72", "#5DADE2"])
    plt.title("Flood vs No Flood — Class Balance")
    plt.xticks([0, 1], ["No Flood", "Flood"], rotation=0)
    plt.tight_layout()
    plt.savefig(os.path.join(out_dir, "class_balance.png"), dpi=120)
    plt.close()

    print(f"EDA visualizations saved to {out_dir}")


if __name__ == "__main__":
    X, y = load_clean_dataset()
    print(f"Feature matrix: {X.shape}, Flood rate: {y.mean():.3f}")
    run_eda()
