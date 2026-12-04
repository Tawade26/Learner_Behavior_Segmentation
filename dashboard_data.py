"""Validated, model-specific views over the saved OULAD experiment outputs."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd


DATA_DIR = Path(__file__).resolve().parent / "data"
MODELS = ("A", "B")
FEATURES = (
    "total_vle_clicks",
    "active_days",
    "assessment_submission_rate",
    "avg_assessment_score",
    "late_submission_ratio",
)
FEATURE_LABELS = {
    "total_vle_clicks": "VLE clicks",
    "active_days": "Active days",
    "assessment_submission_rate": "Submission rate",
    "avg_assessment_score": "Average assessment score",
    "late_submission_ratio": "Late submission ratio",
}


@dataclass(frozen=True)
class DashboardData:
    assignments: pd.DataFrame
    profiles: pd.DataFrame
    metrics: pd.DataFrame
    experiments: pd.DataFrame
    ranking: pd.DataFrame


def load_dashboard_data(data_dir: Path = DATA_DIR) -> DashboardData:
    """Load and check the packaged outputs before the UI uses them."""
    assignments = pd.read_csv(
        data_dir / "student_cluster_assignments.csv",
        dtype={
            "model_set": "string",
            "code_module": "string",
            "code_presentation": "string",
            "id_student": "string",
        },
    )
    profiles = pd.read_csv(data_dir / "model_profiles.csv")
    metrics = pd.read_csv(data_dir / "model_metrics.csv")
    experiments = pd.read_csv(data_dir / "experiment_results.csv")
    ranking = pd.read_csv(data_dir / "ranking.csv")

    required = {
        "model_set", "code_module", "code_presentation", "id_student",
        "cluster", "cluster_name", *FEATURES,
    }
    missing = required.difference(assignments.columns)
    if missing:
        raise ValueError(f"Assignment file is missing columns: {sorted(missing)}")
    if set(assignments["model_set"].dropna()) != set(MODELS):
        raise ValueError("Assignment file must contain Models A and B.")
    if set(metrics["model_set"].dropna()) != set(MODELS):
        raise ValueError("Metrics file must contain Models A and B.")
    if set(profiles["model_set"].dropna()) != set(MODELS):
        raise ValueError("Profiles file must contain Models A and B.")

    keys = ["model_set", "code_module", "code_presentation", "id_student"]
    if assignments[keys].isna().any().any():
        raise ValueError("Assignment identifiers cannot be missing.")
    if assignments.duplicated(keys).any():
        raise ValueError("Assignment file has duplicate learner records within a model.")

    for model in MODELS:
        rows = assignments.loc[assignments["model_set"] == model]
        profile_rows = profiles.loc[profiles["model_set"] == model]
        metric = metrics.loc[metrics["model_set"] == model]
        if len(metric) != 1 or len(profile_rows) != int(metric.iloc[0]["k"]):
            raise ValueError(f"Model {model} has inconsistent metrics or profiles.")
        if set(rows["cluster"]) != set(profile_rows["cluster"]):
            raise ValueError(f"Model {model} has inconsistent cluster identifiers.")
        counts = rows.groupby("cluster").size()
        expected = profile_rows.set_index("cluster")["students"].astype(int)
        if not counts.eq(expected.reindex(counts.index)).all():
            raise ValueError(f"Model {model} profile counts do not match assignments.")
        if rows["cluster_name"].isna().any():
            raise ValueError(f"Model {model} has unnamed clusters.")

    a_keys = set(map(tuple, assignments.loc[assignments["model_set"] == "A", keys[1:]].itertuples(index=False, name=None)))
    b_keys = set(map(tuple, assignments.loc[assignments["model_set"] == "B", keys[1:]].itertuples(index=False, name=None)))
    if a_keys != b_keys:
        raise ValueError("Models A and B must cover the same learner records.")

    return DashboardData(assignments, profiles, metrics, experiments, ranking)


def model_records(data: DashboardData, model: str) -> pd.DataFrame:
    if model not in MODELS:
        raise ValueError(f"Unknown model: {model}")
    return data.assignments.loc[data.assignments["model_set"] == model]


def filter_records(
    rows: pd.DataFrame,
    module: str = "All",
    presentation: str = "All",
    cluster: int | None = None,
    student_query: str = "",
) -> pd.DataFrame:
    mask = pd.Series(True, index=rows.index)
    if module != "All":
        mask &= rows["code_module"].eq(module)
    if presentation != "All":
        mask &= rows["code_presentation"].eq(presentation)
    if cluster is not None:
        mask &= rows["cluster"].eq(cluster)
    if student_query.strip():
        mask &= rows["id_student"].str.contains(student_query.strip(), regex=False, na=False)
    return rows.loc[mask]


def cluster_summary(rows: pd.DataFrame, profiles: pd.DataFrame) -> pd.DataFrame:
    """Summarize the current cohort, retaining zero-count clusters."""
    base = profiles[["cluster", "cluster_name"]].sort_values("cluster").copy()
    total = len(rows)
    grouped = rows.groupby("cluster")
    counts = grouped.size().rename("records")
    means = grouped[list(FEATURES)].mean()
    scored = grouped["avg_assessment_score"].count().rename("scored_records")
    timed = grouped["late_submission_ratio"].count().rename("timed_records")
    result = (
        base.join(counts, on="cluster")
        .join(means, on="cluster")
        .join(scored, on="cluster")
        .join(timed, on="cluster")
    )
    result["records"] = result["records"].fillna(0).astype(int)
    result["scored_records"] = result["scored_records"].fillna(0).astype(int)
    result["timed_records"] = result["timed_records"].fillna(0).astype(int)
    result["percent"] = result["records"].div(total).mul(100) if total else 0.0
    return result


def standardized_profiles(all_rows: pd.DataFrame, cohort_rows: pd.DataFrame) -> pd.DataFrame:
    """Use the full OULAD model's preprocessing baseline for a filtered cohort."""
    matrix = all_rows[list(FEATURES)].astype(float).copy()
    matrix = matrix.fillna(matrix.median())
    for column in ("total_vle_clicks", "active_days"):
        matrix[column] = np.log1p(matrix[column])
    standard_deviation = matrix.std(ddof=0).replace(0, 1)
    standardized = (matrix - matrix.mean()) / standard_deviation
    selected = standardized.loc[cohort_rows.index]
    return selected.groupby(cohort_rows["cluster"]).mean().reindex(
        sorted(all_rows["cluster"].unique())
    )


def model_profile(data: DashboardData, model: str) -> pd.DataFrame:
    return data.profiles.loc[data.profiles["model_set"] == model].sort_values("cluster")


def model_metric(data: DashboardData, model: str) -> pd.Series:
    return data.metrics.loc[data.metrics["model_set"] == model].iloc[0]
