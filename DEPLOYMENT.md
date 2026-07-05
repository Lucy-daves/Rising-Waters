# Deployment Guide

## Pre-deployment checklist
1. Train the model and seed the database locally first:
   ```bash
   python -m ml.train_model
   python seed_models.py
   ```
2. Commit `ml/saved_models/model.pkl` and `metadata.json` — the
   deployed app loads these directly; it does not retrain on boot.
3. Set a real `SECRET_KEY` (never reuse the dev default in production).
4. Push to GitHub.

## Option A — Render (simplest, recommended fallback)
1. Create a new **Web Service** on Render, connect your GitHub repo.
2. Build command: `pip install -r requirements.txt`
3. Start command: `gunicorn app:app --bind 0.0.0.0:$PORT`
4. Add environment variables in the Render dashboard:
   - `FLASK_ENV=production`
   - `SECRET_KEY=<generate a long random string>`
   - `DATABASE_URL` — Render's free Postgres add-on provides this automatically;
     otherwise SQLite persists in the container's ephemeral disk (fine for a
     capstone demo, not for real production).
5. Deploy. Render auto-redeploys on every push to your default branch.

## Option B — IBM Cloud (Cloud Foundry)
1. Install the IBM Cloud CLI and log in:
   ```bash
   ibmcloud login
   ibmcloud target --cf
   ```
2. Create a `manifest.yml` in the project root:
   ```yaml
   applications:
     - name: rising-waters
       memory: 512M
       instances: 1
       buildpacks:
         - python_buildpack
       command: gunicorn app:app --bind 0.0.0.0:$PORT
       env:
         FLASK_ENV: production
         SECRET_KEY: <generate a long random string>
   ```
3. (Optional but recommended) Provision a managed database:
   ```bash
   ibmcloud cf create-service databases-for-postgresql standard rising-waters-db
   ibmcloud cf bind-service rising-waters rising-waters-db
   ```
   Then read `VCAP_SERVICES` in `config.py` to build `DATABASE_URL` — IBM
   Cloud injects credentials there rather than as a plain `DATABASE_URL`
   env var like Render does.
4. Deploy:
   ```bash
   ibmcloud cf push
   ```
5. If IBM Cloud deployment becomes difficult (buildpack issues, quota
   limits, etc.), Render (Option A) is a fully equivalent fallback — same
   `Procfile` and `requirements.txt` work unmodified.

## Post-deployment
- Visit `/register` to create the first account, then manually promote it
  to admin via a one-off DB update (or a small `flask` CLI command you add
  later) since there's no public "become admin" endpoint by design.
- Confirm `/admin` shows the 4 trained models and their metrics.
