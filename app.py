"""Five-page OULAD learner behavior dashboard."""

from __future__ import annotations

import math

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from dashboard_data import (
    FEATURES,
    FEATURE_LABELS,
    MODELS,
    cluster_summary,
    filter_records,
    load_dashboard_data,
    model_metric,
    model_profile,
    model_records,
    standardized_profiles,
)


st.set_page_config(
    page_title="Learner Behavior Analytics",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
      .block-container { padding-top: 1.7rem; padding-bottom: 3rem; max-width: 1320px; }
      [data-testid="stSidebar"] { border-right: 1px solid #e7ecf1; }
      .app-eyebrow { color: #317e93; font-size: .77rem; font-weight: 700;
        letter-spacing: .09em; text-transform: uppercase; margin-bottom: .2rem; }
      .app-subtitle { color: #5a6875; margin-top: -.45rem; margin-bottom: 1rem; }
      .active-model { display: inline-block; padding: .3rem .7rem; border-radius: 100px;
        background: #e7f3f5; color: #175d6e; font-size: .82rem; font-weight: 700; }
      .section-note { color: #5a6875; font-size: .9rem; }
      div[data-testid="stMetric"] { background: #f8fafb; border: 1px solid #e7ecf1;
        border-radius: 12px; padding: .8rem 1rem; }
      div[data-testid="stMetricLabel"] { color: #526171; }
    </style>
    """,
    unsafe_allow_html=True,
)

PAGE_NAMES = ["Overview", "Cluster profiles", "Learners", "Experiments", "About the data"]
COLORS = ["#2a7183", "#d18a39", "#7762a5", "#63a27a"]
DESCRIPTIONS = {
    "A": {
        0: "Very little recorded VLE activity and few submitted assessments.",
        1: "High VLE activity and assessment participation, with most submissions on time.",
        2: "Regular VLE activity and assessment participation, with a higher share of late submissions.",
        3: "Lower assessment completion and a higher share of late submissions.",
    },
    "B": {
        0: "Very little recorded VLE activity and few submitted assessments.",
        1: "High VLE activity and assessment participation; this broader group includes different timing patterns.",
        2: "Moderate activity and a higher share of late submissions.",
    },
}


@st.cache_data(show_spinner="Loading OULAD experiment results…")
def get_data():
    return load_dashboard_data()


def page_header(title: str, subtitle: str, model: str) -> None:
    st.markdown('<div class="app-eyebrow">OULAD · learner behavior analytics</div>', unsafe_allow_html=True)
    st.title(title)
    st.markdown(f'<div class="app-subtitle">{subtitle}</div>', unsafe_allow_html=True)
    st.markdown(f'<span class="active-model">Active: Model {model}</span>', unsafe_allow_html=True)
    st.write("")


def cohort_controls(all_rows: pd.DataFrame, key: str) -> pd.DataFrame:
    """Filter a page's view without changing its trained model assignments."""
    module_options = ["All", *sorted(all_rows["code_module"].unique())]
    left, middle, right = st.columns([1, 1, 1.2])
    module = left.selectbox("Module", module_options, key=f"{key}_module")
    relevant = all_rows if module == "All" else all_rows.loc[all_rows["code_module"] == module]
    presentation_options = ["All", *sorted(relevant["code_presentation"].unique())]
    presentation_key = f"{key}_presentation"
    if st.session_state.get(presentation_key, "All") not in presentation_options:
        st.session_state[presentation_key] = "All"
    presentation = middle.selectbox("Presentation", presentation_options, key=presentation_key)
    rows = filter_records(all_rows, module, presentation)
    right.metric("Records in view", f"{len(rows):,}")
    st.caption("Filters change the displayed cohort. Each record keeps its saved model assignment.")
    return rows


def distribution_chart(summary: pd.DataFrame, title: str = "Cluster distribution") -> go.Figure:
    colors = [COLORS[int(cluster) % len(COLORS)] for cluster in summary["cluster"]]
    fig = go.Figure(
        go.Bar(
            x=summary["records"],
            y=summary["cluster_name"],
            orientation="h",
            marker_color=colors,
            text=[f"{value:.1f}%" for value in summary["percent"]],
            textposition="outside",
            customdata=summary["percent"],
            hovertemplate="%{y}<br>%{x:,} records (%{customdata:.1f}%)<extra></extra>",
        )
    )
    max_records = max(int(summary["records"].max()), 1)
    fig.update_layout(
        title=title,
        height=max(290, 105 + 58 * len(summary)),
        margin=dict(l=15, r=65, t=55, b=40),
        plot_bgcolor="white",
        paper_bgcolor="white",
        font=dict(color="#25313d"),
        xaxis=dict(title="Learner records", range=[0, max_records * 1.23], gridcolor="#e7ecf1"),
        yaxis=dict(title=None, autorange="reversed", automargin=True),
        showlegend=False,
    )
    return fig


def comparison_chart(summary: pd.DataFrame, feature: str) -> go.Figure:
    values = summary[feature].copy()
    is_ratio = feature in ("assessment_submission_rate", "late_submission_ratio")
    if is_ratio:
        values = values.mul(100)
    units = "%" if is_ratio else ("days" if feature == "active_days" else "")
    fig = go.Figure(
        go.Bar(
            x=summary["cluster_name"],
            y=values,
            marker_color=[COLORS[int(c) % len(COLORS)] for c in summary["cluster"]],
            customdata=summary["records"],
            hovertemplate="%{x}<br>%{y:,.1f} " + units + "<br>%{customdata:,} records<extra></extra>",
        )
    )
    fig.update_layout(
        title=f"Average {FEATURE_LABELS[feature].lower()} by cluster",
        height=400,
        margin=dict(l=10, r=20, t=55, b=95),
        plot_bgcolor="white",
        paper_bgcolor="white",
        font=dict(color="#25313d"),
        xaxis=dict(title=None, tickangle=-22, automargin=True),
        yaxis=dict(title=f"{FEATURE_LABELS[feature]} {units}".strip(), gridcolor="#e7ecf1"),
        showlegend=False,
    )
    return fig


def heatmap_chart(zscores: pd.DataFrame, profiles: pd.DataFrame) -> go.Figure:
    values = zscores.reindex(profiles["cluster"].tolist())
    fig = go.Figure(
        go.Heatmap(
            z=values.to_numpy(),
            x=[FEATURE_LABELS[name] for name in FEATURES],
            y=profiles["cluster_name"].tolist(),
            zmin=-2,
            zmax=2,
            zmid=0,
            colorscale="RdBu",
            colorbar=dict(title="Z-score"),
            hovertemplate="%{y}<br>%{x}: %{z:.2f}<extra></extra>",
        )
    )
    fig.update_layout(
        title="Behavior profile relative to all OULAD records",
        height=max(350, 180 + len(profiles) * 55),
        margin=dict(l=10, r=10, t=55, b=105),
        paper_bgcolor="white",
        font=dict(color="#25313d"),
        xaxis=dict(tickangle=-35, automargin=True),
        yaxis=dict(autorange="reversed", automargin=True),
    )
    return fig


def summary_table(summary: pd.DataFrame) -> pd.DataFrame:
    result = summary[["cluster_name", "records", "percent", *FEATURES, "scored_records", "timed_records"]].copy()
    for column in ("assessment_submission_rate", "late_submission_ratio"):
        result[column] = result[column].mul(100)
    result = result.rename(
        columns={
            "cluster_name": "Profile",
            "records": "Records",
            "percent": "Share (%)",
            "total_vle_clicks": "Avg. clicks",
            "active_days": "Avg. active days",
            "assessment_submission_rate": "Avg. submission rate (%)",
            "avg_assessment_score": "Avg. score*",
            "late_submission_ratio": "Avg. late ratio (%)",
            "scored_records": "Records with scores",
            "timed_records": "Records with timing",
        }
    )
    return result.round(1)


def overview(data, model: str) -> None:
    page_header("Overview", "A clear view of the learner behavior groups in OULAD.", model)
    all_rows = model_records(data, model)
    rows = cohort_controls(all_rows, "overview")
    if rows.empty:
        st.info("No records match these filters. Choose All or another cohort.")
        return
    profiles = model_profile(data, model)
    summary = cluster_summary(rows, profiles)

    first, second, third = st.columns(3)
    first.metric("Learner records", f"{len(rows):,}")
    second.metric("Behavior profiles", len(profiles))
    third.metric("Module presentations", rows[["code_module", "code_presentation"]].drop_duplicates().shape[0])

    st.plotly_chart(distribution_chart(summary), width="stretch")
    st.subheader("Group summaries")
    for _, group in summary.iterrows():
        with st.container(border=True):
            left, right = st.columns([3, 1])
            left.markdown(f"**{group['cluster_name']}**")
            left.write(DESCRIPTIONS[model][int(group["cluster"])])
            right.metric("Records", f"{int(group['records']):,}", f"{group['percent']:.1f}% of view", delta_color="off")
    st.caption("Profiles describe observed activity and submissions. They do not measure ability or motivation.")


def cluster_profiles_page(data, model: str) -> None:
    page_header("Cluster profiles", "See how the behavior groups differ in their original feature values.", model)
    all_rows = model_records(data, model)
    rows = cohort_controls(all_rows, "profiles")
    if rows.empty:
        st.info("No records match these filters. Choose All or another cohort.")
        return
    profiles = model_profile(data, model)
    summary = cluster_summary(rows, profiles)
    cluster_ids = profiles["cluster"].astype(int).tolist()
    names = profiles.set_index("cluster")["cluster_name"].to_dict()
    selected = st.selectbox("Focus on a profile", cluster_ids, format_func=lambda c: names[c])
    focused = summary.loc[summary["cluster"] == selected].iloc[0]

    with st.container(border=True):
        st.subheader(focused["cluster_name"])
        st.write(DESCRIPTIONS[model][selected])
        one, two, three, four = st.columns(4)
        one.metric("Records in view", f"{int(focused['records']):,}")
        two.metric("Share of view", f"{focused['percent']:.1f}%")
        three.metric("Average active days", f"{focused['active_days']:.1f}" if pd.notna(focused["active_days"]) else "—")
        four.metric("Average submission rate", f"{focused['assessment_submission_rate'] * 100:.1f}%" if pd.notna(focused["assessment_submission_rate"]) else "—")

    feature = st.selectbox("Compare clusters by feature", FEATURES, format_func=lambda c: FEATURE_LABELS[c])
    st.plotly_chart(comparison_chart(summary, feature), width="stretch")
    if feature == "avg_assessment_score":
        st.caption("Average score uses records with a recorded assessment score. The count appears in the table below.")
    if feature == "late_submission_ratio":
        st.caption("Average late ratio uses records with submission timing. The count appears in the table below.")

    zscores = standardized_profiles(all_rows, rows)
    st.plotly_chart(heatmap_chart(zscores, profiles), width="stretch")
    st.caption("Z-scores compare each group with the full OULAD model population, even when the view is filtered.")
    st.subheader("Exact profile values")
    st.dataframe(summary_table(summary), hide_index=True, width="stretch")
    st.caption("Score and lateness averages exclude records without those values; check their record counts before comparing groups.")


def learners_page(data, model: str) -> None:
    page_header("Learner records", "Find a student-module-presentation record and inspect its saved profile.", model)
    all_rows = model_records(data, model)
    rows = cohort_controls(all_rows, "learners")
    profiles = model_profile(data, model)
    names = profiles.set_index("cluster")["cluster_name"].to_dict()
    left, right = st.columns([1, 2])
    cluster_options = [None, *profiles["cluster"].astype(int).tolist()]
    selected_cluster = left.selectbox(
        "Profile",
        cluster_options,
        format_func=lambda c: "All" if c is None else names[c],
        key="learner_cluster",
    )
    student_query = right.text_input("Student ID contains", key="learner_query", placeholder="Enter an anonymized ID")
    rows = filter_records(rows, cluster=selected_cluster, student_query=student_query)
    st.caption(f"{len(rows):,} matching records. Student IDs are the anonymized identifiers in OULAD.")
    if rows.empty:
        st.info("No learner records match these filters.")
        return

    sort_options = {
        "Student ID": "id_student",
        "Module": "code_module",
        "Presentation": "code_presentation",
        "Profile": "cluster_name",
        "VLE clicks": "total_vle_clicks",
        "Active days": "active_days",
    }
    sort_col, ascending_col, size_col, page_col = st.columns([1.5, .8, .8, .7])
    sort_label = sort_col.selectbox("Sort by", list(sort_options), key="learner_sort")
    ascending = ascending_col.checkbox("Ascending", value=True, key="learner_ascending")
    page_size = size_col.selectbox("Rows per page", [25, 50, 100], key="learner_size")
    number_of_pages = max(1, math.ceil(len(rows) / page_size))
    if st.session_state.get("learner_page", 1) > number_of_pages:
        st.session_state["learner_page"] = 1
    page = page_col.number_input("Page", min_value=1, max_value=number_of_pages, step=1, key="learner_page")
    ordered = rows.sort_values(sort_options[sort_label], ascending=ascending, kind="stable")
    shown = ordered.iloc[(page - 1) * page_size : page * page_size].copy()
    display = shown[
        ["id_student", "code_module", "code_presentation", "cluster_name", *FEATURES]
    ].rename(
        columns={
            "id_student": "Student ID",
            "code_module": "Module",
            "code_presentation": "Presentation",
            "cluster_name": "Profile",
            "total_vle_clicks": "VLE clicks",
            "active_days": "Active days",
            "assessment_submission_rate": "Submission rate (%)",
            "avg_assessment_score": "Avg. score",
            "late_submission_ratio": "Late ratio (%)",
        }
    )
    display["Submission rate (%)"] = display["Submission rate (%)"].mul(100).round(1)
    display["Late ratio (%)"] = display["Late ratio (%)"].mul(100).round(1)
    st.dataframe(display, hide_index=True, width="stretch")
    st.caption(f"Page {page} of {number_of_pages}. Blank score or timing values mean no value was recorded.")

    record_options = shown.index.tolist()
    selected_index = st.selectbox(
        "Inspect a record on this page",
        record_options,
        format_func=lambda i: (
            f"{shown.loc[i, 'id_student']} · {shown.loc[i, 'code_module']} "
            f"{shown.loc[i, 'code_presentation']} · {shown.loc[i, 'cluster_name']}"
        ),
    )
    record = shown.loc[selected_index]
    with st.container(border=True):
        st.subheader(f"Student {record['id_student']} · {record['code_module']} {record['code_presentation']}")
        st.write(f"**Model {model} profile:** {record['cluster_name']}")
        st.write(DESCRIPTIONS[model][int(record["cluster"])])
        one, two, three = st.columns(3)
        one.metric("VLE clicks", f"{record['total_vle_clicks']:,.0f}")
        two.metric("Active days", f"{record['active_days']:,.0f}")
        three.metric("Submission rate", f"{record['assessment_submission_rate'] * 100:.1f}%")
        four, five = st.columns(2)
        score = record["avg_assessment_score"]
        late = record["late_submission_ratio"]
        four.metric("Average assessment score", f"{score:.1f}" if pd.notna(score) else "No score recorded")
        five.metric("Late submission ratio", f"{late * 100:.1f}%" if pd.notna(late) else "No timing recorded")
    st.caption("These are historical dataset records. A profile is a descriptive grouping, not an individual diagnosis.")


def experiment_metric_table(data) -> pd.DataFrame:
    metrics = data.metrics.set_index("model_set").loc[list(MODELS)]
    labels = {
        "k": "Number of clusters",
        "silhouette": "Silhouette score (higher is better)",
        "davies_bouldin": "Davies–Bouldin index (lower is better)",
        "seed_ari": "Seed stability ARI (higher is better)",
        "subsample_ari": "Subsample stability ARI (higher is better)",
        "min_share": "Smallest cluster share",
    }
    rows = []
    for column, label in labels.items():
        a, b = metrics.loc["A", column], metrics.loc["B", column]
        if column == "k":
            a, b = f"{int(a)}", f"{int(b)}"
        elif column == "min_share":
            a, b = f"{a * 100:.1f}%", f"{b * 100:.1f}%"
        else:
            a, b = f"{a:.3f}", f"{b:.3f}"
        rows.append({"Measure": label, "Model A": a, "Model B": b})
    return pd.DataFrame(rows)


def candidate_chart(experiments: pd.DataFrame, selected_k: int) -> go.Figure:
    compact = experiments.loc[experiments["config"] == "D_compact"].sort_values("k")
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=compact["k"], y=compact["silhouette"], mode="lines+markers", name="Silhouette"))
    selected = compact.loc[compact["k"] == selected_k]
    fig.add_trace(go.Scatter(
        x=selected["k"], y=selected["silhouette"], mode="markers", name="Selected model",
        marker=dict(size=15, color="#d18a39", symbol="diamond"),
    ))
    fig.update_layout(
        title="Compact feature set: silhouette across K",
        height=330,
        xaxis=dict(title="Number of clusters (K)", dtick=1),
        yaxis=dict(title="Silhouette score", gridcolor="#e7ecf1"),
        plot_bgcolor="white",
        paper_bgcolor="white",
        font=dict(color="#25313d"),
        margin=dict(l=10, r=10, t=55, b=45),
        legend=dict(orientation="h", y=-.3),
    )
    return fig


def sync_active_model() -> None:
    """Keep the model choice after leaving the Experiments page."""
    st.session_state.active_model = st.session_state.model_choice


def experiments_page(data, model: str) -> None:
    if "model_choice" not in st.session_state:
        st.session_state.model_choice = model
    page_header("Experiments", "Compare the two saved K-Means configurations and how their groups were evaluated.", model)
    selected = st.radio(
        "Select model",
        MODELS,
        format_func=lambda m: f"Model {m} · {int(model_metric(data, m)['k'])} clusters",
        horizontal=True,
        key="model_choice",
        on_change=sync_active_model,
    )
    model = selected
    metric = model_metric(data, model)
    all_rows = model_records(data, model)
    profiles = model_profile(data, model)
    summary = cluster_summary(all_rows, profiles)

    st.caption("Both models use the same five-feature compact set. Model A is selected in every fresh session.")
    one, two, three, four = st.columns(4)
    one.metric("Clusters", int(metric["k"]))
    two.metric("Silhouette ↑", f"{metric['silhouette']:.3f}")
    three.metric("Davies–Bouldin ↓", f"{metric['davies_bouldin']:.3f}")
    four.metric("Smallest cluster", f"{metric['min_share'] * 100:.1f}%")

    left, right = st.columns([1, 1])
    with left:
        st.plotly_chart(distribution_chart(summary, f"Model {model} cluster sizes"), width="stretch")
    with right:
        zscores = standardized_profiles(all_rows, all_rows)
        st.plotly_chart(heatmap_chart(zscores, profiles), width="stretch")

    st.subheader("A versus B")
    st.dataframe(experiment_metric_table(data), hide_index=True, width="stretch")
    st.caption("Silhouette describes separation; Davies–Bouldin describes overlap; ARI measures how similar assignments remain under repeated fits or subsamples.")

    st.subheader("Candidate cluster counts")
    st.plotly_chart(candidate_chart(data.experiments, int(metric["k"])), width="stretch")
    st.caption("The saved experiment tested K = 3–8 for the compact feature set. Model A and B are the selected four- and three-cluster configurations.")

    with st.expander("Features, preprocessing, and interpretation"):
        st.markdown(
            """
            **Inputs to both models:** total VLE clicks, active days, assessment submission rate,
            average assessment score, and late submission ratio. Missing feature values were filled
            with medians; clicks and active days were transformed with `log1p`; the five features
            were standardized before K-Means. The saved experiment used random seed 42 and
            ten initializations.

            These are clusters fitted to historical OULAD records. A higher silhouette value alone
            does not decide the preferred model; cluster sizes, stability, and interpretability matter.
            Profile names were assigned after examining group averages. They should not be treated
            as predictions or measures of learner ability.
            """
        )


def about_page(data, model: str) -> None:
    page_header("About the data", "Definitions and limits for interpreting this historical OULAD dashboard.", model)
    st.subheader("Source and unit of analysis")
    st.write(
        "The dashboard uses saved experiment outputs derived from the Open University Learning "
        "Analytics Dataset (OULAD). Each learner record is one student in one module presentation. "
        "A student may therefore appear in more than one record. The system uses this fixed "
        "historical dataset and does not accept uploads."
    )
    st.subheader("Clustering features")
    definitions = pd.DataFrame(
        [
            ("VLE clicks", "Total recorded clicks on virtual learning resources."),
            ("Active days", "Distinct days with recorded VLE activity."),
            ("Submission rate", "Submitted assessments divided by assessments available in the module presentation."),
            ("Average assessment score", "Mean score where an assessment score was recorded."),
            ("Late submission ratio", "Share of submissions dated after their recorded deadline."),
        ],
        columns=["Feature", "Meaning"],
    )
    st.dataframe(definitions, hide_index=True, width="stretch")
    st.info(
        "A missing score or late-submission value is not the same as zero. In the learner table "
        "it remains blank; the saved model used median filling during clustering."
    )
    st.subheader("How to read the results")
    st.write(
        "Model A groups the records into four profiles; Model B groups the same records into three. "
        "The Experiments page lets you switch models. Counts, profile summaries, and learner "
        "assignments then update together. Module and presentation filters only narrow the view; "
        "they do not retrain either model."
    )
    st.subheader("Limits")
    st.write(
        "These profiles describe observed VLE and assessment behavior in a historical dataset. "
        "They do not establish why a learner behaved a certain way, measure ability or motivation, "
        "predict outcomes, or prescribe an intervention. Score and lateness averages describe only "
        "records with those values. Educators should use context and judgment when interpreting a group."
    )
    with st.expander("Saved data files"):
        st.code(
            "data/student_cluster_assignments.csv\n"
            "data/model_profiles.csv\n"
            "data/model_metrics.csv\n"
            "data/experiment_results.csv\n"
            "data/ranking.csv"
        )


def main() -> None:
    try:
        data = get_data()
    except (OSError, ValueError, pd.errors.ParserError) as error:
        st.error(f"The packaged dashboard data could not be loaded: {error}")
        st.stop()

    if "active_model" not in st.session_state:
        st.session_state.active_model = "A"
    if "page" not in st.session_state:
        st.session_state.page = PAGE_NAMES[0]

    with st.sidebar:
        st.markdown("### Learner Behavior Analytics")
        st.caption("Historical OULAD dashboard")
        page = st.radio("Navigate", PAGE_NAMES, key="page")
        st.divider()
        model = st.session_state.active_model
        st.markdown(f"**Active model:** Model {model}")
        st.caption(f"{int(model_metric(data, model)['k'])} behavior profiles")
        st.caption("Change the model on the Experiments page.")

    model = st.session_state.active_model
    if page == "Overview":
        overview(data, model)
    elif page == "Cluster profiles":
        cluster_profiles_page(data, model)
    elif page == "Learners":
        learners_page(data, model)
    elif page == "Experiments":
        experiments_page(data, model)
    else:
        about_page(data, model)


if __name__ == "__main__":
    main()
