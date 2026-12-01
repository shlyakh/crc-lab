// Demo 2 page (F11b): reads ../data/page2.json (python -m flood_lab.page2) and draws it. Charts use
// the shared helpers of the flood pages (../charts.js). The page computes no statistic and types no
// number: every value, interval and sentence comes from the data file; it only formats them.
import { $, esc, usd, P, plot, keyHtml } from "../charts.js";

let D;
const MINUS = "−";
// Half-up rounding of the number as written (0.6085 -> 0.609), as the generator rounds its sentences.
const fix = (v, d = 2) => (v === null || v === undefined || !Number.isFinite(v) ? "–" : Number(Math.round(Number(`${v}e${d}`)) + `e-${d}`).toFixed(d).replace(/^-/, MINUS));
const pc = (v, d = 1) => (v === null || v === undefined ? "–" : `${fix(100 * v, d)}%`);
const iv = (a, f) => (a ? `${f(a[0])}–${f(a[1])}` : "");
const usdM = (v) => `$${Number(fix(v / 1e6, 1).replace(MINUS, "-")).toLocaleString("en-US", { minimumFractionDigits: 1, maximumFractionDigits: 1 })} M`;
// chart width in viewBox units: the figure's own width, so text keeps its size on a phone
const chartW = (id, max) => Math.round(Math.min(max, Math.max(300, $(id).clientWidth - 26)));
const narrow = () => innerWidth < 640;
const PH = '<span class="ph">placeholder scale</span>';
const COL = { main: "#0b0b0b", c1: "#2a78d6", c2: "#eb6834", c3: "#1baf7a", c4: "#eda100", grey: "#9a988f" };
const csiLabel = (key) => `CSI at ${key.replace("csi_", "")} m`;

function lede(id, sentences) { document.querySelector(`#${id} .lede2`).innerHTML = sentences.map((s) => `<p>${esc(s)}</p>`).join(""); }
function figure(id, title, key, caption) {
  const f = $(id); f.querySelector("h3")?.remove(); f.querySelector(".key")?.remove();
  f.insertAdjacentHTML("afterbegin", `<h3>${title}</h3>${key ? keyHtml(key) : ""}`);
  f.querySelector("figcaption").innerHTML = esc(caption).replace(/Limit:/, "<b>Limit:</b>");
}
function table(id, head, rows, caption = "") {
  $(`${id}-note`)?.remove();
  if (caption) $(id).parentElement.insertAdjacentHTML("beforebegin", `<p class="caption table-note" id="${id}-note" data-ph>${caption}</p>`);
  $(id).innerHTML = `<thead><tr>${head.map((h, i) => `<th class="${i ? "" : "l"}">${h}</th>`).join("")}</tr></thead><tbody>${rows.map((r) => `<tr>${r.map((c, i) => `<td class="${i ? "" : "l"}">${c}</td>`).join("")}</tr>`).join("")}</tbody>`;
}
const tiles = (id, t) => { $(id).innerHTML = t.map(([k, v, n]) => `<div class="tile"><div class="k">${k}</div><div class="v">${v}</div><div class="n">${n}</div></div>`).join(""); };

// ------------------------------------------------------------------------------- 0. opening
function opening() {
  $("opening-text").innerHTML = D.opening.sentences.map((s) => `<p>${esc(s)}</p>`).join("");
  $("opening-result").textContent = D.opening.result;
  $("opening-figs").innerHTML = (D.opening.figures || []).map((f) => `<div class="fig-tile"><div class="k">${esc(f.label)}</div><div class="v">${esc(f.value)}</div><div class="n">${esc(f.note)}</div></div>`).join("");
}

