/* BloodBridge AI — Faithful client-side analytics & validation engine.
 * Direct JS ports of src/features/donor_features.py, src/models/inventory_engine.py,
 * src/analytics/supply_intelligence.py, src/simulation/scenario_simulator.py,
 * src/models/demand_model.py (baselines & surge detection), and src/data/schemas.py.
 */
(function (global) {
  "use strict";

  const BLOOD_GROUPS = ["O+", "O-", "A+", "A-", "B+", "B-", "AB+", "AB-"];

  function parseDateISO(str) {
    if (!str || typeof str !== "string") return null;
    const s = str.trim();
    if (!s) return null;
    const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(s);
    if (m) {
      const d = new Date(Date.UTC(+m[1], +m[2] - 1, +m[3]));
      if (d.getUTCFullYear() === +m[1] && d.getUTCMonth() === +m[2] - 1 && d.getUTCDate() === +m[3]) {
        return d;
      }
      return null;
    }
    const parsed = new Date(s);
    return Number.isNaN(parsed.getTime()) ? null : new Date(Date.UTC(parsed.getUTCFullYear(), parsed.getUTCMonth(), parsed.getUTCDate()));
  }

  function formatDateISO(d) {
    const y = d.getUTCFullYear();
    const m = String(d.getUTCMonth() + 1).padStart(2, "0");
    const day = String(d.getUTCDate()).padStart(2, "0");
    return `${y}-${m}-${day}`;
  }

  function daysBetween(laterISO, earlierISO) {
    const a = parseDateISO(laterISO);
    const b = parseDateISO(earlierISO);
    if (!a || !b) return NaN;
    return Math.round((a.getTime() - b.getTime()) / 86400000);
  }

  function rankPct(arr) {
    const n = arr.length;
    if (n === 0) return [];
    const indexed = arr.map((v, i) => ({ v, i })).sort((a, b) => a.v - b.v);
    const ranks = new Array(n);
    let i = 0;
    while (i < n) {
      let j = i;
      while (j + 1 < n && indexed[j + 1].v === indexed[i].v) j++;
      const avgRank = (i + j) / 2 + 1;
      for (let k = i; k <= j; k++) ranks[indexed[k].i] = avgRank / n;
      i = j + 1;
    }
    return ranks;
  }

  // ---- Engine 1: Donor Intelligence (src/features/donor_features.py) ----
  function segmentDonorsRFM(donors) {
    const rArr = donors.map((d) => Math.max(0, Number(d.recency) || 0));
    const fArr = donors.map((d) => Math.max(0, Number(d.frequency) || 0));
    const tArr = donors.map((d) => Math.max(0, Number(d.time) || 0));
    const rPct = rankPct(rArr);
    const fPct = rankPct(fArr);
    const tPct = rankPct(tArr);

    return donors.map((d, i) => {
      const rec = rArr[i];
      const freq = fArr[i];
      const time = tArr[i];
      const rScore = (1 - rPct[i]) * 100;
      const fScore = fPct[i] * 100;
      const tScore = tPct[i] * 100;
      const engagement = Math.max(0, Math.min(100, Math.round((0.5 * rScore + 0.35 * fScore + 0.15 * tScore) * 10) / 10));

      let segment;
      if (rec <= 4 && freq >= 6) segment = "Active Regulars";
      else if (rec <= 4 && freq < 6) segment = "Recent Returning";
      else if (rec <= 11 && freq >= 4) segment = "Engaged Periodic";
      else if (rec <= 14 && freq < 4) segment = "Low-Frequency Recent";
      else if (rec > 14 && freq >= 5) segment = "Lapsed High-History";
      else segment = "Dormant / Long-Gap";

      let tenure_cohort;
      if (time <= 12) tenure_cohort = "0–12 mo";
      else if (time <= 24) tenure_cohort = "13–24 mo";
      else if (time <= 48) tenure_cohort = "25–48 mo";
      else if (time <= 72) tenure_cohort = "49–72 mo";
      else tenure_cohort = "73+ mo";

      let recency_bucket;
      if (rec <= 2) recency_bucket = "0–2 mo";
      else if (rec <= 6) recency_bucket = "3–6 mo";
      else if (rec <= 12) recency_bucket = "7–12 mo";
      else if (rec <= 24) recency_bucket = "13–24 mo";
      else recency_bucket = "25+ mo";

      return {
        recency: rec,
        frequency: freq,
        time,
        target: Number(d.target) ? 1 : 0,
        donations_per_month: freq / (time + 1),
        recency_to_time_ratio: rec / (time + 1),
        avg_gap_months: Math.max(0, time - rec) / Math.max(freq, 1),
        log_frequency: Math.log1p(freq),
        engagement_score: engagement,
        segment,
        tenure_cohort,
        recency_bucket,
      };
    });
  }

  function groupSummary(segmented, key, order) {
    const map = new Map();
    for (const row of segmented) {
      const k = row[key];
      if (!map.has(k)) {
        map.set(k, { key: k, count: 0, sumR: 0, sumF: 0, sumT: 0, sumE: 0, sumY: 0 });
      }
      const g = map.get(k);
      g.count += 1;
      g.sumR += row.recency;
      g.sumF += row.frequency;
      g.sumT += row.time;
      g.sumE += row.engagement_score;
      g.sumY += row.target;
    }
    const total = Math.max(segmented.length, 1);
    const rows = Array.from(map.values()).map((g) => ({
      label: g.key,
      donor_count: g.count,
      share_pct: (g.count / total) * 100,
      avg_recency_mo: g.sumR / g.count,
      avg_frequency: g.sumF / g.count,
      avg_tenure_mo: g.sumT / g.count,
      avg_engagement_score: g.sumE / g.count,
      observed_return_rate: g.sumY / g.count,
    }));
    if (order) {
      rows.sort((a, b) => order.indexOf(a.label) - order.indexOf(b.label));
    } else {
      rows.sort((a, b) => b.observed_return_rate - a.observed_return_rate);
    }
    return rows;
  }

  function computeThresholdMetrics(yTrue, yProb, threshold) {
    let tp = 0, fp = 0, tn = 0, fn = 0;
    for (let i = 0; i < yTrue.length; i++) {
      const pred = yProb[i] >= threshold ? 1 : 0;
      if (yTrue[i] === 1 && pred === 1) tp++;
      else if (yTrue[i] === 0 && pred === 1) fp++;
      else if (yTrue[i] === 0 && pred === 0) tn++;
      else fn++;
    }
    const precision = tp + fp > 0 ? tp / (tp + fp) : 0;
    const recall = tp + fn > 0 ? tp / (tp + fn) : 0;
    const f1 = precision + recall > 0 ? (2 * precision * recall) / (precision + recall) : 0;
    const predicted_positive_rate = yTrue.length > 0 ? (tp + fp) / yTrue.length : 0;
    return { threshold, precision, recall, f1, predicted_positive_rate, tp, fp, tn, fn };
  }

  // ---- Engine 2: Demand Forecasting Baselines & Surges ----
  function wape(yTrue, yPred) {
    let num = 0, denom = 0;
    for (let i = 0; i < yTrue.length; i++) {
      num += Math.abs(yTrue[i] - yPred[i]);
      denom += Math.abs(yTrue[i]);
    }
    return denom === 0 ? 0 : num / denom;
  }

  function prepareDailySeries(records, bloodGroup = "ALL") {
    const totals = new Map();
    let minDate = null, maxDate = null;
    for (const r of records) {
      const bg = r.blood_group;
      if (bloodGroup !== "ALL" && bg !== bloodGroup) continue;
      const dStr = r.date;
      const u = Number(r.units_demanded) || 0;
      totals.set(dStr, (totals.get(dStr) || 0) + u);
      const dt = parseDateISO(dStr);
      if (dt) {
        if (!minDate || dt < minDate) minDate = dt;
        if (!maxDate || dt > maxDate) maxDate = dt;
      }
    }
    if (!minDate || !maxDate) return [];
    const out = [];
    for (let t = minDate.getTime(); t <= maxDate.getTime(); t += 86400000) {
      const dStr = formatDateISO(new Date(t));
      out.push({ date: dStr, units: totals.get(dStr) || 0 });
    }
    return out;
  }

  function detectDemandSurges(dailySeries, zThreshold = 2.0) {
    if (dailySeries.length < 7) return [];
    const surges = [];
    for (let i = 0; i < dailySeries.length; i++) {
      const start = Math.max(0, i - 13);
      const win = dailySeries.slice(start, i + 1).map((x) => x.units);
      if (win.length < 5) continue;
      const mean = win.reduce((a, b) => a + b, 0) / win.length;
      const variance = win.reduce((a, b) => a + (b - mean) ** 2, 0) / (win.length - 1);
      const std = Math.sqrt(variance);
      if (std === 0) continue;
      const z = (dailySeries[i].units - mean) / std;
      if (z >= zThreshold) {
        surges.push({
          date: dailySeries[i].date,
          units_demanded: dailySeries[i].units,
          rolling_mean: Math.round(mean * 10) / 10,
          z_score: Math.round(z * 100) / 100,
        });
      }
    }
    return surges.sort((a, b) => b.z_score - a.z_score);
  }

  function forecastClientBaseline(dailySeries, horizonDays = 14, method = "ma7") {
    if (dailySeries.length === 0) return [];
    const values = dailySeries.map((d) => d.units);
    let predVal;
    if (method === "naive") {
      predVal = Math.max(0, values[values.length - 1]);
    } else {
      const w = Math.min(7, values.length);
      predVal = values.slice(-w).reduce((a, b) => a + b, 0) / w;
    }
    const mean = values.reduce((a, b) => a + b, 0) / values.length;
    const sigma = Math.max(0.5, Math.sqrt(values.reduce((a, b) => a + (b - mean) ** 2, 0) / Math.max(values.length - 1, 1)));
    const lastDate = parseDateISO(dailySeries[dailySeries.length - 1].date);
    const out = [];
    for (let h = 1; h <= horizonDays; h++) {
      const dt = new Date(lastDate.getTime() + h * 86400000);
      const scale = Math.sqrt(h) / Math.sqrt(3);
      out.push({
        date: formatDateISO(dt),
        forecast: Math.round(predVal * 100) / 100,
        lower_80: Math.round(Math.max(0, predVal - 1.28 * sigma * scale) * 100) / 100,
        upper_80: Math.round((predVal + 1.28 * sigma * scale) * 100) / 100,
        lower_95: Math.round(Math.max(0, predVal - 1.96 * sigma * scale) * 100) / 100,
        upper_95: Math.round((predVal + 1.96 * sigma * scale) * 100) / 100,
      });
    }
    return out;
  }

  // ---- Engine 3: Inventory Intelligence (src/models/inventory_engine.py) ----
  function computeInventorySummary(batches, thresholds, referenceDate = "2026-12-20") {
    const groups = [...new Set([...BLOOD_GROUPS, ...batches.map((b) => b.blood_group).filter(Boolean)])];
    groups.sort((a, b) => {
      const ia = BLOOD_GROUPS.indexOf(a);
      const ib = BLOOD_GROUPS.indexOf(b);
      return (ia === -1 ? 99 : ia) - (ib === -1 ? 99 : ib);
    });

    return groups.map((bg) => {
      const sub = batches.filter((b) => b.blood_group === bg);
      let available = 0, expired = 0, expiring_7d = 0;
      for (const b of sub) {
        const u = Math.max(0, Number(b.units_available) || 0);
        const dte = daysBetween(b.expiry_date, referenceDate);
        available += u;
        if (!Number.isNaN(dte) && dte < 0) expired += u;
        else if (!Number.isNaN(dte) && dte >= 0 && dte <= 7) expiring_7d += u;
      }
      const usable = Math.max(0, available - expired);
      const minThr = Number(thresholds[bg] ?? 30);
      const coveragePct = minThr > 0 ? Math.round((usable / minThr) * 1000) / 10 : 100;

      let status;
      if (usable < minThr * 0.75) status = "Critical";
      else if (usable < minThr) status = "Low Stock";
      else if (expiring_7d > usable * 0.25 && expiring_7d > 0) status = "Watch";
      else status = "Healthy";

      return {
        blood_group: bg,
        available_units: available,
        expired_units: expired,
        usable_units: usable,
        expiring_7d,
        min_threshold: minThr,
        variance_vs_threshold: usable - minThr,
        threshold_coverage_pct: coveragePct,
        status,
        reorder_recommended: usable < minThr,
      };
    });
  }

  function computeExpiryBuckets(batches, referenceDate = "2026-12-20") {
    const bucketNames = [
      "Expired",
      "0–3 Days (Critical)",
      "4–7 Days (High)",
      "8–14 Days (Moderate)",
      "15+ Days (Healthy)",
      "Unknown Date",
    ];
    const counts = new Map(bucketNames.map((n) => [n, 0]));
    const enriched = batches.map((b) => {
      const d = daysBetween(b.expiry_date, referenceDate);
      let bucket;
      if (Number.isNaN(d)) bucket = "Unknown Date";
      else if (d < 0) bucket = "Expired";
      else if (d <= 3) bucket = "0–3 Days (Critical)";
      else if (d <= 7) bucket = "4–7 Days (High)";
      else if (d <= 14) bucket = "8–14 Days (Moderate)";
      else bucket = "15+ Days (Healthy)";
      counts.set(bucket, counts.get(bucket) + Math.max(0, Number(b.units_available) || 0));
      return { ...b, days_to_expiry: d, expiry_bucket: bucket };
    });
    const summary = bucketNames
      .filter((n) => n !== "Unknown Date" || counts.get(n) > 0)
      .map((name) => ({ bucket: name, units: counts.get(name) }));
    return { batches: enriched, summary };
  }

  function summarizeMovements(movements) {
    const map = new Map();
    for (const m of movements) {
      const d = m[0];
      const dir = m[3];
      const u = Math.max(0, Number(m[4]) || 0);
      if (!map.has(d)) map.set(d, { date: d, IN: 0, OUT: 0 });
      const row = map.get(d);
      if (dir === "IN") row.IN += u;
      else row.OUT += u;
    }
    return Array.from(map.values())
      .map((r) => ({ ...r, net_flow: r.IN - r.OUT }))
      .sort((a, b) => a.date.localeCompare(b.date));
  }

  // ---- Shared Supply Intelligence Layer ----
  function buildIntegratedSupplyPlan(inventorySummary, forecastByGroup, horizonDays = 14) {
    const riskOrder = { Critical: 0, Warning: 1, Healthy: 2 };
    return inventorySummary
      .map((inv) => {
        const fc = forecastByGroup[inv.blood_group] || {
          expected_total_demand: 0,
          daily_avg_forecast: 0,
          lower_95_total: 0,
          upper_95_total: 0,
          best_model: "N/A",
        };
        const forecast_demand = Number(fc.expected_total_demand) || 0;
        const daily_avg_forecast = Number(fc.daily_avg_forecast) || forecast_demand / Math.max(horizonDays, 1);
        const projected_net_balance = Math.round((inv.usable_units - forecast_demand) * 10) / 10;
        const projected_supply_gap = Math.round(Math.max(0, forecast_demand - inv.usable_units) * 10) / 10;
        const est_days_of_supply = daily_avg_forecast > 0 ? Math.round((inv.usable_units / daily_avg_forecast) * 10) / 10 : 999;

        let shortage_risk;
        if (projected_net_balance < 0 || est_days_of_supply < horizonDays * 0.6) shortage_risk = "Critical";
        else if (projected_net_balance < inv.min_threshold * 0.5 || inv.usable_units < inv.min_threshold) shortage_risk = "Warning";
        else shortage_risk = "Healthy";

        let planning_opportunity;
        if (shortage_risk === "Critical") {
          planning_opportunity = `Prioritize targeted outreach (~${Math.round(projected_supply_gap)} unit gap over ${horizonDays}d). Verify physical stock manually.`;
        } else if (shortage_risk === "Warning") {
          planning_opportunity = "Monitor closely; review drive schedule and near-expiry units.";
        } else if (inv.expiring_7d > 0) {
          planning_opportunity = `Adequate stock; review ${inv.expiring_7d} unit(s) expiring within 7 days.`;
        } else {
          planning_opportunity = "Within configured planning buffer.";
        }

        return {
          ...inv,
          model_used: fc.best_model,
          forecast_demand: Math.round(forecast_demand * 10) / 10,
          daily_avg_forecast: Math.round(daily_avg_forecast * 100) / 100,
          lower_95_total: fc.lower_95_total || 0,
          upper_95_total: fc.upper_95_total || 0,
          projected_net_balance,
          projected_supply_gap,
          est_days_of_supply,
          shortage_risk,
          planning_opportunity,
        };
      })
      .sort((a, b) => riskOrder[a.shortage_risk] - riskOrder[b.shortage_risk] || a.projected_net_balance - b.projected_net_balance);
  }

  // ---- Scenario Simulator (src/simulation/scenario_simulator.py) ----
  function runWhatIfScenario(basePlan, params) {
    const globalDemandMult = (1 + params.demand_increase_pct / 100) * (1 + params.seasonal_increase_pct / 100);
    const stockMult = Math.max(0, 1 - params.stock_decrease_pct / 100);
    const totalBaseDemand = basePlan.reduce((a, r) => a + r.forecast_demand, 0);
    const effectiveCampaignUnits = params.campaign_postponed
      ? 0
      : Math.max(0, params.planned_campaign_units) * Math.max(0, 1 - params.donor_participation_drop_pct / 100);

    const rows = basePlan.map((r) => {
      const share = totalBaseDemand > 0 ? r.forecast_demand / totalBaseDemand : 1 / Math.max(basePlan.length, 1);
      const groupMult = r.blood_group === params.specific_group ? 1 + params.specific_group_surge_pct / 100 : 1;
      const scenario_demand = Math.round(r.forecast_demand * globalDemandMult * groupMult * 10) / 10;
      const scenario_usable_stock = Math.round(Math.max(0, r.usable_units * stockMult - share * Math.max(0, params.delayed_shipment_units)) * 10) / 10;
      const hypothetical_campaign_inflow = Math.round(share * effectiveCampaignUnits * 10) / 10;
      const scenario_gap_conservative = Math.round(Math.max(0, scenario_demand - scenario_usable_stock) * 10) / 10;
      const scenario_balance_with_campaign = Math.round((scenario_usable_stock + hypothetical_campaign_inflow - scenario_demand) * 10) / 10;

      let scenario_severity;
      if (scenario_gap_conservative > r.min_threshold * 0.5) scenario_severity = "Severe";
      else if (scenario_gap_conservative > 0) scenario_severity = "Moderate";
      else if (scenario_usable_stock < r.min_threshold) scenario_severity = "Elevated";
      else scenario_severity = "Stable";

      return {
        ...r,
        scenario_demand,
        scenario_usable_stock,
        hypothetical_campaign_inflow,
        scenario_gap_conservative,
        scenario_balance_with_campaign,
        scenario_severity,
      };
    });

    const summary = {
      base_total_demand: Math.round(rows.reduce((a, r) => a + r.forecast_demand, 0) * 10) / 10,
      scenario_total_demand: Math.round(rows.reduce((a, r) => a + r.scenario_demand, 0) * 10) / 10,
      base_usable_stock: Math.round(rows.reduce((a, r) => a + r.usable_units, 0) * 10) / 10,
      scenario_usable_stock: Math.round(rows.reduce((a, r) => a + r.scenario_usable_stock, 0) * 10) / 10,
      hypothetical_campaign_inflow: Math.round(effectiveCampaignUnits * 10) / 10,
      base_total_gap: Math.round(rows.reduce((a, r) => a + r.projected_supply_gap, 0) * 10) / 10,
      scenario_total_gap: Math.round(rows.reduce((a, r) => a + r.scenario_gap_conservative, 0) * 10) / 10,
      groups_at_risk_base: rows.filter((r) => r.projected_supply_gap > 0).length,
      groups_at_risk_scenario: rows.filter((r) => r.scenario_gap_conservative > 0).length,
    };
    return { rows, summary };
  }

  // ---- Client-side CSV Parser & Validators (src/data/schemas.py) ----
  function parseCSV(text) {
    const lines = [];
    let row = [];
    let cell = "";
    let inQuotes = false;
    for (let i = 0; i < text.length; i++) {
      const ch = text[i];
      if (inQuotes) {
        if (ch === '"' && text[i + 1] === '"') {
          cell += '"';
          i++;
        } else if (ch === '"') {
          inQuotes = false;
        } else {
          cell += ch;
        }
      } else {
        if (ch === '"') inQuotes = true;
        else if (ch === ",") {
          row.push(cell.trim());
          cell = "";
        } else if (ch === "\n") {
          row.push(cell.trim());
          if (row.some((c) => c !== "")) lines.push(row);
          row = [];
          cell = "";
        } else if (ch !== "\r") {
          cell += ch;
        }
      }
    }
    row.push(cell.trim());
    if (row.some((c) => c !== "")) lines.push(row);
    if (lines.length === 0) return { headers: [], rows: [] };
    const headers = lines[0].map((h) => h.trim());
    const rows = lines.slice(1).map((vals) => {
      const obj = {};
      headers.forEach((h, idx) => {
        obj[h] = vals[idx] ?? "";
      });
      return obj;
    });
    return { headers, rows };
  }

  function findCol(headers, aliases) {
    const lowerMap = new Map(headers.map((h) => [h.toLowerCase().trim(), h]));
    for (const a of aliases) {
      if (lowerMap.has(a.toLowerCase())) return lowerMap.get(a.toLowerCase());
    }
    return null;
  }

  function validateDonorCSV(text) {
    const { headers, rows } = parseCSV(text);
    const errors = [];
    const warnings = [];
    if (rows.length === 0) return { valid: false, errors: ["CSV file is empty or contains no data rows."], warnings, data: [] };

    const cR = findCol(headers, ["recency", "recency (months)", "months since last donation"]);
    const cF = findCol(headers, ["frequency", "frequency (times)", "number of donations"]);
    const cT = findCol(headers, ["time", "time (months)", "months since first donation"]);
    const cY = findCol(headers, ["target", "whether he/she donated blood in march 2007", "donated", "returned"]);
    const missing = [];
    if (!cR) missing.push("recency");
    if (!cF) missing.push("frequency");
    if (!cT) missing.push("time");
    if (!cY) missing.push("target");
    if (missing.length) {
      return { valid: false, errors: [`Missing required donor columns: ${missing.join(", ")}`], warnings, data: [] };
    }

    const cleaned = [];
    let droppedBad = 0;
    const seenTargets = new Set();
    for (const r of rows) {
      const rec = Number(r[cR]);
      const freq = Number(r[cF]);
      const time = Number(r[cT]);
      const tgt = Number(r[cY]);
      if ([rec, freq, time, tgt].some((v) => Number.isNaN(v))) {
        droppedBad++;
        continue;
      }
      if (tgt !== 0 && tgt !== 1) {
        return { valid: false, errors: [`Non-binary target value detected (${r[cY]}). Expected 0 or 1.`], warnings, data: [] };
      }
      seenTargets.add(tgt);
      cleaned.push({ recency: Math.max(0, rec), frequency: Math.max(0, freq), time: Math.max(0, time), target: tgt });
    }
    if (droppedBad > 0) warnings.push(`Dropped ${droppedBad} row(s) with non-numeric values.`);
    if (cleaned.length === 0) errors.push("No valid donor rows remained after cleaning.");
    if (seenTargets.size < 2) warnings.push("Target column has only one class; classification requires both 0 and 1.");
    return { valid: errors.length === 0, errors, warnings, data: cleaned };
  }

  function validateDemandCSV(text) {
    const { headers, rows } = parseCSV(text);
    const errors = [];
    const warnings = [];
    if (rows.length === 0) return { valid: false, errors: ["CSV file is empty or contains no data rows."], warnings, data: [] };

    const cD = findCol(headers, ["date", "demand_date", "day"]);
    const cG = findCol(headers, ["blood_group", "blood group", "group"]);
    const cU = findCol(headers, ["units_demanded", "units", "demand"]);
    const missing = [];
    if (!cD) missing.push("date");
    if (!cG) missing.push("blood_group");
    if (!cU) missing.push("units_demanded");
    if (missing.length) {
      return { valid: false, errors: [`Missing required demand columns: ${missing.join(", ")}`], warnings, data: [] };
    }

    const cleaned = [];
    let badDates = 0, negUnits = 0, unexpectedGroups = 0;
    for (const r of rows) {
      const dt = parseDateISO(r[cD]);
      if (!dt) {
        badDates++;
        continue;
      }
      const bg = String(r[cG]).trim().toUpperCase();
      if (!BLOOD_GROUPS.includes(bg)) unexpectedGroups++;
      let u = Number(r[cU]);
      if (Number.isNaN(u)) u = 0;
      if (u < 0) {
        negUnits++;
        u = 0;
      }
      cleaned.push({ date: formatDateISO(dt), blood_group: bg, units_demanded: u });
    }
    if (badDates > 0) warnings.push(`Dropped ${badDates} row(s) with invalid dates.`);
    if (negUnits > 0) warnings.push(`Clipped ${negUnits} negative demand value(s) to 0.`);
    if (unexpectedGroups > 0) warnings.push(`Found ${unexpectedGroups} row(s) with unexpected blood group labels.`);
    if (cleaned.length === 0) errors.push("No valid demand rows remained after cleaning.");
    return { valid: errors.length === 0, errors, warnings, data: cleaned };
  }

  function validateInventoryCSV(text) {
    const { headers, rows } = parseCSV(text);
    const errors = [];
    const warnings = [];
    if (rows.length === 0) return { valid: false, errors: ["CSV file is empty or contains no data rows."], warnings, data: [] };

    const cB = findCol(headers, ["batch_id", "batch"]);
    const cG = findCol(headers, ["blood_group", "blood group", "group"]);
    const cU = findCol(headers, ["units_available", "units", "stock"]);
    const cE = findCol(headers, ["expiry_date", "expiry", "expires"]);
    const cC = findCol(headers, ["collection_date", "collected"]);
    const cComp = findCol(headers, ["component"]);
    const cLoc = findCol(headers, ["storage_location", "location"]);
    const missing = [];
    if (!cB) missing.push("batch_id");
    if (!cG) missing.push("blood_group");
    if (!cU) missing.push("units_available");
    if (!cE) missing.push("expiry_date");
    if (missing.length) {
      return { valid: false, errors: [`Missing required inventory columns: ${missing.join(", ")}`], warnings, data: [] };
    }

    const cleaned = [];
    let negBatches = 0, inconsistentDates = 0;
    for (const r of rows) {
      let u = Number(r[cU]);
      if (Number.isNaN(u)) u = 0;
      if (u < 0) {
        negBatches++;
        u = 0;
      }
      const colDate = cC ? parseDateISO(r[cC]) : null;
      const expDate = parseDateISO(r[cE]);
      if (colDate && expDate && expDate < colDate) inconsistentDates++;
      cleaned.push({
        batch_id: r[cB] || "UPLOAD",
        blood_group: String(r[cG]).trim().toUpperCase(),
        component: cComp ? r[cComp] : "Whole Blood (RBC)",
        units_available: u,
        collection_date: colDate ? formatDateISO(colDate) : "",
        expiry_date: expDate ? formatDateISO(expDate) : "",
        storage_location: cLoc ? r[cLoc] : "Uploaded Vault",
        data_origin: "USER_UPLOAD",
      });
    }
    if (negBatches > 0) warnings.push(`Clipped ${negBatches} negative unit batch(es) to 0.`);
    if (inconsistentDates > 0) warnings.push(`${inconsistentDates} batch(es) have expiry_date earlier than collection_date.`);
    if (cleaned.length === 0) errors.push("No valid inventory rows remained.");
    return { valid: errors.length === 0, errors, warnings, data: cleaned };
  }

  global.BloodBridgeEngine = {
    BLOOD_GROUPS,
    segmentDonorsRFM,
    groupSummary,
    computeThresholdMetrics,
    wape,
    prepareDailySeries,
    detectDemandSurges,
    forecastClientBaseline,
    computeInventorySummary,
    computeExpiryBuckets,
    summarizeMovements,
    buildIntegratedSupplyPlan,
    runWhatIfScenario,
    validateDonorCSV,
    validateDemandCSV,
    validateInventoryCSV,
  };
})(window);
