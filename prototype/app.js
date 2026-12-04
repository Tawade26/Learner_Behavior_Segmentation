(() => {
  const data = window.PROTOTYPE_DATA;
  const main = document.getElementById('pageContent');
  const labels = {
    overview: 'Overview', profiles: 'Cluster profiles', learners: 'Learners',
    experiments: 'Experiments', about: 'About the data'
  };
  const features = [
    ['total_vle_clicks', 'VLE clicks', 'clicks'],
    ['active_days', 'Active days', 'days'],
    ['assessment_submission_rate', 'Submission rate', '%'],
    ['avg_assessment_score', 'Average score', 'points'],
    ['late_submission_ratio', 'Late submission ratio', '%']
  ];
  const descriptions = {
    A: [
      'Very little recorded VLE activity and few submitted assessments.',
      'High VLE activity and assessment participation, with most submissions on time.',
      'Regular VLE activity and assessment participation, with a higher share of late submissions.',
      'Lower assessment completion and a higher share of late submissions.'
    ],
    B: [
      'Very little recorded VLE activity and few submitted assessments.',
      'High VLE activity and assessment participation in one broader group.',
      'Moderate activity and a higher share of late submissions.'
    ]
  };
  const colors = ['#177c86', '#e3a04d', '#7c80b9', '#75a78c'];
  const state = {
    page: 'overview', model: 'A', module: 'All', presentation: 'All',
    profile: 0, feature: 'total_vle_clicks', learnerCluster: 'All',
    query: '', learnerPage: 1, selectedLearner: null
  };
  const initialPage = window.location.hash.slice(1);
  if (labels[initialPage]) state.page = initialPage;
  if (new URLSearchParams(window.location.search).get('model') === 'B') state.model = 'B';

  const escapeHTML = value => String(value ?? '').replace(/[&<>"']/g, char => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
  }[char]));
  const number = (value, digits = 0) => value == null || !Number.isFinite(Number(value))
    ? '—' : Number(value).toLocaleString('en-US', {minimumFractionDigits: digits, maximumFractionDigits: digits});
  const pct = (value, digits = 1) => value == null ? '—' : `${number(Number(value) * 100, digits)}%`;
  const model = () => data.models[state.model];
  const cohort = () => model().cohorts[`${state.module}|${state.presentation}`] || model().cohorts['All|All'];
  const cohortTotal = () => cohort().reduce((sum, item) => sum + item.count, 0);
  const color = cluster => colors[cluster % colors.length];
  const profileNames = () => model().cohorts['All|All'].map(item => item.name);
  const selectedProfile = () => cohort().find(item => item.cluster === state.profile) || cohort()[0];
  const featureLabel = key => features.find(item => item[0] === key)?.[1] || key;
  const featureValue = (value, feature, digits = 1) => {
    if (value == null) return '—';
    if (feature === 'assessment_submission_rate' || feature === 'late_submission_ratio') return pct(value, digits);
    return number(value, digits);
  };

  function pageTop(eyebrow, title, lead, context = 'OULAD · historical data') {
    return `<div class="page-top"><div><p class="eyebrow">${eyebrow}</p><h1>${title}</h1><p class="page-lead">${lead}</p></div><span class="context-pill">${context}</span></div>`;
  }

  function filters() {
    const modules = ['All', ...Object.keys(data.modules)];
    const presentations = state.module === 'All' ? ['All'] : ['All', ...data.modules[state.module]];
    return `<div class="filter-panel" role="group" aria-label="Cohort filters">
      <div class="filter-title"><strong>Filter the cohort</strong><span>Assignments stay fixed</span></div>
      <label class="field">Module <select id="moduleSelect">${modules.map(item => `<option value="${item}" ${state.module === item ? 'selected' : ''}>${item}</option>`).join('')}</select></label>
      <label class="field">Presentation <select id="presentationSelect" ${state.module === 'All' ? 'disabled' : ''}>${presentations.map(item => `<option value="${item}" ${state.presentation === item ? 'selected' : ''}>${item}</option>`).join('')}</select></label>
      <span class="filter-count">${number(cohortTotal())} records in view</span>
      ${(state.module !== 'All' || state.presentation !== 'All') ? '<button type="button" class="text-button" data-reset-filters>Reset</button>' : ''}
    </div>`;
  }

  function stat(label, value, foot) {
    return `<div class="card stat-card"><div class="stat-label">${label}</div><div class="stat-value">${value}</div><div class="stat-foot">${foot}</div></div>`;
  }

  function distribution(items, compact = false) {
    const maximum = Math.max(1, ...items.map(item => item.count));
    if (compact) {
      return `<div class="compact-bars">${items.map(item => `<div class="compact-bar">
        <span title="${escapeHTML(item.name)}">${escapeHTML(item.name)}</span>
        <div class="bar-track"><i class="bar-fill" style="--bar-color:${color(item.cluster)};width:${item.count / maximum * 100}%"></i></div>
        <strong>${number(item.share,1)}%</strong>
      </div>`).join('')}</div>`;
    }
    return `<div class="distribution-list">${items.map(item => `<div class="distribution-item">
      <div class="distribution-label"><strong>${escapeHTML(item.name)}</strong><span>${number(item.count)} · ${number(item.share,1)}%</span></div>
      <div class="bar-track"><i class="bar-fill" style="--bar-color:${color(item.cluster)};width:${item.count / maximum * 100}%"></i></div>
    </div>`).join('')}</div>`;
  }

  function overview() {
    const items = cohort();
    const presentationCount = state.presentation !== 'All' ? 1
      : state.module === 'All' ? Object.values(data.modules).reduce((sum, values) => sum + values.length, 0)
      : data.modules[state.module].length;
    return pageTop('Overview', 'Understand how learners engage',
      'A clear starting point for exploring behavior groups in the historical VLE dataset.')
      + filters()
      + `<div class="stat-grid">
          ${stat('Learner records', number(cohortTotal()), 'Student × module × presentation')}
          ${stat('Behavior profiles', number(model().k), `Model ${state.model} configuration`)}
          ${stat('Module presentations', number(presentationCount), 'In the current view')}
          ${stat('Silhouette score', number(model().silhouette,3), 'Global model result')}
        </div>
        <div class="main-grid">
          <section class="card panel" aria-labelledby="distributionTitle">
            <div class="panel-head"><div><h2 id="distributionTitle">Cluster distribution</h2><p>Number and share of learner records per profile</p></div><span class="panel-tag">MODEL ${state.model}</span></div>
            ${distribution(items)}
          </section>
          <section class="card panel" aria-labelledby="profileTitle">
            <div class="panel-head"><div><h2 id="profileTitle">Profiles at a glance</h2><p>Names describe recorded behavior</p></div></div>
            <div class="profile-list">${items.map(item => `<div class="profile-list-row">
              <span class="cluster-dot" style="--bar-color:${color(item.cluster)}"></span>
              <div><strong>${escapeHTML(item.name)}</strong><p>${escapeHTML(descriptions[state.model][item.cluster])}</p></div>
              <b>${number(item.share,1)}%</b>
            </div>`).join('')}</div>
          </section>
        </div>
        <div class="bottom-grid">
          <section class="card panel"><div class="panel-head"><div><h2>How to explore</h2><p>Move from the big picture to a record</p></div></div>
            <div class="mini-steps"><div class="mini-step"><strong>Compare groups</strong><span>Cluster profiles</span></div><div class="mini-step"><strong>Inspect records</strong><span>Learners</span></div><div class="mini-step"><strong>Review quality</strong><span>Experiments</span></div></div>
          </section>
          <div class="insight-note"><strong>Interpretation note.</strong> These groups summarize observed activity and assessment behavior. They do not diagnose ability or explain a learner's circumstances.</div>
        </div>`;
  }

  function heatmap(items) {
    const short = ['Clicks','Days','Submit','Score','Late'];
    const header = `<thead><tr><th>Profile</th>${short.map(item => `<th>${item}</th>`).join('')}</tr></thead>`;
    const body = items.map(item => `<tr><td title="${escapeHTML(item.name)}">${escapeHTML(item.name)}</td>${features.map(([key]) => {
      const value = item.z[key];
      if (value == null) return '<td style="background:#f0f3f4">—</td>';
      const strength = Math.min(Math.abs(value) / 2, 1);
      const bg = value >= 0 ? `rgba(23,124,134,${(0.09 + strength * .42).toFixed(2)})` : `rgba(227,160,77,${(0.09 + strength * .42).toFixed(2)})`;
      return `<td style="background:${bg}" title="${escapeHTML(item.name)} · ${featureLabel(key)}: ${number(value,2)} z-score">${number(value,1)}</td>`;
    }).join('')}</tr>`).join('');
    return `<div class="table-wrap"><table class="heatmap" aria-label="Standardized feature means by profile">${header}<tbody>${body}</tbody></table></div>`;
  }

  function profilePage() {
    const items = cohort();
    if (state.profile >= items.length) state.profile = 0;
    const focus = selectedProfile();
    const feature = state.feature;
    const values = items.map(item => item.means[feature] == null ? 0 : Number(item.means[feature]));
    const maximum = Math.max(1, ...values);
    return pageTop('Cluster profiles', 'See what makes each group distinct',
      'Compare engagement, completion, assessment scores, and submission timing.')
      + filters()
      + `<div class="profile-layout">
        <aside class="card profile-picker" aria-label="Choose a cluster profile"><div class="picker-heading">BEHAVIOR PROFILES</div>
          ${items.map(item => `<button type="button" class="profile-choice ${state.profile === item.cluster ? 'selected' : ''}" data-profile="${item.cluster}" aria-pressed="${state.profile === item.cluster}">
            <span class="cluster-dot" style="--bar-color:${color(item.cluster)}"></span><span><strong>${escapeHTML(item.name)}</strong><span>${number(item.count)} records</span></span>
          </button>`).join('')}
        </aside>
        <section class="card profile-detail" aria-labelledby="selectedProfileTitle"><div class="profile-detail-top"><div><span class="cluster-index">CLUSTER ${focus.cluster + 1} · MODEL ${state.model}</span><h2 id="selectedProfileTitle">${escapeHTML(focus.name)}</h2><p>${escapeHTML(descriptions[state.model][focus.cluster])}</p></div>
          <div class="profile-number">${number(focus.share,1)}%<small>of current cohort</small></div></div>
          <div class="detail-metrics">
            <div><span>Average VLE clicks</span><strong>${featureValue(focus.means.total_vle_clicks,'total_vle_clicks',0)}</strong><small>per learner record</small></div>
            <div><span>Average active days</span><strong>${featureValue(focus.means.active_days,'active_days',1)}</strong><small>with VLE activity</small></div>
            <div><span>Submission rate</span><strong>${featureValue(focus.means.assessment_submission_rate,'assessment_submission_rate',1)}</strong><small>average completion</small></div>
          </div>
        </section>
      </div>
      <div class="chart-grid">
        <section class="card panel"><div class="panel-head"><div><h2>Compare a feature</h2><p>Original values across all profiles</p></div><label class="field">Feature <select id="featureSelect">${features.map(([key,label]) => `<option value="${key}" ${state.feature === key ? 'selected' : ''}>${label}</option>`).join('')}</select></label></div>
          <div class="compact-bars">${items.map(item => `<div class="compact-bar"><span title="${escapeHTML(item.name)}">${escapeHTML(item.name)}</span><div class="bar-track"><i class="bar-fill" style="--bar-color:${color(item.cluster)};width:${(item.means[feature] || 0) / maximum * 100}%"></i></div><strong>${featureValue(item.means[feature], feature,1)}</strong></div>`).join('')}</div>
          ${(feature === 'avg_assessment_score' || feature === 'late_submission_ratio') ? `<p class="subtle">Only records with ${feature === 'avg_assessment_score' ? 'scores' : 'submission timing'} contribute to this average.</p>` : ''}
        </section>
        <section class="card panel"><div class="panel-head"><div><h2>Behavior heatmap</h2><p>Z-scores relative to all OULAD learner records</p></div></div>${heatmap(items)}<p class="subtle">Teal: above average · amber: below average</p></section>
      </div>
      <section class="card panel section-gap"><div class="panel-head"><div><h2>Exact profile values</h2><p>Score and timing means exclude missing values</p></div></div>
        <div class="table-wrap"><table class="data-table"><thead><tr><th>Profile</th><th>Records</th><th>Clicks</th><th>Active days</th><th>Submission</th><th>Score</th><th>Lateness</th></tr></thead><tbody>
        ${items.map(item => `<tr><td>${escapeHTML(item.name)}</td><td class="num">${number(item.count)}</td><td class="num">${number(item.means.total_vle_clicks,0)}</td><td class="num">${number(item.means.active_days,1)}</td><td class="num">${pct(item.means.assessment_submission_rate)}</td><td class="num">${number(item.means.avg_assessment_score,1)}</td><td class="num">${pct(item.means.late_submission_ratio)}</td></tr>`).join('')}</tbody></table></div>
      </section>`;
  }

  function learnerKey(row) { return `${row.id}|${row.module}|${row.presentation}`; }
  function filteredLearners() {
    return model().learners.filter(row =>
      (state.module === 'All' || row.module === state.module) &&
      (state.presentation === 'All' || row.presentation === state.presentation) &&
      (state.learnerCluster === 'All' || row.cluster === Number(state.learnerCluster)) &&
      (!state.query || row.id.includes(state.query.trim()))
    );
  }
  function learnerPage() {
    const records = filteredLearners();
    const pages = Math.max(1, Math.ceil(records.length / 10));
    state.learnerPage = Math.min(state.learnerPage, pages);
    const shown = records.slice((state.learnerPage - 1) * 10, state.learnerPage * 10);
    const chosen = records.find(row => learnerKey(row) === state.selectedLearner) || shown[0];
    if (chosen) state.selectedLearner = learnerKey(chosen);
    return pageTop('Learners', 'Inspect a learner record',
      'Review the behaviors behind an anonymized student’s assigned profile.')
      + filters()
      + `<section class="card panel"><div class="panel-head"><div><h2>Learner records</h2><p>A student can appear in more than one module presentation</p></div><span class="panel-tag">MODEL ${state.model}</span></div>
        <form class="search-row" id="learnerForm">
          <label class="field">Student ID <input type="search" id="learnerSearch" placeholder="Search anonymized ID" value="${escapeHTML(state.query)}"></label>
          <label class="field">Profile <select id="learnerClusterSelect"><option value="All">All profiles</option>${profileNames().map((name,i) => `<option value="${i}" ${state.learnerCluster === String(i) ? 'selected' : ''}>${escapeHTML(name)}</option>`).join('')}</select></label>
          <button class="primary-button" type="submit">Search records</button>
          <span class="sample-pill">Prototype sample: ${number(records.length)} matching rows</span>
        </form>
        ${records.length ? `<div class="table-wrap"><table class="data-table"><thead><tr><th>Student ID</th><th>Module</th><th>Presentation</th><th>Assigned profile</th><th>Clicks</th><th>Active days</th></tr></thead><tbody>
          ${shown.map(row => `<tr class="${chosen && learnerKey(row) === learnerKey(chosen) ? 'selected' : ''}"><td><button type="button" data-learner="${escapeHTML(learnerKey(row))}">${escapeHTML(row.id)}</button></td><td>${row.module}</td><td>${row.presentation}</td><td>${escapeHTML(profileNames()[row.cluster])}</td><td class="num">${number(row.clicks)}</td><td class="num">${number(row.days)}</td></tr>`).join('')}
          </tbody></table></div><div class="pagination"><span>Page ${state.learnerPage} of ${pages}</span><button type="button" data-page-step="-1" ${state.learnerPage === 1 ? 'disabled' : ''}>Previous</button><button type="button" data-page-step="1" ${state.learnerPage === pages ? 'disabled' : ''}>Next</button></div>`
          : '<div class="empty">No sample records match those filters.</div>'}
      </section>
      ${chosen ? `<section class="card record-detail"><h3>Selected record · ${escapeHTML(chosen.id)} · ${chosen.module} ${chosen.presentation}</h3><p>Model ${state.model}: ${escapeHTML(profileNames()[chosen.cluster])}</p><div class="record-values">
        <span>VLE clicks<strong>${number(chosen.clicks)}</strong></span><span>Active days<strong>${number(chosen.days)}</strong></span><span>Submission rate<strong>${pct(chosen.submission)}</strong></span><span>Average score<strong>${number(chosen.score,1)}</strong></span><span>Late ratio<strong>${pct(chosen.late)}</strong></span>
      </div></section>` : ''}
      <p class="subtle">This design prototype includes sample learner rows. The working Streamlit dashboard uses the full saved assignment file.</p>`;
  }

  function kChart() {
    const points = data.kResults;
    const left = 42, right = 604, top = 23, bottom = 176, minY = .28, maxY = .43;
    const x = k => left + (k - 3) / 5 * (right - left);
    const y = value => bottom - (value - minY) / (maxY - minY) * (bottom - top);
    const path = points.map((item,i) => `${i ? 'L' : 'M'} ${x(item.k).toFixed(1)} ${y(item.silhouette).toFixed(1)}`).join(' ');
    return `<svg class="line-chart" viewBox="0 0 640 215" role="img" aria-label="Silhouette scores for compact feature set from three to eight clusters; selected model has ${model().k} clusters">
      ${[.30,.35,.40].map(value => `<line class="grid" x1="42" x2="604" y1="${y(value)}" y2="${y(value)}"/><text x="4" y="${y(value)+4}">${value.toFixed(2)}</text>`).join('')}
      <path class="line" d="${path}"/>
      ${points.map(item => `<circle class="${item.k === model().k ? 'selected-point' : 'point'}" cx="${x(item.k)}" cy="${y(item.silhouette)}" r="${item.k === model().k ? 8 : 5}"/><text x="${x(item.k)}" y="203" text-anchor="middle">K=${item.k}</text>`).join('')}
    </svg>`;
  }

  function experimentsPage() {
    const current = model();
    const all = current.cohorts['All|All'];
    const a = data.models.A, b = data.models.B;
    return pageTop('Experiments', 'Review the model choices',
      'Compare the selected clustering results and understand why the groups look different.', 'Two saved K-Means models')
      + `<div class="experiment-intro"><div><h2>Choose the model shown across the dashboard</h2><p class="subtle">Model A is selected when the prototype opens.</p></div>
        <div class="segmented" role="group" aria-label="Select model"><button type="button" data-model="A" class="${state.model === 'A' ? 'active' : ''}" aria-pressed="${state.model === 'A'}">Model A · 4 clusters</button><button type="button" data-model="B" class="${state.model === 'B' ? 'active' : ''}" aria-pressed="${state.model === 'B'}">Model B · 3 clusters</button></div></div>
      <div class="stat-grid">
        ${stat('Number of clusters', number(current.k), `Model ${state.model}`)}
        ${stat('Silhouette score', number(current.silhouette,3), 'Higher indicates separation')}
        ${stat('Davies–Bouldin', number(current.davies,3), 'Lower indicates separation')}
        ${stat('Smallest cluster', pct(current.minShare), 'Share of all records')}
      </div>
      <div class="main-grid experiment-grid">
        <section class="card panel"><div class="panel-head"><div><h2>Selected model distribution</h2><p>All 32,593 learner records</p></div><span class="panel-tag">MODEL ${state.model}</span></div>${distribution(all)}</section>
        <section class="card panel"><div class="panel-head"><div><h2>Compact feature profile</h2><p>Standardized cluster means</p></div></div>${heatmap(all)}<p class="subtle">Both models use clicks, active days, submission rate, average score, and late ratio.</p></section>
      </div>
      <div class="chart-grid">
        <section class="card panel"><div class="panel-head"><div><h2>Candidate cluster counts</h2><p>Silhouette score for K = 3 through 8</p></div></div>${kChart()}</section>
        <section class="card panel comparison-table"><div class="panel-head"><div><h2>Model A versus Model B</h2><p>Saved evaluation metrics</p></div></div><div class="table-wrap"><table class="data-table"><thead><tr><th>Measure</th><th class="${state.model === 'A' ? 'selected-column' : ''}">Model A</th><th class="${state.model === 'B' ? 'selected-column' : ''}">Model B</th></tr></thead><tbody>
          <tr><td>Clusters</td><td>${a.k}</td><td>${b.k}</td></tr><tr><td>Silhouette ↑</td><td>${number(a.silhouette,3)}</td><td>${number(b.silhouette,3)}</td></tr><tr><td>Davies–Bouldin ↓</td><td>${number(a.davies,3)}</td><td>${number(b.davies,3)}</td></tr><tr><td>Seed stability ARI ↑</td><td>${number(a.seedAri,3)}</td><td>${number(b.seedAri,3)}</td></tr><tr><td>Smallest cluster</td><td>${pct(a.minShare)}</td><td>${pct(b.minShare)}</td></tr>
        </tbody></table></div></section>
      </div><div class="insight-note"><strong>Modeling note.</strong> Both configurations use the same five features. Their saved metrics describe the full historical OULAD dataset, even when you filter other pages.</div>`;
  }

  function aboutPage() {
    const glossary = [
      ['VLE clicks', 'Total recorded clicks on virtual learning resources.'],
      ['Active days', 'Distinct days with recorded VLE activity.'],
      ['Submission rate', 'Submitted assessments divided by those available for the module presentation.'],
      ['Average assessment score', 'Mean score among assessments with a recorded score.'],
      ['Late submission ratio', 'Share of submissions recorded after their deadline.']
    ];
    return pageTop('About the data', 'Know what the profiles mean',
      'A transparent guide to the source, features, processing, and limits of this dashboard.')
      + `<div class="main-grid"><section class="card panel"><div class="panel-head"><div><h2>Dataset and record definition</h2><p>Historical Open University Learning Analytics Dataset</p></div></div><p class="subtle">Each learner record represents one student in one module presentation. The same anonymized student ID can occur in more than one presentation. The dashboard uses saved results from a fixed OULAD dataset; there is no upload or live connection.</p></section>
      <section class="card panel"><div class="panel-head"><div><h2>What the model does</h2><p>Descriptive K-Means clustering</p></div></div><p class="subtle">Model A forms four groups and Model B forms three. Profile names were assigned after examining group averages. A label is a summary of recorded behavior, not a diagnosis or prediction.</p></section></div>
      <section class="section-gap"><div class="panel-head"><div><h2>Feature glossary</h2><p>The five inputs shared by Models A and B</p></div></div><div class="feature-list">${glossary.map(([name,description]) => `<div class="card feature-card"><strong>${name}</strong><span>${description}</span></div>`).join('')}</div></section>
      <section class="section-gap"><div class="panel-head"><div><h2>From data to dashboard</h2><p>The main steps in the saved experiment</p></div></div><div class="process-list"><div class="card process-item"><strong>Combine records</strong><span>Aggregate VLE and assessment activity per learner record.</span></div><div class="card process-item"><strong>Prepare features</strong><span>Fill missing modeling values, transform counts, and standardize.</span></div><div class="card process-item"><strong>Group behavior</strong><span>Run K-Means with candidate cluster counts.</span></div><div class="card process-item"><strong>Interpret groups</strong><span>Compare metrics and profile averages before labeling.</span></div></div></section>
      <div class="callout section-gap"><strong>Use with care.</strong> Clusters reflect the available VLE and assessment records. They do not measure ability, motivation, or the cause of an individual learner's activity pattern. Educators should interpret them with course context.</div>`;
  }

  function render() {
    document.querySelectorAll('[data-page]').forEach(button => {
      const active = button.dataset.page === state.page;
      button.classList.toggle('active', active);
      if (active) button.setAttribute('aria-current', 'page');
      else button.removeAttribute('aria-current');
    });
    document.getElementById('breadcrumbPage').textContent = labels[state.page].toUpperCase();
    document.getElementById('activeModelText').textContent = `Model ${state.model} · ${model().k} clusters`;
    main.innerHTML = ({overview, profiles: profilePage, learners: learnerPage, experiments: experimentsPage, about: aboutPage})[state.page]();
  }

  document.addEventListener('click', event => {
    const target = event.target.closest('button');
    if (!target) return;
    if (target.dataset.page) { window.location.hash = target.dataset.page; }
    else if (target.id === 'activeModelButton') { window.location.hash = 'experiments'; }
    else if (target.dataset.model) { state.model = target.dataset.model; state.profile = 0; state.learnerCluster = 'All'; state.selectedLearner = null; render(); }
    else if (target.dataset.profile != null) { state.profile = Number(target.dataset.profile); render(); }
    else if (target.dataset.resetFilters != null) { state.module = 'All'; state.presentation = 'All'; state.learnerPage = 1; render(); }
    else if (target.dataset.learner) { state.selectedLearner = target.dataset.learner; render(); }
    else if (target.dataset.pageStep) { state.learnerPage += Number(target.dataset.pageStep); state.selectedLearner = null; render(); }
  });

  document.addEventListener('change', event => {
    const id = event.target.id;
    if (id === 'moduleSelect') { state.module = event.target.value; state.presentation = 'All'; state.learnerPage = 1; state.selectedLearner = null; render(); }
    else if (id === 'presentationSelect') { state.presentation = event.target.value; state.learnerPage = 1; state.selectedLearner = null; render(); }
    else if (id === 'featureSelect') { state.feature = event.target.value; render(); }
    else if (id === 'learnerClusterSelect') { state.learnerCluster = event.target.value; state.learnerPage = 1; state.selectedLearner = null; render(); }
  });

  document.addEventListener('submit', event => {
    if (event.target.id !== 'learnerForm') return;
    event.preventDefault();
    state.query = document.getElementById('learnerSearch').value.trim();
    state.learnerPage = 1;
    state.selectedLearner = null;
    render();
  });

  window.addEventListener('hashchange', () => {
    const nextPage = window.location.hash.slice(1);
    state.page = labels[nextPage] ? nextPage : 'overview';
    render();
    main.focus({preventScroll:true});
    window.scrollTo(0,0);
  });

  render();
})();