// ------------------------------------------------------------------------------- 1. the storm
function storm() {
  const S = D.storm, st = S.stats;
  lede("storm", S.lede);
  const all = [...S.marks, ...S.sensors].flatMap((p) => [p.observed_m, p.model_m]);
  const max = Math.ceil(Math.max(...all) * 11) / 10;
  plot($("fig-storm"), {
    title: "Modelled against observed depth", w: chartW("fig-storm", 560), h: Math.round(Math.min(380, chartW("fig-storm", 560) * 0.72)),
    x: { min: 0, max, label: "observed depth, m", fmt: (v) => v.toFixed(1) },
    y: { min: 0, max, label: "modelled depth, m", fmt: (v) => v.toFixed(1) },
    lines: [{ pts: [[0, 0], [max, max]], color: COL.grey, width: 1, dash: "4 3", id: "one-to-one" }],
    dots: [
      ...S.marks.map((m) => ({ x: m.observed_m, y: m.model_m, color: m.flagged ? "#c3c2b7" : COL.main, data: { "data-kind": "mark", "data-obs": m.observed_m, "data-model": m.model_m } })),
      ...S.sensors.map((s) => ({ x: s.observed_m, y: s.model_m, color: COL.c1, shape: "square", data: { "data-kind": "sensor", "data-obs": s.observed_m, "data-model": s.model_m } })),
    ],
  });
  figure("fig-storm", "Modelled against observed depth: Ida's surveyed marks and the sensors of " + esc(D.storm_day.day), [
    { label: `Ida, high-water marks (n = ${st.marks.n})`, color: COL.main, box: true },
    { label: "flagged marks", color: "#c3c2b7", box: true },
    { label: `${D.storm_day.day}, FloodNet sensors (n = ${st.sensors.n})`, color: COL.c1, box: true },
    { label: "model = observation", color: COL.grey, dash: true },
  ], S.caption);
  tiles("storm-tiles", [
    ["Ida, marks: RMSE", `${fix(st.marks.rmse_m)} m`, `bias ${fix(st.marks.bias_m)} m, n = ${st.marks.n} at ${st.marks_sites} sites`],
    ["Ida, unflagged marks", `${fix(st.marks_unflagged.rmse_m)} m`, `bias ${fix(st.marks_unflagged.bias_m)} m, n = ${st.marks_unflagged.n}`],
    [`${esc(D.storm_day.day)}, sensors: RMSE`, `${fix(st.sensors.rmse_m)} m`, `bias ${fix(st.sensors.bias_m)} m, n = ${st.sensors.n} of ${st.sensors_in_service} in service`],
    ["Published model, Ida", `${fix(st.published.rmse_calibrated_m)} m`, `after calibrating on ${st.published.marks} marks; ${fix(st.published.rmse_before_calibration_m)} m before`],
  ]);
}

