/* BloodBridge AI — Interactive Showcase Demo UI & SVG Chart Renderer */
(function () {
  "use strict";

  const E = window.BloodBridgeEngine;
  const THRESHOLD_STORAGE_KEY = "bloodbridge_demo_thresholds_v1";
  const THEME_STORAGE_KEY = "bloodbridge_demo_theme_v1";
  const RT_CONFIG_STORAGE_KEY = "bloodbridge_demo_realtime_cfg_v1";

  const state = {
    bundle: null,
    donors: [],
    donorOrigin: "REAL_PUBLIC_BENCHMARK (UCI transfusion.data)",
    demandRecords: [],
    demandIsCustom: false,
    demandOrigin: "SYNTHETIC_DEMO",
    batches: [],
    invOrigin: "SYNTHETIC_DEMO",
    movements: [],
    thresholds: {},
    overviewHorizon: 14,
    demandGroup: "ALL",
    demandHorizon: 14,
    modelThreshold: 0.5,
    rtTimer: null,
    rtActive: false,
  };

  // ---- Utilities ----
  const $ = (id) => document.getElementById(id);
  const fmtInt = (n) => Math.round(Number(n) || 0).toLocaleString("en-US");
  const fmtNum = (n, d = 1) => (Number(n) || 0).toLocaleString("en-US", { minimumFractionDigits: d, maximumFractionDigits: d });
  const fmtPct = (v, d = 1) => `${((Number(v) || 0) * 100).toFixed(d)}%`;
  const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

  function riskBadge(level) {
    if (level === "Critical" || level === "Severe") return `<span class="badge badge-crit">${esc(level)}</span>`;
    if (level === "Warning" || level === "Low Stock" || level === "Moderate" || level === "Elevated" || level === "Watch") {
      return `<span class="badge badge-syn">${esc(level)}</span>`;
    }
    return `<span class="badge badge-real">${esc(level)}</span>`;
  }

  function cssVar(name) {
    return getComputedStyle(document.documentElement).getPropertyValue(name).trim();
  }

  // ---- Theme ----
  function applyTheme(theme) {
    document.documentElement.setAttribute("data-theme", theme);
    $("theme-icon").textContent = theme === "dark" ? "☀️" : "🌙";
    $("theme-label").textContent = theme === "dark" ? "Light" : "Dark";
    try { localStorage.setItem(THEME_STORAGE_KEY, theme); } catch (_) {}
    if (state.bundle) renderAll();
  }

  function initTheme() {
    let saved = "light";
    try { saved = localStorage.getItem(THEME_STORAGE_KEY) || ""; } catch (_) {}
    if (saved !== "dark" && saved !== "light") {
      saved = window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
    }
    applyTheme(saved);
    $("theme-toggle").addEventListener("click", () => {
      const cur = document.documentElement.getAttribute("data-theme");
      applyTheme(cur === "dark" ? "light" : "dark");
    });
  }

  // ---- Tabs (keyboard accessible) ----
  function initTabs() {
    const tabs = Array.from(document.querySelectorAll('[role="tab"]'));
    function activate(tab) {
      for (const t of tabs) {
        const selected = t === tab;
        t.setAttribute("aria-selected", selected ? "true" : "false");
        t.setAttribute("tabindex", selected ? "0" : "-1");
        const panel = $(t.getAttribute("aria-controls"));
        if (panel) {
          panel.classList.toggle("active", selected);
          panel.hidden = !selected;
        }
      }
      if (state.bundle) renderActiveTab();
    }
    tabs.forEach((tab, idx) => {
      tab.addEventListener("click", () => activate(tab));
      tab.addEventListener("keydown", (e) => {
        if (e.key === "ArrowRight") {
          e.preventDefault();
          const next = tabs[(idx + 1) % tabs.length];
          next.focus();
          activate(next);
        } else if (e.key === "ArrowLeft") {
          e.preventDefault();
          const prev = tabs[(idx - 1 + tabs.length) % tabs.length];
          prev.focus();
          activate(prev);
        } else if (e.key === "Home") {
          e.preventDefault();
          tabs[0].focus();
          activate(tabs[0]);
        } else if (e.key === "End") {
          e.preventDefault();
          tabs[tabs.length - 1].focus();
          activate(tabs[tabs.length - 1]);
        }
      });
    });
  }

  // ---- SVG Chart Helpers ----
  function svgGroupedBars(container, labels, series, opts = {}) {
    const W = 580, H = opts.height || 260;
    const padL = 44, padR = 14, padT = 18, padB = 42;
    const cw = W - padL - padR, ch = H - padT - padB;
    const maxVal = Math.max(1, ...series.flatMap((s) => s.values));
    const axisCol = cssVar("--border");
    const textCol = cssVar("--text-muted");
    const groupW = cw / Math.max(labels.length, 1);
    const barW = Math.min(26, (groupW * 0.72) / series.length);

    let out = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(opts.ariaLabel || "Bar chart")}">`;
    for (let g = 0; g <= 4; g++) {
      const y = padT + ch - (g / 4) * ch;
      const val = Math.round((g / 4) * maxVal);
      out += `<line x1="${padL}" y1="${y}" x2="${W - padR}" y2="${y}" stroke="${axisCol}" stroke-dasharray="3,3" />`;
      out += `<text x="${padL - 7}" y="${y + 4}" text-anchor="end" font-size="10" fill="${textCol}">${val}${opts.suffix || ""}</text>`;
    }
    labels.forEach((lbl, i) => {
      const gx = padL + i * groupW + (groupW - barW * series.length) / 2;
      series.forEach((s, si) => {
        const v = Math.max(0, s.values[i] || 0);
        const bh = (v / maxVal) * ch;
        const x = gx + si * barW;
        const y = padT + ch - bh;
        out += `<rect x="${x.toFixed(1)}" y="${y.toFixed(1)}" width="${(barW - 2).toFixed(1)}" height="${bh.toFixed(1)}" rx="3" fill="${s.color}"><title>${esc(lbl)} · ${esc(s.name)}: ${v}${opts.suffix || ""}</title></rect>`;
      });
      const cx = padL + i * groupW + groupW / 2;
      const shortLbl = lbl.length > 10 ? lbl.slice(0, 9) + "…" : lbl;
      out += `<text x="${cx.toFixed(1)}" y="${H - padB + 16}" text-anchor="middle" font-size="10" fill="${textCol}">${esc(shortLbl)}</text>`;
    });
    out += `</svg>`;
    if (series.length > 1) {
      out += `<div class="chart-legend">${series.map((s) => `<span><span class="legend-dot" style="background:${s.color};"></span>${esc(s.name)}</span>`).join("")}</div>`;
    }
    container.innerHTML = out;
  }

  function svgHorizontalBars(container, items, opts = {}) {
    const W = 520;
    const rowH = 30;
    const padL = opts.padL || 152, padR = 52, padT = 10, padB = 14;
    const H = padT + padB + items.length * rowH;
    const cw = W - padL - padR;
    const maxVal = Math.max(0.0001, opts.maxVal || Math.max(...items.map((x) => x.value)));
    const textCol = cssVar("--text");
    const mutedCol = cssVar("--text-muted");
    const trackCol = cssVar("--surface-alt");

    let out = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(opts.ariaLabel || "Horizontal bar chart")}">`;
    items.forEach((it, idx) => {
      const y = padT + idx * rowH;
      const bw = Math.max(2, (Math.max(0, it.value) / maxVal) * cw);
      out += `<text x="${padL - 8}" y="${y + 16}" text-anchor="end" font-size="11" fill="${textCol}">${esc(it.label)}</text>`;
      out += `<rect x="${padL}" y="${y + 5}" width="${cw}" height="16" rx="4" fill="${trackCol}" />`;
      out += `<rect x="${padL}" y="${y + 5}" width="${bw.toFixed(1)}" height="16" rx="4" fill="${it.color || cssVar("--teal")}"><title>${esc(it.label)}: ${esc(it.display)}</title></rect>`;
      out += `<text x="${padL + cw + 6}" y="${y + 17}" font-size="11" font-weight="600" fill="${mutedCol}">${esc(it.display)}</text>`;
    });
    out += `</svg>`;
    container.innerHTML = out;
  }

  function svgForecastChart(container, history, forecast) {
    const W = 680, H = 285;
    const padL = 44, padR = 16, padT = 18, padB = 38;
    const cw = W - padL - padR, ch = H - padT - padB;
    const hPts = history.slice(-75);
    const totalN = hPts.length + forecast.length;
    const allVals = [
      ...hPts.map((p) => p.units),
      ...forecast.map((p) => p.upper_95),
      ...forecast.map((p) => p.lower_95),
    ];
    const maxY = Math.max(10, Math.ceil(Math.max(...allVals) * 1.12));
    const xAt = (i) => padL + (i / Math.max(totalN - 1, 1)) * cw;
    const yAt = (v) => padT + ch - (Math.max(0, v) / maxY) * ch;

    const axisCol = cssVar("--border");
    const textCol = cssVar("--text-muted");
    const navyCol = cssVar("--navy");
    const crimCol = cssVar("--crimson");

    let out = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Demand history and forecast with prediction intervals">`;
    for (let g = 0; g <= 4; g++) {
      const val = Math.round((g / 4) * maxY);
      const y = yAt(val);
      out += `<line x1="${padL}" y1="${y}" x2="${W - padR}" y2="${y}" stroke="${axisCol}" stroke-dasharray="3,3" />`;
      out += `<text x="${padL - 7}" y="${y + 4}" text-anchor="end" font-size="10" fill="${textCol}">${val}</text>`;
    }

    if (forecast.length > 0 && hPts.length > 0) {
      const splitX = xAt(hPts.length - 1);
      out += `<line x1="${splitX.toFixed(1)}" y1="${padT}" x2="${splitX.toFixed(1)}" y2="${padT + ch}" stroke="${textCol}" stroke-dasharray="4,4" />`;

      // 95% CI polygon
      const up95 = forecast.map((p, i) => `${xAt(hPts.length + i).toFixed(1)},${yAt(p.upper_95).toFixed(1)}`).join(" ");
      const lo95 = [...forecast].reverse().map((p, i) => `${xAt(totalN - 1 - i).toFixed(1)},${yAt(p.lower_95).toFixed(1)}`).join(" ");
      out += `<polygon points="${up95} ${lo95}" fill="${crimCol}" fill-opacity="0.14" />`;

      // 80% CI polygon
      const up80 = forecast.map((p, i) => `${xAt(hPts.length + i).toFixed(1)},${yAt(p.upper_80).toFixed(1)}`).join(" ");
      const lo80 = [...forecast].reverse().map((p, i) => `${xAt(totalN - 1 - i).toFixed(1)},${yAt(p.lower_80).toFixed(1)}`).join(" ");
      out += `<polygon points="${up80} ${lo80}" fill="${crimCol}" fill-opacity="0.22" />`;
    }

    // History line
    const hLine = hPts.map((p, i) => `${xAt(i).toFixed(1)},${yAt(p.units).toFixed(1)}`).join(" ");
    out += `<polyline fill="none" stroke="${navyCol}" stroke-width="2" points="${hLine}" />`;

    // Forecast line connected to last history point
    if (forecast.length > 0 && hPts.length > 0) {
      const fPts = [
        `${xAt(hPts.length - 1).toFixed(1)},${yAt(hPts[hPts.length - 1].units).toFixed(1)}`,
        ...forecast.map((p, i) => `${xAt(hPts.length + i).toFixed(1)},${yAt(p.forecast).toFixed(1)}`),
      ].join(" ");
      out += `<polyline fill="none" stroke="${crimCol}" stroke-width="2.4" stroke-dasharray="5,3" points="${fPts}" />`;
    }

    // X-axis date ticks
    const tickIdxs = [0, Math.floor(hPts.length / 2), hPts.length - 1, totalN - 1].filter((v, i, a) => v >= 0 && v < totalN && a.indexOf(v) === i);
    tickIdxs.forEach((ti) => {
      const lbl = ti < hPts.length ? hPts[ti].date : forecast[ti - hPts.length].date;
      out += `<text x="${xAt(ti).toFixed(1)}" y="${H - 12}" text-anchor="middle" font-size="10" fill="${textCol}">${esc(lbl.slice(5))}</text>`;
    });

    out += `</svg>`;
    out += `<div class="chart-legend">
      <span><span class="legend-dot" style="background:${navyCol};"></span>Historical demand</span>
      <span><span class="legend-dot" style="background:${crimCol};"></span>Forecast mean</span>
      <span><span class="legend-dot" style="background:${crimCol};opacity:0.35;"></span>80% &amp; 95% interval</span>
    </div>`;
    container.innerHTML = out;
  }

  function svgROC(container, rocCurves) {
    const W = 440, H = 300;
    const padL = 44, padR = 16, padT = 16, padB = 38;
    const cw = W - padL - padR, ch = H - padT - padB;
    const xAt = (v) => padL + v * cw;
    const yAt = (v) => padT + ch - v * ch;
    const palette = [cssVar("--crimson"), cssVar("--teal"), cssVar("--amber"), "#6366f1"];
    const axisCol = cssVar("--border");
    const textCol = cssVar("--text-muted");

    let out = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="ROC Curves">`;
    for (let g = 0; g <= 4; g++) {
      const v = g * 0.25;
      out += `<line x1="${padL}" y1="${yAt(v)}" x2="${W - padR}" y2="${yAt(v)}" stroke="${axisCol}" stroke-dasharray="3,3" />`;
      out += `<text x="${padL - 7}" y="${yAt(v) + 4}" text-anchor="end" font-size="10" fill="${textCol}">${v.toFixed(2)}</text>`;
      out += `<text x="${xAt(v)}" y="${H - 18}" text-anchor="middle" font-size="10" fill="${textCol}">${v.toFixed(2)}</text>`;
    }
    out += `<line x1="${xAt(0)}" y1="${yAt(0)}" x2="${xAt(1)}" y2="${yAt(1)}" stroke="${textCol}" stroke-dasharray="4,4" />`;
    const names = Object.keys(rocCurves);
    names.forEach((name, idx) => {
      const c = rocCurves[name];
      const pts = c.fpr.map((x, i) => `${xAt(x).toFixed(1)},${yAt(c.tpr[i]).toFixed(1)}`).join(" ");
      out += `<polyline fill="none" stroke="${palette[idx % palette.length]}" stroke-width="2" points="${pts}" />`;
    });
    out += `<text x="${W / 2}" y="${H - 3}" text-anchor="middle" font-size="10" fill="${textCol}">False Positive Rate</text>`;
    out += `</svg>`;
    out += `<div class="chart-legend">${names.map((n, i) => `<span><span class="legend-dot" style="background:${palette[i % palette.length]};"></span>${esc(n)}</span>`).join("")}</div>`;
    container.innerHTML = out;
  }

  function svgCalibration(container, cal) {
    const W = 440, H = 300;
    const padL = 44, padR = 16, padT = 16, padB = 38;
    const cw = W - padL - padR, ch = H - padT - padB;
    const xAt = (v) => padL + v * cw;
    const yAt = (v) => padT + ch - v * ch;
    const axisCol = cssVar("--border");
    const textCol = cssVar("--text-muted");
    const teal = cssVar("--teal");

    let out = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Calibration Curve">`;
    for (let g = 0; g <= 4; g++) {
      const v = g * 0.25;
      out += `<line x1="${padL}" y1="${yAt(v)}" x2="${W - padR}" y2="${yAt(v)}" stroke="${axisCol}" stroke-dasharray="3,3" />`;
      out += `<text x="${padL - 7}" y="${yAt(v) + 4}" text-anchor="end" font-size="10" fill="${textCol}">${v.toFixed(2)}</text>`;
      out += `<text x="${xAt(v)}" y="${H - 18}" text-anchor="middle" font-size="10" fill="${textCol}">${v.toFixed(2)}</text>`;
    }
    out += `<line x1="${xAt(0)}" y1="${yAt(0)}" x2="${xAt(1)}" y2="${yAt(1)}" stroke="${textCol}" stroke-dasharray="4,4" />`;
    const pts = cal.prob_pred.map((x, i) => `${xAt(x).toFixed(1)},${yAt(cal.prob_true[i]).toFixed(1)}`).join(" ");
    out += `<polyline fill="none" stroke="${teal}" stroke-width="2.4" points="${pts}" />`;
    cal.prob_pred.forEach((x, i) => {
      out += `<circle cx="${xAt(x).toFixed(1)}" cy="${yAt(cal.prob_true[i]).toFixed(1)}" r="4.5" fill="${teal}"><title>Pred ${x.toFixed(3)} vs Obs ${cal.prob_true[i].toFixed(3)}</title></circle>`;
    });
    out += `<text x="${W / 2}" y="${H - 3}" text-anchor="middle" font-size="10" fill="${textCol}">Mean Predicted Probability</text>`;
    out += `</svg>`;
    out += `<div class="chart-legend"><span><span class="legend-dot" style="background:${teal};"></span>Calibrated Brier: ${cal.calibrated_brier.toFixed(4)} (Raw: ${cal.raw_brier.toFixed(4)})</span></div>`;
    container.innerHTML = out;
  }

  // ---- Computed helpers ----
  function getForecastByGroup(horizon) {
    if (!state.demandIsCustom) {
      return state.bundle.demand.forecasts_by_group[String(horizon)];
    }
    const out = {};
    for (const bg of E.BLOOD_GROUPS) {
      const daily = E.prepareDailySeries(state.demandRecords, bg);
      const fc = E.forecastClientBaseline(daily, horizon, "ma7");
      const total = fc.reduce((a, r) => a + r.forecast, 0);
      out[bg] = {
        best_model: "7-Day Moving Avg (Live JS)",
        expected_total_demand: Math.round(total * 10) / 10,
        daily_avg_forecast: Math.round((total / horizon) * 100) / 100,
        lower_95_total: Math.round(fc.reduce((a, r) => a + r.lower_95, 0) * 10) / 10,
        upper_95_total: Math.round(fc.reduce((a, r) => a + r.upper_95, 0) * 10) / 10,
        history: daily.slice(-90),
        forecast: fc,
        model_comparison: [],
      };
    }
    return out;
  }

  function getActivePlan(horizon) {
    const invSum = E.computeInventorySummary(state.batches, state.thresholds, state.bundle.meta.reference_date);
    const fcByGroup = getForecastByGroup(horizon);
    return E.buildIntegratedSupplyPlan(invSum, fcByGroup, horizon);
  }

  function kpiHTML(label, value, sub, accent = "") {
    return `<div class="kpi-card ${accent}"><div class="kpi-label">${esc(label)}</div><div class="kpi-value">${esc(value)}</div><div class="kpi-sub">${esc(sub)}</div></div>`;
  }

  // ---- Renderers ----
  function renderOverview() {
    const h = state.overviewHorizon;
    const segmented = E.segmentDonorsRFM(state.donors);
    const segSum = E.groupSummary(segmented, "segment");
    const posRate = segmented.reduce((a, r) => a + r.target, 0) / Math.max(segmented.length, 1);
    const plan = getActivePlan(h);
    const totalFc = plan.reduce((a, r) => a + r.forecast_demand, 0);
    const totalUsable = plan.reduce((a, r) => a + r.usable_units, 0);
    const attention = plan.filter((r) => r.shortage_risk !== "Healthy").length;

    $("overview-kpis").innerHTML = [
      kpiHTML("Donors in Dataset", fmtInt(segmented.length), state.donorOrigin.includes("REAL") ? "Real UCI benchmark" : "Uploaded CSV"),
      kpiHTML("Observed Return Rate", fmtPct(posRate), "Historical binary target", "navy"),
      kpiHTML(`${h}-Day Forecast Demand`, fmtInt(totalFc), state.demandIsCustom ? "Uploaded CSV (MA7)" : "Synthetic demo", "crimson"),
      kpiHTML("Usable Inventory", fmtInt(totalUsable), state.invOrigin === "USER_UPLOAD" ? "Uploaded CSV" : "Excludes expired batches"),
      kpiHTML("Groups Needing Attention", String(attention), "Warning or Critical risk", attention > 0 ? "crimson" : ""),
    ].join("");

    const order = E.BLOOD_GROUPS;
    const orderedPlan = [...plan].sort((a, b) => order.indexOf(a.blood_group) - order.indexOf(b.blood_group));
    svgGroupedBars(
      $("overview-bar-chart"),
      orderedPlan.map((r) => r.blood_group),
      [
        { name: "Usable Stock", values: orderedPlan.map((r) => r.usable_units), color: cssVar("--teal") },
        { name: `${h}d Forecast`, values: orderedPlan.map((r) => Math.round(r.forecast_demand)), color: cssVar("--crimson") },
      ],
      { ariaLabel: "Usable stock vs forecast demand by blood group" }
    );

    svgHorizontalBars(
      $("overview-segment-chart"),
      segSum.map((s) => ({
        label: s.label,
        value: s.observed_return_rate * 100,
        display: fmtPct(s.observed_return_rate),
        color: cssVar("--teal"),
      })),
      { maxVal: 100, ariaLabel: "Donor return rate by RFM segment" }
    );

    $("overview-risk-table").innerHTML = `<table>
      <thead><tr><th>Group</th><th>Usable</th><th>${h}d Forecast</th><th>Net Balance</th><th>Days Supply</th><th>Expiring 7d</th><th>Risk</th><th>Planning Note</th></tr></thead>
      <tbody>${plan.map((r) => `<tr>
        <td><strong>${esc(r.blood_group)}</strong></td>
        <td>${fmtInt(r.usable_units)}</td>
        <td>${fmtNum(r.forecast_demand)}</td>
        <td>${r.projected_net_balance >= 0 ? "+" : ""}${fmtNum(r.projected_net_balance)}</td>
        <td>${r.est_days_of_supply >= 999 ? "—" : fmtNum(r.est_days_of_supply)}</td>
        <td>${fmtInt(r.expiring_7d)}</td>
        <td>${riskBadge(r.shortage_risk)}</td>
        <td class="wrap">${esc(r.planning_opportunity)}</td>
      </tr>`).join("")}</tbody>
    </table>`;
  }

  function renderDonors() {
    const seg = E.segmentDonorsRFM(state.donors);
    const segSum = E.groupSummary(seg, "segment");
    const recSum = E.groupSummary(seg, "recency_bucket", ["0–2 mo", "3–6 mo", "7–12 mo", "13–24 mo", "25+ mo"]);
    const tenSum = E.groupSummary(seg, "tenure_cohort", ["0–12 mo", "13–24 mo", "25–48 mo", "49–72 mo", "73+ mo"]);
    const posRate = seg.reduce((a, r) => a + r.target, 0) / Math.max(seg.length, 1);
    const avgEng = seg.reduce((a, r) => a + r.engagement_score, 0) / Math.max(seg.length, 1);
    const avgFreq = seg.reduce((a, r) => a + r.frequency, 0) / Math.max(seg.length, 1);

    $("donor-origin-badge").textContent = state.donorOrigin.includes("REAL")
      ? `Real UCI Benchmark · ${seg.length} rows`
      : `Uploaded CSV · ${seg.length} rows`;

    $("donor-kpis").innerHTML = [
      kpiHTML("Donor Records", fmtInt(seg.length), "Collinear monetary dropped"),
      kpiHTML("Return Rate", fmtPct(posRate), "Target == 1 share", "navy"),
      kpiHTML("Avg Engagement Score", fmtNum(avgEng, 1), "0–100 behavioural score"),
      kpiHTML("Avg Donations", fmtNum(avgFreq, 1), "Historical frequency", "amber"),
    ].join("");

    svgHorizontalBars(
      $("donor-seg-chart"),
      segSum.map((s) => ({ label: s.label, value: s.observed_return_rate * 100, display: fmtPct(s.observed_return_rate), color: cssVar("--teal") })),
      { maxVal: 100, ariaLabel: "Observed return rate by RFM segment" }
    );
    svgGroupedBars(
      $("donor-rec-chart"),
      recSum.map((r) => r.label),
      [{ name: "Return Rate %", values: recSum.map((r) => Math.round(r.observed_return_rate * 1000) / 10), color: cssVar("--crimson") }],
      { suffix: "%", ariaLabel: "Observed return rate by recency bucket" }
    );

    $("donor-seg-table").innerHTML = `<table>
      <thead><tr><th>Segment</th><th>Donors</th><th>Share</th><th>Avg Recency</th><th>Avg Freq</th><th>Avg Engagement</th><th>Return Rate</th></tr></thead>
      <tbody>${segSum.map((s) => `<tr>
        <td><strong>${esc(s.label)}</strong></td>
        <td>${fmtInt(s.donor_count)}</td>
        <td>${fmtNum(s.share_pct)}%</td>
        <td>${fmtNum(s.avg_recency_mo)} mo</td>
        <td>${fmtNum(s.avg_frequency)}</td>
        <td>${fmtNum(s.avg_engagement_score)}</td>
        <td>${fmtPct(s.observed_return_rate)}</td>
      </tr>`).join("")}</tbody>
    </table>`;

    $("donor-tenure-table").innerHTML = `<table>
      <thead><tr><th>Tenure Cohort</th><th>Donors</th><th>Share</th><th>Avg Recency</th><th>Avg Freq</th><th>Return Rate</th></tr></thead>
      <tbody>${tenSum.map((s) => `<tr>
        <td><strong>${esc(s.label)}</strong></td>
        <td>${fmtInt(s.donor_count)}</td>
        <td>${fmtNum(s.share_pct)}%</td>
        <td>${fmtNum(s.avg_recency_mo)} mo</td>
        <td>${fmtNum(s.avg_frequency)}</td>
        <td>${fmtPct(s.observed_return_rate)}</td>
      </tr>`).join("")}</tbody>
    </table>`;
  }

  function renderDemand() {
    const bg = $("demand-group").value;
    const h = Number($("demand-horizon").value);
    state.demandGroup = bg;
    state.demandHorizon = h;

    let fcObj, surges;
    if (!state.demandIsCustom) {
      fcObj = bg === "ALL"
        ? state.bundle.demand.forecasts_all[String(h)]
        : state.bundle.demand.forecasts_by_group[String(h)][bg];
      surges = state.bundle.demand.surges_z2;
      $("demand-origin-badge").textContent = "Synthetic Demo · Precomputed Python ML";
      $("demand-origin-badge").className = "badge badge-syn";
    } else {
      const daily = E.prepareDailySeries(state.demandRecords, bg);
      const fc = E.forecastClientBaseline(daily, h, "ma7");
      fcObj = {
        best_model: "7-Day Moving Avg (Live JS)",
        expected_total_demand: Math.round(fc.reduce((a, r) => a + r.forecast, 0) * 10) / 10,
        residual_std: 0,
        history: daily.slice(-120),
        forecast: fc,
        model_comparison: [],
      };
      surges = E.detectDemandSurges(E.prepareDailySeries(state.demandRecords, "ALL"), 2.0).slice(0, 20);
      $("demand-origin-badge").textContent = "Uploaded CSV · Live JS MA7";
      $("demand-origin-badge").className = "badge badge-real";
    }

    $("demand-chart-title").textContent = `${bg === "ALL" ? "Total" : bg} Daily Demand & ${h}-Day Forecast (${fcObj.best_model})`;
    $("demand-kpis").innerHTML = [
      kpiHTML("Selected Model", fcObj.best_model, state.demandIsCustom ? "Client baseline" : "Lowest CV MAE", "navy"),
      kpiHTML(`${h}-Day Total`, fmtNum(fcObj.expected_total_demand), "Expected units demanded", "crimson"),
      kpiHTML("Daily Avg Forecast", fmtNum(fcObj.expected_total_demand / h), "Units / day"),
      kpiHTML("Surges Detected", String(surges.length), "Days with z-score ≥ 2.0", "amber"),
    ].join("");

    svgForecastChart($("demand-line-chart"), fcObj.history, fcObj.forecast);

    if (fcObj.model_comparison && fcObj.model_comparison.length > 0) {
      $("demand-comp-table").innerHTML = `<table>
        <thead><tr><th>Model</th><th>MAE</th><th>RMSE</th><th>WAPE %</th><th>Folds</th></tr></thead>
        <tbody>${fcObj.model_comparison.map((m, i) => `<tr>
          <td>${i === 0 ? `<strong>${esc(m.model)} ★</strong>` : esc(m.model)}</td>
          <td>${m.mae === null ? "—" : fmtNum(m.mae, 2)}</td>
          <td>${m.rmse === null ? "—" : fmtNum(m.rmse, 2)}</td>
          <td>${m.wape_pct === null ? "—" : `${fmtNum(m.wape_pct, 2)}%`}</td>
          <td>${m.folds}</td>
        </tr>`).join("")}</tbody>
      </table>`;
    } else {
      $("demand-comp-table").innerHTML = `<div style="padding:14px;" class="small">Full 4-model chronological CV (<code>Holt-Winters</code>, <code>Ridge Lag ML</code>) runs on the default sample or in the local Python app. Uploaded CSVs use live 7-Day Moving Average forecasting in the browser.</div>`;
    }

    $("demand-surge-table").innerHTML = surges.length
      ? `<table><thead><tr><th>Date</th><th>Units</th><th>14d Mean</th><th>z-score</th></tr></thead><tbody>${surges.slice(0, 12).map((s) => `<tr>
          <td>${esc(s.date)}</td><td>${fmtInt(s.units_demanded)}</td><td>${fmtNum(s.rolling_mean)}</td><td><strong>${fmtNum(s.z_score, 2)}</strong></td>
        </tr>`).join("")}</tbody></table>`
      : `<div style="padding:14px;" class="small">No demand surge days exceeded z ≥ 2.0.</div>`;
  }

  function renderInventory() {
    const refDate = state.bundle.meta.reference_date;
    const summary = E.computeInventorySummary(state.batches, state.thresholds, refDate);
    const expiry = E.computeExpiryBuckets(state.batches, refDate);
    const movDaily = E.summarizeMovements(state.movements).slice(-30);

    const totalUsable = summary.reduce((a, r) => a + r.usable_units, 0);
    const totalExpired = summary.reduce((a, r) => a + r.expired_units, 0);
    const totalExp7 = summary.reduce((a, r) => a + r.expiring_7d, 0);
    const reorderCount = summary.filter((r) => r.reorder_recommended).length;

    $("inv-origin-badge").textContent = `${state.invOrigin === "USER_UPLOAD" ? "Uploaded CSV" : "Synthetic Demo"} · ${state.batches.length} batches`;

    $("inv-kpis").innerHTML = [
      kpiHTML("Usable Units", fmtInt(totalUsable), "Across all blood groups"),
      kpiHTML("Expiring ≤ 7 Days", fmtInt(totalExp7), "Priority utilization window", "amber"),
      kpiHTML("Expired Units", fmtInt(totalExpired), "Excluded from usable", totalExpired > 0 ? "crimson" : ""),
      kpiHTML("Reorder Flags", String(reorderCount), "Below min threshold", reorderCount > 0 ? "crimson" : ""),
    ].join("");

    const bucketColors = {
      "Expired": cssVar("--crimson"),
      "0–3 Days (Critical)": "#dc2626",
      "4–7 Days (High)": cssVar("--amber"),
      "8–14 Days (Moderate)": "#0284c7",
      "15+ Days (Healthy)": cssVar("--teal"),
    };
    svgHorizontalBars(
      $("inv-expiry-chart"),
      expiry.summary.map((b) => ({ label: b.bucket, value: b.units, display: `${fmtInt(b.units)} u`, color: bucketColors[b.bucket] || cssVar("--teal") })),
      { padL: 140, ariaLabel: "Inventory shelf-life expiry buckets" }
    );

    svgGroupedBars(
      $("inv-movement-chart"),
      movDaily.slice(-14).map((m) => m.date.slice(5)),
      [
        { name: "IN", values: movDaily.slice(-14).map((m) => m.IN), color: cssVar("--teal") },
        { name: "OUT", values: movDaily.slice(-14).map((m) => m.OUT), color: cssVar("--crimson") },
      ],
      { ariaLabel: "Recent daily IN and OUT stock movements" }
    );

    $("inv-summary-table").innerHTML = `<table>
      <thead><tr><th>Group</th><th>Usable</th><th>Expiring 7d</th><th>Expired</th><th>Min Threshold (Edit)</th><th>Coverage</th><th>Status</th></tr></thead>
      <tbody>${summary.map((r) => `<tr>
        <td><strong>${esc(r.blood_group)}</strong></td>
        <td>${fmtInt(r.usable_units)}</td>
        <td>${fmtInt(r.expiring_7d)}</td>
        <td>${fmtInt(r.expired_units)}</td>
        <td><input type="number" min="0" max="1000" step="1" data-thr-group="${esc(r.blood_group)}" value="${r.min_threshold}" style="width:76px;padding:4px 7px;" aria-label="Minimum threshold for ${esc(r.blood_group)}" /></td>
        <td>${fmtNum(r.threshold_coverage_pct)}%</td>
        <td>${riskBadge(r.status)}</td>
      </tr>`).join("")}</tbody>
    </table>`;

    $("inv-summary-table").querySelectorAll("input[data-thr-group]").forEach((inp) => {
      inp.addEventListener("change", () => {
        const bg = inp.getAttribute("data-thr-group");
        const val = Math.max(0, Math.round(Number(inp.value) || 0));
        state.thresholds[bg] = val;
        try { localStorage.setItem(THRESHOLD_STORAGE_KEY, JSON.stringify(state.thresholds)); } catch (_) {}
        renderInventory();
        renderOverview();
      });
    });

    $("inv-batch-table").innerHTML = `<table>
      <thead><tr><th>Batch ID</th><th>Group</th><th>Component</th><th>Units</th><th>Expiry Date</th><th>Days Left</th><th>Bucket</th></tr></thead>
      <tbody>${expiry.batches.slice(0, 40).map((b) => `<tr>
        <td><code>${esc(b.batch_id)}</code></td>
        <td><strong>${esc(b.blood_group)}</strong></td>
        <td>${esc(b.component)}</td>
        <td>${fmtInt(b.units_available)}</td>
        <td>${esc(b.expiry_date)}</td>
        <td>${Number.isNaN(b.days_to_expiry) ? "—" : b.days_to_expiry}</td>
        <td>${esc(b.expiry_bucket)}</td>
      </tr>`).join("")}</tbody>
    </table>`;
  }

  function renderScenario() {
    const params = {
      demand_increase_pct: Number($("sc-demand").value),
      seasonal_increase_pct: Number($("sc-seasonal").value),
      stock_decrease_pct: Number($("sc-stock-loss").value),
      delayed_shipment_units: Number($("sc-delay").value),
      donor_participation_drop_pct: Number($("sc-drop").value),
      specific_group: $("sc-group").value,
      specific_group_surge_pct: Number($("sc-group-surge").value),
      campaign_postponed: $("sc-postponed").checked,
      planned_campaign_units: 60,
    };

    $("sc-demand-val").textContent = `${params.demand_increase_pct}%`;
    $("sc-seasonal-val").textContent = `${params.seasonal_increase_pct}%`;
    $("sc-stock-loss-val").textContent = `${params.stock_decrease_pct}%`;
    $("sc-delay-val").textContent = `${params.delayed_shipment_units}`;
    $("sc-drop-val").textContent = `${params.donor_participation_drop_pct}%`;
    $("sc-group-surge-val").textContent = `${params.specific_group_surge_pct}%`;

    const basePlan = getActivePlan(14);
    const { rows, summary } = E.runWhatIfScenario(basePlan, params);

    $("scenario-kpis").innerHTML = [
      kpiHTML("Scenario Demand", fmtNum(summary.scenario_total_demand), `Base: ${fmtNum(summary.base_total_demand)}`, "crimson"),
      kpiHTML("Scenario Usable Stock", fmtNum(summary.scenario_usable_stock), `Base: ${fmtNum(summary.base_usable_stock)}`),
      kpiHTML("Conservative Gap", fmtNum(summary.scenario_total_gap), `Base gap: ${fmtNum(summary.base_total_gap)}`, summary.scenario_total_gap > 0 ? "crimson" : ""),
      kpiHTML("Hypothetical Inflow", fmtNum(summary.hypothetical_campaign_inflow), params.campaign_postponed ? "Campaign postponed" : "Not counted as stock", "amber"),
      kpiHTML("Groups w/ Gap", `${summary.groups_at_risk_scenario} / ${rows.length}`, `Base: ${summary.groups_at_risk_base}`, summary.groups_at_risk_scenario > summary.groups_at_risk_base ? "crimson" : "navy"),
    ].join("");

    const ordered = [...rows].sort((a, b) => E.BLOOD_GROUPS.indexOf(a.blood_group) - E.BLOOD_GROUPS.indexOf(b.blood_group));
    svgGroupedBars(
      $("scenario-chart"),
      ordered.map((r) => r.blood_group),
      [
        { name: "Scenario Stock", values: ordered.map((r) => Math.round(r.scenario_usable_stock)), color: cssVar("--teal") },
        { name: "Scenario Demand", values: ordered.map((r) => Math.round(r.scenario_demand)), color: cssVar("--crimson") },
      ],
      { ariaLabel: "Scenario usable stock vs scenario demand" }
    );

    $("scenario-table").innerHTML = `<table>
      <thead><tr><th>Group</th><th>Scenario Stock</th><th>Scenario Demand</th><th>Gap (Conservative)</th><th>Hypothetical Inflow</th><th>Balance w/ Drive</th><th>Severity</th></tr></thead>
      <tbody>${rows.map((r) => `<tr>
        <td><strong>${esc(r.blood_group)}</strong></td>
        <td>${fmtNum(r.scenario_usable_stock)}</td>
        <td>${fmtNum(r.scenario_demand)}</td>
        <td>${fmtNum(r.scenario_gap_conservative)}</td>
        <td>+${fmtNum(r.hypothetical_campaign_inflow)}</td>
        <td>${r.scenario_balance_with_campaign >= 0 ? "+" : ""}${fmtNum(r.scenario_balance_with_campaign)}</td>
        <td>${riskBadge(r.scenario_severity)}</td>
      </tr>`).join("")}</tbody>
    </table>`;
  }

  function renderModels() {
    const dm = state.bundle.donor_model;
    const best = dm.metrics[0];
    $("model-kpis").innerHTML = [
      kpiHTML("Selected Model", dm.best_model_name, "Highest CV ROC-AUC", "navy"),
      kpiHTML("CV ROC-AUC", best.cv_roc_auc.toFixed(4), `${dm.train_size} train rows`),
      kpiHTML("Test ROC-AUC", best.test_roc_auc.toFixed(4), `${dm.test_size} holdout rows`, "crimson"),
      kpiHTML("Calibrated Brier", dm.calibration.calibrated_brier.toFixed(4), `Raw: ${dm.calibration.raw_brier.toFixed(4)}`, "amber"),
    ].join("");

    renderThresholdExplorer();
    svgROC($("model-roc-chart"), dm.roc_curves);
    svgCalibration($("model-cal-chart"), dm.calibration);

    svgHorizontalBars(
      $("model-perm-chart"),
      dm.feature_importance.map((f) => ({
        label: f.feature,
        value: Math.max(0, f.importance_mean),
        display: f.importance_mean.toFixed(4),
        color: cssVar("--crimson"),
      })),
      { padL: 158, ariaLabel: "Permutation feature importance" }
    );

    $("model-comp-table").innerHTML = `<table>
      <thead><tr><th>Model</th><th>CV ROC</th><th>CV PR</th><th>Test ROC</th><th>Test F1</th><th>Test Brier</th></tr></thead>
      <tbody>${dm.metrics.map((m, i) => `<tr>
        <td>${i === 0 ? `<strong>${esc(m.model)} ★</strong>` : esc(m.model)}</td>
        <td>${m.cv_roc_auc.toFixed(4)}</td>
        <td>${m.cv_pr_auc.toFixed(4)}</td>
        <td>${m.test_roc_auc.toFixed(4)}</td>
        <td>${m.test_f1.toFixed(4)}</td>
        <td>${m.test_brier.toFixed(4)}</td>
      </tr>`).join("")}</tbody>
    </table>`;
  }

  function renderThresholdExplorer() {
    const dm = state.bundle.donor_model;
    const thr = Number($("threshold-slider").value);
    state.modelThreshold = thr;
    $("threshold-val").textContent = thr.toFixed(2);
    const tm = E.computeThresholdMetrics(dm.y_test, dm.y_prob_calibrated, thr);
    $("threshold-metrics").innerHTML = [
      kpiHTML("Precision", fmtPct(tm.precision), `TP=${tm.tp}, FP=${tm.fp}`),
      kpiHTML("Recall", fmtPct(tm.recall), `FN=${tm.fn}, TN=${tm.tn}`, "crimson"),
      kpiHTML("F1 Score", fmtNum(tm.f1, 3), "Harmonic mean", "navy"),
      kpiHTML("Flagged Rate", fmtPct(tm.predicted_positive_rate), "Holdout predicted positives", "amber"),
    ].join("");
  }

  function renderDataCentre() {
    const camps = state.bundle.inventory.campaigns;
    $("campaigns-table").innerHTML = `<table>
      <thead><tr><th>ID</th><th>Campaign</th><th>Date</th><th>Focus</th><th>Invited</th><th>Attended</th><th>Units</th><th>Response</th><th>Yield</th></tr></thead>
      <tbody>${camps.map((c) => `<tr>
        <td><code>${esc(c.campaign_id)}</code></td>
        <td>${esc(c.campaign_name)}</td>
        <td>${esc(c.start_date)}</td>
        <td>${esc(c.blood_group_focus)}</td>
        <td>${fmtInt(c.invited_count)}</td>
        <td>${fmtInt(c.attended_count)}</td>
        <td>${fmtInt(c.units_collected)}</td>
        <td>${fmtPct(c.response_rate)}</td>
        <td>${fmtPct(c.collection_yield)}</td>
      </tr>`).join("")}</tbody>
    </table>`;

    $("provenance-summary").innerHTML = `<table>
      <thead><tr><th>Dataset</th><th>Active Rows</th><th>Origin</th></tr></thead>
      <tbody>
        <tr><td><strong>Donor Records</strong></td><td>${fmtInt(state.donors.length)}</td><td>${esc(state.donorOrigin)}</td></tr>
        <tr><td><strong>Demand History</strong></td><td>${fmtInt(state.demandRecords.length)}</td><td>${esc(state.demandOrigin)}</td></tr>
        <tr><td><strong>Inventory Batches</strong></td><td>${fmtInt(state.batches.length)}</td><td>${esc(state.invOrigin)}</td></tr>
        <tr><td><strong>Stock Movements</strong></td><td>${fmtInt(state.movements.length)}</td><td>SYNTHETIC_DEMO</td></tr>
        <tr><td><strong>Campaigns</strong></td><td>${fmtInt(camps.length)}</td><td>SYNTHETIC_DEMO</td></tr>
      </tbody>
    </table>`;
  }

  function renderActiveTab() {
    const active = document.querySelector('[role="tab"][aria-selected="true"]');
    const id = active ? active.getAttribute("data-tab") : "overview";
    if (id === "overview") renderOverview();
    else if (id === "donors") renderDonors();
    else if (id === "demand") renderDemand();
    else if (id === "inventory") renderInventory();
    else if (id === "scenario") renderScenario();
    else if (id === "models") renderModels();
    else if (id === "data") renderDataCentre();
  }

  function renderAll() {
    renderOverview();
    renderDonors();
    renderDemand();
    renderInventory();
    renderScenario();
    renderModels();
    renderDataCentre();
  }

  // ---- Wire Controls & Uploads ----
  function wireControls() {
    $("overview-horizon").addEventListener("change", (e) => {
      state.overviewHorizon = Number(e.target.value);
      renderOverview();
    });
    $("demand-group").addEventListener("change", renderDemand);
    $("demand-horizon").addEventListener("change", renderDemand);
    $("threshold-slider").addEventListener("input", renderThresholdExplorer);

    $("reset-thresholds").addEventListener("click", () => {
      state.thresholds = { ...state.bundle.meta.default_min_thresholds };
      try { localStorage.removeItem(THRESHOLD_STORAGE_KEY); } catch (_) {}
      renderInventory();
      renderOverview();
    });

    ["sc-demand", "sc-seasonal", "sc-stock-loss", "sc-delay", "sc-drop", "sc-group", "sc-group-surge", "sc-postponed"].forEach((id) => {
      $(id).addEventListener("input", renderScenario);
      $(id).addEventListener("change", renderScenario);
    });
    $("scenario-reset").addEventListener("click", () => {
      $("sc-demand").value = 0;
      $("sc-seasonal").value = 0;
      $("sc-stock-loss").value = 0;
      $("sc-delay").value = 0;
      $("sc-drop").value = 0;
      $("sc-group").value = "None";
      $("sc-group-surge").value = 0;
      $("sc-postponed").checked = false;
      renderScenario();
    });
    $("sc-preset-trauma").addEventListener("click", () => {
      $("sc-demand").value = 15;
      $("sc-seasonal").value = 0;
      $("sc-stock-loss").value = 5;
      $("sc-delay").value = 20;
      $("sc-drop").value = 10;
      $("sc-group").value = "O-";
      $("sc-group-surge").value = 30;
      $("sc-postponed").checked = false;
      renderScenario();
    });
    $("sc-preset-holiday").addEventListener("click", () => {
      $("sc-demand").value = 10;
      $("sc-seasonal").value = 15;
      $("sc-stock-loss").value = 0;
      $("sc-delay").value = 40;
      $("sc-drop").value = 35;
      $("sc-group").value = "None";
      $("sc-group-surge").value = 0;
      $("sc-postponed").checked = true;
      renderScenario();
    });

    function showUploadMsg(id, res, okText) {
      const el = $(id);
      if (!res.valid) {
        el.innerHTML = `<span style="color:var(--crimson-text);font-weight:600;">Error:</span> ${esc(res.errors.join(" "))}`;
        return;
      }
      const warn = res.warnings.length ? ` Warnings: ${esc(res.warnings.join(" "))}` : "";
      el.innerHTML = `<span style="color:var(--teal-text);font-weight:600;">${esc(okText)}</span>${warn}`;
    }

    $("upload-donor").addEventListener("change", async (e) => {
      const file = e.target.files[0];
      if (!file) return;
      const text = await file.text();
      const res = E.validateDonorCSV(text);
      if (res.valid) {
        state.donors = res.data;
        state.donorOrigin = `USER_UPLOAD (${file.name})`;
        renderDonors();
        renderOverview();
        renderDataCentre();
      }
      showUploadMsg("upload-donor-msg", res, `Loaded ${res.data.length} valid donor rows.`);
    });

    $("upload-demand").addEventListener("change", async (e) => {
      const file = e.target.files[0];
      if (!file) return;
      const text = await file.text();
      const res = E.validateDemandCSV(text);
      if (res.valid) {
        state.demandRecords = res.data;
        state.demandIsCustom = true;
        state.demandOrigin = `USER_UPLOAD (${file.name})`;
        renderDemand();
        renderOverview();
        renderScenario();
        renderDataCentre();
      }
      showUploadMsg("upload-demand-msg", res, `Loaded ${res.data.length} valid demand rows.`);
    });

    $("upload-inventory").addEventListener("change", async (e) => {
      const file = e.target.files[0];
      if (!file) return;
      const text = await file.text();
      const res = E.validateInventoryCSV(text);
      if (res.valid) {
        state.batches = res.data;
        state.invOrigin = "USER_UPLOAD";
        renderInventory();
        renderOverview();
        renderScenario();
        renderDataCentre();
      }
      showUploadMsg("upload-inventory-msg", res, `Loaded ${res.data.length} valid inventory batches.`);
    });

    $("reset-all-data").addEventListener("click", () => {
      stopRealtimeFeed();
      loadBundleIntoState(state.bundle);
      $("upload-donor").value = "";
      $("upload-demand").value = "";
      $("upload-inventory").value = "";
      $("upload-donor-msg").textContent = "";
      $("upload-demand-msg").textContent = "";
      $("upload-inventory-msg").textContent = "";
      $("rt-msg").textContent = "";
      renderAll();
    });

    // ---- Realtime Data Feed (CSV / JSON URL polling) ----
    function stopRealtimeFeed() {
      if (state.rtTimer) {
        clearInterval(state.rtTimer);
        state.rtTimer = null;
      }
      state.rtActive = false;
      $("rt-stop-btn").disabled = true;
      $("rt-status-badge").textContent = "Not Connected";
      $("rt-status-badge").className = "badge badge-neutral";
    }

    function rowsToCSV(rows) {
      if (!Array.isArray(rows) || rows.length === 0) return "";
      const headers = [...new Set(rows.flatMap((r) => (r && typeof r === "object" ? Object.keys(r) : [])))];
      if (!headers.length) return "";
      const escCell = (v) => {
        const s = v === null || v === undefined ? "" : String(v);
        return /[",\n\r]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
      };
      return [headers.join(","), ...rows.map((r) => headers.map((h) => escCell(r[h])).join(","))].join("\n");
    }

    async function fetchAndApplyRealtime(isAuto = false) {
      const ds = $("rt-dataset").value;
      const rawUrl = $("rt-url").value.trim();
      const fmt = $("rt-format").value;
      const intervalSec = Number($("rt-interval").value) || 0;
      const msgEl = $("rt-msg");
      const badgeEl = $("rt-status-badge");

      let parsedUrl;
      try {
        parsedUrl = new URL(rawUrl);
        if (parsedUrl.protocol !== "https:" && parsedUrl.protocol !== "http:") {
          throw new Error("Only http:// and https:// URLs are allowed.");
        }
      } catch (err) {
        msgEl.innerHTML = `<span style="color:var(--crimson-text);font-weight:600;">Invalid URL:</span> ${esc(err.message || "Enter a valid http/https URL.")}`;
        badgeEl.textContent = "Error";
        badgeEl.className = "badge badge-crit";
        return;
      }

      if (!isAuto) {
        badgeEl.textContent = "Syncing…";
        badgeEl.className = "badge badge-syn";
        msgEl.textContent = "Fetching live endpoint…";
      }

      try {
        const resp = await fetch(parsedUrl.href, {
          method: "GET",
          headers: { Accept: "application/json, text/csv, text/plain;q=0.9, */*;q=0.8" },
          cache: "no-store",
        });
        if (!resp.ok) throw new Error(`HTTP ${resp.status} ${resp.statusText}`);
        const ct = (resp.headers.get("content-type") || "").toLowerCase();
        const text = (await resp.text()).trim();
        if (!text) throw new Error("Endpoint returned an empty body.");

        const isJson = fmt === "json" || (fmt === "auto" && (ct.includes("json") || text.startsWith("[") || text.startsWith("{")));
        let csvText = text;
        if (isJson) {
          const payload = JSON.parse(text);
          let arr = null;
          if (Array.isArray(payload)) arr = payload;
          else if (payload && typeof payload === "object") {
            for (const k of ["data", "records", "rows", "items", "results"]) {
              if (Array.isArray(payload[k])) { arr = payload[k]; break; }
            }
          }
          if (!arr) throw new Error("JSON must be an array of objects or wrap one in data/records/rows/items/results.");
          csvText = rowsToCSV(arr);
        }

        const validator = ds === "donor" ? E.validateDonorCSV : ds === "demand" ? E.validateDemandCSV : E.validateInventoryCSV;
        const res = validator(csvText);
        if (!res.valid) {
          throw new Error(res.errors.join(" "));
        }

        const host = parsedUrl.host;
        const ts = new Date().toLocaleTimeString();
        if (ds === "donor") {
          state.donors = res.data;
          state.donorOrigin = `REALTIME_FEED (${host})`;
        } else if (ds === "demand") {
          state.demandRecords = res.data;
          state.demandIsCustom = true;
          state.demandOrigin = `REALTIME_FEED (${host})`;
        } else {
          state.batches = res.data;
          state.invOrigin = `REALTIME_FEED (${host})`;
        }

        try {
          localStorage.setItem(RT_CONFIG_STORAGE_KEY, JSON.stringify({ ds, url: parsedUrl.href, fmt, intervalSec }));
        } catch (_) {}

        state.rtActive = true;
        $("rt-stop-btn").disabled = false;
        badgeEl.textContent = intervalSec > 0 ? `Live · ${intervalSec}s` : "Synced";
        badgeEl.className = "badge badge-real";
        const warnTxt = res.warnings.length ? ` Warnings: ${esc(res.warnings.join(" "))}` : "";
        msgEl.innerHTML = `<span style="color:var(--teal-text);font-weight:600;">Synced ${res.data.length} ${esc(ds)} rows</span> from <code>${esc(host)}</code> at ${esc(ts)}.${warnTxt}`;
        renderAll();

        if (!isAuto) {
          if (state.rtTimer) clearInterval(state.rtTimer);
          state.rtTimer = intervalSec > 0 ? setInterval(() => fetchAndApplyRealtime(true), intervalSec * 1000) : null;
        }
      } catch (err) {
        badgeEl.textContent = "Error";
        badgeEl.className = "badge badge-crit";
        msgEl.innerHTML = `<span style="color:var(--crimson-text);font-weight:600;">Feed error:</span> ${esc(err.message)} (Check URL, schema, or CORS headers.)`;
      }
    }

    $("rt-fetch-btn").addEventListener("click", () => fetchAndApplyRealtime(false));
    $("rt-stop-btn").addEventListener("click", () => {
      stopRealtimeFeed();
      $("rt-msg").textContent = "Auto-refresh stopped. Active data remains until restored.";
    });

    try {
      const savedRt = JSON.parse(localStorage.getItem(RT_CONFIG_STORAGE_KEY) || "null");
      if (savedRt && savedRt.url) {
        $("rt-dataset").value = savedRt.ds || "inventory";
        $("rt-url").value = savedRt.url;
        $("rt-format").value = savedRt.fmt || "auto";
        $("rt-interval").value = String(savedRt.intervalSec || 0);
      }
    } catch (_) {}
  }

  function loadBundleIntoState(bundle) {
    state.bundle = bundle;
    state.donors = bundle.donors.records.map((r) => ({ recency: r[0], frequency: r[1], monetary: r[2], time: r[3], target: r[4] }));
    state.donorOrigin = bundle.meta.origins.donor;
    state.demandRecords = bundle.demand.records.map((r) => ({ date: r[0], blood_group: r[1], units_demanded: r[2] }));
    state.demandIsCustom = false;
    state.demandOrigin = bundle.meta.origins.demand;
    state.batches = bundle.inventory.batches.map((b) => ({ ...b }));
    state.invOrigin = bundle.meta.origins.inventory;
    state.movements = bundle.inventory.movements;

    let savedThr = null;
    try { savedThr = JSON.parse(localStorage.getItem(THRESHOLD_STORAGE_KEY) || "null"); } catch (_) {}
    state.thresholds = savedThr && typeof savedThr === "object"
      ? { ...bundle.meta.default_min_thresholds, ...savedThr }
      : { ...bundle.meta.default_min_thresholds };
  }

  function populateSelects() {
    const dg = $("demand-group");
    const sg = $("sc-group");
    E.BLOOD_GROUPS.forEach((bg) => {
      const o1 = document.createElement("option");
      o1.value = bg;
      o1.textContent = bg;
      dg.appendChild(o1);

      const o2 = document.createElement("option");
      o2.value = bg;
      o2.textContent = bg;
      sg.appendChild(o2);
    });
  }

  async function boot() {
    initTheme();
    initTabs();
    populateSelects();
    wireControls();

    const statusEl = $("demo-status");
    try {
      const res = await fetch("./data/demo_bundle.json", { cache: "no-cache" });
      if (!res.ok) throw new Error(`HTTP ${res.status} loading ./data/demo_bundle.json`);
      const bundle = await res.json();
      loadBundleIntoState(bundle);
      statusEl.hidden = true;
      $("demo-shell").hidden = false;
      renderAll();
    } catch (err) {
      statusEl.className = "status-banner error";
      statusEl.innerHTML = `<strong>Unable to load demo data:</strong> ${esc(err.message)}. Serve this folder over HTTP (e.g. <code>python -m http.server</code>) or deploy via GitHub Pages.`;
    }
  }

  document.addEventListener("DOMContentLoaded", boot);
})();
