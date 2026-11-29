// Flood page (F11, first part): reads data/page.json (python -m flood_lab.page) and the FP10 card
// data/f11/rerun.json with its record tests/records/f11-rerun.json. Draws every chart as plain SVG;
// no library, no build step. The page computes no statistic: exceedance points, losses and annuity
// factors come from the data; the break-even view multiplies them (BCR = avoided EAL per dollar of
// value x value x annuity / cost), and the smoke test compares its marks with points computed in Python.
const $ = (id) => document.getElementById(id);
const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
const NS = "http://www.w3.org/2000/svg";

function usd(v) {
  if (v === null || v === undefined || !Number.isFinite(v)) return "–";
  const a = Math.abs(v);
  if (a >= 1e9) return `$${(v / 1e9).toFixed(2)} B`;
  if (a >= 1e6) return `$${(v / 1e6).toFixed(2)} M`;
  if (a >= 1e3) return `$${(v / 1e3).toFixed(1)}k`;
  return `$${v.toFixed(0)}`;
}
const usdRange = (xs) => { const lo = Math.min(...xs), hi = Math.max(...xs); return lo === hi ? usd(lo) : `${usd(lo)} to ${usd(hi)}`; };
const pct = (v, d = 1) => (v === null || v === undefined ? "–" : `${(100 * v).toFixed(d)}%`);
const metres = (v, d = 2) => `${v.toFixed(d)} m`;
const oneIn = (p) => (p > 0 ? `about 1 in ${p >= 0.5 ? (1 / p).toFixed(1) : Math.round(1 / p).toLocaleString("en-US")} years` : "never in the catalogue");
const P = '<span class="tag">[P]</span>';

let D, RERUN = null, RECORD = null;
const state = { site: null, measure: null, family: "low", cost: null };

// ---------------------------------------------------------------------------------------- charts
function el(tag, attrs = {}, parent) { const n = document.createElementNS(NS, tag); for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, v); if (parent) parent.appendChild(n); return n; }
function scale(ax, r0, r1) {
  const log = ax.type === "log";
  const t = (v) => (log ? Math.log10(Math.max(v, ax.min)) : v);
  const a = t(ax.min), b = t(ax.max);
  const f = (v) => r0 + ((t(v) - a) / (b - a)) * (r1 - r0);
  f.inv = (px) => { const u = a + ((px - r0) / (r1 - r0)) * (b - a); return log ? 10 ** u : u; };
  return f;
}
function ticks(ax) {
  if (ax.ticks) return ax.ticks;
  if (ax.type === "log") { const out = []; for (let e = Math.ceil(Math.log10(ax.min)); e <= Math.floor(Math.log10(ax.max)); e++) out.push(10 ** e); return out; }
  const span = ax.max - ax.min, raw = span / 5, mag = 10 ** Math.floor(Math.log10(raw)), step = [1, 2, 2.5, 5, 10].map((m) => m * mag).find((s) => span / s <= 6);
  const out = []; for (let v = Math.ceil(ax.min / step) * step; v <= ax.max + 1e-12; v += step) out.push(+v.toPrecision(12)); return out;
}
// Exceedance points [[x, p]] (P(X > x) for x_i <= x < x_{i+1}) to a step path in data space.
function steps(points, xmax) {
  const out = [];
  points.forEach(([x, p], i) => { const next = i + 1 < points.length ? points[i + 1][0] : xmax; out.push([x, p], [next, p]); });
  return out;
}
const pAt = (points, x) => { let p = 1; for (const [xi, pi] of points) { if (xi <= x) p = pi; else break; } return p; };