// ------------------------------------------------------------------------------- 2. the emulator
function emulator() {
  const E = D.emulator;
  lede("emulator", E.lede);
  const img = $("fig-emulator").querySelector("img");
  img.src = E.figure.src; img.parentElement.href = E.figure.src; img.alt = "Maps of solver depth, emulator depth and their difference for six held-out storms";
  figure("fig-emulator", "Solver, emulator and difference on held-out storms", null, E.caption);
  const hw = E.hardware;
  const [K1, K3] = Object.keys(E.rows[0].emulator).filter((k) => k.startsWith("csi_")).sort();
  tiles("emulator-tiles", [
    [`Held-out storms, ${csiLabel(K1)}`, fix(E.rows[0].emulator[K1], 3), `copying the nearest solver run: ${fix(E.rows[0].copy[K1], 3)}`],
    [`New terrain (held-out block), ${csiLabel(K1)}`, fix(E.rows[1].emulator[K1], 3), "weak: no claim of transfer"],
    ["Training", `${fix(E.training_seconds / 60, 1)} min`, `${E.steps.toLocaleString("en-US")} steps, ${E.members} model; ${esc(hw.chip)}, ${hw.memory_gb} GB, PyTorch ${esc(E.torch)}`],
    ["Filling the unrun years", `${fix(E.prediction_seconds / 60, 1)} min`, `${E.unrun_years.toLocaleString("en-US")} of ${E.years.toLocaleString("en-US")} years, with dropout passes`],
    ["Expected annual loss, solver runs", usdM(E.eal.solver), `${E.runs} runs; interval ${iv(E.eal.solver_interval, usdM)}`],
    ["… with the emulator's years", usdM(E.eal.extended), `${E.years.toLocaleString("en-US")} years; interval ${iv(E.eal.extended_interval, usdM)}`],
  ]);
  const m = (o, k) => (o ? (k.startsWith("csi") ? fix(o[k], 3) : `${fix(o[k], 3)} m`) : "–");
  table("emulator-table", ["Scored on", "Storms", csiLabel(K1), csiLabel(K3), "RMSE, wet cells", "Bias", `Reference: ${csiLabel(K1)}`, "Reference"],
    E.rows.map((r) => [esc(r.split), r.storms, m(r.emulator, K1), m(r.emulator, K3), m(r.emulator, "rmse_wet_m"), m(r.emulator, "bias_wet_m"), m(r.copy, K1), `<span class="small">${esc(r.copy_label)}</span>`]));
  $("emulator-table").querySelectorAll("tbody td:last-child").forEach((td) => td.classList.add("wrap"));
  plot($("fig-reliability"), {
    title: "Calibration", w: chartW("fig-reliability", 420), h: 300, m: { l: 50 },
    x: { min: 0, max: 1, label: "emulator's probability of wet (bin mean)", fmt: (v) => v.toFixed(1) },
    y: { min: 0, max: 1, label: "share the solver wets", fmt: (v) => v.toFixed(1) },
    lines: [{ pts: [[0, 0], [1, 1]], color: COL.grey, width: 1, dash: "4 3", id: "diagonal" },
      { pts: E.reliability.map((b) => [b.mean_p, b.solver_wet_share]), color: COL.c1, width: 1.5, id: "reliability" }],
    dots: E.reliability.map((b) => ({ x: b.mean_p, y: b.solver_wet_share, color: COL.c1, data: { "data-p": b.mean_p, "data-share": b.solver_wet_share, "data-cells": b.cells } })),
  });
  figure("fig-reliability", "Calibration on held-out storms", null, E.reliability_caption);
  $("emulator-sensitivity").innerHTML = `<span class="sens">${esc(E.sensitivity).replace(/Limit:/, "<b>Limit:</b>")}</span>`;
  models(E);
}

// The main model with the ensemble's member band beside it, and the ensemble as a comparison.
function models(E) {
  const M = E.models, K = Object.keys(M.main.scores.test).filter((k) => k.startsWith("csi_")).sort()[0];
  const rows = [["test", "held-out storms"], ["block", "held-out block (new terrain)"]];
  const yOf = (i) => rows.length - 1 - i + 0.5;
  const all = rows.flatMap(([s]) => [M.main.scores[s][K], M.ensemble.scores[s][K], M.reference[s][K], ...M.band.scores[s][K]]);
  const lines = [], dots = [];
  rows.forEach(([s], i) => {
    const b = M.band.scores[s][K], yy = yOf(i);
    lines.push({ pts: [[b[0], yy], [b[1], yy]], color: COL.c1, width: 6, id: `band|${s}` });
    dots.push({ x: M.reference[s][K], y: yy, color: COL.grey, shape: "square", r: 5, data: { "data-model": "reference", "data-split": s, "data-v": M.reference[s][K] } });
    dots.push({ x: M.ensemble.scores[s][K], y: yy - 0.18, color: COL.c2, r: 5, data: { "data-model": "ensemble", "data-split": s, "data-v": M.ensemble.scores[s][K] } });
    dots.push({ x: M.main.scores[s][K], y: yy, color: COL.main, r: 6, data: { "data-model": "main", "data-split": s, "data-v": M.main.scores[s][K] } });
  });
  const lo = Math.floor(Math.min(...all) * 10) / 10, hi = Math.ceil(Math.max(...all) * 10) / 10;
  plot($("fig-models"), {
    title: "Model uncertainty", w: chartW("fig-models", 640), h: 190, m: { l: narrow() ? 140 : 190 },
    x: { min: lo, max: hi, label: `${csiLabel(K)} (higher is better)`, fmt: (v) => v.toFixed(1) },
    y: { min: 0, max: rows.length, label: "", ticks: rows.map((_, i) => yOf(i)), fmt: (v) => rows[rows.length - 1 - Math.floor(v)][1] },
    hlines: [{ y: 1, color: "#e1e0d9" }], lines, dots,
  });
  figure("fig-models", "The main model, the members' band and the ensemble", [
    { label: "main model", color: COL.main, box: true },
    { label: `${M.band.members} members alone (lowest to highest)`, color: COL.c1, box: true },
    { label: "ensemble of the members (comparison)", color: COL.c2, box: true },
    { label: "copy the nearest solver run (reference)", color: COL.grey, box: true },
  ], M.caption);
  const r = (s) => `${fix(M.reference[s][K], 3)}`;
  table("models-table", ["Model set", `${csiLabel(K)}, held-out storms`, `${csiLabel(K)}, held-out block`, `Expected annual loss, ${E.years.toLocaleString("en-US")} years`],
    [
      ["Main: one model with dropout passes", fix(M.main.scores.test[K], 3), fix(M.main.scores.block[K], 3), usdM(M.main.eal_extended)],
      [`Uncertainty: ${M.band.members} members alone, lowest–highest`, iv(M.band.scores.test[K], (v) => fix(v, 3)), iv(M.band.scores.block[K], (v) => fix(v, 3)), iv(M.band.eal_extended, usdM)],
      [`Comparison: ensemble of ${M.band.members} (not the main model)`, fix(M.ensemble.scores.test[K], 3), fix(M.ensemble.scores.block[K], 3), usdM(M.ensemble.eal_extended)],
      ["Reference: copy the nearest solver run", r("test"), `${r("block")} (reads the solver runs there)`, `solver runs alone: ${usdM(M.solver_eal)} (${iv(M.solver_interval, usdM)})`],
    ]);
  $("models-table").querySelectorAll("tbody td:first-child").forEach((td) => td.classList.add("wrap"));
}

