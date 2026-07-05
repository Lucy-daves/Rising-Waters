"""
ml/train_model.py
------------------
Trains and compares Decision Tree, Random Forest, KNN, and XGBoost on the
flood-risk dataset. Each candidate is a full sklearn Pipeline
(preprocessing + classifier) fit only on the training split — this means
the persisted model.pkl is self-contained: it accepts a raw DataFrame with
the original column names and handles imputation/scaling/one-hot-encoding
internally, so there's no separate scaler.pkl to keep in sync at
inference time.

The dataset is imbalanced (~10% flood-positive), so every candidate uses
class weighting / balancing where supported, and the winning model is
selected by F1 score rather than accuracy (a model that always predicts
"No Flood" would score ~90% accuracy while being useless).

Persists:
    ml/saved_models/model.pkl       <- winning full pipeline (preprocessing + model)
    ml/saved_models/metadata.json   <- feature schema + per-model metrics
    ml/saved_models/eda/roc_curves.png
    ml/saved_models/eda/accuracy_comparison.png
    ml/saved_models/eda/confusion_matrix_<model>.png

Also returns full per-model metrics so seed_models.py can populate the
ML_Model table.
"""

import os
import json
import joblib
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns

from sklearn.pipeline import Pipeline
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.neighbors import KNeighborsClassifier
from xgboost import XGBClassifier
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    confusion_matrix, classification_report, roc_curve, auc
)

from ml.preprocessing import (
    build_preprocessor, train_test_split_data,
    NUMERIC_FEATURES, CATEGORICAL_FEATURES,
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SAVED_MODELS_DIR = os.path.join(BASE_DIR, "saved_models")
EDA_DIR = os.path.join(SAVED_MODELS_DIR, "eda")

MODEL_PATH = os.path.join(SAVED_MODELS_DIR, "model.pkl")
METADATA_PATH = os.path.join(SAVED_MODELS_DIR, "metadata.json")


def build_candidates(scale_pos_weight: float) -> dict:
    return {
        "Decision Tree": DecisionTreeClassifier(
            max_depth=8, class_weight="balanced", random_state=42
        ),
        "Random Forest": RandomForestClassifier(
            n_estimators=300, max_depth=12, class_weight="balanced",
            random_state=42, n_jobs=-1,
        ),
        "K-Nearest Neighbors": KNeighborsClassifier(n_neighbors=9),
        "XGBoost": XGBClassifier(
            n_estimators=300, max_depth=5, learning_rate=0.08,
            subsample=0.9, colsample_bytree=0.9, eval_metric="logloss",
            scale_pos_weight=scale_pos_weight, random_state=42, n_jobs=-1,
        ),
    }


def evaluate_model(pipeline, X_test, y_test) -> dict:
    y_pred = pipeline.predict(X_test)
    y_proba = pipeline.predict_proba(X_test)[:, 1]

    return {
        "accuracy": accuracy_score(y_test, y_pred),
        "precision": precision_score(y_test, y_pred, zero_division=0),
        "recall": recall_score(y_test, y_pred, zero_division=0),
        "f1_score": f1_score(y_test, y_pred, zero_division=0),
        "confusion_matrix": confusion_matrix(y_test, y_pred).tolist(),
        "classification_report": classification_report(y_test, y_pred, output_dict=True),
        "y_proba": y_proba,
    }


def plot_confusion_matrix(name, cm, out_dir=EDA_DIR):
    os.makedirs(out_dir, exist_ok=True)
    plt.figure(figsize=(4, 4))
    sns.heatmap(np.array(cm), annot=True, fmt="d", cmap="Blues",
                xticklabels=["No Flood", "Flood"], yticklabels=["No Flood", "Flood"])
    plt.title(f"Confusion Matrix — {name}")
    plt.ylabel("Actual")
    plt.xlabel("Predicted")
    plt.tight_layout()
    safe_name = name.replace(" ", "_").lower()
    plt.savefig(os.path.join(out_dir, f"confusion_matrix_{safe_name}.png"), dpi=120)
    plt.close()


def plot_roc_curves(results: dict, y_test, out_dir=EDA_DIR):
    os.makedirs(out_dir, exist_ok=True)
    plt.figure(figsize=(6, 6))
    for name, metrics in results.items():
        fpr, tpr, _ = roc_curve(y_test, metrics["y_proba"])
        roc_auc = auc(fpr, tpr)
        plt.plot(fpr, tpr, label=f"{name} (AUC={roc_auc:.3f})")
    plt.plot([0, 1], [0, 1], linestyle="--", color="gray")
    plt.xlabel("False Positive Rate")
    plt.ylabel("True Positive Rate")
    plt.title("ROC Curves — Model Comparison")
    plt.legend(loc="lower right")
    plt.tight_layout()
    plt.savefig(os.path.join(out_dir, "roc_curves.png"), dpi=120)
    plt.close()


def plot_accuracy_comparison(results: dict, out_dir=EDA_DIR):
    os.makedirs(out_dir, exist_ok=True)
    names = list(results.keys())
    accs = [results[n]["accuracy"] for n in names]
    f1s = [results[n]["f1_score"] for n in names]

    x = np.arange(len(names))
    width = 0.35
    plt.figure(figsize=(8, 5))
    plt.bar(x - width / 2, accs, width, label="Accuracy", color="#1B4F72")
    plt.bar(x + width / 2, f1s, width, label="F1 Score", color="#5DADE2")
    plt.xticks(x, names, rotation=15)
    plt.ylim(0, 1)
    plt.title("Model Comparison — Accuracy vs F1 Score")
    plt.legend()
    plt.tight_layout()
    plt.savefig(os.path.join(out_dir, "accuracy_comparison.png"), dpi=120)
    plt.close()


def train_and_select_best():
    X_train, X_test, y_train, y_test = train_test_split_data()

    neg, pos = (y_train == 0).sum(), (y_train == 1).sum()
    scale_pos_weight = neg / pos

    candidates = build_candidates(scale_pos_weight)
    results = {}

    for name, clf in candidates.items():
        pipeline = Pipeline(steps=[
            ("preprocessor", build_preprocessor()),
            ("classifier", clf),
        ])
        pipeline.fit(X_train, y_train)
        metrics = evaluate_model(pipeline, X_test, y_test)
        metrics["pipeline_object"] = pipeline
        results[name] = metrics
        plot_confusion_matrix(name, metrics["confusion_matrix"])
        print(f"{name:22s} | Acc: {metrics['accuracy']:.4f} | Prec: {metrics['precision']:.4f} "
              f"| Rec: {metrics['recall']:.4f} | F1: {metrics['f1_score']:.4f}")

    plot_roc_curves(results, y_test)
    plot_accuracy_comparison(results)

    best_name = max(results, key=lambda n: results[n]["f1_score"])
    best_pipeline = results[best_name]["pipeline_object"]

    os.makedirs(SAVED_MODELS_DIR, exist_ok=True)
    joblib.dump(best_pipeline, MODEL_PATH)

    metadata = {
        "best_model": best_name,
        "numeric_features": NUMERIC_FEATURES,
        "categorical_features": CATEGORICAL_FEATURES,
        "metrics": {
            name: {k: v for k, v in m.items()
                   if k not in ("pipeline_object", "y_proba", "classification_report")}
            for name, m in results.items()
        },
    }
    with open(METADATA_PATH, "w") as f:
        json.dump(metadata, f, indent=2)

    print(f"\nBest model selected: {best_name} (F1={results[best_name]['f1_score']:.4f})")
    print(f"Saved: {MODEL_PATH}, {METADATA_PATH}")

    return results, best_name


if __name__ == "__main__":
    train_and_select_best()
