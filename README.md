# Learner Behavior Analytics Dashboard

A five-page Streamlit dashboard for the saved OULAD K-Means experiments. It uses a fixed historical dataset. There is no dataset upload, live VLE connection, model training at page load, or automated intervention feature.

## Run

From this folder in PowerShell:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

If `.venv` is absent, create it first with `python -m venv .venv`. The dashboard uses relative paths and can be launched from any working directory as long as `app.py` and the packaged `data` folder remain together.

## Pages

1. **Overview:** current cohort size, cluster distribution, and short profile summaries.
2. **Cluster profiles:** selected cluster details, original-scale feature comparison, standardized heatmap, and exact values.
3. **Learners:** module, presentation, profile, and ID filters; a paged record table and details for one record.
4. **Experiments:** Model A/B switch, model metrics, cluster sizes, heatmap, and candidate K silhouette scores.
5. **About the data:** record and feature definitions, preprocessing, and interpretation limits.

## UI design prototype

The Streamlit app now uses the prototype's dark sidebar, light dashboard canvas, teal accents, cards, and page layouts. Its shared styling lives in `styles.css`. Open `prototype/index.html` to review the standalone, clickable design reference; see `prototype/README.md` for details.

Model A is the four-cluster default. Model B has three clusters. The selector is on **Experiments** and remains active across pages for the current session. A new session begins with Model A. Both models use the compact feature set: total VLE clicks, active days, assessment submission rate, average assessment score, and late submission ratio.

Module and presentation filters change only the records displayed. They do not retrain K-Means. A learner record means one student in one module presentation, so a student ID can occur more than once.

## Packaged results

The `data` folder contains copies of these saved outputs from the earlier experiments:

- `student_cluster_assignments.csv`, `model_profiles.csv`, `model_metrics.csv`, `set_a_heatmap.png`, and `set_b_heatmap.png` from `../finalll_present/kmeans_stage2_simple/dashboard_models/`.
- `experiment_results.csv` and `ranking.csv` from `../experiment/kmeans_stage2_simple/`.

The charts use the CSV values directly. The included PNG heatmaps are retained as source artifacts; the dashboard renders a live heatmap from the saved learner features so module and presentation filters remain consistent.

The saved metrics are global experiment results. Do not read them as scores recalculated for a filtered cohort. Score and lateness averages exclude records without those values; the dashboard shows the number of records contributing to each average.

## Current scope decisions

This implementation follows the later simple dashboard proposal and the five-page wireframe. The separate seven-cluster presentation experiment is not one of the selectable models. PCA and SUS evaluation are not included in this dashboard version.