// ------------------------------------------------------------------------------- 3. pricing
const SET_COL = { solver: COL.main, emulator_on_runs: COL.c2, extended: COL.c1, more_years: COL.grey };
function unitFmt(id, v) {
  if (id === "a_share") return pc(v, 2);
  if (id === "c_sensors") return `${fix(v * D.pricing.sensors, 0)} of ${D.pricing.sensors}`;
  if (id === "b_largest_m2") return `${Math.round(v).toLocaleString("en-US")} m²`;
  if (id === "d_peak_1h_mm") return `${fix(v, 1)} mm`;
  return fix(v, 4);
}
function pricing() {
  const R = D.pricing, idx = R.indices, SETS = R.set_order, G = SETS.length + 1;
  lede("pricing", R.lede);
  const y = (i, j) => (idx.length - 1 - i) * G + (SETS.length - 1 - j) + 1;
  const xmax = Math.max(...SETS.flatMap((s) => idx.map((x) => R.frequency[s][x.id].intervals.p_pay?.[1] ?? R.frequency[s][x.id].p_pay))) * 100 * 1.15;
  const lines = [], dots = [];
  idx.forEach((x, i) => SETS.forEach((s, j) => {
    const f = R.frequency[s][x.id], yy = y(i, j);
    if (f.intervals.p_pay) lines.push({ pts: [[100 * f.intervals.p_pay[0], yy], [100 * f.intervals.p_pay[1], yy]], color: SET_COL[s], width: 2, id: `${x.id}|${s}` });
    dots.push({ x: 100 * f.p_pay, y: yy, color: SET_COL[s], r: 4.5, cls: "freq", data: { "data-index": x.id, "data-set": s, "data-p": f.p_pay } });
  }));
  plot($("fig-pricing"), {
    title: "How often each index pays", w: chartW("fig-pricing", 640), h: 120 + 18 * idx.length * G, m: { l: narrow() ? 140 : 150 },
    x: { min: 0, max: xmax, label: "years with a payment, %", fmt: (v) => `${v}` },
    y: { min: 0, max: idx.length * G, label: "", ticks: idx.map((_, i) => (idx.length - 1 - i) * G + G / 2), fmt: (v) => idx[idx.length - 1 - Math.floor(v / G)].short },
    hlines: idx.slice(1).map((_, i) => ({ y: (i + 1) * G, color: "#e1e0d9" })),
    lines, dots,
  });
  figure("fig-pricing", `How often each index pays, triggers at the ${R.attach_return_period_y}-year level`,
    SETS.map((s) => ({ label: R.sets[s], color: SET_COL[s], box: true })), R.caption);
  const T = R.triggers;
  table("trigger-table", ["Index", "Trigger, solver runs (main)", "Interval", `Trigger, ${D.emulator.years.toLocaleString("en-US")}-year set`, `Full limit at (${R.exhaust_return_period_y}-year level)`, "Years with a positive index"],
    idx.map((x) => {
      const s = T.solver[x.id], e = T.extended[x.id];
      const v = (val) => unitFmt(x.id, val);
      const fixed = s.attachment_interval[0] === s.attachment_interval[1];
      return [esc(x.name), v(s.attachment) + (/year level$/.test(s.attachment_rule) ? "" : `<br><span class="small mute">${esc(s.attachment_rule)}</span>`), fixed ? "a fixed rule" : iv(s.attachment_interval, v), v(e.attachment), v(s.exhaustion_100y), pc(s.share_of_years_positive)];
    }), `Payment: ${pc(R.min_share, 0)} of the limit at the trigger (${PH}), rising linearly to the full limit (${PH}).`);
  $("trigger-table").querySelectorAll("tbody td:nth-child(2)").forEach((td) => td.classList.add("wrap"));
  const F = R.frequency.solver;
  table("money-table", ["Index", "Paid in a loss year / paid, no loss / loss, unpaid (% of years)", "False-negative rate", "Coverage ratio", "Shortfall a year", "Overpayment a year", "Pure premium a year", "Underpaid in a loss year"],
    idx.map((x) => {
      const f = F[x.id], I = f.intervals;
      return [esc(x.short), `${pc(f.paid_and_loss)} / ${pc(f.paid_no_loss)} / ${pc(f.unpaid_loss)}`, `${fix(f.false_negative_rate)} (${iv(I.false_negative_rate, fix)})`, `${fix(f.coverage_ratio)} (${iv(I.coverage_ratio, fix)})`, `${usdM(f.expected_shortfall)}`, `${usdM(f.expected_overpayment)}`, `${usdM(f.pure_premium)} (${iv(I.pure_premium, usdM)})`, pc(f.p_underpayment_in_loss_years, 0)];
    }), `Loss year: modelled portfolio loss at or above ${usdM(R.loss_year_usd)} (${PH}). Limit ${usdM(R.limit_usd)} (${PH}).`);
  $("money-caption").innerHTML = esc(R.money_caption).replace(/Limit:/, "<b>Limit:</b>");
  table("covers-table", ["Index", "Cover", "Pure premium", "Coverage ratio", "Shortfall", "Overpayment", "Correlation, payout and loss", "Underpaid in a loss year"],
    idx.flatMap((x) => ["fixed", "fitted"].map((k, j) => {
      const c = R.covers[x.id][k];
      return [j ? "" : esc(x.short), k === "fixed" ? "fixed schedule (main)" : "fitted, out of sample", usdM(c.pure_premium), fix(c.coverage_ratio), usdM(c.expected_shortfall), usdM(c.expected_overpayment), fix(c.correlation_payout_loss), pc(c.p_underpayment_in_loss_years, 0)];
    })), `Dollar figures a year, solver runs; capped at the limit (${PH}).`);
  $("covers-caption").innerHTML = esc(R.covers_caption).replace(/Limit:/, "<b>Limit:</b>");
  $("placeholders").innerHTML = R.placeholders.map((p) => `<li data-ph><b>${esc(p.name)}</b> (${PH}): ${esc(p.value)}</li>`).join("");
}

