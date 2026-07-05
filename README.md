# Rising Waters: A Machine Learning Approach to Flood Prediction

## Phase 1 — Architecture, Folder Structure & Database Design

This phase establishes the skeleton the rest of the project builds on:
a runnable Flask app factory, a fully verified SQLAlchemy schema, and the
directory layout every later phase will populate.

---

## 1. System Architecture

Five layers, matching the architecture diagram:

| Layer | Responsibility | Tech |
|---|---|---|
| **User Layer** | Browser access | HTML/CSS/JS via any modern browser |
| **Presentation Layer** | Dashboard, input form, results, history | Jinja2 templates + Bootstrap 5 |
| **Application Layer** | Routing, validation, orchestration | Flask blueprints |
| **Machine Learning Layer** | Trained model pipeline (preprocessing + classifier) inference | scikit-learn / XGBoost + joblib |
| **Data Layer** | Persistence | SQLite (dev) → Postgres-compatible (prod), via SQLAlchemy ORM |

Deployment layer: Local → Git push → GitHub → IBM Cloud (or Render fallback) → live app.

## 2. Folder Structure

```
rising-waters/
├── app.py                     # Application factory, extension init, blueprint registration
├── config.py                  # Environment-based configuration (dev/test/prod)
├── requirements.txt
├── README.md
├── .env.example
├── database/
│   ├── __init__.py            # Shared db + login_manager instances
│   └── models/
│       ├── __init__.py        # Registers all models on metadata
│       ├── user.py            # Users table + password hashing + Flask-Login
│       ├── flood_input.py     # FloodInputData table
│       ├── ml_model.py        # ML_Model table
│       └── prediction_result.py  # Prediction_Result table
├── routes/                    # Blueprints — added in Phase 4/5
├── services/                  # Business logic layer — added in Phase 4
├── ml/
│   ├── dataset/                # flood_dataset.csv (real dataset) — Phase 2
│   ├── saved_models/           # model.pkl (full pipeline), metadata.json — Phase 3
│   ├── preprocessing.py         # Phase 2
│   ├── train_model.py           # Phase 3
│   └── predict.py               # Phase 3
├── templates/                  # Jinja2 templates — Phase 6
└── static/
    ├── css/ ├── js/ └── images/  # Phase 6
```

## 3. Database Design

Implements the ER diagram exactly, with one deliberate normalization
decision explained below.

### Tables

**Users**
| Column | Type | Notes |
|---|---|---|
| UserID | INTEGER PK | autoincrement |
| Name | VARCHAR(120) | |
| Email | VARCHAR(150) | unique, indexed |
| Password | VARCHAR(255) | PBKDF2-SHA256 hash, never plaintext |
| Role | ENUM(admin, user) | |

**FloodInputData**

Location/environmental features used by the ML pipeline. Real dataset:
`ml/dataset/flood_dataset.csv` (25,000 rows, Sri Lanka location data).
`flood_risk_score` and `inundation_area_sqm` from the raw CSV are
deliberately excluded as model inputs — they're derived from the outcome
itself and would leak the target.

| Column | Type | Notes |
|---|---|---|
| InputID | INTEGER PK | |
| UserID | INTEGER FK → Users | CASCADE delete |
| ElevationM | FLOAT | |
| DistanceToRiverM | FLOAT | |
| PopulationDensityPerKm2 | FLOAT | |
| BuiltUpPercent | FLOAT | |
| Rainfall7dMm | FLOAT | |
| MonthlyRainfallMm | FLOAT | |
| DrainageIndex | FLOAT | 0 (poor) – 1 (excellent) |
| Ndvi | FLOAT | vegetation index, -1 to 1 |
| Ndwi | FLOAT | water index, -1 to 1 |
| HistoricalFloodCount | INTEGER | |
| InfrastructureScore | FLOAT | |
| NearestHospitalKm | FLOAT | |
| NearestEvacKm | FLOAT | |
| Landcover | VARCHAR(40) | Wetland / Agriculture / Forest / Urban / Plantation / Bare Soil / Scrub |
| SoilType | VARCHAR(40) | Loamy / Clay / Silty / Sandy / Peaty |
| WaterSupply | VARCHAR(40) | Municipal / Well / Surface water / Rainwater harvesting / Tube-well |
| Electricity | VARCHAR(40) | Grid / Mixed / Off-grid (solar) / Unknown |
| RoadQuality | VARCHAR(40) | Good (paved) / Fair / Poor (unpaved) / No road access |
| UrbanRural | VARCHAR(20) | Urban / Rural |
| WaterPresenceFlag | VARCHAR(20) | Likely / Unlikely |

**ML_Model**
| Column | Type | Notes |
|---|---|---|
| ModelID | INTEGER PK | |
| ModelName | VARCHAR(120) | |
| AlgorithmType | VARCHAR(60) | Decision Tree / Random Forest / KNN / XGBoost |
| Accuracy | FLOAT | |
| Precision / Recall / F1Score | FLOAT | extended beyond the diagram to support the required model-comparison dashboard |
| ModelFile | VARCHAR(255) | path to the serialized .pkl |
| IsActive | BOOLEAN | exactly one row is the "live" model |

**Prediction_Result**
| Column | Type | Notes |
|---|---|---|
| PredictionID | INTEGER PK | |
| InputID | INTEGER FK → FloodInputData | unique (1:1 — one prediction per submission) |
| ModelID | INTEGER FK → ML_Model | |
| FloodResult | BOOLEAN | |
| FloodProbability | FLOAT | |
| PredictionDate | DATETIME | |

### Relationships

```
Users (1) ───< (N) FloodInputData (1) ───(1) Prediction_Result (N) >─── (1) ML_Model
```

**Normalization note:** the source ER diagram also draws a direct
`Users → Prediction_Result` edge. That edge is redundant once
`FloodInputData.UserID` exists, since a `Prediction_Result` already reaches
its owning user in one hop through `FloodInputData`. Storing `UserID` a
second time on `Prediction_Result` would risk the two values drifting out
of sync. The implementation exposes `PredictionResult.user` as a Python
property that walks the existing relationship, so every requirement in
the spec ("user who generated it," in prediction history) is satisfied
without denormalizing the schema. This is noted here rather than silently
diverging from the diagram.

## 4. Execution Flow (implemented incrementally)

```
Register → Login → Dashboard → Enter location/environmental parameters
   → Flask validates → Pipeline (impute/scale/encode) transforms values
   → Load model.pkl → Predict
   → Store FloodInputData + PredictionResult → Show result → Appears in History
```

## 5. Verification performed in this phase

Ran an end-to-end smoke test against a real SQLite database:
- Created all 4 tables from the ORM models
- Registered a user, hashed + verified their password
- Inserted an ML_Model row
- Inserted a FloodInputData row linked to the user
- Inserted a PredictionResult linked to both FloodInputData and ML_Model
- Confirmed `PredictionResult.user` correctly resolves through the relationship chain

All checks passed. The app currently boots (`python app.py`) and serves a
placeholder homepage until Phase 4 registers the real blueprints.

## 6. Setup (works today)

```bash
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
python app.py
```

---

**Next: Phase 2 — Dataset analysis + preprocessing** (EDA, missing value
handling, outlier removal, feature scaling, train/test split, and the
visualizations: heatmap, boxplots, histograms, distribution plots,
correlation matrix).
