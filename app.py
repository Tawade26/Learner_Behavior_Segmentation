"""Five-page OULAD learner behavior dashboard."""

from __future__ import annotations

import math
from html import escape
from pathlib import Path
from textwrap import dedent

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
    f"<style>{(Path(__file__).resolve().parent / 'styles.css').read_text(encoding='utf-8')}</style>",
    unsafe_allow_html=True,
)

PAGE_NAMES = ["Overview", "Cluster profiles", "Learners", "Experiments", "About the data"]
NAV_ICONS = ["▦", "◫", "⌕", "◈", "ⓘ"]
COLORS = ["#177c86", "#e3a04d", "#7c80b9", "#75a78c"]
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


def page_header(title: str, headline: str, subtitle: str, model: str, data) -> None:
    cluster_count = int(model_metric(data, model)["k"])
    total = len(model_records(data, model))
    st.markdown(
        dedent(f"""
        <div class="ui-topbar">
          <div class="ui-breadcrumb"><span>ANALYTICS</span><span>/</span><strong>{escape(title.upper())}</strong></div>
          <div class="ui-topbar-right"><span class="ui-topbar-count">{total:,} learner records</span>
            <span class="ui-model-pill">Model {model} · {cluster_count} clusters</span></div>
        </div>
        <div class="ui-page-top"><div><p class="ui-eyebrow">{escape(title)}</p>
          <h1>{escape(headline)}</h1><p class="ui-page-lead">{escape(subtitle)}</p></div>
          <span class="ui-context-pill">OULAD · historical data</span></div>
        """),
        unsafe_allow_html=True,
    )


def cohort_controls(all_rows: pd.DataFrame, key: str) -> pd.DataFrame:
    """Filter a page's view without changing its trained model assignments."""
    module_options = ["All", *sorted(all_rows["code_module"].unique())]
    with st.container(border=True):
        intro, left, middle, right = st.columns([1.05, 1, 1, 1.05], vertical_alignment="center")
        intro.markdown(
            '<div class="ui-filter-intro"><strong>Filter the cohort</strong><span>Assignments stay fixed</span></div>',
            unsafe_allow_html=True,
        )
        module = left.selectbox("Module", module_options, key=f"{key}_module")
        relevant = all_rows if module == "All" else all_rows.loc[all_rows["code_module"] == module]
        presentation_options = ["All", *sorted(relevant["code_presentation"].unique())]
        presentation_key = f"{key}_presentation"
        if st.session_state.get(presentation_key, "All") not in presentation_options:
            st.session_state[presentation_key] = "All"
        presentation = middle.selectbox("Presentation", presentation_options, key=presentation_key)
        rows = filter_records(all_rows, module, presentation)
        right.markdown(
            f'<div class="ui-filter-count">{len(rows):,} records in view</div>',
            unsafe_allow_html=True,
        )
    st.write("")
    return rows


def section_heading(title: str, detail: str = "") -> None:
    secondary = f"<small>{escape(detail)}</small>" if detail else ""
    st.markdown(
        f'<div class="ui-section-heading">{escape(title)}{secondary}</div>',
        unsafe_allow_html=True,
    )


def display_number(value: float, digits: int = 1) -> str:
    return f"{value:,.{digits}f}" if pd.notna(value) else "—"


def display_percent(value: float) -> str:
    return f"{value * 100:.1f}%" if pd.notna(value) else "—"


def distribution_panel(summary: pd.DataFrame, model: str, title: str, detail: str) -> None:
    maximum = max(int(summary["records"].max()), 1)
    bars = []
    for _, row in summary.iterrows():
        cluster = int(row["cluster"])
        bars.append(
            f'<div><div class="ui-bar-title"><strong>{escape(str(row["cluster_name"]))}</strong>'
            f'<span>{int(row["records"]):,} · {row["percent"]:.1f}%</span></div>'
            f'<div class="ui-bar-track"><span class="ui-bar-fill" '
            f'style="--cluster-color:{COLORS[cluster % len(COLORS)]};'
            f'width:{int(row["records"]) / maximum * 100:.1f}%"></span></div></div>'
        )
    st.markdown(
        f'<section class="ui-card"><div class="ui-card-head"><div><h2>{escape(title)}</h2>'
        f'<p>{escape(detail)}</p></div><span class="ui-panel-tag">MODEL {model}</span></div>'
        f'<div class="ui-distribution">{"".join(bars)}</div></section>',
        unsafe_allow_html=True,
    )


