// Chókwè forward-scenario page (forward trial). Reads data/forward.json, written by
// `python -m flood_lab.mozambique.page_forward`; types no number. The page computes only: the difference between a period
// and the first period, the colour class of a value from the breaks in the file, and the chart's geometry. Each hexagon is
// one H3 cell exactly as CRC Open stores the variable. The JRC 90 m image is the Mozambique map page's own
// (../data/layers.json, layer "depth-chokwe"); the choice is hidden when that file is not there.
"use strict";
(async () => {
  const LIB = "https://cdn.jsdelivr.net/npm/maplibre-gl@6.16.0/dist/maplibre-gl.mjs";
  const LIB_CSS = "https://cdn.jsdelivr.net/npm/maplibre-gl@6.16.0/dist/maplibre-gl.css";
  const STYLE = "https://tiles.openfreemap.org/styles/positron";

  const $ = (id) => document.getElementById(id);
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
  const int = (v) => Number(v).toLocaleString("en-GB");
  const css = (name) => getComputedStyle(document.documentElement).getPropertyValue(name).trim();
  const narrow = () => matchMedia("(max-width: 760px)").matches;

  let D, parent = null;
  try {
    D = await fetch("data/forward.json").then((r) => { if (!r.ok) throw new Error("forward.json"); return r.json(); });
  } catch (e) {
    document.body.dataset.error = "data";
    $("lede").textContent = `The page's data did not load (${e.message}). Run python -m flood_lab.mozambique.page_forward.`;
    return;
  }
  // the paired loss run (optional): its per-cell layer joins the variables, its totals fill the section below the map
  let LOSS = null;
  try { LOSS = await fetch("data/loss.json").then((r) => (r.ok ? r.json() : null)); } catch (e) { LOSS = null; }
  if (LOSS) D.variables.push(LOSS.variable);
  try { parent = await fetch("../data/layers.json").then((r) => (r.ok ? r.json() : null)); } catch (e) { parent = null; }
  const jrcImage = parent && parent.layers.find((l) => l.id === "depth-chokwe" && l.files && l.files[String(D.return_period)]);

  const RP = D.return_period;
  const VARS = new Map(D.variables.map((v) => [v.id, v]));
  const river = D.variables[0];
  const JRC = "jrc";
  const jrcByCell = new Map(D.jrc.cells.map((c) => [c.id, c]));
  const LEVEL = ["--c0", "--c1", "--c2", "--c3", "--c4"];
  const UP = ["--c1", "--c3", "--c4"];
  const DOWN = ["--people-1", "--people-2", "--people-3"];

  const state = { show: river.id, mode: "level", index: 0, all: false, cell: { [river.id]: D.reference.cell, jrc: D.reference.cell }, outlines: true, image: false, playing: null };
  const cur = () => VARS.get(state.show);
  const isJrc = () => state.show === JRC;
  const fmt = (v, d, unit) => `${Number(v).toLocaleString("en-GB", { minimumFractionDigits: d, maximumFractionDigits: d })}${unit === "%" ? "" : " "}${unit}`.trim();
  const cu = (v) => v.change_unit || v.unit;
  const phrase = (v) => v.phrase || `${v.title.toLowerCase()}, once in ${RP} years`;
  const signed = (v, d, unit) => `${v > 0 ? "+" : v < 0 ? "−" : ""}${fmt(Math.abs(v), d, unit)}`;
  const area = (v) => (v.cell_area_km2 >= 100 ? int(Math.round(v.cell_area_km2)) : String(v.cell_area_km2));
  const stopsOf = (v) => (state.all ? v.periods.map((_, i) => i) : v.stops);
  const cellOf = (v, id) => v.cells.find((c) => c.id === id);
  const valueOf = (cellId, index, id = state.show) => { const c = cellOf(VARS.get(id), cellId); return c ? c.values[index] : null; };
  const changeOf = (cellId, index, id = state.show) => {
    const a = valueOf(cellId, 0, id), b = valueOf(cellId, index, id);
    return a == null || b == null ? null : b - a;
  };

  // ---------- colour classes ----------
  function levelColour(v, breaks) {
    if (v == null) return css("--nodata");
    if (v <= 0) return null; // dry: outline only
    let k = 0; while (k < breaks.length && v >= breaks[k]) k++;
    return css(LEVEL[k]);
  }
  function changeColour(d, breaks) {
    if (d == null) return css("--nodata");
    const a = Math.abs(d);
    if (a < breaks[0]) return css("--rule");
    let k = 0; while (k < breaks.length - 1 && a >= breaks[k + 1]) k++;
    return css((d > 0 ? UP : DOWN)[k]);
  }
  function colourOf(cellId) {
    if (isJrc()) return levelColour(jrcByCell.get(cellId).mean_wet, D.jrc.breaks);
    const v = cur();
    return state.mode === "level" ? levelColour(valueOf(cellId, state.index), v.breaks) : changeColour(changeOf(cellId, state.index), v.change_breaks);
  }

  // ---------- fixed text ----------
  const firstYear = river.periods[0].label, lastYear = river.periods[river.periods.length - 1].label;
  $("title").textContent = `How does the once-in-${RP}-years flood at ${D.town.name} change as the climate warms?`;
  $("disclaimer").textContent = `Draft, forward trial. One climate pathway (${D.scenario}) from one source (CRC Open); regional screening, not a forecast for any building or field.`;
  $("lede").textContent = `River flood depth and heaviest rain expected once in ${RP} years on average, from ${firstYear} to ${lastYear}, as CRC Open gives them under ${D.scenario}. `
    + `Each hexagon is one cell of the data. Move the period; click a cell to read its numbers.`;
  const rain = D.variables[1];
  $("resolution").innerHTML = `CRC Open stores each variable on a grid of hexagons (H3 cells), and the map draws exactly those cells. `
    + `<b>River flood: ${int(river.cell_count)} cells of about ${river.cell_area_km2} km²</b> (H3 resolution ${river.resolution}). `
    + `<b>Rain: ${int(rain.cell_count)} cells of about ${area(rain)} km²</b> (resolution ${rain.resolution}), so the whole town shares one rain cell. `
    + `The JRC present-day map has pixels of about ${D.jrc.pixel_m} m.`;
  $("jrc-image-text").textContent = `Show the JRC ${D.jrc.pixel_m} m map (present day) underneath`;
  if (!jrcImage) $("jrc-image-row").hidden = true;
  $("limits").innerHTML = [
    river.label ? `CRC Open describes its river flood variable in these words: “${river.label}” So the change over time shown here is not an independent projection for ${D.scenario}; what drives it is an open question for the publisher.` : null,
    `One pathway only: this CRC Open release holds ${D.scenario}, the highest of the usual pathways. Nothing here says how likely that pathway is.`,
    `A river flood cell covers about ${river.cell_area_km2} km² and has one depth; a rain cell covers about ${area(rain)} km². Read both as regional screening.`,
    `Rain is given for 10-year windows that overlap; from one window to the next the ${RP}-year value goes down as often as up, so single steps are noise and only the long run means something.`,
    `${int(river.cells_without_value)} of the ${int(river.cell_count)} river flood cells have no ${RP}-year value in at least one year; they are drawn in grey for those years.`,
    `The JRC maps and CRC Open differ in model, cell size and method. Their difference is not a climate signal.`,
    `The JRC maps assume no dikes or levees and cover rivers draining 500 km² or more.`,
  ].filter(Boolean).map((t) => `<li>${esc(t)}</li>`).join("");
  $("sources").innerHTML = [
    `<b>CRC Open</b>, release ${esc(D.crc_open.release)}, read through crc-sdk ${esc(D.versions["crc-sdk"])}. Attribution: ${esc(D.crc_open.attribution)}. <span class="meta">Licence ${esc(D.crc_open.licence)} (non-commercial).</span>`,
    `<b>JRC global river flood hazard maps</b>, read through crc-sdk. ${esc(D.jrc.attribution)}. <span class="meta">Licence ${esc(D.jrc.licence)}.</span>`,
  ].map((t) => `<li>${t}</li>`).join("");
  $("foot").innerHTML = `Built ${esc(D.built_at.slice(0, 10))} by <code>${esc(D.generator)}</code>. `
    + `<a href="https://github.com/shlyakh/crc-lab/blob/main/docs/flood/notebooks/MZ-forward-crcopen-chokwe.ipynb" target="_blank" rel="noopener">How computed: the trial notebook ↗</a> · <a href="../">Mozambique river flood map</a>`;

  // ---------- controls ----------
  function choice(el, items, get, set) {
    el.innerHTML = items.map((it) => `<button type="button" role="radio" data-v="${esc(it.id)}">${esc(it.title)}${it.note ? `<small>${esc(it.note)}</small>` : ""}</button>`).join("");
    el.onclick = (e) => { const b = e.target.closest("button"); if (b && !b.disabled) { set(b.dataset.v); render(); } };
    return () => el.querySelectorAll("button").forEach((b) => b.setAttribute("aria-checked", String(b.dataset.v === get())));
  }
  const markShow = choice($("show"), [
    ...D.variables.map((v) => ({ id: v.id, title: v.title, note: v.note || `${area(v)} km² cells` })),
    { id: JRC, title: "River flood, present day", note: `JRC ${D.jrc.pixel_m} m map, per cell` },
  ], () => state.show, (id) => {
    const from = isJrc() ? null : cur().periods[state.index];
    state.show = id;
    if (id !== JRC) {
      // stay on the period closest in time to the one shown
      const v = cur(); const s = stopsOf(v);
      state.index = from ? s.reduce((best, i) => (Math.abs(v.periods[i].start - from.start) < Math.abs(v.periods[best].start - from.start) ? i : best), s[0]) : s[0];
      if (!state.cell[id]) state.cell[id] = nearestCell(v, [D.town.longitude, D.town.latitude]);
    }
  });
  const markMode = choice($("mode"), [{ id: "level", title: "Level" }, { id: "change", title: `Change since ${firstYear}` }], () => state.mode, (m) => { state.mode = m; });
  function nearestCell(v, [lon, lat]) {
    let best = null, bd = Infinity;
    for (const c of v.cells) {
      const n = c.ring.length - 1; let x = 0, y = 0;
      for (let i = 0; i < n; i++) { x += c.ring[i][0]; y += c.ring[i][1]; }
      const d = (x / n - lon) ** 2 + (y / n - lat) ** 2;
      if (d < bd) { bd = d; best = c.id; }
    }
    return best;
  }
  $("period").oninput = (e) => { stop(); state.index = stopsOf(cur())[Number(e.target.value)]; render(); };
  $("all-periods").onchange = (e) => {
    state.all = e.target.checked;
    const v = cur(); const s = stopsOf(v);
    if (!s.includes(state.index)) state.index = s.reduce((best, i) => (Math.abs(i - state.index) < Math.abs(best - state.index) ? i : best), s[0]);
    render();
  };
  $("outlines").onchange = (e) => { state.outlines = e.target.checked; render(); };
  $("jrc-image").onchange = (e) => { state.image = e.target.checked; render(); };
  function stop() { if (state.playing) { clearInterval(state.playing); state.playing = null; $("play").textContent = "▶"; $("play").setAttribute("aria-label", "Play through the periods"); } }
  $("play").onclick = () => {
    if (state.playing) return stop();
    const step = () => { const s = stopsOf(cur()); const k = s.indexOf(state.index); state.index = s[(k + 1) % s.length]; render(); if (s.indexOf(state.index) === s.length - 1) stop(); };
    if (stopsOf(cur()).indexOf(state.index) === stopsOf(cur()).length - 1) state.index = stopsOf(cur())[0], render();
    state.playing = setInterval(step, 900); $("play").textContent = "❚❚"; $("play").setAttribute("aria-label", "Pause");
  };

  // ---------- panel ----------
  function panel() {
    markShow(); markMode();
    const jrc = isJrc();
    $("period-sec").classList.toggle("off", jrc);
    $("mode").querySelectorAll("button").forEach((b) => { b.disabled = jrc; });
    if (jrc) {
      $("period-now").textContent = "Present day";
      $("ticks").innerHTML = "";
      const id = state.cell[JRC]; const c = jrcByCell.get(id);
      $("figure").innerHTML = c
        ? `<span class="big">${fmt(c.mean_wet, 2, "m")}</span><span class="unit">mean depth of the flooded pixels, once in ${RP} years</span>`
          + `<span class="sub">Deepest pixel ${fmt(c.max, 2, "m")}; about ${Math.round(c.wet_share * 100)}% of the cell is flooded.</span><span class="id">${esc(id)}</span>`
        : `<span class="big na">Dry in the JRC map</span><span class="id">${esc(id)}</span>`;
      $("chart").innerHTML = ""; $("chart-read").textContent = "The JRC map is for the present day only, so there is no change over time to draw."; $("chart-table").innerHTML = "";
      return;
    }
    const v = cur(); const s = stopsOf(v); const p = v.periods[state.index];
    $("period").max = String(s.length - 1); $("period").value = String(s.indexOf(state.index));
    $("period-now").textContent = p.label;
    $("period-label").textContent = p.start === p.end ? "Year" : "10-year period";
    $("all-periods").closest("label").hidden = v.stops.length === v.periods.length;
    $("all-periods-text").textContent = `Stop at every period CRC Open has (${v.periods.length}), not only every ${D.step_years} years`;
    $("ticks").innerHTML = `<span>${esc(v.periods[s[0]].label)}</span><span>${esc(v.periods[s[s.length - 1]].label)}</span>`;
    const id = state.cell[v.id]; const val = valueOf(id, state.index); const d = changeOf(id, state.index);
    const where = id === D.reference.cell ? `the cell that holds ${D.town.name} town` : "the chosen cell";
    $("figure").innerHTML = (val == null
      ? `<span class="big na">No ${RP}-year value</span><span class="sub">CRC Open's curve for this cell does not reach this return period in ${esc(p.label)}.</span>`
      : `<span class="big">${fmt(val, v.digits, v.unit)}</span><span class="unit">${esc(phrase(v))}, ${esc(p.label)}</span>`
        + (state.index > 0 && d != null ? `<span class="sub">${signed(d, v.digits, cu(v))} since ${esc(v.periods[0].label)} (${fmt(valueOf(id, 0), v.digits, v.unit)}), in ${where}.</span>` : `<span class="sub">In ${where}.</span>`))
      + `<span class="id">${esc(id)} · H3 resolution ${v.resolution} · about ${area(v)} km²</span>`;
    chart(v, id);
  }

  function chart(v, id) {
    const c = cellOf(v, id); const W = 320, H = 150, L = 34, R = 10, T = 10, B = 22;
    const pts = v.periods.map((p, i) => ({ i, x: p.start, y: c.values[i], label: p.label })).filter((p) => p.y != null);
    const ref = v.id === river.id ? jrcByCell.get(id) : null;
    if (!pts.length) { $("chart").innerHTML = ""; $("chart-read").textContent = ""; $("chart-table").innerHTML = ""; return; }
    const ys = pts.map((p) => p.y).concat(ref ? [ref.mean_wet] : []);
    const fromZero = v.unit !== "mm";
    let lo = fromZero ? 0 : Math.min(...ys), hi = Math.max(...ys);
    const pad = (hi - lo || 1) * 0.08; if (!fromZero) lo -= pad; hi += pad;
    const x0 = v.periods[0].start, x1 = v.periods[v.periods.length - 1].start;
    const X = (x) => L + (W - L - R) * (x - x0) / (x1 - x0), Y = (y) => T + (H - T - B) * (1 - (y - lo) / (hi - lo));
    const ticks = [lo, (lo + hi) / 2, hi];
    const stops = new Set(stopsOf(v));
    const svg = [`<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(phrase(v))} in the chosen cell, by period">`];
    for (const t of ticks) svg.push(`<line class="grid" x1="${L}" x2="${W - R}" y1="${Y(t)}" y2="${Y(t)}"/><text x="${L - 5}" y="${Y(t) + 4}" text-anchor="end">${Number(t).toFixed(v.digits ? 1 : 0)}</text>`);
    svg.push(`<text x="${L}" y="${H - 5}">${x0}</text><text x="${W - R}" y="${H - 5}" text-anchor="end">${x1}</text><text x="${(L + W - R) / 2}" y="${H - 5}" text-anchor="middle">${v.periods[0].start === v.periods[0].end ? "year" : "first year of the 10-year period"} · ${esc(v.unit)}</text>`);
    if (ref) svg.push(`<line class="ref" x1="${L}" x2="${W - R}" y1="${Y(ref.mean_wet)}" y2="${Y(ref.mean_wet)}"/><text class="reflab" ${pts[pts.length - 1].y > ref.mean_wet ? `x="${W - R}" y="${Y(ref.mean_wet) + 13}" text-anchor="end"` : `x="${L + 4}" y="${Y(ref.mean_wet) - 5}"`}>JRC present day ${fmt(ref.mean_wet, 2, "m")}</text>`);
    svg.push(`<line class="cross" id="cross" y1="${T}" y2="${H - B}" x1="-10" x2="-10"/>`);
    svg.push(`<path class="line" d="${pts.map((p, k) => `${k ? "L" : "M"}${X(p.x).toFixed(1)} ${Y(p.y).toFixed(1)}`).join(" ")}"/>`);
    for (const p of pts) if (p.i === state.index) svg.push(`<circle class="cur" cx="${X(p.x)}" cy="${Y(p.y)}" r="5.5"/>`);
      else if (stops.has(p.i)) svg.push(`<circle class="pt" cx="${X(p.x)}" cy="${Y(p.y)}" r="4"/>`);
    svg.push(`<rect class="hit" x="${L - 6}" y="0" width="${W - L - R + 12}" height="${H}"/></svg>`);
    $("chart").innerHTML = svg.join("");
    const rest = ref ? `Dashed: the JRC present-day map's mean flooded depth in the same cell.` : "";
    const read = (p) => { $("chart-read").textContent = p ? `${p.label}: ${fmt(p.y, v.digits, v.unit)}. Click to go to this period.` : `Hover the chart to read a period. ${rest}`; };
    read(null);
    const hit = $("chart").querySelector(".hit"), cross = $("chart").querySelector("#cross");
    const near = (e) => { const b = hit.getBoundingClientRect(); const x = (L - 6) + (e.clientX - b.left) / b.width * (W - L - R + 12); return pts.reduce((a, p) => (Math.abs(X(p.x) - x) < Math.abs(X(a.x) - x) ? p : a), pts[0]); };
    hit.onmousemove = (e) => { const p = near(e); cross.setAttribute("x1", X(p.x)); cross.setAttribute("x2", X(p.x)); read(p); };
    hit.onmouseleave = () => { cross.setAttribute("x1", -10); cross.setAttribute("x2", -10); read(null); };
    hit.onclick = (e) => { stop(); const p = near(e); if (!stops.has(p.i)) { state.all = true; $("all-periods").checked = true; } state.index = p.i; render(); };
    $("chart-table").innerHTML = `<table><thead><tr><th>Period</th><th>${esc(v.unit)}</th><th>since ${esc(v.periods[0].label)}</th></tr></thead><tbody>`
      + v.periods.map((p, i) => { const y = c.values[i], d = changeOf(id, i, v.id); return `<tr${i === state.index ? ' class="on"' : ""}><th>${esc(p.label)}</th><td>${y == null ? "no value" : fmt(y, v.digits, "")}</td><td>${d == null || !i ? "" : signed(d, v.digits, "")}</td></tr>`; }).join("")
      + (ref ? `<tr><th>JRC present day</th><td>${fmt(ref.mean_wet, 2, "")}</td><td></td></tr>` : "") + `</tbody></table>`;
  }

  // ---------- legend ----------
  function legend() {
    const rows = []; const jrc = isJrc(); const v = jrc ? null : cur();
    const unit = jrc ? "m" : v.unit;
    const n = (x) => String(Number(Number(x).toFixed(2)));
    if (jrc || state.mode === "level") {
      const b = jrc ? D.jrc.breaks : v.breaks;
      rows.push(`<b>${jrc ? `Mean depth of flooded ${D.jrc.pixel_m} m pixels, once in ${RP} years (m)` : esc(v.legend || `${v.title}, once in ${RP} years (${unit})`)}</b>`);
      LEVEL.forEach((t, k) => rows.push(`<span class="row"><i style="background:${css(t)}"></i>${k === 0 ? `under ${n(b[0])}` : k === b.length ? `${n(b[k - 1])} or more` : `${n(b[k - 1])} to ${n(b[k])}`}</span>`));
      if (jrc || v.id === river.id) rows.push(`<span class="row"><i class="open"></i>${jrc ? "not drawn: no flooded pixel" : "cell with zero depth"}</span>`);
    } else {
      const b = v.change_breaks;
      rows.push(`<b>Change since ${esc(v.periods[0].label)} (${esc(cu(v))})</b>`);
      [2, 1, 0].forEach((k) => rows.push(`<span class="row"><i style="background:${css(UP[k])}"></i>${k === 2 ? `${n(b[2])} or more ${v.more}` : `${n(b[k])} to ${n(b[k + 1])} ${v.more}`}</span>`));
      rows.push(`<span class="row"><i style="background:${css("--rule")}"></i>within ${n(b[0])}</span>`);
      [0, 1, 2].forEach((k) => rows.push(`<span class="row"><i style="background:${css(DOWN[k])}"></i>${k === 2 ? `${n(b[2])} or more ${v.less}` : `${n(b[k])} to ${n(b[k + 1])} ${v.less}`}</span>`));
    }
    if (!jrc) rows.push(`<span class="row"><i style="background:${css("--nodata")}"></i>no value</span>`);
    rows.push(`<span class="gap"></span><span class="row"><i class="sel"></i>chosen cell</span><span class="row"><i class="dash"></i>area read from CRC Open</span><span class="row"><i class="dot"></i>${esc(D.town.name)} town</span>`);
    $("legend").innerHTML = rows.join("");
  }

  // ---------- map ----------
  let map = null, mapReady = false;
  function features() {
    const cells = isJrc() ? D.jrc.cells : cur().cells;
    return { type: "FeatureCollection", features: cells.map((c) => {
      const colour = colourOf(c.id);
      return { type: "Feature", properties: { id: c.id, colour: colour || "#000", filled: colour ? 1 : 0 }, geometry: { type: "Polygon", coordinates: [c.ring] } };
    }) };
  }
  function selected() {
    const id = state.cell[state.show];
    const c = (isJrc() ? D.jrc : cur()).cells.find((x) => x.id === id);
    return { type: "FeatureCollection", features: c ? [{ type: "Feature", properties: {}, geometry: { type: "Polygon", coordinates: [c.ring] } }] : [] };
  }
  function drawMap() {
    if (!mapReady) return;
    map.getSource("cells").setData(features());
    map.getSource("sel").setData(selected());
    const under = state.image && jrcImage;
    map.setPaintProperty("cells-fill", "fill-opacity", ["case", ["==", ["get", "filled"], 1], under ? 0.4 : 0.78, 0]);
    map.setLayoutProperty("cells-line", "visibility", state.outlines ? "visible" : "none");
    if (jrcImage) map.setLayoutProperty("jrc-image", "visibility", under ? "visible" : "none");
  }
  function chip() {
    if (isJrc()) { $("chip").innerHTML = `<b>JRC present day</b> · ${int(D.jrc.cells.length)} cells with a flooded pixel · H3 resolution ${D.jrc.resolution}`; return; }
    const v = cur();
    $("chip").innerHTML = `<b>${esc(v.title)}</b> · ${esc(v.periods[state.index].label)} · ${int(v.cell_count)} cells of about ${area(v)} km²`;
  }
  function tipText(id) {
    if (isJrc()) { const c = jrcByCell.get(id); return `<b>${fmt(c.mean_wet, 2, "m")}</b> mean flooded depth · deepest ${fmt(c.max, 2, "m")}<br>${esc(id)}`; }
    const v = cur(); const val = valueOf(id, state.index); const d = changeOf(id, state.index);
    return `<b>${val == null ? "no value" : fmt(val, v.digits, v.unit)}</b> in ${esc(v.periods[state.index].label)}${d != null && state.index ? ` · ${signed(d, v.digits, cu(v))} since ${esc(v.periods[0].label)}` : ""}<br>${esc(id)}`;
  }
  async function makeMap() {
    const link = document.createElement("link"); link.rel = "stylesheet"; link.href = LIB_CSS;
    const cssReady = new Promise((res) => { link.onload = res; link.onerror = res; setTimeout(res, 5000); });
    document.head.appendChild(link);
    let lib; try { lib = await import(LIB); } catch (e) { return false; }
    await cssReady;
    const maplibregl = lib.default || lib;
    const [w, s, e, n] = D.box;
    const pad = narrow() ? 24 : { top: 40, bottom: 60, right: 400, left: 420 };
    map = new maplibregl.Map({ container: "map", style: STYLE, bounds: [[w, s], [e, n]], fitBoundsOptions: { padding: pad },
      attributionControl: { compact: true, customAttribution: `CRC Open (${D.crc_open.attribution}, ${D.crc_open.licence}) · JRC / Copernicus EMS river flood maps` } });
    map.addControl(new maplibregl.NavigationControl({ showCompass: false }), "top-right");
    const ok = await new Promise((res) => { map.on("load", () => res(true)); map.on("error", () => {}); setTimeout(() => res(map.loaded()), 15000); });
    if (!ok) return false;
    document.querySelector(".maplibregl-ctrl-attrib.maplibregl-compact-show")?.classList.remove("maplibregl-compact-show");
    const before = (map.getStyle().layers.find((l) => l.type === "symbol") || {}).id;
    if (jrcImage) {
      map.addSource("jrc-image", { type: "image", url: `../data/${jrcImage.files[String(RP)]}`, coordinates: jrcImage.coordinates });
      map.addLayer({ id: "jrc-image", type: "raster", source: "jrc-image", layout: { visibility: "none" }, paint: { "raster-resampling": "nearest", "raster-fade-duration": 0, "raster-opacity": 0.9 } }, before);
    }
    map.addSource("cells", { type: "geojson", data: features() });
    map.addLayer({ id: "cells-fill", type: "fill", source: "cells", paint: { "fill-color": ["get", "colour"], "fill-opacity": 0.78, "fill-antialias": false } }, before);
    map.addLayer({ id: "cells-line", type: "line", source: "cells", paint: { "line-color": css("--ink-2"), "line-width": ["interpolate", ["linear"], ["zoom"], 8, 0.3, 11, 0.9], "line-opacity": 0.55 } }, before);
    map.addSource("box", { type: "geojson", data: { type: "Feature", properties: {}, geometry: { type: "LineString", coordinates: [[w, s], [e, s], [e, n], [w, n], [w, s]] } } });
    map.addLayer({ id: "box", type: "line", source: "box", paint: { "line-color": css("--ink-2"), "line-width": 1.5, "line-dasharray": [3, 2] } });
    map.addSource("sel", { type: "geojson", data: selected() });
    map.addLayer({ id: "sel", type: "line", source: "sel", paint: { "line-color": css("--ink"), "line-width": 2.5 } });
    map.addSource("town", { type: "geojson", data: { type: "Feature", properties: { name: D.town.name }, geometry: { type: "Point", coordinates: [D.town.longitude, D.town.latitude] } } });
    map.addLayer({ id: "town", type: "circle", source: "town", paint: { "circle-radius": 4, "circle-color": css("--ink"), "circle-stroke-color": css("--surface"), "circle-stroke-width": 2 } });
    const tip = $("tip");
    map.on("mousemove", "cells-fill", (e) => {
      const f = e.features && e.features[0]; if (!f) return;
      map.getCanvas().style.cursor = "pointer";
      tip.hidden = false; tip.innerHTML = tipText(f.properties.id);
      tip.style.left = `${Math.min(e.point.x + 14, map.getContainer().clientWidth - 250)}px`; tip.style.top = `${e.point.y + 14}px`;
    });
    map.on("mouseleave", "cells-fill", () => { map.getCanvas().style.cursor = ""; tip.hidden = true; });
    map.on("click", "cells-fill", (e) => { const f = e.features && e.features[0]; if (f) select(f.properties.id); });
    mapReady = true;
    return true;
  }
  function select(id) {
    if (isJrc()) { if (jrcByCell.has(id)) state.cell[JRC] = id; else return; } else if (cellOf(cur(), id)) state.cell[state.show] = id; else return;
    render();
  }

  // ---------- the paired loss run, below the map ----------
  function lossSection() {
    if (!LOSS) return;
    const B = LOSS.book, S = LOSS.simulation, Y = LOSS.years, first = Y[0], last = Y[Y.length - 1];
    const mid = Y.find((y) => y.year === 2050) || Y[Math.floor(Y.length / 2)];
    const pct = (x, d = 1) => `${Number(x).toFixed(d)}%`;
    const money = (x) => `${LOSS.book.currency} ${int(Math.round(x))}`;
    const P = `<span class="p" title="Placeholder: a made-up input, not a measured one">[P]</span>`;
    $("loss").hidden = false; $("loss-link").hidden = false;
    $("loss-say").innerHTML = `A placeholder book ${P}: one residential building at the centre of each of ${int(B.buildings)} river flood cells, each insured for ${money(B.value_each)}, with no deductible. `
      + `Climate Risk Commons simulates ${int(S.trials)} years of flooding for each of ${Y.length} years of climate between ${first.year} and ${last.year}, with the same random draws every time, so the years differ only by the flood depths.`;
    $("loss-tiles").innerHTML = [first, mid, last].map((y, k) => `<li><span class="n">${pct(y.loss_cost_pct)}</span><span class="k">of the book's value lost in an average year, ${y.year} climate</span>`
      + `<span class="d">${k ? `${signed(y.change_pct_points, 1, "points")} since ${first.year}` : `${money(y.average_annual_loss)} of ${money(B.total_insured_value)}`} · once in 100 years: ${pct(y.return_period_loss_pct["100"])}</span></li>`).join("");

    // chart: average year (solid) and the year that comes once in 100 (dashed), percent of insured value
    const W = 720, H = 240, L = 40, R = 150, T = 14, Bm = 26;
    const hi = Math.ceil(Math.max(...Y.map((y) => y.return_period_loss_pct["100"])) / 10) * 10;
    const X = (x) => L + (W - L - R) * (x - first.year) / (last.year - first.year), Yy = (v) => T + (H - T - Bm) * (1 - v / hi);
    const path = (get) => Y.map((y, k) => `${k ? "L" : "M"}${X(y.year).toFixed(1)} ${Yy(get(y)).toFixed(1)}`).join(" ");
    const svg = [`<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Share of the book's value lost per year, by year of climate: the average year and the year that comes once in 100">`];
    for (let t = 0; t <= hi; t += hi / 4) svg.push(`<line class="grid" x1="${L}" x2="${W - R}" y1="${Yy(t)}" y2="${Yy(t)}"/><text x="${L - 6}" y="${Yy(t) + 4}" text-anchor="end">${t}%</text>`);
    for (const y of Y) svg.push(`<text x="${X(y.year)}" y="${H - 7}" text-anchor="middle">${y.year}</text>`);
    svg.push(`<path class="line2" d="${path((y) => y.return_period_loss_pct["100"])}"/><path class="line" d="${path((y) => y.loss_cost_pct)}"/>`);
    for (const y of Y) svg.push(`<circle class="pt2" cx="${X(y.year)}" cy="${Yy(y.return_period_loss_pct["100"])}" r="4"><title>${y.year}: ${pct(y.return_period_loss_pct["100"])} once in 100 years</title></circle>`
      + `<circle class="pt" cx="${X(y.year)}" cy="${Yy(y.loss_cost_pct)}" r="4"><title>${y.year}: ${pct(y.loss_cost_pct)} in an average year</title></circle>`);
    svg.push(`<text class="endlab" x="${W - R + 10}" y="${Yy(last.return_period_loss_pct["100"]) + 4}">once in 100 years ${pct(last.return_period_loss_pct["100"])}</text>`
      + `<text class="endlab" x="${W - R + 10}" y="${Yy(last.loss_cost_pct) + 4}">average year ${pct(last.loss_cost_pct)}</text></svg>`);
    $("loss-chart").innerHTML = svg.join("");
    $("loss-read").textContent = `Share of the book's insured value lost in a year, by year of climate. Solid: the average year. Dashed: the year that comes once in 100. Hover a point for its value.`;
    $("loss-table").innerHTML = `<table><thead><tr><th>Climate of</th><th>Average year</th><th>Change since ${first.year} (points)</th><th>Once in 10 years</th><th>Once in 100 years</th></tr></thead><tbody>`
      + Y.map((y) => `<tr><th>${y.year}</th><td>${pct(y.loss_cost_pct, 2)}</td><td>${y.change_pct_points == null ? "" : `${signed(y.change_pct_points, 2, "")} ± ${Number(y.change_standard_error_pct_points).toFixed(2)}`}</td>`
        + `<td>${pct(y.return_period_loss_pct["10"], 2)}</td><td>${pct(y.return_period_loss_pct["100"], 2)}</td></tr>`).join("") + `</tbody></table>`;

    const cv = LOSS.damage.curve;
    const total = cv.find((c) => c[1] >= 1)[0];
    const deep = river.cells.filter((c) => c.values[c.values.length - 1] != null && c.values[c.values.length - 1] >= total).length;
    $("loss-limits").innerHTML = [
      `The change is the result; the level is not a loss estimate. Every building is given the one depth of its ${river.cell_area_km2} km² cell, with no dikes and no raised floors, which is why ${pct(first.loss_cost_pct)} of the value is lost in an average year even in ${first.year}.`,
      `The book is made up: equal value in every cell, wherever people live or not. Real exposure would weight the cells very differently.`,
      river.label ? `The flood depths are CRC Open's river flood under ${LOSS.scenario}, which its publisher describes as “not independently fitted SSP585 projections”. The loss change inherits that question in full.` : null,
      `Damage comes from the built-in flood damage model of Climate Risk Commons for Africa, residential buildings: ${cv.filter((c) => [1, 2, 4, 6].includes(c[0])).map((c) => `${Math.round(c[1] * 100)}% of value at ${c[0]} m`).join(", ")}. In ${last.year}, ${int(deep)} of the ${int(river.cell_count)} cells have a ${RP}-year depth of ${total} m or more, where the model's damage is already total.`,
      `${int(B.cells_left_out)} of the ${int(river.cell_count)} cells are left out: ${int(B.cells_unreadable)} whose curve gives no depth at some probability in some year, and ${int(B.cells_refused)} the simulator refused (its reason: “${B.refused_reasons.join("; ")}”).`,
      `Each run draws a spread around the damage curve (${S.secondary_uncertainty}) and links nearby cells (correlation ${S.peak_correlation} at zero distance, fading over ${S.decay_length_km} km); these are the framework's defaults, not fitted here.`,
      `The curves give no depth at probability 1, so damage is taken to total loss there. That assumption adds at most ${S.tail_completion_bound_pct} points to an average year.`,
      `Run again with two other seeds, the average-year figure moves by at most ${LOSS.convergence.largest_spread_pct_points} points.`,
    ].filter(Boolean).map((t) => `<li>${esc(t)}</li>`).join("");
    $("loss-how-body").innerHTML = `<p>Climate Risk Commons (crc-sdk ${esc(LOSS.versions["crc-sdk"])}, crc-framework ${esc(LOSS.versions["crc-framework"])}) does the whole calculation; the insured-loss simulation is new in 1.3.0. For each year of climate:</p>`
      + `<pre><code>${esc(`damage = Impact.builtin(BuiltinImpact.INUNDATION)
evaluation = (
    dataset.evaluate(book)                  # ${LOSS.variable_id} from CRC Open, ${B.buildings} cells
    .select(periods=[year])
    .probabilities(${JSON.stringify(S.probability_grid)})
    .impact("damage_fraction", damage, variable="${LOSS.variable_id}",
            context=InundationContext(region=FloodRegion.AFRICA, asset_type=AssetType.RESIDENTIAL))
)
run = LossRun(evaluation, damage_response="damage_fraction", peril="${LOSS.peril}",
              policy=PolicyColumns(total_insured_value="insured_value", currency="${B.currency}", ...),
              spec=AnnualLossSpec(trials=${S.trials}, seed=${S.seed}),
              tail_completion=TailCompletion(lower=${S.tail_completion.lower}, upper=${S.tail_completion.upper}))
change = run.read().compare(baseline)       # future minus ${first.year}, trial by trial`)}</code></pre>`
      + `<p>The built-in damage curve as the model returns it:</p><table><thead><tr><th>Depth (m)</th>${cv.map((c) => `<th>${c[0]}</th>`).join("")}</tr></thead><tbody><tr><th>Share of value</th>${cv.map((c) => `<td>${Math.round(c[1] * 100)}%</td>`).join("")}</tr></tbody></table>`
      + `<p>Generated by <code>${esc(LOSS.generator)}</code> on ${esc(LOSS.built_at.slice(0, 10))}. The map layer “${esc(LOSS.variable.title)}” shows the same runs cell by cell.</p>`;
  }
  lossSection();

  function render() { panel(); legend(); chip(); drawMap(); }
  if (narrow()) $("maplegend").open = false;
  render();
  const ok = await makeMap();
  if (!ok) $("chip").textContent = "The map did not load (no connection to the map library or the base map). The panel still works.";
  else drawMap();

  // for the smoke test (tools/smoke-mozambique-forward.mjs)
  window.__forward = {
    state, data: D, loss: LOSS, valueOf, changeOf, colourOf, select,
    setShow: (id) => { $("show").querySelector(`button[data-v="${id}"]`).click(); },
    setMode: (m) => { $("mode").querySelector(`button[data-v="${m}"]`).click(); },
    setIndex: (i) => { state.index = i; if (!stopsOf(cur()).includes(i)) { state.all = true; $("all-periods").checked = true; } render(); },
    drawn: () => (mapReady ? map.querySourceFeatures("cells").length : 0),
    reference: () => { const r = D.reference, v = VARS.get(r.variable); const last = v.periods.length - 1;
      return { first: valueOf(r.cell, 0, r.variable), last: valueOf(r.cell, last, r.variable), change: Math.round(changeOf(r.cell, last, r.variable) * 1000) / 1000 }; },
  };
  document.body.dataset.ready = "1";
})();
