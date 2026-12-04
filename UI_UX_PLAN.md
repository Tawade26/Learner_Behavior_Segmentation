# Learner Behavior Analytics — UI/UX plan

## Implementation scope

- The dashboard is a desktop-first Streamlit application for educators using the historical OULAD dataset.
- Model A is the existing four-cluster `D_compact` experiment; Model B is the existing three-cluster `D_compact` experiment. Both use the same five clustering features.
- Model A is the default on every fresh dashboard session.
- The model choice is controlled in **Experiments** and applies to every page. The active model remains visible in the header so charts and learner assignments are never ambiguous.
- This implementation follows the later, simpler project proposal. It uses interactive Plotly charts. PCA, radar charts, and SUS evaluation are outside this version.
- The dashboard uses packaged historical OULAD results. It has no dataset upload.

## Information architecture

| Page | Main question | Primary content |
| --- | --- | --- |
| Overview | What groups were found? | Record count, cluster distribution, short group summaries, data context |
| Cluster profiles | How do the groups differ? | Profile selector, original-value comparisons, standardized heatmap, plain-language interpretation |
| Learners | Which group contains a record? | Searchable, filterable student-module-presentation table and a record detail view |
| Experiments | Why were these models selected? | Model A/B selector, K and features, evaluation metrics, cluster-size chart, model comparison and method notes |
| About the data | What do the data and labels mean? | OULAD sources, feature definitions, preprocessing, limitations |

Navigation order: Overview → Cluster profiles → Learners → Experiments → About the data. The first screen is Overview.

## Shared layout and behavior

- **Header:** project title, active model badge, compact dataset label. The badge links to Experiments.
- **Left navigation:** five pages, one active at a time. On narrow screens it becomes a top select/menu.
- **Page heading:** one sentence describing the page's purpose.
- **Filters:** module and presentation appear near the top of Overview, Cluster profiles, and Learners. Default is All. Counts and charts show the filtered cohort, while the underlying trained cluster assignments remain fixed. Clearly show the filtered record count.
- **Terminology:** use “learner record” for a student in a particular module and presentation. Use “cluster” for the numeric group and “profile” for its descriptive name. The same student ID may have more than one record.
- **Charts:** label values and units directly; colors remain consistent for a cluster within the active model. Do not rely on color alone. Every chart has an adjacent table or text equivalent.
- **No-data state:** explain when a filter combination has no records and offer a clear way back to All.

## Desktop wireframes

### Shared shell and Overview

```text
┌──────────────────────────────────────────────────────────────────────────────┐
│ Learner Behavior Analytics                         Active: Model A  OULAD   │
├───────────────────┬──────────────────────────────────────────────────────────┤
│ Overview ●        │ Overview                                         [info]  │
│ Cluster profiles  │ How learner behavior groups are distributed              │
│ Learners          │                                                          │
│ Experiments       │ Module [All ▼]   Presentation [All ▼]   32,593 records  │
│ About the data    │                                                          │
│                   │ [Records analyzed] [Profiles: 4] [Modules/presentations] │
│                   │                                                          │
│                   │ Cluster distribution                                     │
│                   │ [horizontal bars with counts and percentages]           │
│                   │                                                          │
│                   │ Group summaries                                          │
│                   │ [name] [record count] [one-sentence behavior description]│
└───────────────────┴──────────────────────────────────────────────────────────┘
```

### Cluster profiles

```text
┌───────────────────┬──────────────────────────────────────────────────────────┐
│ Navigation        │ Cluster profiles                                         │
│                   │ Module [All ▼]   Presentation [All ▼]                     │
│                   │ Profile [Select a cluster ▼]                              │
│                   │                                                          │
│                   │ [Profile name]  [Count and share of filtered cohort]     │
│                   │ [Short interpretation; describes behavior only]         │
│                   │                                                          │
│                   │ Behavior comparison       Standardized feature heatmap  │
│                   │ [original units chart]      [all clusters × features]   │
│                   │                                                          │
│                   │ [Exact feature values table]                             │
└───────────────────┴──────────────────────────────────────────────────────────┘
```

### Learners

```text
┌───────────────────┬──────────────────────────────────────────────────────────┐
│ Navigation        │ Learner records                                          │
│                   │ Module [All ▼] Presentation [All ▼] Profile [All ▼]      │
│                   │ Student ID [Search       ]                               │
│                   │                                                          │
│                   │ ID | Module | Presentation | Profile | Clicks | Days ... │
│                   │ ──────────────────────────────────────────────────────── │
│                   │ rows with sort and pagination                            │
│                   │                                                          │
│                   │ Selected record → feature values and cluster explanation │
└───────────────────┴──────────────────────────────────────────────────────────┘
```

### Experiments — model switch

```text
┌───────────────────┬──────────────────────────────────────────────────────────┐
│ Navigation        │ Experiments                                              │
│                   │ Select model:  (● Model A: 4 clusters) (○ Model B: 3)   │
│                   │                                                          │
│                   │ Selected model: feature set, K, preprocessing, seed      │
│                   │ [Silhouette] [Davies–Bouldin] [Stability] [Min. share]   │
│                   │                                                          │
│                   │ Cluster sizes              Profile heatmap               │
│                   │ [bar chart]                [selected model only]         │
│                   │                                                          │
│                   │ A vs B comparison table                                  │
│                   │ Metric | A | B | How to read it                           │
│                   │                                                          │
│                   │ How the experiments were run / metric definitions        │
└───────────────────┴──────────────────────────────────────────────────────────┘
```

When Model B is selected, the header changes to Model B and every page uses B's three assignments, names, profiles, counts, and charts. A fresh session returns to Model A. The comparison table always displays both models for context.

### About the data

```text
┌───────────────────┬──────────────────────────────────────────────────────────┐
│ Navigation        │ About the data                                           │
│                   │ Source and record definition                             │
│                   │ Feature glossary                                         │
│                   │ Cleaning and modeling steps                              │
│                   │ How to read cluster labels and metrics                   │
│                   │ Limitations and appropriate use                          │
└───────────────────┴──────────────────────────────────────────────────────────┘
```

## Responsive behavior

- At tablet width, the sidebar narrows or moves above content; the two chart columns stack.
- At phone width, filters stack, charts use full width, and the learner table scrolls horizontally with its first identifying columns visible where practical.
- Large touch targets and visible text labels support keyboard and touch use. All controls have labels; focus remains visible.

## Implemented choices

1. Model A is the four-cluster output and Model B is the three-cluster output from `finalll_present/nn.py`.
2. The five-page dashboard uses the saved OULAD experiment results and the later simple proposal scope.
3. The Experiments selector updates the entire dashboard and defaults to Model A in a fresh session.
