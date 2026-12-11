// NYC citywide flood, map page. Reads data/meta.json, data/nta.geojson and data/b/<nta>.json, written by
// `python -m flood_lab.page_citywide` from the release table; types no number. The page computes only the class
// breaks it colours by (quintiles of the neighbourhood values shown) and nothing else. At street zoom it adds the
// flood map tiles of the my-building page (../flood/data/mine/map/) and the buildings of the neighbourhoods in view.
"use strict";
(async () => {
  const LIB = "https://cdn.jsdelivr.net/npm/maplibre-gl@6.16.0/dist/maplibre-gl.mjs";
  const LIB_CSS = "https://cdn.jsdelivr.net/npm/maplibre-gl@6.16.0/dist/maplibre-gl.css";
  const STYLE = "https://tiles.openfreemap.org/styles/positron";
  const TILES = "../flood/data/mine/map/";
  const RELEASE = "https://github.com/shlyakh/crc-lab/releases/tag/flood-nyc-v0.1";
  const CARD = "https://github.com/shlyakh/crc-lab/releases/download/flood-nyc-v0.1/DATA_CARD.md";
  const COLAB = "https://colab.research.google.com/github/shlyakh/crc-lab/blob/main/docs/flood/notebooks/flood_nyc_start.ipynb";
  const HOW = "https://github.com/shlyakh/crc-lab/blob/main/src/flood_lab/page_citywide.py";
  const B_ZOOM = 14, T_ZOOM = 15, MODERATE = 1; // scenario 1 of the tiles: Moderate Flood, current sea levels

  const $ = (id) => document.getElementById(id);
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
  const money = (v) => v == null || !isFinite(v) ? "–" : v >= 1e9 ? `$${(v / 1e9).toFixed(2)}B` : v >= 1e6 ? `$${(v / 1e6).toFixed(v >= 1e8 ? 0 : 1)}M`
    : v >= 1e3 ? `$${(v / 1e3).toFixed(v >= 1e5 ? 0 : 1)}k` : `$${Math.round(v)}`;
  const int = (v) => (v == null ? "–" : Number(v).toLocaleString("en-US"));
  const css = (name, fb) => getComputedStyle(document.documentElement).getPropertyValue(name).trim() || fb;
  const C = ["--c0", "--c1", "--c2", "--c3", "--c4"].map((n) => css(n, "#5598e7"));
  const NODATA = css("--nodata", "#c3c2b7"), INK = css("--ink", "#0b0b0b"), MUTE = css("--mute", "#6f6d68"), ACC = css("--accent", "#1c5cab");

  let M, G;
  try {
    [M, G] = await Promise.all(["meta.json", "nta.geojson"].map((f) => fetch(`data/${f}`).then((r) => { if (!r.ok) throw new Error(f); return r.json(); })));
  } catch (e) {
    document.body.dataset.error = "data";
    $("detail").innerHTML = `<div class="sec"><p class="sub">The page's data did not load (${esc(e.message)}). Run <code>python -m flood_lab.page_citywide</code>.</p></div>`;
    return;
  }
  const ntas = G.features.map((f) => f.properties);
  const byCode = new Map(ntas.map((p) => [p.nta, p]));

  // ---------- what colours the map ----------
  const METRICS = [
    { id: "rain", name: "Rain loss a year", unit: money },
    { id: "share", name: "Per $1,000 of value", unit: (v) => (v == null ? "–" : `$${v.toFixed(2)}`) },
    { id: "wet", name: "Buildings wet, moderate storm", unit: int },
    { id: "fill", name: "Basement fill break-even", unit: money },
    { id: "fema", name: "In FEMA 1% area", unit: int },
  ];
  const state = { metric: "rain", range: "high", freq: "city", sel: null, building: null, showB: true, showRain: true, showFema: true };
  const metric = () => METRICS.find((m) => m.id === state.metric);
  function key() {
    switch (state.metric) {
      case "rain": return `rain_${state.range}${state.freq === "a14" ? "_a14" : ""}`;
      case "share": return `share_${state.range}`;
      case "wet": return "wet_moderate";
      case "fill": return "fill_median";
      default: return "fema1";
    }
  }
  const TITLES = {
    rain: () => `Rain loss a year, ${state.range === "high" ? "high" : "low"} end, ${state.freq === "a14" ? "NOAA Atlas 14" : "City"} frequencies`,
    share: () => `Rain loss a year per $1,000 of building value, ${state.range} end`,
    wet: () => "Buildings wet in the City's moderate storm, current sea level",
    fill: () => "Basement fill: median break-even cost per home",
    fema: () => "Buildings in FEMA's preliminary 1% annual-chance area",
  };

  function breaks(k) {
    const v = ntas.map((p) => p[k]).filter((x) => x != null && x > 0).sort((a, b) => a - b);
    if (!v.length) return [];
    const q = (f) => v[Math.min(v.length - 1, Math.floor(f * v.length))];
    const out = [q(0.2), q(0.4), q(0.6), q(0.8)];
    return out.filter((x, i) => i === 0 || x > out[i - 1]);
  }

  // ---------- band ----------
  const T = M.totals_usd, N = M.counts;
  $("lede").textContent = `${int(N.buildings)} buildings in a mapped rain or storm-tide area of the city, in ${ntas.filter((p) => p.buildings > 0).length} neighbourhoods, from the release ${M.release}. Choose what colours the map on the left; click a neighbourhood, or zoom in and click a building.`;
  $("kpis").innerHTML = [
    [`${money(T.rain_eal_low_usd)}–${money(T.rain_eal_high_usd)}`, "rain loss a year, whole city (City frequencies)"],
    [int(N.buildings), "buildings, one row each in the table"],
    [money(N.fill_median_usd), `median break-even of basement fill over ${int(N.fill_homes)} homes`],
  ].map(([v, l]) => `<div class="kpi"><div class="v">${v}</div><div class="l">${l}</div></div>`).join("");

  // ---------- controls ----------
  function seg(el, items, get, set) {
    el.innerHTML = items.map(([id, name]) => `<button type="button" data-id="${id}" aria-pressed="${get() === id}">${esc(name)}</button>`).join("");
    el.onclick = (e) => { const b = e.target.closest("button"); if (!b) return; set(b.dataset.id); render(); };
  }
  function controls() {
    seg($("metric"), METRICS.map((m) => [m.id, m.name]), () => state.metric, (v) => (state.metric = v));
    seg($("range"), [["low", "Low end"], ["high", "High end"]], () => state.range, (v) => (state.range = v));
    seg($("freq"), [["city", "City frequencies"], ["a14", "NOAA Atlas 14"]], () => state.freq, (v) => (state.freq = v));
    $("rain-opts").hidden = !["rain", "share"].includes(state.metric);
    $("freq").hidden = state.metric !== "rain";
  }
  $("show-b").onchange = (e) => { state.showB = e.target.checked; street(); };
  $("show-rain").onchange = (e) => { state.showRain = e.target.checked; street(); };
  $("show-fema").onchange = (e) => { state.showFema = e.target.checked; street(); };

  // ---------- list ----------
  function rank() {
    const k = key(), m = metric();
    $("rank-title").textContent = `Highest: ${m.name.toLowerCase()}`;
    const rows = ntas.filter((p) => p[k] != null && p[k] > 0).sort((a, b) => b[k] - a[k]).slice(0, 40);
    $("rank").innerHTML = rows.map((p, i) => `<li><button type="button" data-nta="${p.nta}" aria-selected="${state.sel === p.nta}">
      <span class="rk">${i + 1}</span><span class="nm">${esc(p.name)}<small>${esc(p.borough)}</small></span><span class="am">${m.unit(p[k])}</span></button></li>`).join("");
  }
  $("rank").onclick = (e) => { const b = e.target.closest("button"); if (b) select(b.dataset.nta, true); };
  $("foot").innerHTML = `<span>Release ${esc(M.release)}, commit ${esc(M.commit.slice(0, 10))}, built ${esc(M.built_at.slice(0, 10))}; crc-sdk ${esc(M.versions["crc-sdk"] || "")}, crc-framework ${esc(M.versions["crc-framework"] || "")}.</span>
    <span>${int(N.nta_missing)} buildings fall in no neighbourhood and are left off the map. A median break-even is shown only over ${M.statement.fill_min_homes} homes or more.</span>
    <a href="${HOW}" target="_blank" rel="noopener">How the map figures are made ↗</a>`;

  // ---------- detail ----------
  function caveats() {
    return `<div class="sec"><p class="lab">Read with</p><ul class="caveats">${M.labels.map((l) => `<li>${esc(l)}</li>`).join("")}</ul></div>`;
  }
  function links() {
    return `<div class="sec links"><p class="lab">Go further</p>
      <a href="../flood/mine/">Look up one address: what would a flood cost my building?</a>
      <a href="${COLAB}" target="_blank" rel="noopener">Open the notebook in Colab ↗</a>
      <a href="${RELEASE}" target="_blank" rel="noopener">Download the building table (CSV, Parquet) ↗</a>
      <a href="${CARD}" target="_blank" rel="noopener">Data card: columns, sources, known biases ↗</a></div>`;
  }
  function detail() {
    if (state.building) return buildingDetail(state.building);
    const p = byCode.get(state.sel);
    if (!p) { $("detail").innerHTML = `<div class="sec"><p class="sub">Click a neighbourhood on the map or in the list.</p></div>${links()}${caveats()}`; return; }
    $("detail").innerHTML = `<div class="sec">
      <h2>${esc(p.name)}</h2><p class="sub">${esc(p.borough)} · ${esc(p.nta)} · ${int(p.buildings)} buildings in the table</p>
      <div class="big">
        <div><div class="v">${money(p.rain_low)}–${money(p.rain_high)}</div><div class="l">rain loss a year, City frequencies</div></div>
        <div><div class="v">${money(p.rain_low_a14)}–${money(p.rain_high_a14)}</div><div class="l">with NOAA Atlas 14 frequencies</div></div>
        <div><div class="v">${p.share_low == null ? "–" : `$${p.share_low.toFixed(2)}–$${p.share_high.toFixed(2)}`}</div><div class="l">a year per $1,000 of building value</div></div>
        <div><div class="v">${money(p.fill_median)}</div><div class="l">median basement-fill break-even over ${int(p.fill_n)} homes</div></div>
      </div>
      <dl class="facts">
        <dt>Wet in the moderate storm, current sea level</dt><dd>${int(p.wet_moderate)}</dd>
        <dt>Wet in the Extreme 2080 map</dt><dd>${int(p.wet_extreme)}</dd>
        <dt>In FEMA's 1% area (storm tide)</dt><dd>${int(p.fema1)}</dd>
        <dt>In FEMA's 0.2% area</dt><dd>${int(p.fema02)}</dd>
      </dl>
      <p class="how">Storm tide is counted, not priced: its dollar figures are a bathtub upper bound. Basement fill is set against a published cost of $8,500 to $30,000 per home. <a href="${CARD}" target="_blank" rel="noopener">How computed ↗</a></p>
    </div>${links()}${caveats()}`;
  }
  const GROUP_NAMES = { residential: "Residential", commercial: "Commercial", industrial: "Industrial", other: "Other use", unknown: "Use not known" };
  const CLASS_NAMES = ["not mapped wet", "shallow flooding (nuisance)", "deep and contiguous flooding"];
  const COAST_NAMES = ["outside FEMA's mapped areas", "FEMA 1% annual-chance area", "FEMA 0.2% annual-chance area"];
  function buildingDetail(b) {
    const p = byCode.get(b.nta);
    $("detail").innerHTML = `<div class="sec">
      <button type="button" class="back" id="back">← ${esc(p ? p.name : "Neighbourhood")}</button>
      <h2>Building ${esc(b.bin)}</h2><p class="sub">${esc(GROUP_NAMES[M.groups[b.g]] || "")} · BIN ${esc(b.bin)}</p>
      <div class="big">
        <div><div class="v">${b.rl == null ? "–" : `${money(b.rl)}–${money(b.rh)}`}</div><div class="l">rain loss a year, City frequencies</div></div>
        <div><div class="v">${money(b.fb)}</div><div class="l">basement-fill break-even${b.fb == null ? " (fill does not avoid rain loss here, or does not apply)" : ""}</div></div>
      </div>
      <dl class="facts">
        <dt>Moderate storm, current sea level</dt><dd>${CLASS_NAMES[b.cm]}</dd>
        <dt>Extreme 2080 map</dt><dd>${CLASS_NAMES[b.ce]}</dd>
        <dt>Storm tide</dt><dd>${COAST_NAMES[b.co]}</dd>
      </dl>
      <p class="how">For the building's own record, its value and the damage per storm, look its address up on the my-building page. <a href="${CARD}" target="_blank" rel="noopener">How computed ↗</a></p>
    </div>${links()}`;
    $("back").onclick = () => { state.building = null; render(); };
  }

  // ---------- map ----------
  let lib = null, map = null;
  const bFiles = new Map(), tFiles = new Map();
  let tIndex = null, tCells = null;
  const msg = (t) => ($("map-msg").textContent = t);

  function ntaPaint() {
    const k = key(), br = breaks(k);
    const step = ["step", ["get", k], C[0]];
    br.forEach((b, i) => step.push(b, C[Math.min(i + 1, 4)]));
    return { br, color: ["case", ["==", ["typeof", ["get", k]], "number"], ["case", [">", ["get", k], 0], step, NODATA], NODATA] };
  }
  // building dots: fixed classes, named in the legend
  function dotPaint() {
    switch (state.metric) {
      case "wet": return { color: ["match", ["get", "cm"], 1, C[1], 2, C[4], NODATA],
        legend: [[C[1], "shallow (nuisance)"], [C[4], "deep and contiguous"], [NODATA, "not mapped wet"]] };
      case "fema": return { color: ["match", ["get", "co"], 1, C[4], 2, C[1], NODATA],
        legend: [[C[4], "FEMA 1% area"], [C[1], "FEMA 0.2% area"], [NODATA, "outside both"]] };
      case "fill": return { color: ["case", ["==", ["typeof", ["get", "fb"]], "number"], ["step", ["get", "fb"], C[0], 2000, C[1], 5000, C[2], 8500, C[3], 30000, C[4]], NODATA],
        legend: [[C[0], "under $2k"], [C[1], "$2k–$5k"], [C[2], "$5k–$8.5k"], [C[3], "$8.5k–$30k (published cost range)"], [C[4], "over $30k: pays at any published cost"], [NODATA, "fill does not avoid rain loss"]] };
      default: {
        const k = state.range === "high" ? "rh" : "rl";
        return { color: ["case", ["==", ["typeof", ["get", k]], "number"], ["case", [">", ["get", k], 0], ["step", ["get", k], C[0], 100, C[1], 1000, C[2], 5000, C[3], 20000, C[4]], NODATA], NODATA],
          legend: [[C[0], "under $100 a year"], [C[1], "$100–$1k"], [C[2], "$1k–$5k"], [C[3], "$5k–$20k"], [C[4], "over $20k"], [NODATA, "no rain loss, or no figure"]] };
      }
    }
  }
  function legend(br) {
    const m = metric(), fmt = m.unit;
    const rows = [];
    rows.push(`<b>${esc(TITLES[state.metric]())}</b>`);
    const edges = [0, ...br];
    edges.forEach((lo, i) => {
      const hi = edges[i + 1];
      const label = hi == null ? `${fmt(lo)} and more` : i === 0 ? `under ${fmt(hi)}` : `${fmt(lo)}–${fmt(hi)}`;
      rows.push(`<div class="row"><i style="background:${C[Math.min(i, 4)]}"></i>${label}</div>`);
    });
    rows.push(`<div class="row"><i style="background:${NODATA}"></i>none, or no figure</div>`);
    if (map && map.getZoom() >= B_ZOOM && state.showB) {
      rows.push(`<div class="gap"></div><b>Buildings${state.metric === "rain" && state.freq === "a14" ? " (City frequencies)" : ""}</b>`);
      for (const [c, l] of dotPaint().legend) rows.push(`<div class="row"><i class="dot" style="background:${c}"></i>${esc(l)}</div>`);
    }
    if (map && map.getZoom() >= T_ZOOM && (state.showRain || state.showFema)) {
      rows.push(`<div class="gap"></div><b>Flood maps</b>`);
      if (state.showRain) rows.push(`<div class="row"><i style="background:${C[1]};opacity:.5"></i>City map, moderate storm: shallow</div><div class="row"><i style="background:${C[4]};opacity:.5"></i>deep and contiguous</div>`);
      if (state.showFema) rows.push(`<div class="row"><i style="background:${INK};opacity:.25"></i>FEMA 1% area</div><div class="row"><i style="background:${MUTE};opacity:.15"></i>FEMA 0.2% area</div>`);
    }
    $("legend").innerHTML = rows.join("");
  }

  function paint() {
    const { br, color } = ntaPaint();
    if (map && map.getLayer("nta-fill")) {
      map.setPaintProperty("nta-fill", "fill-color", color);
      map.setPaintProperty("b-dots", "circle-color", dotPaint().color);
      map.setFilter("nta-sel", ["==", ["get", "nta"], state.sel || ""]);
    }
    legend(br);
  }

  function bboxOverlap(a, b) { return a[0] <= b[2] && a[2] >= b[0] && a[1] <= b[3] && a[3] >= b[1]; }
  async function street() {
    if (!map || !map.getSource("b")) return;
    const z = map.getZoom(), bb = map.getBounds(), view = [bb.getWest(), bb.getSouth(), bb.getEast(), bb.getNorth()];
    $("zoom-hint").hidden = z >= T_ZOOM;
    map.setLayoutProperty("b-dots", "visibility", state.showB && z >= B_ZOOM ? "visible" : "none");
    map.setLayoutProperty("t-rain", "visibility", state.showRain && z >= T_ZOOM ? "visible" : "none");
    map.setLayoutProperty("t-fema", "visibility", state.showFema && z >= T_ZOOM ? "visible" : "none");
    legend(ntaPaint().br);
    const jobs = [];
    if (state.showB && z >= B_ZOOM) {
      for (const [code, n] of Object.entries(M.ntas)) {
        if (!n.file || bFiles.has(code) || !bboxOverlap(n.bbox, view)) continue;
        bFiles.set(code, fetch(`data/${n.file}`).then((r) => (r.ok ? r.json() : null)).then((c) => (c ? dots(code, c) : null)).catch(() => null));
        jobs.push(bFiles.get(code));
      }
    }
    if ((state.showRain || state.showFema) && z >= T_ZOOM) {
      if (!tIndex) {
        try { tIndex = await (await fetch(TILES + "index.json")).json(); tCells = new Set(tIndex.cells || Object.keys(tIndex.files || {})); } catch (e) { tIndex = false; }
      }
      if (tIndex) {
        const g = tIndex.grid, o = g.origin, d = g.cell_deg;
        for (let c = Math.floor((view[0] - o[0]) / d); c <= Math.floor((view[2] - o[0]) / d); c++)
          for (let r = Math.floor((view[1] - o[1]) / d); r <= Math.floor((view[3] - o[1]) / d); r++) {
            const n = `${c}_${r}`;
            if ((tCells.size && !tCells.has(n)) || tFiles.has(n)) continue;
            tFiles.set(n, fetch(TILES + n + ".json").then((x) => (x.ok ? x.json() : null)).then((fc) => (fc ? fc.features : null)).catch(() => null));
            jobs.push(tFiles.get(n));
          }
      }
    }
    if (!jobs.length) return;
    msg("Loading buildings and flood maps…");
    await Promise.all(jobs);
    const feats = [];
    for (const p of bFiles.values()) { const f = await p; if (f) feats.push(...f); }
    map.getSource("b").setData({ type: "FeatureCollection", features: feats });
    const rain = [], fema = [];
    for (const p of tFiles.values()) {
      const f = await p;
      if (f) for (const x of f) { if (x.properties.k === "f") fema.push(x); else if (x.properties.s === MODERATE) rain.push(x); }
    }
    map.getSource("t-rain").setData({ type: "FeatureCollection", features: rain });
    map.getSource("t-fema").setData({ type: "FeatureCollection", features: fema });
    state.loaded = { buildings: feats.length, rain: rain.length, fema: fema.length };
    msg("");
  }
  function dots(code, c) {
    return c.lon.map((lon, i) => ({ type: "Feature", geometry: { type: "Point", coordinates: [lon, c.lat[i]] },
      properties: { nta: code, bin: c.bin[i], g: c.group[i], cm: c.cls_mod[i], ce: c.cls_ext[i], rl: c.rain_low[i], rh: c.rain_high[i], co: c.coast[i], fb: c.fill_be[i] } }));
  }

  async function makeMap() {
    const link = document.createElement("link"); link.rel = "stylesheet"; link.href = LIB_CSS;
    const cssReady = new Promise((res) => { link.onload = res; link.onerror = res; setTimeout(res, 5000); });
    document.head.appendChild(link);
    try { lib = await import(LIB); } catch (e) { return false; }
    await cssReady;
    const maplibregl = lib.default || lib;
    map = new maplibregl.Map({ container: "map", style: STYLE, bounds: [[-74.26, 40.49], [-73.70, 40.92]], fitBoundsOptions: { padding: 10 },
      attributionControl: { compact: true, customAttribution: "Flood figures: crc-lab flood-nyc-v0.1 · NYC Stormwater Flood Maps · FEMA preliminary flood zones · NTAs: NYC DCP" } });
    map.addControl(new maplibregl.NavigationControl({ showCompass: false }), "top-right");
    const ok = await new Promise((res) => { map.on("load", () => res(true)); map.on("error", () => {}); setTimeout(() => res(map.loaded()), 15000); });
    if (!ok) return false;
    const empty = { type: "FeatureCollection", features: [] };
    const before = (map.getStyle().layers.find((l) => l.type === "symbol") || {}).id;
    map.addSource("nta", { type: "geojson", data: G, promoteId: "nta" });
    map.addSource("t-rain", { type: "geojson", data: empty });
    map.addSource("t-fema", { type: "geojson", data: empty });
    map.addSource("b", { type: "geojson", data: empty });
    map.addLayer({ id: "nta-fill", type: "fill", source: "nta", paint: { "fill-color": NODATA,
      "fill-opacity": ["interpolate", ["linear"], ["zoom"], 11, 0.72, B_ZOOM, 0.35, T_ZOOM + 1, 0.12] } }, before);
    map.addLayer({ id: "nta-line", type: "line", source: "nta", paint: { "line-color": "#ffffff", "line-width": 0.6, "line-opacity": 0.8 } }, before);
    map.addLayer({ id: "t-fema", type: "fill", source: "t-fema", layout: { visibility: "none" },
      paint: { "fill-color": ["match", ["get", "a"], "1", INK, MUTE], "fill-opacity": ["match", ["get", "a"], "1", 0.22, 0.12], "fill-antialias": false } }, before);
    map.addLayer({ id: "t-rain", type: "fill", source: "t-rain", layout: { visibility: "none" },
      paint: { "fill-color": ["match", ["get", "c"], 2, C[4], 3, C[0], C[1]], "fill-opacity": 0.5, "fill-antialias": false } }, before);
    map.addLayer({ id: "nta-sel", type: "line", source: "nta", filter: ["==", ["get", "nta"], ""], paint: { "line-color": INK, "line-width": 2.2 } }, before);
    map.addLayer({ id: "b-dots", type: "circle", source: "b", layout: { visibility: "none" },
      paint: { "circle-color": NODATA, "circle-radius": ["interpolate", ["linear"], ["zoom"], B_ZOOM, 2.2, 17, 5], "circle-stroke-color": "#ffffff", "circle-stroke-width": 0.4 } });
    map.on("click", (e) => {
      const b = map.getLayer("b-dots") && map.getLayoutProperty("b-dots", "visibility") === "visible"
        ? map.queryRenderedFeatures([[e.point.x - 4, e.point.y - 4], [e.point.x + 4, e.point.y + 4]], { layers: ["b-dots"] }) : [];
      if (b.length) { state.building = b[0].properties; state.sel = state.building.nta; render(false); return; }
      const n = map.queryRenderedFeatures(e.point, { layers: ["nta-fill"] });
      if (n.length) select(n[0].properties.nta, false);
    });
    map.on("mousemove", (e) => {
      const hit = map.queryRenderedFeatures(e.point, { layers: ["nta-fill"] }).length;
      map.getCanvas().style.cursor = hit ? "pointer" : "";
    });
    map.on("moveend", street);
    return true;
  }

  function select(code, fly) {
    state.sel = code; state.building = null;
    render(false);
    const n = M.ntas[code];
    if (fly && map && n) map.fitBounds([[n.bbox[0], n.bbox[1]], [n.bbox[2], n.bbox[3]]], { padding: 40, maxZoom: 14.5, duration: 600 });
  }

  function render(all = true) {
    controls();
    rank();
    detail();
    paint();
    if (all) street();
  }

  // opens on the neighbourhood with the highest rain loss (high end, City frequencies)
  state.sel = ntas.filter((p) => p.rain_high != null).sort((a, b) => b.rain_high - a.rain_high)[0].nta;
  render(false);
  const ok = await makeMap();
  if (!ok) msg("The map could not be loaded: the map library or the background map did not answer. The list and the figures work without it.");
  render();
  window.__citywide = { state, meta: M, ntas, sum: (k) => ntas.reduce((s, p) => s + (p[k] || 0), 0), map: () => map };
  document.body.dataset.ready = "1";
})();