// ------------------------------------------------------------------------------- 4. one real storm
const DAY_SERIES = [
  ["value", "main case", COL.main, 0],
  ["nearest_run", "nearest solver run", COL.c1, 0.22],
  ["emulator_aorc", "emulator on AORC rain", COL.c2, -0.22],
  ["emulator_mrms", "emulator on MRMS radar rain", COL.c3, 0.11],
  ["modelled", "(c) modelled by the replay", COL.c4, 0.22],
  ["mrms", "(d) read on MRMS radar rain", COL.c3, 0.11],
];
function stormDay() {
  const S = D.storm_day, rows = S.rows;
  lede("storm-day", S.lede);
  const ratios = rows.flatMap((r) => [...DAY_SERIES.map(([k]) => r[k]), r.exhaustion].filter((v) => Number.isFinite(v) && v > 0).map((v) => v / r.attachment));
  const xmin = 10 ** Math.floor(Math.log10(Math.min(...ratios))), xmax = 10 ** Math.ceil(Math.log10(Math.max(...ratios)));
  const yOf = (i) => rows.length - 1 - i + 0.5;
  const dots = [];
  rows.forEach((r, i) => {
    dots.push({ x: r.exhaustion / r.attachment, y: yOf(i), color: "#c3c2b7", shape: "square", r: 4, data: { "data-index": r.id, "data-series": "exhaustion" } });
    DAY_SERIES.forEach(([k, , c, dy]) => { if (Number.isFinite(r[k]) && r[k] > 0) dots.push({ x: r[k] / r.attachment, y: yOf(i) + dy, color: c, r: k === "value" ? 6 : 4.5, data: { "data-index": r.id, "data-series": k, "data-value": r[k] } }); });
  });
  plot($("fig-day"), {
    title: "Each index against its trigger", w: chartW("fig-day", 640), h: 300, m: { l: narrow() ? 140 : 150 },
    x: { type: "log", min: xmin, max: xmax, label: "index ÷ trigger (log scale; 1 = the trigger)", fmt: (v) => `${v}×` },
    y: { min: 0, max: rows.length, label: "", ticks: rows.map((_, i) => yOf(i)), fmt: (v) => rows[rows.length - 1 - Math.floor(v)].short },
    vlines: [{ x: 1, color: COL.main, dash: "3 3" }],
    hlines: rows.slice(1).map((_, i) => ({ y: i + 1, color: "#e1e0d9" })),
    dots,
  });
  figure("fig-day", `${esc(S.day)}: would each index have paid?`, [
    ...DAY_SERIES.map(([, l, c]) => ({ label: l, color: c, box: true })).filter((k, i, a) => a.findIndex((x) => x.label === k.label) === i),
    { label: "full limit (exhaustion)", color: "#c3c2b7", box: true }, { label: "trigger", color: COL.main, dash: true },
  ], S.caption);
  const v = (r, val) => (val === undefined ? "–" : r.id === "c_sensors" ? pc(val, 0) : unitFmt(r.id, val));
  table("day-table", ["Index", "Value (main case)", "Trigger", "Paid", "Share of the limit", "Nearest solver run", "Emulator, AORC rain", "Emulator, MRMS rain"],
    rows.map((r) => [esc(r.short), v(r, r.value) + (r.id === "c_sensors" ? `<br><span class="small mute">${r.sensors_above_depth} of ${r.sensors_in_service} sensors in service</span>` : r.id === "d_peak_1h_mm" ? `<br><span class="small mute">MRMS: ${fix(r.mrms, 1)} mm</span>` : ""), r.id === "c_sensors" ? unitFmt(r.id, r.attachment) : v(r, r.attachment), r.paid ? '<span class="paid-yes">yes</span>' : '<span class="paid-no">no</span>', pc(r.share_of_limit, 0), v(r, r.nearest_run), v(r, r.emulator_aorc), v(r, r.emulator_mrms)]),
    `Share of the limit: the payout under the placeholder schedule (${PH}).`);
  $("pilot").innerHTML = S.pilot.map((p) => `<li><span class="who">${esc(p.who)}</span>: ${esc(p.text)}${p.url ? ` <a href="${esc(p.url)}" rel="noopener">source</a>` : ""}</li>`).join("");
}

