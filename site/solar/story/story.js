// Texas hail and wind risk, the story (plan Stage T, docs/plan-solar-page.md). Reads ../data/story.json (written by
// python -m crc_lab.page_solar) and types no number. The words come from story-text.html; this file inserts and fills
// them, then runs the title card, the map and the charts. Its only arithmetic is layout: bar lengths against the
// largest value shown beside them, circle sizes, axis ticks and the projection of the title card's dots.
// Steps carry data-stage (map | chart) and data-view; curve steps add data-curve (main | stow | glass) and the measures
// step data-life. The stage reads the active step's attributes and nothing else.
"use strict";
(async () => {
  const LIB = "https://cdn.jsdelivr.net/npm/maplibre-gl@6.16.0/dist/maplibre-gl.mjs";
  const LIB_CSS = "https://cdn.jsdelivr.net/npm/maplibre-gl@6.16.0/dist/maplibre-gl.css";
  const STYLE = "https://tiles.openfreemap.org/styles/positron";
  const FLY_MS = 1200;

  const $ = (id) => document.getElementById(id);
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
  const fix1 = (v) => v.toLocaleString("en-US", { minimumFractionDigits: 1, maximumFractionDigits: 1 });
  const money = (v) => (Math.abs(v) >= 1e10 ? "$" + fix1(v / 1e9) + "\u{a0}B" : "$" + fix1(v / 1e6) + "\u{a0}M");
  const pct = (s, d = 1) => (100 * s).toFixed(d) + "%";
  const int = (v) => Math.round(v).toLocaleString("en-US");
  const list = (xs) => (xs.length < 2 ? xs.join("") : xs.slice(0, -1).join(", ") + " and " + xs[xs.length - 1]);
  const css = (name) => getComputedStyle(document.documentElement).getPropertyValue(name).trim();
  const narrow = () => matchMedia("(max-width: 760px)").matches;
  const reducedMotion = matchMedia("(prefers-reduced-motion: reduce)");
  const P = '<span class="p" title="Placeholder: the generator has not written this figure yet">[P]</span>';
  const CLASS_VARS = ["--c0", "--c1", "--c2", "--c3", "--c4"];

  let D, html, LEDGER;
  try {
    const get = (u, kind) => fetch(u).then((r) => { if (!r.ok) throw new Error(u); return r[kind](); });
    [D, html, LEDGER] = await Promise.all([get("../data/story.json", "json"), get("story-text.html", "text"), get("sources.json", "json")]);
  } catch (e) {
    document.body.dataset.error = "data";
    $("hero-text").insertAdjacentHTML("afterbegin", '<p class="hero-note">The story\'s data did not load (' + esc(e.message) + "). Run python -m crc_lab.page_solar.</p>");
    return;
  }
  D.alias = { region: D.where.regions[D.where.top_region], source: D.where.source };
  const TAGS = D.tags.meanings;
  const tagEl = (t) => {
    const m = t && String(t).match(/\[(S|L|I|P|D)\]/);
    return m ? '<span class="tag' + (m[0] === "[P]" ? " p" : "") + '" tabindex="0" title="' + esc(m[0] + ": " + (TAGS[m[0]] || "")) + '">' + m[0] + "</span>" : "";
  };

  // ---------- the words ----------
  const doc = new DOMParser().parseFromString("<!doctype html><body>" + html + "</body>", "text/html");
  $("hero-text").prepend(...document.importNode(doc.querySelector('[data-part="hero"]'), true).childNodes);
  document.querySelector(".scrolly-steps").append(...[...doc.querySelectorAll(".scrolly-step")].map((s) => document.importNode(s, true)));
  $("after").append(...document.importNode(doc.querySelector('[data-part="after"]'), true).childNodes);

  const at = (path) => path.split(".").reduce((o, k) => (o == null ? undefined : o[k]), D);
  const FMT = {
    money, pct: (v) => pct(v, 1), pct0: (v) => pct(v, 0), int, text: String, c: (v) => v.toFixed(1), list: (v) => list(v),
    x: (v) => v.toFixed(1) + " times", mm: (v) => v + " mm",
  };
  function fill(root) {
    for (const el of root.querySelectorAll("[data-n]")) {
      const spec = el.dataset.n, cut = spec.indexOf(":");
      const fmt = spec.slice(0, cut), path = spec.slice(cut + 1);
      const block = D[path.split(".")[0]], v = at(path);
      // a figure whose block names no source, or that is missing, is a placeholder
      const sourced = block != null && (typeof block !== "object" || !!block.source);
      if (!sourced || v == null || v === "" || (Array.isArray(v) && !v.length)) el.innerHTML = P;
      else el.textContent = FMT[fmt](v);
    }
    for (const el of root.querySelectorAll("[data-tag]")) { const t = tagEl(at(el.dataset.tag)); if (t) el.outerHTML = t; else el.remove(); }
    for (const el of root.querySelectorAll("[data-href]")) { const v = at(el.dataset.href); if (v) el.setAttribute("href", v); }
    // outside context (chapter 8): each sentence names its ledger entries in data-src; a sentence whose entry is
    // missing or not checked "S" is marked, and the smoke test fails on it. The card lists the sources it used.
    const byId = new Map(LEDGER.map((e) => [e.id, e]));
    const used = [];
    for (const el of root.querySelectorAll("[data-src]")) {
      const ids = el.dataset.src.split(/\s+/).filter(Boolean);
      for (const i of ids) if (!used.includes(i)) used.push(i);
      el.classList.add(ids.every((i) => byId.get(i)?.checked === "S") ? "ctx-src" : "src-unchecked");
    }
    for (const list of root.querySelectorAll(".ledger-list")) {
      const step = list.closest(".scrolly-step");
      const mine = [...new Set([...step.querySelectorAll("[data-src]")].flatMap((el) => el.dataset.src.split(/\s+/).filter(Boolean)))];
      const seen = new Map();
      for (const i of mine) { const e = byId.get(i); if (!e) continue; if (!seen.has(e.url)) seen.set(e.url, { e, ids: [] }); seen.get(e.url).ids.push(i); }
      list.innerHTML = [...seen.values()].map(({ e, ids }) => '<li data-ids="' + esc(ids.join(" ")) + '">' + esc(e.publisher) + ', <a href="' + esc(e.url) + '" rel="noopener">' + esc(e.title) + "</a>, " + esc(e.published) + "</li>").join("");
    }
  }
  fill(document);
  document.title = "How to read " + D.title + ": a story (draft)";

  // keys: legends live in the card, never over the map
  const breaks = D.plants.breaks_musd;
  const classLabel = (i) => (i === 0 ? "under $" + breaks[0] + " M" : i === breaks.length ? "$" + breaks[i - 1] + " M or more" : "$" + breaks[i - 1] + " M to $" + breaks[i] + " M");
  const classKey = '<li class="ramp">' + CLASS_VARS.map((v, i) => '<span><i class="sw" style="--sw:var(' + v + ')"></i>' + esc(classLabel(i)) + "</span>").join("") + "</li>";
  $("key-loss").innerHTML = classKey;
  $("key-north").innerHTML = classKey;
  $("tag-list").innerHTML = Object.entries(TAGS).map(([t, what]) => "<li>" + tagEl(t) + "<span>" + esc(what) + "</span></li>").join("");

  // ---------- title card: the plants as dots ----------
  const F = Object.fromEntries(D.plants.fields.map((f, i) => [f, i]));
  const ROWS = D.plants.rows;
  {
    const lons = ROWS.map((r) => r[F.lon]), lats = ROWS.map((r) => r[F.lat]);
    const w0 = Math.min(...lons), e0 = Math.max(...lons), s0 = Math.min(...lats), n0 = Math.max(...lats);
    const k = Math.cos(((s0 + n0) / 2) * Math.PI / 180), W = 600, H = Math.round((W * (n0 - s0)) / ((e0 - w0) * k)), m = 14;
    const vmax = Math.max(...ROWS.map((r) => r[F.value_usd]));
    const svg = $("hero-dots");
    svg.setAttribute("viewBox", -m + " " + -m + " " + (W + 2 * m) + " " + (H + 2 * m));
    svg.innerHTML = [...ROWS].sort((a, b) => b[F.value_usd] - a[F.value_usd]).map((r) => {
      const x = ((r[F.lon] - w0) / (e0 - w0)) * W, y = ((n0 - r[F.lat]) / (n0 - s0)) * H;
      return '<circle cx="' + x.toFixed(1) + '" cy="' + y.toFixed(1) + '" r="' + (1.5 + 11 * Math.sqrt(r[F.value_usd] / vmax)).toFixed(1) + '"></circle>';
    }).join("");
    $("hero-cap").innerHTML = "<b>" + int(D.portfolio.plants) + " plants</b> · each dot one plant, sized by replacement value";
  }

  // ---------- charts ----------
  const box = $("chart-box");
  const C = D.curves;
  const state = { stage: null, view: null, curve: "main", stow: C.main_stow_index, glass: C.main.glass_class, life: 15, size: C.d_mm.indexOf(50) >= 0 ? C.d_mm.indexOf(50) : 0, mapView: null };
  const curveOf = (glass, stowIdx) => C.plant[glass][C.main.direction][stowIdx];
  const glassLabel = (id) => (C.glass.find((g) => g.id === id) || { label: id }).label;
  const table = (head, rows) => '<table><thead><tr>' + head.map((h, i) => '<th scope="col">' + h + "</th>").join("") + "</tr></thead><tbody>"
    + rows.map((r) => "<tr>" + r.map((c, i) => (i ? "<td>" + c + "</td>" : '<th scope="row">' + c + "</th>")).join("") + "</tr>").join("") + "</tbody></table>";

  function leadChart() {
    const figs = D.lead.figures;
    const max = Math.max(...figs.flatMap((f) => [f.value, ...f.ranges.map((r) => r.value)]));
    return '<h3 class="ch-title">The three lead figures of Results, in US dollars a year</h3><div class="lead-rows">' + figs.map((f) =>
      '<div class="lead-row" data-id="' + esc(f.id) + '"><div class="lr-k">' + esc(f.label) + " " + tagEl(f.tag) + '</div><div class="lr-v">' + money(f.value) + "</div>"
      + '<div class="lr-track"><i class="lr-bar" style="width:' + (100 * f.value / max).toFixed(2) + '%"></i>'
      + f.ranges.map((r, i) => '<i class="lr-mark m' + i + '" style="left:' + (100 * r.value / max).toFixed(2) + '%" title="' + esc(r.label + ": " + money(r.value)) + '"></i>').join("") + "</div>"
      + '<ul class="lr-rng">' + f.ranges.map((r, i) => '<li><i class="mk m' + i + '"></i>' + esc(r.label) + " " + tagEl(r.tag) + " <b>" + money(r.value) + "</b></li>").join("") + "</ul></div>").join("") + "</div>";
  }
  $("table-lead").innerHTML = table(["Figure", "Value a year", "Range"], D.lead.figures.map((f) => [esc(f.label), money(f.value), f.ranges.map((r) => esc(r.label) + ": " + money(r.value)).join("<br>")]));

  function curveChart() {
    // drawn at the box's own width, so the 13 px labels stay 13 px on a phone
    const W = Math.max(280, Math.min(720, box.clientWidth || 640)), H = narrow() ? Math.round(W * 0.62) : 360, L = 48, R = 12, T = 12, BOT = 42;
    const xs = C.d_mm, xmax = xs[xs.length - 1];
    const lines = state.curve === "stow" ? C.stow_chances.map((p, i) => ({ key: String(i), label: "chance " + p.toFixed(2), y: curveOf(C.main.glass_class, i), on: i === state.stow, main: i === C.main_stow_index }))
      : state.curve === "glass" ? C.glass.map((g) => ({ key: g.id, label: g.label, y: curveOf(g.id, C.main_stow_index), on: g.id === state.glass, main: g.id === C.main.glass_class }))
      : [{ key: "main", label: "main case", y: curveOf(C.main.glass_class, C.main_stow_index), on: true, main: true }];
    const ymax = Math.max(...Object.values(C.plant).flatMap((byDir) => byDir[C.main.direction].flat()));
    const top = Math.ceil(ymax * 10) / 10;
    const X = (v) => L + ((W - L - R) * v) / xmax, Y = (v) => T + (H - T - BOT) * (1 - v / top);
    const path = (ys) => ys.map((y, i) => (i ? "L" : "M") + X(xs[i]).toFixed(1) + " " + Y(y).toFixed(1)).join("");
    const yt = []; for (let v = 0; v <= top + 1e-9; v += 0.1) yt.push(v);
    const xt = xs.filter((x) => x % (W < 480 ? 40 : 20) === 0);
    const sel = lines.find((l) => l.on), sx = xs[state.size], sy = sel.y[state.size];
    const svg = '<svg viewBox="0 0 ' + W + " " + H + '" class="curve" role="img" aria-label="Damage curve v1: share of plant value lost by hail size">'
      + yt.map((v) => '<line class="grid" x1="' + L + '" x2="' + (W - R) + '" y1="' + Y(v) + '" y2="' + Y(v) + '"></line><text class="ax" x="' + (L - 6) + '" y="' + (Y(v) + 4) + '" text-anchor="end">' + Math.round(v * 100) + "%</text>").join("")
      + xt.map((x) => '<text class="ax" x="' + X(x) + '" y="' + (H - BOT + 18) + '" text-anchor="middle">' + x + "</text>").join("")
      + '<text class="ax" x="' + ((L + W - R) / 2) + '" y="' + (H - 6) + '" text-anchor="middle">Largest hailstone at the plant, mm</text>'
      + lines.filter((l) => !l.on).map((l) => '<path class="ln off' + (l.main ? " main" : "") + '" d="' + path(l.y) + '"></path>').join("")
      + '<path class="ln on" d="' + path(sel.y) + '"></path>'
      + '<line class="probe" x1="' + X(sx) + '" x2="' + X(sx) + '" y1="' + T + '" y2="' + (H - BOT) + '"></line><circle class="dot" cx="' + X(sx) + '" cy="' + Y(sy) + '" r="5"></circle>'
      + "</svg>";
    const what = state.curve === "stow" ? "chance of reaching stow " + C.stow_chances[state.stow].toFixed(2) : state.curve === "glass" ? glassLabel(state.glass) : glassLabel(C.main.glass_class) + ", chance of stow " + C.stow_chances[C.main_stow_index].toFixed(2);
    return '<h3 class="ch-title">Damage curve v1: share of a plant\'s value lost, by hail size</h3><p class="ch-sub">' + esc(what) + " · at " + sx + " mm: <b>" + pct(sy) + "</b> of value</p>" + svg;
  }
  const sizeRows = C.d_mm.map((x, i) => [x, i]).filter(([x]) => x % 10 === 0);
  $("table-curve").innerHTML = table(["Hail size", "Share of value lost"], sizeRows.map(([x, i]) => [x + " mm", pct(curveOf(C.main.glass_class, C.main_stow_index)[i])]));
  const stowTable = table(["Hail size", ...C.stow_chances.map((p) => "stow " + p.toFixed(2))], sizeRows.map(([x, i]) => [x + " mm", ...C.stow_chances.map((p, k) => pct(curveOf(C.main.glass_class, k)[i]))]));
  const glassTable = table(["Hail size", ...C.glass.map((g) => esc(g.label))], sizeRows.map(([x, i]) => [x + " mm", ...C.glass.map((g) => pct(curveOf(g.id, C.main_stow_index)[i]))]));
  $("ch5b").querySelector(".scrolly-card .try").insertAdjacentHTML("beforebegin", '<details class="values"><summary>Read the chart values</summary><div id="table-stow">' + stowTable + "</div></details>");
  $("ch5c").querySelector(".scrolly-card .try").insertAdjacentHTML("beforebegin", '<details class="values"><summary>Read the chart values</summary><div id="table-glass">' + glassTable + "</div></details>");
  const slider = $("size");
  slider.max = String(C.d_mm.length - 1); slider.value = String(state.size);
  const sizeOut = () => { $("size-out").textContent = C.d_mm[state.size] + " mm"; };
  slider.oninput = () => { state.size = Number(slider.value); sizeOut(); if (state.view === "curve") draw(); };
  sizeOut();
  const choices = (id, items, current, onPick) => {
    const el = $(id);
    el.innerHTML = items.map(([k, label]) => '<button type="button" data-k="' + esc(k) + '" aria-pressed="' + (k === current) + '">' + esc(label) + "</button>").join("");
    el.onclick = (e) => { const b = e.target.closest("button"); if (!b) return; onPick(b.dataset.k); for (const x of el.querySelectorAll("button")) x.setAttribute("aria-pressed", String(x === b)); draw(); };
  };
  const stowChoices = () => choices("pick-stow", C.stow_chances.map((p, i) => [String(i), p.toFixed(2) + (i === C.main_stow_index ? " (main)" : "")]), String(state.stow), (k) => { state.stow = Number(k); });
  const glassChoices = () => choices("pick-glass", C.glass.map((g) => [g.id, g.label]), state.glass, (k) => { state.glass = k; });
  const lifeChoices = () => choices("pick-life", D.measures.lives.map((y) => [String(y), y + " years"]), String(state.life), (k) => { state.life = Number(k); });
  stowChoices(); glassChoices(); lifeChoices();

  const HAZ = { hail: "--c3", wind: "--c1", tornado: "--c0" };
  function hazardChart() {
    const W = D.where, hz = W.hazards;
    const regs = Object.values(W.regions), max = Math.max(...regs.map((r) => r.eal_usd));
    const seg = (by, scale) => '<div class="stack">' + hz.map((h) => '<i style="width:' + (100 * by[h.id] / scale).toFixed(2) + "%;--sw:var(" + HAZ[h.id] + ')" title="' + esc(h.label + ": " + money(by[h.id])) + '"></i>').join("") + "</div>";
    const total = hz.reduce((a, h) => a + h.eal_usd, 0); // layout only: the bar's full width
    return '<h3 class="ch-title">Expected loss a year by hazard, all plants</h3>'
      + seg(Object.fromEntries(hz.map((h) => [h.id, h.eal_usd])), total)
      + '<ul class="hz">' + hz.map((h) => '<li><i class="sw" style="--sw:var(' + HAZ[h.id] + ')"></i><b>' + esc(h.label) + "</b> " + tagEl(h.tag) + " " + money(h.eal_usd) + ' <span class="mute">' + pct(h.share) + "</span></li>").join("") + "</ul>"
      + '<h3 class="ch-title">By region</h3>' + regs.map((r) => '<div class="reg"><div class="rk">' + esc(r.label) + ' <span class="mute">' + int(r.plants) + " plants</span></div>" + seg(r.by_hazard, max) + '<div class="rv">' + money(r.eal_usd) + "</div></div>").join("");
  }
  $("table-hazards").innerHTML = table(["Hazard", "A year", "Share"], D.where.hazards.map((h) => [esc(h.label) + " " + tagEl(h.tag), money(h.eal_usd), pct(h.share)]))
    + table(["Region", "A year", "Plants"], Object.values(D.where.regions).map((r) => [esc(r.label), money(r.eal_usd), int(r.plants)]));

  function measureChart() {
    const M = D.measures, life = String(state.life);
    const max = Math.max(...M.rows.flatMap((m) => [...Object.values(m.break_even_c_per_w_ac), ...m.costs.map((c) => c.high)]));
    const w = (v) => (100 * v / max).toFixed(2) + "%";
    return '<h3 class="ch-title">Break-even over ' + life + " years at " + esc(M.rate) + ", " + esc(M.unit) + "</h3>"
      + '<div class="ms">' + M.rows.map((m) => '<div class="m-row" data-id="' + esc(m.id) + '"><div class="m-k"><b>' + esc(m.id) + '</b> <span class="lbl">' + esc(m.label) + "</span></div>"
        + '<div class="m-track"><i class="m-bar" style="width:' + w(m.break_even_c_per_w_ac[life]) + '"></i>'
        + m.costs.map((c) => '<i class="m-cost" style="left:' + w(c.low) + ";width:calc(" + w(c.high) + " - " + w(c.low) + ' + 3px)" title="' + esc("Sourced cost " + c.low.toFixed(1) + " to " + c.high.toFixed(1) + " " + c.tag) + '"></i>').join("") + "</div>"
        + '<div class="mv">' + m.break_even_c_per_w_ac[life].toFixed(1) + (m.costs.length ? ' <span class="mute cost">cost ' + m.costs.map((c) => c.low.toFixed(1) + "–" + c.high.toFixed(1) + " " + tagEl(c.tag)).join(", ") + "</span>" : "") + "</div></div>").join("") + "</div>"
      + '<p class="ch-key"><span><i class="sw" style="--sw:var(--c3)"></i>break-even</span><span><i class="sw hatch"></i>sourced cost, low to high</span></p>';
  }
  $("table-measures").innerHTML = table(["Measure", ...D.measures.lives.map((y) => y + " years"), "Sourced cost"], D.measures.rows.map((m) => [esc(m.id),
    ...D.measures.lives.map((y) => m.break_even_c_per_w_ac[String(y)].toFixed(1)), m.costs.length ? m.costs.map((c) => c.low.toFixed(1) + "–" + c.high.toFixed(1) + " " + tagEl(c.tag)).join("<br>") : "none"]));

  const pastPanel = () => '<div class="past ctx"><h3>Past storms at plants in this study</h3><ul class="kinds"><li>Midway Solar</li><li>Fighting Jays Solar and three neighbours</li><li>Texas Solar Nova 1 and 2</li></ul><p>Reported by insurers, brokers, the press and tracker makers, each fact checked at its source. Not modelled here: none of these losses is a result of this study.</p></div>';
  const assetsPanel = () => '<div class="past"><span class="p big" title="Placeholder: these assets are not modelled yet">[P]</span><h3>Other asset types: not modelled yet</h3><ul class="kinds"><li>Car dealerships</li><li>Communities</li><li>Large plants and distribution centres</li></ul><p>The card gives the evidence from past storms in North Texas and its sources.</p></div>';
  const standing = () => {
    const li = (i) => "<li>" + esc(i.what) + " " + tagEl(i.tag) + "</li>";
    return '<div class="stand"><div><h3 class="ch-title">Built on sources or measured</h3><ul>' + D.standing.solid.map(li).join("") + '</ul></div><div><h3 class="ch-title">Placeholders still in</h3><ul>' + D.standing.placeholder.map(li).join("") + "</ul></div></div>";
  };
  const nextPanel = () => '<h3 class="ch-title">What could come next</h3><ol class="next">' + D.next.items.map((n) => "<li>" + esc(n.what) + "</li>").join("") + "</ol>";
  const CHARTS = { lead: leadChart, curve: curveChart, hazards: hazardChart, measures: measureChart, past: pastPanel, assets: assetsPanel, standing, next: nextPanel };
  function draw() {
    const f = CHARTS[state.view];
    if (!f) return;
    box.innerHTML = f();
    box.dataset.view = state.view;
    box.dataset.detail = state.view === "curve" ? state.curve + ":" + (state.curve === "stow" ? state.stow : state.curve === "glass" ? state.glass : "main") : state.view === "measures" ? String(state.life) : "";
  }

  // ---------- map ----------
  const byId = new Map(ROWS.map((r) => [r[F.id], r]));
  const NF = Object.fromEntries(D.north.fields.map((f, i) => [f, i]));
  const north = new Map(D.north.rows.map((r) => [r[NF.id], r]));
  const PICK = D.pick;
  const bboxOf = (pts) => [[Math.min(...pts.map((p) => p[0])), Math.min(...pts.map((p) => p[1]))], [Math.max(...pts.map((p) => p[0])), Math.max(...pts.map((p) => p[1]))]];
  const northBands = D.where.bands.filter((b) => b.region === D.where.regions.north.label);
  const PLACES = {
    texas: bboxOf(ROWS.map((r) => [r[F.lon], r[F.lat]])),
    bands: bboxOf(D.where.bands.flatMap((b) => [[b.lon[0], b.lat[0]], [b.lon[1], b.lat[1]]])),
    north: bboxOf(northBands.flatMap((b) => [[b.lon[0], b.lat[0]], [b.lon[1], b.lat[1]]])),
    pick: [[PICK.lon - 1.2, PICK.lat - 0.8], [PICK.lon + 1.2, PICK.lat + 0.8]],
    "close-high": D.closeups.high.focus,
    "close-south": D.closeups.south.focus,
  };
  const CLOSE = { "close-high": D.closeups.high, "close-south": D.closeups.south };
  const VIEW_PLACE = { value: "texas", loss: "texas", plant: "pick", "close-high": "close-high", "close-south": "close-south", "north-reports": "north", "north-radar": "north", bands: "bands" };
  const pad = () => {
    if (narrow()) return { top: 56, left: 16, right: 16, bottom: Math.round(innerHeight * 0.5) };
    const card = Math.min(440, innerWidth * 0.4);
    return { top: 56, bottom: 32, right: 64, left: Math.round(innerWidth * 0.06 + card + 32) };
  };
  document.documentElement.style.setProperty("--chart-left", pad().left + "px");
  let map = null, stage = null, place = null;
  async function makeMap() {
    const link = document.createElement("link"); link.rel = "stylesheet"; link.href = LIB_CSS;
    const cssReady = new Promise((res) => { link.onload = res; link.onerror = res; setTimeout(res, 5000); });
    document.head.appendChild(link);
    let lib;
    try { lib = await import(LIB); } catch (e) { return false; }
    await cssReady;
    const maplibregl = lib.default || lib;
    map = new maplibregl.Map({ container: "map", style: STYLE, bounds: PLACES.texas, fitBoundsOptions: { padding: pad() },
      scrollZoom: false, dragRotate: false, cooperativeGestures: true,
      attributionControl: { compact: true, customAttribution: "Plants: USPVDB and EIA via crc-lab · Hail: NOAA storm reports and radar via crc-lab · " + D.closeups.imagery.attribution } });
    map.addControl(new maplibregl.NavigationControl({ showCompass: false }), "top-right");
    const ok = await new Promise((res) => { map.on("load", () => res(true)); map.on("error", () => {}); setTimeout(() => res(map.loaded()), 15000); });
    if (!ok) return false;
    document.querySelector(".maplibregl-ctrl-attrib.maplibregl-compact-show")?.classList.remove("maplibregl-compact-show");
    const vmax = Math.max(...ROWS.map((r) => r[F.value_usd]));
    const features = ROWS.map((r) => {
      const n = north.get(r[F.id]);
      const props = { id: r[F.id], name: r[F.name], value_usd: r[F.value_usd], v1_usd: r[F.v1_usd], band: r[F.band] };
      if (n) Object.assign(props, { reports: n[NF.reports_eal_usd], radar: n[NF.radar_v0_eal_usd] });
      return { type: "Feature", properties: props, geometry: { type: "Point", coordinates: [r[F.lon], r[F.lat]] } };
    });
    map.addSource("plants", { type: "geojson", data: { type: "FeatureCollection", features } });
    const font = (map.getStyle().layers.find((l) => l.layout && l.layout["text-font"]) || { layout: { "text-font": ["Noto Sans Regular"] } }).layout["text-font"];
    map.addSource("bands", { type: "geojson", data: { type: "FeatureCollection", features: D.where.bands.map((b) => ({ type: "Feature", properties: { band: b.band },
      geometry: { type: "LineString", coordinates: [[b.lon[0], b.lat[0]], [b.lon[1], b.lat[0]], [b.lon[1], b.lat[1]], [b.lon[0], b.lat[1]], [b.lon[0], b.lat[0]]] } })) } });
    map.addSource("border", { type: "geojson", data: { type: "Feature", properties: {}, geometry: { type: "MultiLineString", coordinates: D.border.rings } } });
    map.addSource("band-labels", { type: "geojson", data: { type: "FeatureCollection", features: D.where.bands.map((b) => ({ type: "Feature",
      properties: { label: b.band + "\n" + money(b.eal_usd) }, geometry: { type: "Point", coordinates: [(b.lon[0] + b.lon[1]) / 2, (b.lat[0] + b.lat[1]) / 2] } })) } });
    // the close-up views: aerial imagery (USGS The National Map, public domain) under the plants' array outlines
    const IM = D.closeups.imagery;
    const firstSymbol = (map.getStyle().layers.find((l) => l.type === "symbol") || {}).id;
    map.addSource("imagery", { type: "raster", tiles: [IM.tiles], tileSize: 256, maxzoom: IM.maxzoom, attribution: IM.attribution });
    map.addLayer({ id: "imagery", type: "raster", source: "imagery", layout: { visibility: "none" } }, firstSymbol);
    map.addSource("outlines", { type: "geojson", data: { type: "FeatureCollection", features: D.closeups.plants.flatMap((p) => p.outline.map((ring) => ({
      type: "Feature", properties: { id: p.id }, geometry: { type: "Polygon", coordinates: [ring] } }))) } });
    map.addLayer({ id: "outline-line", type: "line", source: "outlines", layout: { visibility: "none" }, paint: { "line-color": "#ffe14d", "line-width": 2.5 } });
    map.addLayer({ id: "border-line", type: "line", source: "border", layout: { visibility: "none" }, paint: { "line-color": css("--ink-2"), "line-width": 1.2 } });
    map.addLayer({ id: "band-lines", type: "line", source: "bands", layout: { visibility: "none" }, paint: { "line-color": css("--ink"), "line-width": 1.5, "line-dasharray": [3, 2] } });
    map.addLayer({ id: "plants", type: "circle", source: "plants", paint: {
      "circle-radius": ["interpolate", ["linear"], ["sqrt", ["get", "value_usd"]], 0, 2.5, Math.sqrt(vmax), 16],
      "circle-color": css("--mute"), "circle-opacity": 0.8, "circle-stroke-color": "#ffffff", "circle-stroke-width": 0.8 } });
    map.addLayer({ id: "pick-ring", type: "circle", source: "plants", filter: ["==", ["get", "id"], PICK.id], layout: { visibility: "none" },
      paint: { "circle-radius": 22, "circle-color": "rgba(0,0,0,0)", "circle-stroke-color": css("--ink"), "circle-stroke-width": 2.5 } });
    map.addLayer({ id: "pick-label", type: "symbol", source: "plants", filter: ["==", ["get", "id"], PICK.id], layout: { visibility: "none", "text-field": ["get", "name"],
      "text-font": font, "text-size": 14, "text-anchor": "bottom", "text-offset": [0, -1.9], "text-allow-overlap": true }, paint: { "text-color": css("--ink"), "text-halo-color": "#ffffff", "text-halo-width": 2 } });
    map.addLayer({ id: "band-labels", type: "symbol", source: "band-labels", layout: { visibility: "none", "text-field": ["get", "label"], "text-font": font, "text-size": 13,
      "text-allow-overlap": true, "text-ignore-placement": true }, paint: { "text-color": css("--ink"), "text-halo-color": "#ffffff", "text-halo-width": 2 } });
    stage = ScrollyMapLibre.create(map, { padding: pad, duration: FLY_MS });
    return true;
  }
  const classColour = (field) => ["step", ["get", field], css(CLASS_VARS[0]), ...breaks.flatMap((b, i) => [b * 1e6, css(CLASS_VARS[i + 1])])];
  const CHIP = {
    value: () => "<b>" + int(D.portfolio.plants) + " plants</b> · sized by replacement value",
    loss: () => "<b>Expected hail loss a year</b> · damage curve v1 · all plants",
    plant: () => "<b>" + esc(PICK.name) + "</b> · " + esc(PICK.county) + " County",
    "close-high": () => "<b>" + esc(D.closeups.high.name) + "</b> · array outline over aerial imagery",
    "close-south": () => "<b>" + esc(D.closeups.south.name) + "</b> · array outline over aerial imagery",
    "north-reports": () => "<b>From storm reports</b> · " + esc(D.north.report_years) + " · damage curve v0 · north",
    "north-radar": () => "<b>From radar hail</b> · damage curve v0 · north",
    bands: () => "<b>Hail, wind and tornado by band</b> · expected loss a year",
    lead: () => "<b>Results</b> · lead figures",
    curve: () => "<b>Methods</b> · damage curve v1",
    hazards: () => "<b>Results</b> · loss by hazard",
    measures: () => "<b>Results</b> · break-even of the measures",
    past: () => "<b>Past storms</b> · reported, not modelled",
    assets: () => "<b>Other asset types</b> · placeholder",
    standing: () => "<b>Results</b> · where the study stands",
    next: () => "<b>Results</b> · what could come next",
  };
  function paintMap() {
    if (!map || !map.getLayer("plants")) return;
    const v = state.view;
    const close = CLOSE[v];
    const vis = { "pick-ring": v === "plant", "pick-label": v === "plant", "band-lines": v === "bands", "border-line": v === "bands", "band-labels": v === "bands",
      imagery: !!close, "outline-line": !!close, plants: !close };
    if (close) map.setFilter("outline-line", ["==", ["get", "id"], close.id]);
    for (const [id, on] of Object.entries(vis)) map.setLayoutProperty(id, "visibility", on ? "visible" : "none");
    const colour = v === "loss" || v === "plant" ? classColour("v1_usd") : v === "north-reports" ? classColour("reports") : v === "north-radar" ? classColour("radar") : css("--mute");
    map.setPaintProperty("plants", "circle-color", colour);
    map.setPaintProperty("plants", "circle-opacity", v === "plant" ? ["case", ["==", ["get", "id"], PICK.id], 1, 0.25] : v === "bands" ? 0.35 : 0.85);
    map.setFilter("plants", v.startsWith("north") ? ["has", "radar"] : null);
    state.mapView = v;
  }

  function onStep(i, el, info) {
    state.stage = el.dataset.stage; state.view = el.dataset.view;
    const st = $("stage"); st.dataset.stage = state.stage; st.dataset.view = state.view;
    $("stage-chip").innerHTML = (CHIP[state.view] || (() => ""))();
    if (state.stage === "chart") {
      if (state.view === "curve") {
        state.curve = el.dataset.curve || "main";
        state.stow = C.main_stow_index; state.glass = C.main.glass_class; stowChoices(); glassChoices();
      }
      if (state.view === "measures") { state.life = Number(el.dataset.life) || D.measures.lives[0]; lifeChoices(); }
      draw();
    } else {
      paintMap();
      const p = VIEW_PLACE[state.view];
      if (stage && (p !== place || i === 0)) { stage.apply({ bounds: PLACES[p] }, info); place = p; }
    }
    document.body.dataset.step = String(i);
  }

  // ---------- progress bar ----------
  const progressBar = $("progress-bar");
  const progress = () => { const h = document.documentElement.scrollHeight - innerHeight; progressBar.style.width = (h > 0 ? (100 * scrollY) / h : 0) + "%"; };
  addEventListener("scroll", progress, { passive: true }); progress();

  // ---------- footer ----------
  const v = Object.entries(D.versions).map(([k, x]) => esc(k) + " " + esc(x)).join(", ");
  $("end").innerHTML = '<p class="fine">Built from the committed report data files, plants.json and curves.json by <code>' + esc(D.generated_by) + "</code>; data of " + esc(D.data_as_of) + "; " + v
    + '. <a href="' + esc(D.links.algorithms) + '" target="_blank" rel="noopener">Every calculation ↗</a></p>';

  const ok = await makeMap();
  document.body.dataset.map = ok ? "ok" : "failed";
  if (!ok) $("stage-msg").textContent = "The map could not be loaded: the map library or the background map did not answer. The story's text and charts work without it.";
  const scrolly = Scrolly.create({ root: document.querySelector(".scrolly"), onStep });
  addEventListener("resize", () => {
    document.documentElement.style.setProperty("--chart-left", pad().left + "px");
    if (state.stage === "chart") draw();
    if (map && place) { const cam = map.cameraForBounds(PLACES[place], { padding: pad() }); if (cam) map.jumpTo(cam); }
  });
  window.__solarStory = { data: D, state, scrolly, map: () => map, places: PLACES, money };
  document.body.dataset.ready = "1";
})();
