"""Create compact, real OULAD summaries for the standalone design prototype."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd


HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent / "data"
FEATURES = [
    "total_vle_clicks",
    "active_days",
    "assessment_submission_rate",
    "avg_assessment_score",
    "late_submission_ratio",
]


def clean(value):
    if pd.isna(value):
        return None
    if isinstance(value, (np.integer, int)):
        return int(value)
    if isinstance(value, (np.floating, float)):
        return float(value)
    return str(value)


def main() -> None:
    assignments = pd.read_csv(
        SOURCE / "student_cluster_assignments.csv",
        dtype={"id_student": "string", "code_module": "string", "code_presentation": "string"},
    )
    profiles = pd.read_csv(SOURCE / "model_profiles.csv")
    metrics = pd.read_csv(SOURCE / "model_metrics.csv")
    experiments = pd.read_csv(SOURCE / "experiment_results.csv")
    payload = {"modules": {}, "models": {}, "kResults": []}

    for module, group in assignments.loc[assignments["model_set"] == "A"].groupby("code_module"):
        payload["modules"][str(module)] = sorted(group["code_presentation"].unique().tolist())

    candidates = experiments.loc[experiments["config"] == "D_compact"].sort_values("k")
    payload["kResults"] = [
        {"k": int(row.k), "silhouette": float(row.silhouette), "davies": float(row.davies_bouldin)}
        for row in candidates.itertuples()
    ]

    for model in ("A", "B"):
        rows = assignments.loc[assignments["model_set"] == model].copy().reset_index(drop=True)
        model_profiles = profiles.loc[profiles["model_set"] == model].sort_values("cluster")
        metric = metrics.loc[metrics["model_set"] == model].iloc[0]
        scaled = rows[FEATURES].astype(float).copy()
        scaled = scaled.fillna(scaled.median())
        scaled[["total_vle_clicks", "active_days"]] = np.log1p(
            scaled[["total_vle_clicks", "active_days"]]
        )
        scaled = (scaled - scaled.mean()) / scaled.std(ddof=0).replace(0, 1)
        for feature in FEATURES:
            rows[f"z_{feature}"] = scaled[feature]

        def aggregate(cohort: pd.DataFrame) -> list[dict]:
            groups = cohort.groupby("cluster")
            result = []
            for profile in model_profiles.itertuples():
                cluster = int(profile.cluster)
                subset = groups.get_group(cluster) if cluster in groups.indices else cohort.iloc[0:0]
                item = {
                    "cluster": cluster,
                    "name": profile.cluster_name,
                    "count": len(subset),
                    "share": len(subset) / len(cohort) * 100 if len(cohort) else 0,
                    "scored": int(subset["avg_assessment_score"].count()),
                    "timed": int(subset["late_submission_ratio"].count()),
                    "means": {feature: clean(subset[feature].mean()) for feature in FEATURES},
                    "z": {feature: clean(subset[f"z_{feature}"].mean()) for feature in FEATURES},
                }
                result.append(item)
            return result

        cohorts = {"All|All": aggregate(rows)}
        for module, module_rows in rows.groupby("code_module"):
            cohorts[f"{module}|All"] = aggregate(module_rows)
            for presentation, presentation_rows in module_rows.groupby("code_presentation"):
                cohorts[f"{module}|{presentation}"] = aggregate(presentation_rows)

        samples = rows.groupby(["code_module", "code_presentation", "cluster"], sort=True).head(3)
        learners = []
        for row in samples.itertuples():
            learners.append(
                {
                    "id": str(row.id_student),
                    "module": str(row.code_module),
                    "presentation": str(row.code_presentation),
                    "cluster": int(row.cluster),
                    "clicks": clean(row.total_vle_clicks),
                    "days": clean(row.active_days),
                    "submission": clean(row.assessment_submission_rate),
                    "score": clean(row.avg_assessment_score),
                    "late": clean(row.late_submission_ratio),
                }
            )

        payload["models"][model] = {
            "k": int(metric["k"]),
            "silhouette": float(metric["silhouette"]),
            "davies": float(metric["davies_bouldin"]),
            "seedAri": float(metric["seed_ari"]),
            "subsampleAri": float(metric["subsample_ari"]),
            "minShare": float(metric["min_share"]),
            "cohorts": cohorts,
            "learners": learners,
        }

    output = HERE / "data.js"
    output.write_text("window.PROTOTYPE_DATA = " + json.dumps(payload, separators=(",", ":")) + ";\n", encoding="utf-8")
    print(f"Wrote {output.name} ({output.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