// ------------------------------------------------------------------------------- 5. noisy labels
function labels() {
  const L = D.labels;
  lede("labels", L.lede);
  const img = $("fig-labels").querySelector("img");
  img.src = L.figure.src; img.parentElement.href = L.figure.src; img.alt = "Candidate days: each source's reports, the fused probability of a flood day and the days each index paid";
  figure("fig-labels", "Day by source, the fused label and the days each index paid", null, L.caption);
  table("sources-table", ["Source", "Days observed", "Reports", "Sensitivity", "Specificity"],
    L.sources.map((s) => [esc(s.name), s.observed_days, s.reports, `${fix(s.sensitivity)} (${iv(s.sensitivity_interval, fix)})`, s.specificity === null ? "not identifiable" : `${fix(s.specificity)} (${iv(s.specificity_interval, fix)})`]));
  table("scores-table", ["Index", "Depth or rain from", "Days (flood days)", "Paid", "Precision", "Recall", "PR-AUC"],
    L.scores.map((s) => [esc(D.pricing.indices.find((x) => x.id === s.index).short), esc(s.how), `${s.days} (${s.flood_days})`, s.days_paid, fix(s.precision), `${fix(s.recall)} (${iv(s.recall_interval, fix)})`, `${fix(s.pr_auc)} (${iv(s.pr_auc_interval, fix)})`]));
  const np = L.no_precedent;
  $("ft8").innerHTML = `<p><b>How new this is.</b> ${esc(L.ft8)}</p><p>Where a survey of published work found no precedent (${esc(np.caveat.charAt(0).toLowerCase() + np.caveat.slice(1))}):</p><ul>${np.items.map((x) => `<li>${esc(x)}</li>`).join("")}</ul>`;
}