def profile_glance_panel(summary: pd.DataFrame, model: str) -> None:
    items = []
    for _, row in summary.iterrows():
        cluster = int(row["cluster"])
        items.append(
            f'<div class="ui-glance-row"><span class="ui-cluster-dot" '
            f'style="--cluster-color:{COLORS[cluster % len(COLORS)]}"></span><div>'
            f'<strong>{escape(str(row["cluster_name"]))}</strong>'
            f'<p>{escape(DESCRIPTIONS[model][cluster])}</p></div>'
            f'<b>{row["percent"]:.1f}%</b></div>'
        )
    st.markdown(
        '<section class="ui-card"><div class="ui-card-head"><div><h2>Profiles at a glance</h2>'
        '<p>Names describe recorded behavior</p></div></div>'
        f'<div class="ui-glance">{"".join(items)}</div></section>',
        unsafe_allow_html=True,
    )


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
        height=350,
        margin=dict(l=10, r=20, t=20, b=95),
        plot_bgcolor="white",
        paper_bgcolor="white",
        font=dict(color="#182b36"),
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
            colorscale=[[0, "#e3a04d"], [0.5, "#f4f7f8"], [1, "#177c86"]],
            colorbar=dict(title="Z-score"),
            hovertemplate="%{y}<br>%{x}: %{z:.2f}<extra></extra>",
        )
    )
    fig.update_layout(
        height=max(330, 160 + len(profiles) * 55),
        margin=dict(l=10, r=10, t=20, b=105),
        paper_bgcolor="white",
        font=dict(color="#182b36"),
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
    page_header(
        "Overview",
        "Understand how learners engage",
        "A clear starting point for exploring behavior groups in the historical VLE dataset.",
        model,
        data,
    )
    all_rows = model_records(data, model)
    rows = cohort_controls(all_rows, "overview")
    if rows.empty:
        st.info("No records match these filters. Choose All or another cohort.")
        return
    profiles = model_profile(data, model)
    summary = cluster_summary(rows, profiles)

    first, second, third, fourth = st.columns(4)
    first.metric("Learner records", f"{len(rows):,}")
    second.metric("Behavior profiles", len(profiles))
    third.metric("Module presentations", rows[["code_module", "code_presentation"]].drop_duplicates().shape[0])
    fourth.metric("Silhouette score", f"{model_metric(data, model)['silhouette']:.3f}")

    st.write("")
    left, right = st.columns([1.4, .9], gap="medium")
    with left:
        distribution_panel(summary, model, "Cluster distribution", "Number and share of learner records per profile")
    with right:
        profile_glance_panel(summary, model)
    st.write("")
    left, right = st.columns([1, 1], gap="medium")
    with left:
        st.markdown(
            '<div class="ui-card"><div class="ui-card-head"><div><h2>How to explore</h2>'
            '<p>Move from the big picture to a record</p></div></div>'
            '<div class="ui-steps"><div class="ui-step"><strong>Compare groups</strong><span>Cluster profiles</span></div>'
            '<div class="ui-step"><strong>Inspect records</strong><span>Learners</span></div>'
            '<div class="ui-step"><strong>Review quality</strong><span>Experiments</span></div></div></div>',
            unsafe_allow_html=True,
        )
    with right:
        st.markdown(
            '<div class="ui-note"><strong>Interpretation note.</strong> These groups summarize observed '
            "activity and assessment behavior. They do not diagnose ability or explain a learner's circumstances.</div>",
            unsafe_allow_html=True,
        )


def cluster_profiles_page(data, model: str) -> None:
    page_header(
        "Cluster profiles",
        "See what makes each group distinct",
        "Compare engagement, completion, assessment scores, and submission timing.",
        model,
        data,
    )
    all_rows = model_records(data, model)
    rows = cohort_controls(all_rows, "profiles")
    if rows.empty:
        st.info("No records match these filters. Choose All or another cohort.")
        return
    profiles = model_profile(data, model)
    summary = cluster_summary(rows, profiles)
    cluster_ids = profiles["cluster"].astype(int).tolist()
    names = profiles.set_index("cluster")["cluster_name"].to_dict()
    if st.session_state.get("profile_focus", cluster_ids[0]) not in cluster_ids:
        st.session_state.profile_focus = cluster_ids[0]
    picker, detail = st.columns([.82, 2.18], gap="medium")
    with picker:
        with st.container(border=True):
            st.markdown('<div class="ui-nav-label" style="color:#60727d">BEHAVIOR PROFILES</div>', unsafe_allow_html=True)
            selected = st.radio(
                "Focus on a profile",
                cluster_ids,
                format_func=lambda c: names[c],
                key="profile_focus",
                label_visibility="collapsed",
            )
    focused = summary.loc[summary["cluster"] == selected].iloc[0]
    with detail:
        st.markdown(
            f'<section class="ui-card ui-profile-detail"><div class="ui-profile-top"><div>'
            f'<span class="ui-profile-index">CLUSTER {selected + 1} · MODEL {model}</span>'
            f'<h2>{escape(str(focused["cluster_name"]))}</h2>'
            f'<p>{escape(DESCRIPTIONS[model][selected])}</p></div>'
            f'<div class="ui-profile-share">{focused["percent"]:.1f}%<small>of current cohort</small></div></div>'
            '<div class="ui-detail-metrics">'
            f'<div><span>Average VLE clicks</span><strong>{display_number(focused["total_vle_clicks"], 0)}</strong></div>'
            f'<div><span>Average active days</span><strong>{display_number(focused["active_days"])}</strong></div>'
            f'<div><span>Submission rate</span><strong>{display_percent(focused["assessment_submission_rate"])}</strong></div>'
            '</div></section>',
            unsafe_allow_html=True,
        )

    st.write("")
    compare, heatmap = st.columns([1, 1], gap="medium")
    with compare:
        with st.container(border=True):
            section_heading("Compare a feature", "Original values across all profiles")
            feature = st.selectbox("Feature", FEATURES, format_func=lambda c: FEATURE_LABELS[c])
            st.plotly_chart(comparison_chart(summary, feature), width="stretch")
            if feature == "avg_assessment_score":
                st.caption("Only records with scores contribute to this average.")
            if feature == "late_submission_ratio":
                st.caption("Only records with submission timing contribute to this average.")
    zscores = standardized_profiles(all_rows, rows)
    with heatmap:
        with st.container(border=True):
            section_heading("Behavior heatmap", "Z-scores relative to all OULAD records")
            st.plotly_chart(heatmap_chart(zscores, profiles), width="stretch")
            st.caption("The full OULAD population sets the baseline, even when the view is filtered.")

    section_heading("Exact profile values", "Score and timing means exclude missing values")
    st.dataframe(summary_table(summary), hide_index=True, width="stretch")
    st.caption("Check records with scores and records with timing before comparing those averages.")


def learners_page(data, model: str) -> None:
    page_header(
        "Learners",
        "Inspect a learner record",
        "Review the behaviors behind an anonymized student's assigned profile.",
        model,
        data,
    )
    all_rows = model_records(data, model)
    rows = cohort_controls(all_rows, "learners")
    profiles = model_profile(data, model)
    names = profiles.set_index("cluster")["cluster_name"].to_dict()
    with st.container(border=True):
        section_heading("Learner records", "A student can appear in more than one module presentation")
        left, right = st.columns([1, 2])
        cluster_options = [None, *profiles["cluster"].astype(int).tolist()]
        selected_cluster = left.selectbox(
            "Profile",
            cluster_options,
            format_func=lambda c: "All" if c is None else names[c],
            key="learner_cluster",
        )
        student_query = right.text_input("Student ID contains", key="learner_query", placeholder="Search anonymized ID")
        rows = filter_records(rows, cluster=selected_cluster, student_query=student_query)
        st.caption(f"{len(rows):,} matching records. Student IDs are anonymized in OULAD.")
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

    st.write("")
    st.markdown(
        '<section class="ui-card ui-profile-detail">'
        f'<span class="ui-profile-index">SELECTED RECORD · MODEL {model}</span>'
        f'<h2>Student {escape(str(record["id_student"]))} · '
        f'{escape(str(record["code_module"]))} {escape(str(record["code_presentation"]))}</h2>'
        f'<p>{escape(str(record["cluster_name"]))} — '
        f'{escape(DESCRIPTIONS[model][int(record["cluster"])])}</p>'
        '<div class="ui-record-values">'
        f'<div><span>VLE clicks</span><strong>{display_number(record["total_vle_clicks"], 0)}</strong></div>'
        f'<div><span>Active days</span><strong>{display_number(record["active_days"], 0)}</strong></div>'
        f'<div><span>Submission rate</span><strong>{display_percent(record["assessment_submission_rate"])}</strong></div>'
        f'<div><span>Average score</span><strong>{display_number(record["avg_assessment_score"])}</strong></div>'
        f'<div><span>Late ratio</span><strong>{display_percent(record["late_submission_ratio"])}</strong></div>'
        '</div></section>',
        unsafe_allow_html=True,
    )
    st.caption("A profile is a descriptive grouping of historical records, not an individual diagnosis.")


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
    fig.add_trace(go.Scatter(
        x=compact["k"], y=compact["silhouette"], mode="lines+markers", name="Silhouette",
        line=dict(color="#177c86", width=3), marker=dict(color="#177c86", size=8),
    ))
    selected = compact.loc[compact["k"] == selected_k]
    fig.add_trace(go.Scatter(
        x=selected["k"], y=selected["silhouette"], mode="markers", name="Selected model",
        marker=dict(size=15, color="#e3a04d", symbol="diamond"),
    ))
    fig.update_layout(
        height=330,
        xaxis=dict(title="Number of clusters (K)", dtick=1),
        yaxis=dict(title="Silhouette score", gridcolor="#e7ecf1"),
        plot_bgcolor="white",
        paper_bgcolor="white",
        font=dict(color="#182b36"),
        margin=dict(l=10, r=10, t=20, b=45),
        legend=dict(orientation="h", y=-.3),
    )
    return fig


def sync_active_model() -> None:
    """Keep the model choice after leaving the Experiments page."""
    st.session_state.active_model = st.session_state.model_choice


def experiments_page(data, model: str) -> None:
    if "model_choice" not in st.session_state:
        st.session_state.model_choice = model
    page_header(
        "Experiments",
        "Review the model choices",
        "Compare the selected clustering results and understand why the groups look different.",
        model,
        data,
    )
    section_heading("Choose the model shown across the dashboard", "Model A is selected in every fresh session")
    selected = st.segmented_control(
        "Select model",
        MODELS,
        format_func=lambda m: f"Model {m} · {int(model_metric(data, m)['k'])} clusters",
        required=True,
        key="model_choice",
        on_change=sync_active_model,
        label_visibility="collapsed",
    )
    model = selected
    metric = model_metric(data, model)
    all_rows = model_records(data, model)
    profiles = model_profile(data, model)
    summary = cluster_summary(all_rows, profiles)

    st.write("")
    one, two, three, four = st.columns(4)
    one.metric("Number of clusters", int(metric["k"]))
    two.metric("Silhouette score", f"{metric['silhouette']:.3f}")
    three.metric("Davies–Bouldin", f"{metric['davies_bouldin']:.3f}")
    four.metric("Smallest cluster", f"{metric['min_share'] * 100:.1f}%")

    st.write("")
    left, right = st.columns([1, 1])
    with left:
        distribution_panel(summary, model, "Selected model distribution", "All 32,593 learner records")
    with right:
        with st.container(border=True):
            section_heading("Compact feature profile", "Standardized cluster means")
            zscores = standardized_profiles(all_rows, all_rows)
            st.plotly_chart(heatmap_chart(zscores, profiles), width="stretch")
            st.caption("Both models use clicks, active days, submission rate, score, and lateness.")

    st.write("")
    left, right = st.columns([1, 1], gap="medium")
    with left:
        with st.container(border=True):
            section_heading("Candidate cluster counts", "Silhouette score for K = 3 through 8")
            st.plotly_chart(candidate_chart(data.experiments, int(metric["k"])), width="stretch")
    with right:
        with st.container(border=True):
            section_heading("Model A versus Model B", "Saved evaluation metrics")
            st.dataframe(experiment_metric_table(data), hide_index=True, width="stretch")
    st.markdown(
        '<div class="ui-note"><strong>Modeling note.</strong> Both configurations use the same five '
        'features. The saved metrics describe all OULAD records, even when other pages are filtered.</div>',
        unsafe_allow_html=True,
    )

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
    page_header(
        "About the data",
        "Know what the profiles mean",
        "A transparent guide to the source, features, processing, and limits of this dashboard.",
        model,
        data,
    )
    left, right = st.columns([1, 1], gap="medium")
    with left:
        st.markdown(
            '<div class="ui-card"><div class="ui-card-head"><div><h2>Dataset and record definition</h2>'
            '<p>Historical Open University Learning Analytics Dataset</p></div></div>'
            '<p class="ui-page-lead">Each learner record represents one student in one module '
            'presentation. The same anonymized student ID can occur in more than one presentation. '
            'The dashboard uses a fixed OULAD dataset; it has no upload or live connection.</p></div>',
            unsafe_allow_html=True,
        )
    with right:
        st.markdown(
            '<div class="ui-card"><div class="ui-card-head"><div><h2>What the model does</h2>'
            '<p>Descriptive K-Means clustering</p></div></div>'
            '<p class="ui-page-lead">Model A forms four groups and Model B forms three. Profile '
            'names were assigned after examining group averages. A label summarizes recorded '
            'behavior; it is not a diagnosis or prediction.</p></div>',
            unsafe_allow_html=True,
        )

    section_heading("Feature glossary", "The five inputs shared by Models A and B")
    glossary = [
        ("VLE clicks", "Total recorded clicks on virtual learning resources."),
        ("Active days", "Distinct days with recorded VLE activity."),
        ("Submission rate", "Submitted assessments divided by those available for the module presentation."),
        ("Average assessment score", "Mean score among assessments with a recorded score."),
        ("Late submission ratio", "Share of submissions recorded after their deadline."),
    ]
    st.markdown(
        '<div class="ui-feature-grid">'
        + "".join(
            f'<div class="ui-feature"><strong>{escape(name)}</strong><span>{escape(detail)}</span></div>'
            for name, detail in glossary
        )
        + '</div>',
        unsafe_allow_html=True,
    )
    section_heading("From data to dashboard", "The main steps in the saved experiment")
    st.markdown(
        '<div class="ui-process">'
        '<div class="ui-process-step"><strong>Combine records</strong><span>Aggregate VLE and assessment activity per learner record.</span></div>'
        '<div class="ui-process-step"><strong>Prepare features</strong><span>Fill missing modeling values, transform counts, and standardize.</span></div>'
        '<div class="ui-process-step"><strong>Group behavior</strong><span>Run K-Means with candidate cluster counts.</span></div>'
        '<div class="ui-process-step"><strong>Interpret groups</strong><span>Compare metrics and averages before labeling.</span></div>'
        '</div>',
        unsafe_allow_html=True,
    )
    st.write("")
    st.markdown(
        '<div class="ui-note"><strong>Use with care.</strong> Clusters reflect available VLE and '
        'assessment records. They do not measure ability, motivation, or the cause of an individual '
        "learner's activity pattern. Score and timing averages include only records with those values.</div>",
        unsafe_allow_html=True,
    )
    with st.expander("Saved data files"):
        st.code(
            "data/student_cluster_assignments.csv\n"
            "data/model_profiles.csv\n"
            "data/model_metrics.csv\n"
            "data/experiment_results.csv\n"
            "data/ranking.csv"
        )


def navigate_to(page: str) -> None:
    st.session_state.page = page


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
        st.markdown(
            '<div class="ui-brand"><div class="ui-brand-mark"><i></i><i></i><i></i></div>'
            '<div><strong>Learner<br>Analytics</strong><small>OULAD workspace</small></div></div>'
            '<div class="ui-nav-label">WORKSPACE</div>',
            unsafe_allow_html=True,
        )
        for title, icon in zip(PAGE_NAMES, NAV_ICONS):
            st.button(
                f"{icon}  {title}",
                key=f"nav_{title.lower().replace(' ', '_')}",
                type="primary" if st.session_state.page == title else "tertiary",
                width="stretch",
                on_click=navigate_to,
                args=(title,),
            )
        model = st.session_state.active_model
        st.markdown(
            '<div class="ui-sidebar-footer"><span class="ui-dataset-chip">Historical OULAD dataset</span>'
            f'<p>Active: Model {model} · {int(model_metric(data, model)["k"])} profiles<br>'
            'Change the model on Experiments.</p></div>',
            unsafe_allow_html=True,
        )

    page = st.session_state.page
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