function plot(host, o) {
  const W = o.w || 520, H = o.h || 260, m = { l: 58, r: 14, t: 10, b: 40, ...(o.m || {}) };
  host.querySelector("svg.chart")?.remove();
  const svg = el("svg", { class: "chart", viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": o.title || "" });
  host.insertBefore(svg, host.querySelector("figcaption") || null);
  const X = scale(o.x, m.l, W - m.r), Y = scale(o.y, H - m.b, m.t);
  const g = el("g", { class: "grid" }, svg), ax = el("g", { class: "axis" }, svg);
  for (const b of o.bands || []) {
    const x0 = X(Math.max(b.x0, o.x.min)), x1 = X(Math.min(b.x1, o.x.max));
    if (x1 > x0) el("rect", { x: x0, y: b.top ? m.t : H - m.b - (b.h || (H - m.b - m.t)), width: x1 - x0, height: b.h || H - m.b - m.t, fill: b.fill, opacity: b.opacity ?? 1, class: b.cls || "" }, svg);
  }
  for (const v of ticks(o.x)) { el("line", { x1: X(v), x2: X(v), y1: m.t, y2: H - m.b }, g); const t = el("text", { x: X(v), y: H - m.b + 14, "text-anchor": "middle" }, ax); t.textContent = o.x.fmt ? o.x.fmt(v) : v; }
  for (const v of ticks(o.y)) { el("line", { x1: m.l, x2: W - m.r, y1: Y(v), y2: Y(v) }, g); const t = el("text", { x: m.l - 6, y: Y(v) + 4, "text-anchor": "end" }, ax); t.textContent = o.y.fmt ? o.y.fmt(v) : v; }
  el("line", { x1: m.l, x2: W - m.r, y1: H - m.b, y2: H - m.b }, ax); el("line", { x1: m.l, x2: m.l, y1: m.t, y2: H - m.b }, ax);
  const xl = el("text", { x: (m.l + W - m.r) / 2, y: H - 6, "text-anchor": "middle" }, ax); xl.textContent = o.x.label;
  const yl = el("text", { x: 12, y: (m.t + H - m.b) / 2, "text-anchor": "middle", transform: `rotate(-90 12 ${(m.t + H - m.b) / 2})` }, ax); yl.textContent = o.y.label;
  const clipId = `c${Math.random().toString(36).slice(2)}`;
  el("rect", { x: m.l, y: m.t - 1, width: W - m.l - m.r, height: H - m.t - m.b + 2 }, el("clipPath", { id: clipId }, svg));
  const body = el("g", { "clip-path": `url(#${clipId})` }, svg);
  for (const h of o.hlines || []) { el("line", { x1: m.l, x2: W - m.r, y1: Y(h.y), y2: Y(h.y), stroke: h.color, "stroke-width": 1.2, "stroke-dasharray": h.dash || "" }, body); if (h.label) { const t = el("text", { x: m.l + 6, y: Y(h.y) - 5, "text-anchor": "start", class: "lbl" }, svg); t.textContent = h.label; } }
  for (const v of o.vlines || []) { el("line", { y1: m.t, y2: H - m.b, x1: X(v.x), x2: X(v.x), stroke: v.color, "stroke-width": 1, "stroke-dasharray": v.dash || "" }, body); }
  for (const s of o.lines || []) {
    const pts = s.pts.filter(([x, y]) => Number.isFinite(x) && Number.isFinite(y)).map(([x, y]) => [X(Math.min(Math.max(x, o.x.min), o.x.max)), Y(Math.min(Math.max(y, o.y.min), o.y.max))]);
    if (pts.length < 2) continue;
    el("path", { d: "M" + pts.map((p) => p.map((v) => v.toFixed(1)).join(",")).join("L"), fill: "none", stroke: s.color, "stroke-width": s.width || 2, "stroke-dasharray": s.dash || "", "stroke-linejoin": "round", "data-series": s.id || "" }, body);
    if (s.label) { const [lx, ly] = pts[s.labelAt === "start" ? 0 : pts.length - 1]; const t = el("text", { x: Math.min(lx + 4, W - m.r - 2), y: ly - 12, "text-anchor": s.labelAt === "start" ? "start" : "end", class: "lbl" }, svg); t.textContent = s.label; }
  }
  for (const d of o.dots || []) {
    if (!(d.x >= o.x.min && d.x <= o.x.max && d.y >= o.y.min && d.y <= o.y.max)) continue;
    el("circle", { cx: X(d.x), cy: Y(d.y), r: 5, fill: d.color, stroke: "#fcfcfb", "stroke-width": 2, class: d.cls || "", ...(d.data || {}) }, svg);
    if (d.label) { const t = el("text", { x: X(d.x) + (d.anchor === "end" ? -8 : 8), y: Y(d.y) + (d.dy ?? -8), "text-anchor": d.anchor || "start", class: "lbl" }, svg); t.textContent = d.label; }
  }
  if (o.hover) {
    const cross = el("line", { class: "crosshair", y1: m.t, y2: H - m.b, x1: 0, x2: 0, visibility: "hidden" }, svg);
    const hit = el("rect", { class: "hit", x: m.l, y: m.t, width: W - m.l - m.r, height: H - m.t - m.b }, svg);
    const tip = $("tip");
    hit.addEventListener("pointermove", (e) => {
      const r = svg.getBoundingClientRect(), px = ((e.clientX - r.left) / r.width) * W;
      cross.setAttribute("x1", px); cross.setAttribute("x2", px); cross.setAttribute("visibility", "visible");
      tip.innerHTML = o.hover(X.inv(px)); tip.hidden = false;
      tip.style.left = `${Math.min(e.clientX + 14, innerWidth - 290)}px`; tip.style.top = `${e.clientY + 14}px`;
    });
    hit.addEventListener("pointerleave", () => { tip.hidden = true; cross.setAttribute("visibility", "hidden"); });
  }
  return svg;
}
function keyHtml(items) { return `<div class="key">${items.map((k) => `<span><i class="${k.dash ? "dash" : ""}${k.box ? " box" : ""}" style="${k.box ? `background:${k.color}` : `border-color:${k.color}`}"></i>${esc(k.label)}</span>`).join("")}</div>`; }
const famColor = (f) => getComputedStyle(document.documentElement).getPropertyValue(`--fam-${f}`).trim();
function setFigure(id, title, key, caption) {
  const f = $(id); f.querySelector("h3")?.remove(); f.querySelector(".key")?.remove();
  f.insertAdjacentHTML("afterbegin", `<h3>${title}</h3>${key ? keyHtml(key) : ""}`);
  f.querySelector("figcaption").innerHTML = caption;
}

// ------------------------------------------------------------------------------------- the page
const site = () => D.sites[state.site];
const fam = () => site().families[state.family];
const measureLabel = (id) => D.measures.find((m) => m.id === id).label;
const famName = (f) => D.families.find((x) => x.id === f).name;

function controls() {
  $("site-pick").innerHTML = [D.lead, D.second].map((id) => `<button type="button" role="radio" data-site="${id}">${esc(D.sites[id].name)}${id === D.lead ? " (lead)" : ""}</button>`).join("");
  $("measure-pick").innerHTML = D.measures.map((m) => `<button type="button" role="radio" data-measure="${m.id}">${esc(m.label)} ${"<span class='tag' style='color:inherit'>[P]</span>"}</button>`).join("");
  $("family-pick").innerHTML = D.families.map((f) => `<option value="${f.id}">${esc(f.name)}</option>`).join("");
  $("site-pick").addEventListener("click", (e) => { const b = e.target.closest("button"); if (b) set({ site: b.dataset.site }); });
  $("measure-pick").addEventListener("click", (e) => { const b = e.target.closest("button"); if (b) set({ measure: b.dataset.measure }); });
  $("family-pick").addEventListener("change", (e) => set({ family: e.target.value }));
  const [c0, c1] = D.breakeven.cost_axis.map(Math.log10);
  $("cost").addEventListener("input", (e) => set({ cost: 10 ** (c0 + (c1 - c0) * (+e.target.value / 1000)) }, false));
}
function set(change, write = true) {
  Object.assign(state, change);
  if (write) { const p = new URLSearchParams({ site: state.site, measure: state.measure, family: state.family }); history.replaceState(null, "", `#${p}`); }
  render();
}

function render() {
  const s = site(), f = fam();
  document.querySelectorAll("#site-pick button").forEach((b) => b.setAttribute("aria-checked", b.dataset.site === state.site));
  document.querySelectorAll("#measure-pick button").forEach((b) => b.setAttribute("aria-checked", b.dataset.measure === state.measure));
  $("family-pick").value = state.family;
  const [c0, c1] = D.breakeven.cost_axis.map(Math.log10);
  $("cost").value = Math.round(((Math.log10(state.cost) - c0) / (c1 - c0)) * 1000);
  $("cost-out").textContent = usd(state.cost);
  const kv = s.kv ? `${s.kv.toFixed(0)} kV ${esc(s.kind)} substation` : "substation";
  $("site-line").innerHTML = `${esc(s.name)} (<code>${esc(s.id)}</code>), ${kv}. Replacement value ${usd(s.values.low)} to ${usd(s.values.high)}, mid ${usd(s.values.mid)} ${P} (${esc(s.value_note)}).${s.id === D.lead ? ` Lead asset: ${esc(D.lead_rule)}.` : ""}`;
  tiles(s); depthChart(s); curveChart(s); exceedChart(s, f); noValue(s); familyTable(s); lossCurves(); breakeven(s);
  document.body.dataset.site = state.site; document.body.dataset.measure = state.measure; document.body.dataset.family = state.family;
}

function tiles(s) {
  const fams = Object.values(s.families), m = state.measure;
  const be = fams.map((f) => f.measures[m].break_even["0.07|main"]);
  const t = [
    [`Deepest water, ${D.catalogue.runs}-storm catalogue`, metres(s.max_lead_depth_m), `lead depth over 25 m² ${P}`],
    ...(s.ida_lead_depth_m !== undefined && s.ida_lead_depth_m !== null ? [["Ida 2021 replay", metres(s.ida_lead_depth_m, 3), "the lead-asset rule"]] : []),
    ["Wet in", pct(s.wet_share_of_years), `of synthetic years (≥ ${D.dry_threshold_m} m ${P})`],
    ["Expected annual loss", usdRange(fams.map((f) => f.eal)), `four families, mid value ${P}`],
    [`Avoided, ${measureLabel(m)}`, usdRange(fams.map((f) => f.measures[m].avoided_eal)), `a year, mid value ${P}`],
    ["Break-even cost at 7%", usdRange(be), `${D.breakeven.lives[m.split("_")[0]].main} y life ${P}; the raise pays below this`],
    ["Out of service", pct(s.outage.baseline.annual_probability, 1), `a year, above ${metres(D.outage_threshold_m)}`],
  ];
  $("tiles").innerHTML = t.map(([k, v, n]) => `<div class="tile"><div class="k">${k}</div><div class="v">${v}</div><div class="n">${n}</div></div>`).join("");
}

function depthBands(xmax) {
  const sc = D.depth_scale, out = [];
  sc.breaks_m.forEach((b, i) => out.push({ x0: b, x1: i + 1 < sc.breaks_m.length ? sc.breaks_m[i + 1] : xmax, fill: sc.colours[i], opacity: 0.35 }));
  return out;
}
function depthKey() { return D.depth_scale.labels.map((l, i) => ({ label: `${l} [${D.depth_scale.tags[i]}]`, color: D.depth_scale.colours[i], box: true })); }

function depthChart(s) {
  const pts = s.depth_exceedance, xmax = Math.max(0.7, s.max_lead_depth_m * 1.15);
  const pmin = 1 / D.catalogue.M;
  plot($("fig-depth"), {
    title: "Depth frequency", x: { min: 0, max: xmax, label: "lead depth, m", fmt: (v) => v.toFixed(1) }, y: { type: "log", min: pmin, max: 1, label: "P(year's depth > x)", fmt: (v) => (v >= 0.01 ? v : v.toExponential(0)) },
    bands: depthBands(xmax),
    lines: [{ pts: steps(pts, xmax).map(([x, p]) => [x, Math.max(p, pmin)]), color: "#0b0b0b", width: 2 }],
    dots: Object.entries(s.depth_rp).filter(([, d]) => d > 0).map(([t, d]) => ({ x: d, y: 1 / +t, color: "#0b0b0b", label: `1 in ${t}`, dy: -8 })),
    hover: (x) => `Depth ${x.toFixed(3)} m: exceeded in ${pct(pAt(pts, x), 1)} of years (${oneIn(pAt(pts, x))})`,
  });
  setFigure("fig-depth", `Depth frequency at ${esc(s.name)}`, depthKey(), D.captions.depth.replace(/^Lead depth/, "Lead depth"));
}

function curveChart(s) {
  const xmax = 3, m = state.measure;
  const lines = D.families.map((f) => ({ pts: s.families[f.id].curve, color: famColor(f.id), width: f.id === state.family ? 2.5 : 1.3, id: f.id }));
  lines.push({ pts: s.families[state.family].curve_measures[m], color: famColor(state.family), width: 2.5, dash: "6 4", id: "measure" });
  const ymax = Math.max(...D.families.flatMap((f) => s.families[f.id].curve.filter(([x]) => x <= xmax).map(([, y]) => y))) * 1.08;
  plot($("fig-curves"), {
    title: "Damage-curve envelope", x: { min: 0, max: xmax, label: "depth above ground, m", fmt: (v) => v.toFixed(1) }, y: { min: 0, max: ymax, label: "damage ratio", fmt: (v) => `${Math.round(v * 100)}%` },
    bands: depthBands(xmax).map((b) => ({ ...b, h: 8 })),
    vlines: [{ x: s.max_lead_depth_m, color: "#0b0b0b", dash: "2 3" }],
    lines,
    hover: (x) => D.families.map((f) => { const c = s.families[f.id].curve; let y = 0; for (let i = 1; i < c.length; i++) if (c[i][0] >= x) { const [x0, y0] = c[i - 1], [x1, y1] = c[i]; y = y0 + ((y1 - y0) * (x - x0)) / (x1 - x0 || 1); break; } return `${esc(f.name)}: ${pct(y)}`; }).join("<br>") + `<br><span class="mute">depth ${x.toFixed(2)} m</span>`,
  });
  setFigure("fig-curves", "Damage-curve envelope, four families",
    [...D.families.map((f) => ({ label: f.name, color: famColor(f.id) })), { label: `${famName(state.family)}, ${measureLabel(m)} [P]`, color: famColor(state.family), dash: true }, { label: "deepest catalogue depth", color: "#0b0b0b", dash: true }],
    D.captions.curves);
}

function exceedChart(s, f) {
  const m = state.measure, before = f.exceedance, after = f.measures[m].exceedance || [];
  const xmax = Math.max(...before.map(([x]) => x)) * 1.05 || 1, pmin = 1 / D.catalogue.M;
  const none = after.every(([x, p]) => p === 0 || x === 0 && p === 0);
  plot($("fig-exceed"), {
    title: "Loss exceedance", x: { min: 0, max: xmax, label: `loss in the year, USD, mid value [P]`, fmt: usd }, y: { type: "log", min: pmin, max: 1, label: "P(year's loss > x)", fmt: (v) => (v >= 0.01 ? v : v.toExponential(0)) },
    lines: [
      { pts: steps(before, xmax).map(([x, p]) => [x, Math.max(p, pmin)]), color: famColor(state.family), width: 2, id: "before" },
      ...(none ? [] : [{ pts: steps(after, xmax).map(([x, p]) => [x, Math.max(p, pmin)]), color: famColor(state.family), width: 2, dash: "6 4", id: "after" }]),
    ],
    hover: (x) => `Loss ${usd(x)}: exceeded in ${pct(pAt(before, x), 1)} of years before, ${pct(pAt(after, x), 1)} after`,
  });
  setFigure("fig-exceed", `Loss exceedance, ${esc(famName(state.family))}`,
    [{ label: "no measure", color: famColor(state.family) }, { label: `${measureLabel(m)} [P]${none ? ": no loss in any catalogue year" : ""}`, color: famColor(state.family), dash: true }],
    D.captions.exceedance);
}

function noValue(s) {
  const m = state.measure, rows = D.families.map((f) => { const x = s.families[f.id]; return `<tr><td class="l"><span class="sw" style="background:${famColor(f.id)}"></span>${esc(f.name)}</td><td>${pct(x.ead_ratio, 3)}</td><td>${pct(x.ratio_rp["100"], 2)}</td><td>${pct(x.ratio_rp["500"], 2)}</td><td>${pct(x.measures[m].avoided_eal_per_value, 3)}</td></tr>`; }).join("");
  $("no-value").innerHTML = `<h3>Results that need no replacement value</h3><div class="scroll"><table class="data" style="margin-top:4px"><thead><tr><th class="l">Family</th><th>Expected annual damage, share of value</th><th>Damage ratio, 1 in 100</th><th>1 in 500</th><th>Avoided a year, share of value (${esc(measureLabel(m))})</th></tr></thead><tbody>${rows}</tbody></table></div><p class="caption">${esc(D.captions.no_value)}</p>`;
}

function familyTable(s) {
  const m = state.measure, life = D.breakeven.lives[m.split("_")[0]];
  const head = `<thead><tr><th class="l">Curve family</th><th>Expected annual loss ${P}</th>${D.return_periods.map((t) => `<th>Loss, 1 in ${t}</th>`).join("")}<th>Avoided a year, ${esc(measureLabel(m))}</th><th>Break-even at 7%, ${life.main} y (${life.low}–${life.high} y) ${P}</th><th>Break-even at 3.1% (not a FEMA rate), ${life.main} y</th><th>Break-even at 7%, across the value range ${P}</th></tr></thead>`;
  const rows = D.families.map((f) => {
    const x = s.families[f.id], q = x.measures[m];
    return `<tr class="${f.id === state.family ? "sel" : ""}" data-family="${f.id}"><td class="l"><span class="sw" style="background:${famColor(f.id)}"></span>${esc(f.name)} <code>${esc(x.curve_id)}</code></td><td>${usd(x.eal)}</td>${D.return_periods.map((t) => `<td>${usd(x.loss_rp[t])}</td>`).join("")}<td>${usd(q.avoided_eal)}</td><td>${usd(q.break_even["0.07|main"])} (${usd(q.break_even["0.07|low"])}–${usd(q.break_even["0.07|high"])})</td><td>${usd(q.break_even["0.031|main"])}</td><td>${usd(q.break_even_7_main_by_value.low)}–${usd(q.break_even_7_main_by_value.high)}</td></tr>`;
  }).join("");
  $("family-table").innerHTML = head + `<tbody>${rows}</tbody>`;
  $("cap-table").innerHTML = `<b>Loss by return period and break-even cost.</b> ${esc(D.captions.loss_rp)} Break-even cost: the largest measure cost at which the benefit-cost ratio is 1; no measure cost is assumed. Dollar figures rest on the placeholder replacement value ${P}.`;
  const o = s.outage;
  $("cap-outage").innerHTML = `<b>Outage.</b> Annual probability out of service: ${pct(o.baseline.annual_probability, 1)} without a measure, ${pct((o[m] || o.baseline).annual_probability, 1)} with ${esc(measureLabel(m))}; deepest catalogue depth ${metres(o.max_lead_depth_m)} against ${metres(D.outage_threshold_m)}. ${esc(D.captions.outage)}`;
  document.querySelectorAll("#family-table tbody tr").forEach((tr) => tr.addEventListener("click", () => set({ family: tr.dataset.family })));
}

function lossCurves() {
  const m = state.measure, pmin = 1 / D.catalogue.M, host = $("loss-grid");
  const panels = [D.lead, D.second].map((id) => { const f = D.sites[id].families[state.family]; return { id, title: `${D.sites[id].name}, ${famName(state.family)}`, before: f.exceedance, after: f.measures[m].exceedance || [], after_label: `${measureLabel(m)} [P]` }; });
  const pf = D.portfolio;
  panels.push({ id: "buildings", title: `Buildings of the study area (${pf.buildings.toLocaleString("en-US")})`, before: pf.baseline, after: pf.fm8_all, after_label: `dry floodproofing ${pf.height_m} m, all [P]`, after2: pf.fm8_nonres, after2_label: `non-residential only [P]` });
  host.innerHTML = panels.map((p) => `<figure class="fig" id="lc-${p.id}"><figcaption></figcaption></figure>`).join("");
  for (const p of panels) {
    const xmax = Math.max(...p.before.map(([x]) => x)) * 1.05 || 1;
    const line = (pts, dash, color, id) => ({ pts: steps(pts, xmax).map(([x, q]) => [x, Math.max(q, pmin)]), color, dash, width: 2, id });
    const col = p.id === "buildings" ? "#52514e" : famColor(state.family);
    const lines = [line(p.before, "", col, "before")];
    if (p.after.some(([, q]) => q > 0)) lines.push(line(p.after, "6 4", col, "after"));
    if (p.after2) lines.push(line(p.after2, "2 3", col, "after2"));
    plot($(`lc-${p.id}`), { w: 360, h: 240, m: { l: 50 }, title: p.title, x: { min: 0, max: xmax, label: "loss in the year, USD", fmt: usd, ticks: [0, xmax / 2, xmax].map((v) => +v.toPrecision(2)) }, y: { type: "log", min: pmin, max: 1, label: "P(loss > x)", fmt: (v) => (v >= 0.01 ? v : v.toExponential(0)) }, lines,
      hover: (x) => `Loss ${usd(x)}: ${pct(pAt(p.before, x), 1)} of years before, ${pct(pAt(p.after, x), 1)} after${p.after2 ? `, ${pct(pAt(p.after2, x), 1)} non-residential only` : ""}` });
    const key = [{ label: "no measure", color: col }, { label: p.after_label + (lines.length === 1 ? ": no loss left" : ""), color: col, dash: true }];
    if (p.after2) key.push({ label: p.after2_label, color: col, dash: true });
    setFigure(`lc-${p.id}`, esc(p.title), key, p.id === "buildings" ? `Expected annual loss ${usd(pf.eal_baseline)}; avoided ${usd(pf.avoided_all)} (all), ${usd(pf.avoided_nonres)} (non-residential, ${pf.buildings_nonres.toLocaleString("en-US")} buildings) ${P}.` : `Expected annual loss ${usd(D.sites[p.id].families[state.family].eal)} ${P}.`);
  }
  $("cap-loss-curves").innerHTML = `<b>Loss curves.</b> ${esc(D.captions.loss_curves)}`;
}

function breakeven(s) {
  const B = s.breakeven, m = state.measure, kind = m.split("_")[0], life = B.lives[kind], C = state.cost;
  const fam_ = state.family, rho = s.families[fam_].measures[m].avoided_eal_per_value;
  const A = (r, y) => B.annuity[`${r}|${y}`];
  const [v0, v1] = B.value_axis, bcr = (v, r, y) => (rho * v * A(r, y)) / C, vstar = (r, y) => (rho > 0 ? C / (rho * A(r, y)) : null);
  const xs = [v0, v1];
  const lines = [], dots = [];
  const color = famColor(fam_);
  lines.push({ pts: xs.map((v) => [v, bcr(v, "0.07", life.main)]), color, width: 2.5, id: "r7", label: "7% (FEMA)", labelAt: "end" });
  lines.push({ pts: xs.map((v) => [v, bcr(v, "0.031", life.main)]), color, width: 2, dash: "6 4", id: "r31", label: "3.1%, not a FEMA rate", labelAt: "start" });
  const lifeBand = [[v0, bcr(v0, "0.07", life.low)], [v1, bcr(v1, "0.07", life.low)], [v1, bcr(v1, "0.07", life.high)], [v0, bcr(v0, "0.07", life.high)]];
  const svgHost = $("fig-breakeven");
  const range = s.values, y0 = 1e-3, y1 = 1e2;
  const v7 = vstar("0.07", life.main), v31 = vstar("0.031", life.main);
  if (v7) dots.push({ x: v7, y: 1, color: "#b42318", label: `BCR = 1 at ${usd(v7)}`, cls: "be-dot", data: { "data-rate": "0.07", "data-value": v7 }, dy: 20 });
  if (v31) dots.push({ x: v31, y: 1, color: "#b42318", label: `${usd(v31)} (3.1%, not a FEMA rate)`, cls: "be-dot", data: { "data-rate": "0.031", "data-value": v31 }, dy: -12, anchor: "end" });
  const svg = plot(svgHost, {
    w: 960, h: 340, m: { l: 64, b: 42 }, title: "Break-even view",
    x: { type: "log", min: v0, max: v1, label: "replacement value, USD (placeholder range FD4 shaded) [P]", fmt: usd }, y: { type: "log", min: y0, max: y1, label: "benefit-cost ratio", fmt: (v) => (v >= 1 ? v : v.toString()) },
    bands: [{ x0: range.low, x1: range.high, fill: "var(--fd4)", opacity: 0.8 }],
    vlines: [{ x: range.mid, color: "#52514e", dash: "3 3" }],
    hlines: [{ y: 1, color: "#b42318", label: "BCR = 1" }],
    lines, dots,
    hover: (v) => `Value ${usd(v)}: BCR ${bcr(v, "0.07", life.main).toPrecision(3)} at 7% (life ${life.low}–${life.high} y: ${bcr(v, "0.07", life.low).toPrecision(3)}–${bcr(v, "0.07", life.high).toPrecision(3)}); ${bcr(v, "0.031", life.main).toPrecision(3)} at 3.1% (not a FEMA rate)`,
  });
  // the life band, drawn under the lines
  const X = scale({ type: "log", min: v0, max: v1 }, 64, 960 - 14), Y = scale({ type: "log", min: y0, max: y1 }, 340 - 42, 10);
  const band = el("path", { d: "M" + lifeBand.map(([v, b]) => `${X(v).toFixed(1)},${Y(Math.min(Math.max(b, y0), y1)).toFixed(1)}`).join("L") + "Z", fill: "var(--life)", class: "life-band" });
  svg.querySelector("g[clip-path]").prepend(band);
  setFigure("fig-breakeven", `${esc(s.name)}, ${esc(measureLabel(m))} ${P}, ${esc(famName(fam_))}: benefit-cost ratio against replacement value at a measure cost of ${usd(C)}`,
    [{ label: "7% (FEMA), life " + life.main + " y [P]", color }, { label: "3.1% (not a FEMA rate)", color, dash: true }, { label: `life ${life.low}–${life.high} y at 7% [P]`, color: "rgba(42,120,214,.25)", box: true }, { label: "placeholder value range (FD4) [P]", color: "#f3e3bf", box: true }, { label: "mid value", color: "#52514e", dash: true }],
    `${esc(D.captions.breakeven)} Measure cost: ${usd(C)}, ${esc(B.default_cost_note)}. Project life: ${esc(B.life_note)}.`);
  // table: break-even value per family, at this cost
  const rows = D.families.map((f) => {
    const r = s.families[f.id].measures[m].avoided_eal_per_value;
    const vs = (rate, y) => (r > 0 ? C / (r * A(rate, y)) : null);
    const inRange = (v) => (v === null ? "never (no avoided loss)" : v <= range.low ? "below the range: pays across it" : v >= range.high ? "above the range: does not pay in it" : "inside the range");
    const v = vs("0.07", life.main);
    return `<tr class="${f.id === fam_ ? "sel" : ""}" data-family="${f.id}"><td class="l"><span class="sw" style="background:${famColor(f.id)}"></span>${esc(f.name)}</td><td>${pct(r, 4)}</td><td data-v7="${v ?? ""}">${usd(v)}</td><td>${usd(vs("0.07", life.high))} to ${usd(vs("0.07", life.low))}</td><td>${usd(vs("0.031", life.main))}</td><td class="l">${inRange(v)}</td><td>${r > 0 ? (r * range.mid * A("0.07", life.main) / C).toPrecision(3) : "0"}</td></tr>`;
  }).join("");
  $("breakeven-table").innerHTML = `<thead><tr><th class="l">Curve family</th><th>Avoided loss a year per dollar of value (needs no value)</th><th>Value at BCR = 1, 7%, ${life.main} y</th><th>…across life ${life.low}–${life.high} y [P]</th><th>Value at BCR = 1, 3.1% (not a FEMA rate)</th><th class="l">Against the placeholder range ${usd(range.low)}–${usd(range.high)}</th><th>BCR at mid value, 7%</th></tr></thead><tbody>${rows}</tbody>`;
  document.querySelectorAll("#breakeven-table tbody tr").forEach((tr) => tr.addEventListener("click", () => set({ family: tr.dataset.family })));
}

// ------------------------------------------------------------------------------- asset classes
const N = (x) => x.toLocaleString("en-US");
const tagged = (t) => esc(t).replaceAll("[P]", P);
function assets() {
  const A = D.assets, S = A.substations, B = A.buildings, X = A.example, C = A.components, F = A.schematics;
  $("cap-assets").innerHTML = tagged(D.captions.assets);
  const vc = S.value_classes.map((c) => `<li><b>${esc(c.class)}</b> (${c.sites.map(esc).join(", ")}): ${usd(c.low)} to ${usd(c.high)}, mid ${usd(c.mid)} ${P}<br><span class="mute">low: ${esc(c.low_source)}; high: ${esc(c.high_source)}; mid: ${esc(c.mid_rule)}</span></li>`).join("");
  const out = [...S.removed.map((r) => `<li>${esc(r.name)} (<code>${esc(r.id)}</code>), removed: ${esc(r.reason)}</li>`), ...S.left_out.map((r) => `<li>${esc(r.name)}: ${esc(r.reason)}</li>`)].join("");
  $("class-substations").innerHTML = `<h3>Substations</h3>
    <div><span class="count" data-n="${S.in_sums}">${S.in_sums}</span> in the loss sums, of ${S.kept} kept and ${S.count} records</div>
    <dl><dt>Value</dt><dd>placeholder range by class (FD4):<ul>${vc}</ul></dd>
    <dt>Curves</dt><dd>${S.families.length} families, never one (C-3), by the site's role (C-5): ${S.families.map((f) => esc(f.name)).join("; ")}</dd>
    <dt>Depth</dt><dd>${esc(S.depth).replace("[P]", P)}, in every catalogue run (point route, ${S.depth_point_compared} sites). The grid cell is a comparison only (${S.depth_grid_compared} site centroids in a read cell).</dd>
    <dt>Left out</dt><dd><ul>${out}</ul></dd></dl>
    <p class="caption">${tagged(D.captions.assets_substations)}</p>`;
  const routes = B.routes.map((r) => `<tr><td class="l">${esc(r.route)}</td><td>${N(r.count)}</td><td class="l wrap">${esc(r.basis)} <span class="tag">[${esc(r.tag)}]</span></td><td>${usd(r.value_median)}</td><td>${usd(r.value_total)}</td></tr>`).join("");
  const reasons = Object.entries(B.left_out_by_reason).sort((a, b) => b[1] - a[1]).map(([k, v]) => `<li>${N(v)}: ${esc(k)}</li>`).join("");
  $("class-buildings").innerHTML = `<h3>Buildings</h3>
    <div><span class="count" data-n="${B.in_sums}">${N(B.in_sums)}</span> in the loss sums, of ${N(B.count)}; value in the sums ${usd(B.value_in_sums)}</div>
    <dl><dt>Value</dt><dd>one route per building (mid value, 2026 USD):
      <div class="scroll"><table class="data" id="route-table"><thead><tr><th class="l">Route</th><th>Buildings</th><th class="l">Value basis</th><th>Median</th><th>Total</th></tr></thead><tbody>${routes}</tbody></table></div></dd>
    <dt>Curves</dt><dd>${N(B.curves_used)} Hazus structure curves for ${N(B.with_curve)} buildings: ${esc(B.curve_source)}</dd>
    <dt>Depth</dt><dd>${esc(B.depth)}, read at the depth above first floor (BD-2); ${N(B.depth_point_compared)} buildings. The grid cell is a comparison only (${N(B.depth_grid_compared)} buildings in a read cell).</dd>
    <dt>How the loss arises</dt><dd>share of the buildings' expected annual loss (${usd(B.mechanisms.eal_total_usd)}), year by building:<ul id="mechanisms">${Object.entries(B.mechanisms.mechanisms).sort((a, b) => b[1].share - a[1].share).map(([k, m]) => `<li data-mechanism="${k}" data-share="${m.share}"><b>${pct(m.share)}</b> ${tagged(m.label)}</li>`).join("")}</ul></dd>
    <dt>Left out</dt><dd>${N(B.left_out)} buildings, ${usd(B.left_out_value)} of value, never counted as zero:<ul id="left-out">${reasons}</ul></dd></dl>
    <p class="caption">${tagged(D.captions.assets_buildings)}</p>`;
  // the two schematics: SVG on the page, PNG one click away; captions and sources from the data
  const fig = (id, key, alt) => {
    const f = $(id), file = F.files[key];
    f.insertAdjacentHTML("afterbegin", `<img src="${esc(file.svg)}" alt="${esc(alt)}" width="1100" height="640" loading="lazy">`);
    f.querySelector("figcaption").innerHTML = `${tagged(F.captions[key])} <a href="${esc(file.png)}">PNG</a><div class="src">Numbers from: ${Object.entries(F.sources[key]).map(([k, v]) => `${esc(k)}: <code>${esc(v)}</code>`).join("; ")}</div>`;
  };
  fig("fig-sub-schematic", "substation", `Side view of ${F.substation.name}: control house, switchgear on its base, transformers, water lines (${F.stamp})`);
  fig("fig-bld-schematic", "building", `Side view of building ${X.id}: basement, first floor, water at the wall (${F.stamp})`);
  // the component split (FA)
  const comp = Object.fromEntries(C.components.map((c) => [c.name, c]));
  const h = Math.max(...C.raises.map((r) => r.height_m));
  const rows = C.raises.filter((r) => r.height_m === h).map((r) => { const c = comp[r.target]; return `<tr data-target="${r.target}"><td class="l">${r.target === "site" ? "whole site" : esc(c.label)}</td><td>${c ? `${pct(c.share)} ${P}` : "–"}</td><td>${c ? metres(c.height_m, c.height_m ? 4 : 0) + ` [${esc(c.height_tag)}]` : "–"}</td><td>${usd(r.avoided_eal)}</td><td data-share="${r.share_of_site}">${pct(r.share_of_site)}</td><td>${usd(r.break_even_7)}</td><td>${usd(r.break_even_31)}</td></tr>`; }).join("");
  const rec = C.recombination.map((r) => `<tr><td class="l">${esc(r.name)}</td><td>${usd(r.eal_single)}</td><td>${usd(r.eal_whole)}</td><td>${r.max_rel_difference.toExponential(1)}</td><td>${r.eq9_1_ratio.toFixed(3)}</td></tr>`).join("");
  $("components").innerHTML = `<h3>The substation as three subsystems (FA)</h3>
    <p class="small" style="margin:0">${esc(F.substation.name)}, ${esc(C.family_name)}, mid value ${usd(C.value_mid)} ${P}. Raise by ${h} m ${P}, one subsystem or the whole site:</p>
    <div class="scroll"><table class="data" id="component-table"><thead><tr><th class="l">Raised</th><th>Value share</th><th>Height above ground</th><th>Avoided a year</th><th>Of the whole-site raise</th><th>Break-even 7%, ${C.life_y} y ${P}</th><th>3.1% (not a FEMA rate)</th></tr></thead><tbody>${rows}</tbody></table></div>
    <p class="small" style="margin:8px 0 0">Recombination: the three subsystems, each on the site's curve (FA-R1, main), give back the single-curve expected annual loss; reading each at depth minus its height (FA-R2, sensitivity) does not.</p>
    <div class="scroll"><table class="data" id="recombination-table"><thead><tr><th class="l">Curve family</th><th>Single curve (F6)</th><th>Three subsystems, FA-R1</th><th>Largest difference per year (relative)</th><th>FA-R2 / single</th></tr></thead><tbody>${rec}</tbody></table></div>
    <p class="caption" id="cap-components">${tagged(D.captions.components)}</p>`;
  // the worked example building
  $("example").innerHTML = `<h3>One worked example: building ${esc(X.id)}</h3>
    <div class="scroll"><table class="data kv" id="example-table"><tbody>
      <tr><td class="l">Occupancy, storeys, basement</td><td>${esc(X.occupancy)}, ${X.storeys}, ${esc(X.basement)}</td></tr>
      <tr><td class="l">Value (mid, ${esc(X.route)} route)</td><td data-v="${X.value_mid_usd_2026}">${usd(X.value_mid_usd_2026)} <span class="tag">[${esc(X.value_tag)}]</span>${X.value_substitute ? " substitute" : ""}</td></tr>
      <tr><td class="l">First-floor height (${esc(X.ffh_source)})</td><td data-v="${X.ffh_m}">${metres(X.ffh_m, 3)}</td></tr>
      <tr><td class="l">Curve</td><td class="wrap"><code>${esc(X.curve_id)}</code>, ${esc(X.curve_note)}</td></tr>
      <tr><td class="l">Expected annual loss</td><td data-v="${X.eal_usd}">${usd(X.eal_usd)}</td></tr>
      <tr><td class="l">1-in-100 year: water at the wall</td><td>${metres(X.depth_100y_m, 3)}; above first floor ${metres(X.depth_above_floor_m)} (BD-2)${X.ratio_100y !== null ? `; curve read: damage ratio ${X.ratio_100y.toFixed(4)}` : ""}</td></tr>
      <tr><td class="l">1-in-100 loss</td><td data-v="${X.loss_100y_usd}">${usd(X.loss_100y_usd)}</td></tr>
      <tr><td class="l">Wet in</td><td>${X.runs_read} of ${X.runs} catalogue runs</td></tr>
      <tr><td class="l">Chosen from</td><td>${X.selection.candidates} candidates among ${N(X.selection.class_buildings)} ${esc(X.selection.class_occupancy)} buildings on <code>${esc(X.selection.class_curve)}</code></td></tr>
    </tbody></table></div>
    <p class="small mute" style="margin:6px 0 0">Value basis: ${esc(X.value_source)}.</p>
    <p class="caption" id="cap-example">${tagged(D.captions.example)}</p>`;
  comparison(A.comparison);
}

// "CRC and other frameworks": data/comparison.json (python -m flood_lab.comparison), copied into
// page.json by flood_lab.page when it is committed; nothing is drawn otherwise. One row per
// framework; each cell has its text and one tag; "tested here" cells are marked apart. The
// references are not resolved here: the caption links the research note.
function comparison(T) {
  const host = $("comparison");
  if (!T || !T.columns || !T.rows) { host.hidden = true; host.innerHTML = ""; return; }
  const slot = (tag) => T.tags.indexOf(tag);
  const mark = (tag) => `<i class="cmp-mark ${tag === T.tested_tag ? "tested" : `t${slot(tag)}`}" title="${esc(tag)}" aria-label="${esc(tag)}"></i>`;
  const head = T.columns.map((c) => `<th class="l">${esc(c)}</th>`).join("");
  const body = T.rows.map((r) => `<tr><th class="l" scope="row">${esc(r.framework)}</th>${r.cells.map((c) => `<td class="l${c.tag === T.tested_tag ? " tested" : ""}" data-tag="${esc(c.tag)}">${mark(c.tag)}${esc(c.text)}</td>`).join("")}</tr>`).join("");
  const legend = T.tags.map((t) => `<span data-tag="${esc(t)}">${mark(t)}${esc(t)}</span>`).join("");
  const href = `https://github.com/shlyakh/crc-lab/blob/main/${esc(T.source)}`;
  host.innerHTML = `<h3>CRC and other frameworks</h3>
    <div class="cmp-legend" id="comparison-legend">${legend}</div>
    <div class="scroll cmp-scroll"><table class="data cmp" id="comparison-table"><thead><tr>${head}</tr></thead><tbody>${body}</tbody></table></div>
    <p class="caption" id="cap-comparison">${esc(D.captions.comparison)} Each cell's references are in the research note: <a href="${href}">${esc(T.source)}</a>.</p>`;
  host.hidden = false;
}

// ------------------------------------------------------------------------------------- flow
const FLOW_COLUMNS = [["SRC"], ["HAZ", "CHK"], ["CRC", "EXT"], ["OWN", "OUT", "OUT2"]];
function flow() {
  const F = D.flow, host = $("flow-diagram");
  const style = (cls) => F.styles[cls] || {};
  $("flow-legend").innerHTML = Object.entries(F.legend).map(([cls, label]) => `<span><i style="background:${style(cls).fill};border-color:${style(cls).stroke}"></i>${esc(label)}</span>`).join("") + `<span><i style="border-style:dashed;border-color:#898781"></i>not built yet</span>`;
  const groups = Object.fromEntries(F.groups.map((g) => [g.id, g]));
  const cols = FLOW_COLUMNS.map((ids) => `<div class="flow-col">${ids.filter((id) => groups[id]).map((id) => { const g = groups[id]; return `<div class="flow-group" data-group="${id}">${g.title ? `<h3>${esc(g.title)}</h3>` : ""}${g.nodes.map((n) => { const node = F.nodes[n], st = style(node.class); return `<div class="node${node.not_built ? " not-built" : ""}" id="node-${n}" data-node="${n}" style="background:${st.fill};border-color:${st.stroke}"><b>${esc(node.label[0])}</b>${node.label.slice(1).map(esc).join("<br>")}${node.not_built ? `<span class="nb">not built yet (${esc(node.not_built)})</span>` : ""}</div>`; }).join("")}</div>`; }).join("")}</div>`);
  host.insertAdjacentHTML("beforeend", cols.join(""));
  const draw = () => {
    const svg = $("flow-edges"), box = host.getBoundingClientRect();
    svg.innerHTML = "";
    if (getComputedStyle(svg).display === "none") return;
    svg.setAttribute("viewBox", `0 0 ${box.width} ${box.height}`);
    for (const [a, b, dashed] of F.edges) {
      const ra = $(`node-${a}`).getBoundingClientRect(), rb = $(`node-${b}`).getBoundingClientRect();
      let d;
      if (rb.left > ra.right - 4) { const x1 = ra.right - box.left, y1 = ra.top + ra.height / 2 - box.top, x2 = rb.left - box.left, y2 = rb.top + rb.height / 2 - box.top, cx = (x1 + x2) / 2; d = `M${x1},${y1}C${cx},${y1} ${cx},${y2} ${x2},${y2}`; }
      else if (rb.right < ra.left + 4) { const x1 = ra.left - box.left, y1 = ra.top + ra.height / 2 - box.top, x2 = rb.right - box.left, y2 = rb.top + rb.height / 2 - box.top, cx = (x1 + x2) / 2; d = `M${x1},${y1}C${cx},${y1} ${cx},${y2} ${x2},${y2}`; }
      else { const x1 = ra.left - box.left + 6, y1 = ra.top + ra.height / 2 - box.top, x2 = rb.left - box.left + 6, y2 = rb.top + rb.height / 2 - box.top, cx = Math.min(x1, x2) - 22; d = `M${x1},${y1}C${cx},${y1} ${cx},${y2} ${x2},${y2}`; }
      el("path", { d, class: dashed || F.nodes[a].not_built || F.nodes[b].not_built ? "dash" : "", "data-a": a, "data-b": b }, svg);
    }
  };
  draw(); addEventListener("resize", draw);
  host.addEventListener("pointerover", (e) => { const n = e.target.closest(".node"); if (!n) return; const id = n.dataset.node; document.querySelectorAll("#flow-edges path").forEach((p) => p.classList.toggle("on", p.dataset.a === id || p.dataset.b === id)); n.classList.add("on"); });
  host.addEventListener("pointerout", (e) => { const n = e.target.closest(".node"); if (!n) return; n.classList.remove("on"); document.querySelectorAll("#flow-edges path.on").forEach((p) => p.classList.remove("on")); });
  $("cap-flow").innerHTML = `<b>The chain.</b> ${esc(D.captions.flow)} Drawn from <code>${esc(F.source)}</code>.`;
}

// ------------------------------------------------------------------------------------- re-run
function rerun() {
  const host = $("rerun-card");
  if (!RERUN) { host.innerHTML = `<p class="empty">No re-run card has been written yet: run the command below.</p>`; return; }
  const R = RERUN, life = R.life_y, fams = Object.entries(R.families);
  const rows = fams.map(([id, f]) => { const x = f.levels.mid; return `<tr><td class="l"><span class="sw" style="background:${famColor(id)}"></span>${esc(f.name)}</td><td>${usd(x.eal_baseline)}</td><td>${usd(x.avoided_eal)}</td><td>${usd(x.break_even[`0.07|${life.main}`])} (${usd(x.break_even[`0.07|${life.low}`])}–${usd(x.break_even[`0.07|${life.high}`])})</td><td>${usd(x.break_even[`0.031|${life.main}`])}</td><td>${usd(f.levels.low.break_even[`0.07|${life.main}`])}–${usd(f.levels.high.break_even[`0.07|${life.main}`])}</td></tr>`; }).join("");
  const badge = (v) => `<span class="badge ${v === true ? "pass" : v === false ? "fail" : "none"}">${v === true ? "pass" : v === false ? "fail" : "not judged"}</span>`;
  const checks = RECORD ? RECORD.checks.map((c) => `<li>${badge(c.passed)}<span>${esc(c.name)}: <span class="mute">${esc(typeof c.value === "object" ? (c.value.mode || c.value.families || c.value.cases || "") : c.value)}${c.name.includes("minute") ? " s" : ""}</span></span></li>`).join("") : "<li>record not found</li>";
  host.innerHTML = `<div><h3 style="margin:0 0 6px;font-size:var(--f-l)" id="rerun-title">${esc(R.site_label)}: raise by ${R.height_m} m ${P}</h3>
    <p class="small mute" style="margin:0 0 8px">Deepest catalogue depth ${metres(R.depth.max_lead_m)}; wet in ${pct(R.depth.wet_share_of_years)} of years; out of service ${pct(R.outage.annual_probability.baseline)} a year before, ${pct(R.outage.annual_probability.measure)} after. N = ${R.catalogue.runs} storms, M = ${R.catalogue.M.toLocaleString("en-US")} years.</p>
    <div class="scroll"><table class="data" id="rerun-table"><thead><tr><th class="l">Curve family</th><th>Expected annual loss ${P}</th><th>Avoided a year</th><th>Break-even 7%, ${life.main} y (${life.low}–${life.high} y) ${P}</th><th>3.1% (not a FEMA rate)</th><th>7%, across the value range ${P}</th></tr></thead><tbody>${rows}</tbody></table></div></div>
    <div><pre>${esc(R.command)}</pre><p class="small" style="margin:0 0 6px">Record <code>f11-rerun</code> ${RECORD ? `${badge(RECORD.passed)}, written ${esc(RECORD.created_at)}` : ""}; the run took ${R.seconds.total_to_card} s to the card (CRC ${R.seconds.crc} s). <a href="tests/#record-f11-rerun">Open in the gallery</a></p><ul class="checks" id="rerun-checks">${checks}</ul></div>`;
  $("cap-rerun").innerHTML = `<b>Live re-run.</b> ${esc(D.captions.rerun)}`;
}

// ------------------------------------------------------------------------------------- checks
function checksSection() {
  const G = D.gallery, n = { pass: 0, fail: 0, "not judged": 0 };
  G.records.forEach((r) => (n[r.verdict] += 1));
  const recomputed = G.sources.filter((s) => s.level === "values recomputed by an independent reader").length;
  const confirmed = G.sources.filter((s) => s.level === "facts confirmed").length;
  $("gallery-tiles").innerHTML = [["Check records", G.records.length, "one card each in the gallery"], ["Pass", n.pass, "every rule passed", "pass"], ["Not judged", n["not judged"], "a rule waits for a person"], ["Fail", n.fail, "a rule failed", n.fail ? "fail" : ""], ["Sources", G.sources.length, "one row each below"], ["Facts confirmed", confirmed, "identity, licence, fields, coverage read"], ["Values recomputed", recomputed, "read a second time by independent code"]]
    .map(([k, v, note, cls]) => `<div class="tile ${cls || ""}"><div class="k">${k}</div><div class="v">${v}</div><div class="n">${note}</div></div>`).join("");
  const cards = G.stage_cards.map((id) => G.records.find((r) => r.id === id)).filter(Boolean);
  $("stage-cards").innerHTML = `Stage cards with figure, numbers, threshold and badge: ${cards.map((r) => `<a href="tests/#record-${esc(r.id)}">${esc(r.stage)}: ${esc(r.title)}</a> (${esc(r.verdict)})`).join("; ")}.`;
  $("sources-table").innerHTML = `<thead><tr><th class="l">Source</th><th>Stage</th><th>Facts confirmed</th><th>Differ</th><th>Not checked</th><th class="l">Level of check</th></tr></thead><tbody>${G.sources.map((s) => `<tr><td class="l wrap">${esc(s.title)}</td><td>${esc(s.stage)}</td><td>${s.facts.confirmed}</td><td>${s.facts.differs}</td><td>${s.facts["not checked"]}</td><td class="l">${esc(s.level)}${s.second_reader ? ` (${esc(s.second_reader)})` : ""}</td></tr>`).join("")}</tbody>`;
  $("cap-gallery").innerHTML = `<b>Sources and checks.</b> ${esc(D.captions.gallery)}`;
  const F = D.finding, I = F.ida, N = (x) => x.toLocaleString("en-US");
  const dated = (iso) => new Date(iso + "T12:00:00Z").toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric", timeZone: "UTC" });
  const day = (iso) => dated(iso).replace(/ \d{4}$/, "");
  $("finding").innerHTML = `<h3>One finding: the publisher's clock</h3>
    <ul class="finding">
      <li><b>Before.</b> Dated by the published GMT timestamp, Ida's flooding falls on ${esc(day(I.gmt_date))}.</li>
      <li><b>After.</b> Dated by the New York day, it falls on ${esc(day(I.local_day))}; ${N(F.changed)} of ${N(F.events)} events change day.</li>
    </ul>
    <p class="small">Ida's ${I.events} events start between ${esc(I.first_gmt)} and ${esc(I.last_gmt)} GMT on ${esc(dated(I.gmt_date))}, the evening of ${esc(day(I.local_day))} in New York. It was caught by an independent second reader of the publisher's file, and by a planted fault (one event given its GMT date as the local day) that the check catches (${F.fault_check.passed ? "pass" : "fail"}). <a href="https://github.com/shlyakh/crc-lab/blob/main/${esc(F.report)}">F2 report</a>; <a href="tests/#record-${esc(F.record)}">gallery card</a>.</p>
    <p class="caption" id="cap-finding"><b>Limit.</b> ${esc(D.captions.finding.replace(/^Limit: /, ""))}</p>`;
}

function foot() {
  const sw = Object.entries(D.software).map(([k, v]) => `${esc(k)} ${esc(v)}`).join(", ");
  $("foot").innerHTML = `<h2>Limits</h2><ul>${D.limits.map((l) => `<li>${esc(l)}</li>`).join("")}</ul>
    <p>Tags: [S] stated in a named source, [I] computed here, [P] placeholder or our choice. Money: ${esc(D.currency)}. Depth classes (FP7): ${D.depth_scale.labels.map(esc).join("; ")}.</p>
    <p class="mute">Generated by <code>${esc(D.generated_by)}</code> from committed files; ${sw}. Draft: not reviewed.</p>`;
}

// ------------------------------------------------------------------------------------- tour
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
async function tour() {
  const say = (t) => { $("tour").hidden = false; $("tour-text").innerHTML = t; };
  const go = (id) => $(id).scrollIntoView({ behavior: "smooth", block: "start" });
  const flash = (id) => { const n = $(id); n.classList.remove("flash"); void n.offsetWidth; n.classList.add("flash"); };
  const lead = D.sites[D.lead];
  document.body.dataset.demo = "running";
  const A = D.assets;
  const steps = [
    ...(A.comparison ? [[() => { go("comparison"); say(`CRC beside ${A.comparison.rows.length - 1} other open frameworks. Green cells were tested here; the others were read at each project's own documentation, and no ranking is intended.`); flash("comparison"); }, 11000]] : []),
    [() => { go("assets"); say(`Two asset classes: ${A.substations.in_sums} substations and ${A.buildings.in_sums.toLocaleString("en-US")} buildings carry a loss; what is left out is named with its reason. Below: ${esc(A.schematics.substation.name)} as three subsystems, and one ordinary building.`); flash("class-substations"); flash("class-buildings"); }, 12000],
    [() => { go("answer"); say(`The question: should ${esc(lead.name)} be raised? The answer is generated from the F6 and F7 results.`); }, 9000],
    [() => { go("card"); say("The lead-asset card: how deep the water gets, how often, and what it costs a year."); flash("tiles"); }, 9000],
    [() => { $("fig-depth").scrollIntoView({ behavior: "smooth", block: "center" }); say(`Depth frequency from ${D.catalogue.runs} catalogue storms, in the one depth colour scale of the lab.`); flash("fig-depth"); }, 9000],
    [() => { say("Four published substation curves disagree; the card keeps all four instead of choosing one."); flash("fig-curves"); }, 9000],
    [() => { set({ measure: D.measures[0].id }); say(`A lower raise: ${esc(D.measures[0].label)}. Part of the loss remains.`); flash("fig-exceed"); }, 8000],
    [() => { set({ measure: D.question }); say(`${esc(measureLabel(D.question))}: no catalogue storm reaches the raised equipment.`); flash("fig-exceed"); }, 8000],
    [() => { $("family-table").scrollIntoView({ behavior: "smooth", block: "center" }); say("Loss by return period and the break-even cost for each curve family. Values on a placeholder are marked [P]."); flash("family-table"); }, 9000],
    [() => { set({ site: D.second }); say(`The second site, ${esc(D.sites[D.second].name)}, with the same controls.`); go("card"); }, 8000],
    [() => { set({ site: D.lead }); go("loss-curves"); say("Loss curves before and after, for both substations and the buildings around them."); }, 9000],
    [() => { go("breakeven"); say("Break-even: the benefit-cost ratio against replacement value, so the answer can be read without trusting the placeholder value."); flash("fig-breakeven"); }, 10000],
    [async () => { const [c0, c1] = D.breakeven.cost_axis.map(Math.log10); say("Move the measure cost: the value at which the ratio reaches 1 moves with it. 3.1% is not a FEMA rate."); for (let i = 0; i <= 20; i++) { set({ cost: 10 ** (c0 + (c1 - c0) * (0.5 - 0.25 * Math.sin((i / 20) * Math.PI))) }, false); await sleep(250); } set({ cost: D.breakeven.default_cost }, false); }, 4000],
    [() => { set({ family: D.families[1].id }); say(`Another curve family, ${esc(D.families[1].name)}: the break-even value moves by more than the range of values.`); }, 8000],
    [() => { set({ family: D.families[0].id }); go("flow"); say("The chain: green steps are CRC 1.0, teal is the event-loss extension written here, grey is the lab's own code."); }, 11000],
    [() => { go("rerun"); say("The live re-run: one command re-runs F6 and F7 for one substation and one raise height, and rewrites this card and its test record."); flash("rerun-card"); }, 11000],
    [() => { go("checks"); say("How it was checked: every stage writes a record with its rules and verdicts; every source lists the facts read from the publisher."); flash("gallery-tiles"); }, 11000],
    [() => { $("sources-table").scrollIntoView({ behavior: "smooth", block: "center" }); say("Facts confirmed and values recomputed by an independent reader are named apart."); }, 9000],
    [() => { go("answer"); say("Draft page. The test gallery has every record behind it."); }, 6000],
  ];
  for (const [fn, ms] of steps) { await fn(); await sleep(ms); }
  $("tour").hidden = true;
  document.body.dataset.demo = "done";
}

// ------------------------------------------------------------------------------------- start
async function main() {
  try {
    D = await (await fetch("data/page.json", { cache: "no-store" })).json();
    try { RERUN = await (await fetch("data/f11/rerun.json", { cache: "no-store" })).json(); } catch { RERUN = null; }
    try { const r = await fetch("tests/records/f11-rerun.json", { cache: "no-store" }); RECORD = r.ok ? await r.json() : null; } catch { RECORD = null; }
    const a = Object.fromEntries(new URLSearchParams(location.hash.slice(1)));
    state.site = D.sites[a.site] ? a.site : D.lead;
    state.measure = D.measures.some((m) => m.id === a.measure) ? a.measure : D.question;
    state.family = D.families.some((f) => f.id === a.family) ? a.family : D.families[0].id;
    state.cost = D.breakeven.default_cost;
    const lead = D.sites[D.lead];
    $("question").textContent = `Should ${lead.name} be raised by ${measureLabel(D.question).replace(/^raise /, "")}?`;
    $("answer-text").innerHTML = esc(D.captions.answer).replaceAll("[P]", P);
    $("answer-limit").innerHTML = `<b>Limit.</b> ${esc(D.captions.answer_limit)}`;
    if (!D.draft) { $("draft-badge").hidden = true; $("draft-note").hidden = true; }
    controls(); render(); assets(); flow(); rerun(); checksSection(); foot();
    document.body.dataset.ready = "1";
    if (new URLSearchParams(location.search).get("demo") === "1") tour();
  } catch (e) {
    document.body.dataset.error = String(e && e.stack || e);
    console.error(e);
  }
}
main();