// ------------------------------------------------------------------------------- 6. checks, limits
function checks() {
  const C = D.checks;
  lede("checks", C.lede);
  const badge = (p) => (p === true ? '<span class="badge pass">pass</span>' : p === false ? '<span class="badge fail">fail</span>' : '<span class="badge none">reported</span>');
  $("check-cards").innerHTML = `<div class="cards">${C.cards.map((c) => `<div class="card"><a href="../tests/#record-${esc(c.id)}"><b>${esc(c.title)}</b></a> ${badge(c.verdict === "pass" ? true : c.verdict === "fail" ? false : null)}<ul>${C.checks[c.id].map((k) => `<li>${badge(k.passed)}<span>${esc(k.name)}</span></li>`).join("")}</ul></div>`).join("")}</div>`;
  $("fig-checks").querySelector("figcaption").innerHTML = esc(C.caption).replace(/Limit:/, "<b>Limit:</b>");
  $("fig-checks").insertAdjacentHTML("afterbegin", `<h3>${C.records} check records, ${C.sources} sources; the three behind this page</h3>`);
  $("limits").innerHTML = `<h2>Limits</h2>${D.limits.map((g) => `<h3 class="sub">${esc(g.from)}</h3><ul>${g.items.map((x) => `<li>${esc(x)}</li>`).join("")}</ul>`).join("")}<p class="small">Generated by <code>${esc(D.generated_by)}</code> from committed records and data; crc-sdk ${esc(D.software["crc-sdk"])}, crc-framework ${esc(D.software["crc-framework"])}.</p>`;
}

async function main() {
  try {
    D = await (await fetch("../data/page2.json", { cache: "no-store" })).json();
    if (!D.draft) { $("draft-badge").hidden = true; $("draft-note").hidden = true; }
    opening(); storm(); emulator(); pricing(); stormDay(); labels(); checks();
    let w = innerWidth, t;
    addEventListener("resize", () => { clearTimeout(t); t = setTimeout(() => { if (innerWidth !== w) { w = innerWidth; storm(); emulator(); pricing(); stormDay(); } }, 200); });
    document.body.dataset.ready = "1";
  } catch (e) {
    document.body.dataset.error = String((e && e.stack) || e);
    console.error(e);
  }
}
main();
