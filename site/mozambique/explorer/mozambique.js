// Mozambique river flood, the Explorer: a map workbench (second design of 20 Dec 2026, owner: "significantly different
// from the Story, more datasets, easier to explore"). Toolbar (period, Go to, basemap, view), dataset catalogue (left),
// map (middle), inspector (right: Summary, Here, Provinces, Places, Check, Tables, Method). State in the address.
//
// Reads data/layers.json and data/meta.json (python -m flood_lab.page_mozambique) and the files they name, and types no
// number. What the page computes itself, all from those files: date text; bar lengths; the class breaks of the two 20 km
// grids (fifths and quarters of the squares' values, shown in the legend); the outline of each 20 km square (from the
// grid row and column in its id and the size and origin of the hot-spot squares in meta.json); which province holds a
// point (point in polygon); the depth, people and check class under a clicked point (the colour of the published image
// at that pixel, matched to the legend); file sizes summed; CSV text. countWet is the smoke test's count.
//
// Sea flood (screening), stage M15a: also reads coastal/coastal.json (flood_lab.checks.m15a_coastal) and its images; without
// that file the page works as before, with no sea group and no Coast tab. The sea maps have their own return periods
// (coastal.json return_periods); the sea dataset follows the toolbar's period when the sea has a map for it, or a period
// picked in its own row; when it follows the toolbar and the sea has no map for that period, it says so and draws
// nothing (no nearest period is substituted). The sea and river maps are compared, never added. Computed here from
// coastal.json: areas rounded to whole km², shares, the class under a clicked point (as for the river maps), CSV text.
//
// Basemaps: the blue relief of the Story (the default: OpenFreeMap Positron restyled, with the land's relief from Mapzen
// Terrain Tiles, design.js), OpenFreeMap Positron (OpenStreetMap via OpenMapTiles) and EOX Sentinel-2 cloudless 2016
// (CC BY 4.0, checked 20 Dec 2026: tiles answer 200 with CORS). The population circles (people-cells) are not drawn (owner).
//
// Design: Sandy Tayts (https://sandy.tayts.com; design/mozambique-story/), shared with the Story through design.css and
// design.js: ?theme=classic|crazy picks the design (remembered, for both pages; it sits beside this page's #address),
// and the map images, which carry the colours of ../shared/tokens.css (on :root), are repainted in the browser in the
// design's (on body), as the Story does, so a dataset has the same colours on both pages and its key shows the colours
// drawn. The page reads the file colours (rootCss) only to tell a pixel's class; everything drawn uses the design's (css).
// The Summary says the land under water by comparison with a US place, from story/areas.json, by the Story's own rule
// (MozStoryText.util.sizeOf, story/story-text.js); the ratio is computed here from the two areas in km².
"use strict";
(async () => {
  const LIB = "https://cdn.jsdelivr.net/npm/maplibre-gl@6.16.0/dist/maplibre-gl.mjs";
  const LIB_CSS = "https://cdn.jsdelivr.net/npm/maplibre-gl@6.16.0/dist/maplibre-gl.css";
  const STYLE = "https://tiles.openfreemap.org/styles/positron";
  const EOX = { tiles: "https://tiles.maps.eox.at/wmts/1.0.0/s2cloudless_3857/default/g/{z}/{y}/{x}.jpg",
    attribution: '<a href="https://cloudless.eox.at" target="_blank" rel="noopener">Sentinel-2 cloudless 2016 by EOX IT Services GmbH</a> (Contains modified Copernicus Sentinel data 2016), CC BY 4.0' };
  const DATA = "../data/";
  const FADE_MS = 200, FLY_MS = 1000;

  const $ = (id) => document.getElementById(id);
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
  const int = (v) => Number(v).toLocaleString("en-GB");
  const pct = (x) => `${Math.round(100 * x)}%`;
  // the design's colours (design.css, on body) for what is drawn; the colours of the files (tokens.css, on :root) to read them
  const css = MozDesign.css, rootCss = MozDesign.rootCss;
  const PT = MozDesign.painter();
  const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  const day = (iso) => { const d = new Date(`${String(iso).slice(0, 10)}T00:00:00Z`); return `${d.getUTCDate()} ${MONTHS[d.getUTCMonth()]} ${d.getUTCFullYear()}`; };
  const list = (xs) => xs.length < 2 ? xs.join("") : `${xs.slice(0, -1).join(", ")} and ${xs[xs.length - 1]}`;
  const upper = (s) => s.charAt(0).toUpperCase() + s.slice(1);
  const words = (k) => upper(String(k).replace(/_/g, " "));
  const narrow = () => matchMedia("(max-width: 900px)").matches;
  const reducedMotion = matchMedia("(prefers-reduced-motion: reduce)");
  const ext = (href, text) => `<a href="${esc(href)}" target="_blank" rel="noopener">${text} ↗</a>`;
  // a swatch in the colour drawn: permanent water (--mute in the files) is drawn in the colour of the sea
  const drawn = (token) => (token === "--mute" ? "--sea" : token);
  const sw = (token, cls = "") => `<span class="sw ${cls}" style="--sw:var(${esc(drawn(token))})"></span>`;
  // a swatch of a colour the page draws itself (not a file colour repainted), so drawn() does not apply: the future
  // cells "deeper in an earlier climate" are drawn in --mute itself (fColour)
  const swSelf = (token) => `<span class="sw" style="--sw:var(${esc(token)})"></span>`;
  const ramp = (tokens) => tokens.map((t) => sw(t)).join("");
  // 2 significant figures, for class breaks computed by the page
  const sig2 = (v) => { if (v <= 0) return 0; const p = 10 ** (Math.floor(Math.log10(v)) - 1); return Math.round(v / p) * p; };

  let L, M;
  try {
    [L, M] = await Promise.all(["layers.json", "meta.json"].map((f) => fetch(DATA + f).then((r) => { if (!r.ok) throw new Error(f); return r.json(); })));
  } catch (e) {
    document.body.dataset.error = "data";
    $("cat-body").innerHTML = `<p class="muted">The page's data did not load (${esc(e.message)}). Run python -m flood_lab.page_mozambique.</p>`;
    return;
  }

  // the coastal screening (stage M15a); the page works without it
  const C = await fetch("../coastal/coastal.json").then((r) => (r.ok ? r.json() : null)).catch(() => null);
  // the reference areas of the Story (US places, each checked at its source); without them the Summary has no comparison
  const AREAS = await fetch("../story/areas.json").then((r) => (r.ok ? r.json() : null)).catch(() => null);
  const COAST = "../coastal/";

  // ---------- the data, by name ----------
  const S = M.story, SAT = M.satellite, PV = S.provinces, CROP = S.cropland, R = S.rice_screen, RC = R.check, H = S.hotspots;
  const HOT = H.places, HP = H.parameters.period, CHOKWE = L.views.chokwe.title, PERIODS = L.periods;
  const EV = S.events, SHOWN = EV.filter((e) => e.state === "shown"), E26 = SHOWN[SHOWN.length - 1];
  const sources = new Map(L.sources.map((s) => [s.id, s]));
  const JRC = sources.get("jrc-flood-maps");
  const layer = (id) => L.layers.find((l) => l.id === id);
  const per = (rp) => M.computed.periods[String(rp)];
  const item = (id) => M.exposure.items.find((x) => x.id === id);
  const peopleAt = (rp) => S.people.by_period[String(rp)];
  const DEPTH = layer("depth-country").legend, WATER = layer("water-country").legend, POP = S.population.legend;
  // the crc-lab site's root, where the flood lab's test records and gallery are published; on the site of its own
  // (tools/build-mozambique-site.py) this line is given crc-lab's full address
  const LAB = "../../";
  const recordUrl = (file) => `${LAB}${String(file).replace(/^site\//, "")}`;
  // an area said by comparison with a US place of about its size (story/areas.json, entries checked "S"), by the Story's
  // rule and in its words (story-text.js, sizeOf: the closest in size, a multiple preferred to a fraction, nothing under a
  // fifth); the ratio is computed from the two areas in km². Without areas.json, no comparison
  const areaSaid = (km2) => {
    if (!AREAS || !window.MozStoryText || !(km2 > 0)) return null;
    const refs = AREAS.filter((x) => x.checked === "S" && x.audience === "US"), fit = MozStoryText.util.sizeOf(km2, refs);
    const ref = fit && refs.find((x) => x.id === fit.id);
    return ref ? { id: ref.id, say: `${fit.how} the size of ${ref.name}`.trim(), url: ref.url, source: ref.source } : null;
  };
  $("disclaimer").textContent = M.disclaimer;

  // the 20 km grid: size and origin from the hot-spot squares (row, column and bounds in meta.json)
  const G = (() => {
    const c = HOT[0].cell, size = c.bounds[2] - c.bounds[0];
    return { size, x0: c.bounds[0] - c.col * size, y0: c.bounds[3] + c.row * size };
  })();
  const cellOf = (lng, lat) => ({ row: Math.floor((G.y0 - lat) / G.size), col: Math.floor((lng - G.x0) / G.size) });
  const cellBox = (row, col) => [G.x0 + col * G.size, G.y0 - (row + 1) * G.size, G.x0 + (col + 1) * G.size, G.y0 - row * G.size];
  const cellId = (row, col) => `r${row}c${col}`;

  // ---------- state ----------
  const DEFAULT_ON = ["depth", "water", "chokwe90", "provlines", "osm-roads", "osm-places", "osm-buildings"];
  const state = { rp: L.default_period, on: new Set(DEFAULT_ON), op: {}, tab: "summary", base: "relief", province: null, at: null, sort: { key: "people", dir: -1 }, table: "periods", seaRp: null, fy: null, fmode: "level" };

  // ---------- the sea (coastal.json) ----------
  const SEA_RPS = C ? C.return_periods : [];
  // the sea map's period: the one picked in its row, or the toolbar's when the sea has a map for it, else none
  const seaRp = () => (state.seaRp != null ? state.seaRp : SEA_RPS.includes(state.rp) ? state.rp : null);
  const seaImg = (view, mapId, rp) => C && C.images.find((x) => x.view === view && x.map === mapId && x.return_period === rp);
  const seaRow = (rp) => C.national.find((r) => r.return_period === rp);
  const BEIRA = C ? Object.fromEntries(C.beira.maps.map((m) => [m.id, m])) : {};
  const BEIRA_DS = [["sea-beira-aq", "aqueduct_1km"], ["sea-beira-d1", "deltares_1km"], ["sea-beira-d90", "deltares_90m"]];
  const mapTitle = (id) => (BEIRA[id] ? BEIRA[id].title.replace(/^[A-Z]\.\s*/, "") : id);
  const csrc = (id) => (C && C.sources.find((x) => x.id === id)) || {};
  const km = (v) => int(Math.round(v));
  const pct1 = (x) => `${(100 * x).toFixed(1)}%`;
  const P = `<span class="p" title="Placeholder: these depth classes are this study's choice, not from a source">[P]</span>`;
  const repoBase = M.how_computed.split("/blob/main/")[0] + "/blob/main/";

  // ---------- extra files: the 20 km grids (people for every period, cropland) and the province outlines ----------
  let GRID = null, PROV = null;
  try {
    const get = (f) => fetch(DATA + f).then((r) => { if (!r.ok) throw new Error(f); return r.json(); });
    const [people, crop, prov] = await Promise.all([Promise.all(PERIODS.map((rp) => get(peopleAt(rp).file))), get(CROP.file), get(layer("provinces").file)]);
    const cells = new Map();
    const at = (id) => { if (!cells.has(id)) { const [, r, c] = id.match(/^r(\d+)c(\d+)$/); cells.set(id, { id, row: Number(r), col: Number(c) }); } return cells.get(id); };
    PERIODS.forEach((rp, i) => { for (const f of people[i].features) at(f.properties.id)[`p${rp}`] = f.properties.people; });
    for (const f of crop.features) at(f.properties.id).ha = f.properties.ha;
    const quant = (vals, k) => { const v = [...vals].sort((a, b) => a - b); return [...Array(k - 1).keys()].map((i) => sig2(v[Math.floor(((i + 1) * v.length) / k)])); };
    GRID = { cells, people: quant(people[PERIODS.indexOf(L.default_period)].features.map((f) => f.properties.people), 5), crop: quant(crop.features.map((f) => f.properties.ha), 4),
      fc: { type: "FeatureCollection", features: [...cells.values()].map((c) => { const b = cellBox(c.row, c.col);
        return { type: "Feature", properties: c, geometry: { type: "Polygon", coordinates: [[[b[0], b[1]], [b[2], b[1]], [b[2], b[3]], [b[0], b[3]], [b[0], b[1]]]] } }; }) } };
    PROV = prov;
  } catch (e) { GRID = null; }

  // which province holds a point (even-odd rule over every ring)
  const inRing = (x, y, ring) => { let inside = false; for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) { const [xi, yi] = ring[i], [xj, yj] = ring[j]; if ((yi > y) !== (yj > y) && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) inside = !inside; } return inside; };
  const polys = (g) => (g.type === "Polygon" ? [g.coordinates] : g.type === "MultiPolygon" ? g.coordinates : []);
  const provinceAt = (lng, lat) => { if (!PROV) return null; for (const f of PROV.features) { if (f.properties.kind !== "outline") continue; let n = 0; for (const p of polys(f.geometry)) for (const r of p) if (inRing(lng, lat, r)) n++; if (n % 2) return f.properties.name; } return null; };
  const provinceBox = (name) => { const f = PROV && PROV.features.find((x) => x.properties.kind === "outline" && x.properties.name === name); if (!f) return null;
    const pts = polys(f.geometry).flat(2); return [Math.min(...pts.map((p) => p[0])), Math.min(...pts.map((p) => p[1])), Math.max(...pts.map((p) => p[0])), Math.max(...pts.map((p) => p[1]))]; };

  // ---------- future climate (forward trial): CRC Open's own H3 cells for the whole country ----------
  // Loaded when one of these datasets is first switched on: forward/data/country.json (python -m
  // flood_lab.mozambique.forward_country) and, when it is there, forward/data/country_loss.json (python -m
  // flood_lab.risk.forward_loss_country). Each hexagon is one cell as CRC Open stores the variable. The page computes only
  // the difference from the first period, the colour class from the breaks in the file, and which cell holds a point.
  const FKEYS = { "fc-rflood": "crc:rflood", "fc-rx1day": "crc:rx1day", "fc-rx5day": "crc:rx5day", "fc-cflood": "crc:cflood", "fc-loss": "loss" };
  const F_NAMES = { "fc-rflood": "River flood depth, future climate (H3 cells)", "fc-rx1day": "Wettest day, future climate (H3 cells)",
    "fc-rx5day": "Wettest 5 days, future climate (H3 cells)", "fc-cflood": "Coastal flood depth, future climate (H3 cells)", "fc-loss": "Average yearly loss, placeholder book (H3 cells)" };
  const F_LEVEL = ["--c0", "--c1", "--c2", "--c3", "--c4"], F_UP = ["--chg-more-1", "--chg-more-2", "--chg-more-3"], F_DOWN = ["--chg-less-1", "--chg-less-2", "--chg-less-3"];
  // change between two climates (design.css, --chg-*): more of the variable is redder, less of it teal, whatever it is.
  // How often today's level returns: more often is redder; "as today or rarer" is the pale teal
  const F_SHIFT = ["--chg-more-3", "--chg-more-2", "--chg-more-1", "--chg-same", "--chg-less-1"];
  // River flood by return period and decade: forward/data/decades_cells.json holds, for the same cells in the same
  // order, the depth class for each of its return periods and climates, and decades.json the areas. With them the river
  // flood dataset follows the toolbar's return period; without them it stays at the trial's one return period.
  const F_JOIN = (window.MozStoryText && MozStoryText.DECADE_JOIN_TOKENS) || ["--chg-more-1", "--chg-more-2", "--chg-more-3", "--chg-more-4"];
  const fJoinToken = (k) => F_JOIN[Math.min(F_JOIN.length - 1, Math.floor((k - 1) / 2))];
  const fDec = (v) => (v.id === "crc:rflood" && FWD.DEC ? FWD.DEC : null);
  const fRp = (v) => (fDec(v) && FWD.DEC.return_periods.includes(state.rp) ? state.rp : FWD.C.return_period);
  const fBase = (v) => fRp(v) === FWD.C.return_period; // the return period country.json holds values for
  // a cell's depth class in the decade file: "-" no value, "0" dry, "1"… a class of the breaks; deep: at the footprint's depth or deeper
  const fClass = (v, i, k, rp = fRp(v)) => { const D = fDec(v); return D.classes[i][D.return_periods.indexOf(rp) * D.periods.length + k]; };
  const fDeep = (c) => c !== "-" && Number(c) >= 2;
  const fClassText = (v, c) => { const b = v.breaks, n = Number(c), u = ` ${v.unit}`; return c === "-" ? "no value" : c === "0" ? "no flood" : n === 1 ? `under ${b[0]}${u}` : n > b.length ? `${b[n - 2]}${u} and over` : `${b[n - 2]} to ${b[n - 1]}${u}`; };
  // where the footprint's depth spreads: how a cell stands in climate k against the first climate
  const fSpread = (v, i, k) => { const a = fClass(v, i, 0), now = fClass(v, i, k); if (a === "-" || now === "-") return "none";
    if (fDeep(now)) return fDeep(a) ? "both" : Number(FWD.DEC.joins[i][FWD.DEC.return_periods.indexOf(fRp(v))]) || k;
    for (let j = 0; j < k; j++) if (fDeep(fClass(v, i, j))) return "left";
    return ""; };
  const fmodeOf = (v) => (state.fmode === "spread" ? (fDec(v) ? "spread" : "level") : state.fmode === "shift" && !v.cells.shift ? "level" : state.fmode !== "level" && !fBase(v) ? "level" : state.fmode);
  const fshiftText = (s, v) => (s == null ? "no value" : s === 0 ? "no flood today" : s <= v.shift_low ? `once in ${v.shift_low} years or more often` : s >= v.shift_high ? `once in ${v.shift_high} years or more rarely` : `once in ${s} years`);
  let FWD = null, FWD_LOADING = null, FWD_ERR = null, BEFORE;
  const F_MODES = ["change", "shift", "spread"];
  const F_SHOWN = {};
  const fvar = (key) => (FWD ? FWD.vars.get(FKEYS[key]) : null);
  const fIndex = (v) => v.periods.reduce((best, p, i) => (Math.abs(p.start - state.fy) < Math.abs(v.periods[best].start - state.fy) ? i : best), 0);
  const fnum = (x, v) => Number(x).toLocaleString("en-GB", { minimumFractionDigits: v.digits, maximumFractionDigits: v.digits }) + (v.unit === "%" ? "%" : ` ${v.unit}`);
  const fdiff = (d, v) => `${d > 0 ? "+" : d < 0 ? "−" : ""}${Number(Math.abs(d)).toLocaleString("en-GB", { minimumFractionDigits: v.digits, maximumFractionDigits: v.digits })} ${v.unit === "%" ? "points" : v.unit}`;
  const fwhat = (v, rp = fRp(v)) => (v.id === "loss" ? "of a building's value lost in an average year" : `${v.title.toLowerCase()}, once in ${rp} years`);
  // the loss is on a placeholder book: wherever it is shown as a figure, it carries [P] (design guide 1)
  const P_BOOK = `<span class="p" title="Placeholder: one identical building in each cell, this study's choice, not a count of real buildings">[P]</span>`;
  // owner, 22 Dec 2026: the loss figures stay until the run is repeated, with this line beside them (review of 22 Dec,
  // docs/flood/reports/review-2026-12-22/code-forward.md F1)
  const LOSS_BIAS = "These loss figures come from a run on ten probability ranks, which biases them upward: by about a tenth round Chókwè, against a finer grid, and the country's figures carry the same kind of bias. The run is being repeated.";
  const fwhatHtml = (v, rp, up = false) => { const t = fwhat(v, rp); return esc(up ? upper(t) : t) + (v.id === "loss" ? ` ${P_BOOK}` : ""); };
  const farea = (v) => (v.cell_area_km2 >= 100 ? int(Math.round(v.cell_area_km2)) : String(v.cell_area_km2));
  function fColour(v, i, k) {
    if (fmodeOf(v) === "spread") { const w = fSpread(v, i, k); return w === "none" ? css("--nodata") : w === "both" ? css("--c1") : w === "left" ? css("--mute") : w ? css(fJoinToken(w)) : ""; }
    if (!fBase(v)) { const c = fClass(v, i, k); return c === "-" ? css("--nodata") : c === "0" ? "" : css(F_LEVEL[Number(c) - 1]); }
    const now = v.cells.values[i][k];
    if (now == null) return css("--nodata");
    if (fmodeOf(v) === "shift") {
      const sft = v.cells.shift[i][k];
      if (sft == null) return css("--nodata");
      if (sft === 0) return ""; // no flood today: nothing to follow
      let c = 0; while (c < v.shift_breaks.length && sft >= v.shift_breaks[c]) c++;
      return css(F_SHIFT[c]);
    }
    if (fmodeOf(v) === "change") {
      const first = v.cells.values[i][0]; if (first == null) return css("--nodata");
      const d = now - first, a = Math.abs(d), b = v.change_breaks;
      return a < b[0] ? css("--chg-same") : css((d > 0 ? F_UP : F_DOWN)[a >= b[2] ? 2 : a >= b[1] ? 1 : 0]);
    }
    if (now <= 0) return ""; // a cell with zero depth is not drawn
    let c = 0; while (c < v.breaks.length && now >= v.breaks[c]) c++;
    return css(F_LEVEL[c]);
  }
  function fFeatures(v) {
    const k = fIndex(v), out = [];
    for (let i = 0; i < v.cells.ids.length; i++) { const colour = fColour(v, i, k); if (colour) out.push({ type: "Feature", properties: { i, colour }, geometry: v.geom[i] }); }
    return { type: "FeatureCollection", features: out };
  }
  const fCellAt = (v, lng, lat) => v.geom.findIndex((g) => inRing(lng, lat, g.coordinates[0]));
  function loadForward() {
    if (FWD || FWD_LOADING) return FWD_LOADING;
    FWD_LOADING = (async () => {
      try {
        const C = await fetch("../forward/data/country.json").then((r) => { if (!r.ok) throw new Error("forward/data/country.json"); return r.json(); });
        let LOSS = null;
        try { LOSS = await fetch("../forward/data/country_loss.json").then((r) => (r.ok ? r.json() : null)); } catch (e) { LOSS = null; }
        const vars = new Map();
        for (const v of C.variables) {
          v.geom = v.cells.rings.map((r) => { const ring = []; for (let j = 0; j < r.length; j += 2) ring.push([r[j], r[j + 1]]); ring.push(ring[0]); return { type: "Polygon", coordinates: [ring] }; });
          vars.set(v.id, v);
        }
        if (LOSS) {
          const river = vars.get(LOSS.variable_id), at = new Map(river.cells.ids.map((id, i) => [id, i])), Y = LOSS.layer;
          vars.set("loss", { id: "loss", title: Y.title, unit: Y.unit, digits: Y.digits, breaks: Y.breaks, change_breaks: Y.change_breaks, more: "higher", less: "lower", resolution: river.resolution,
            cell_area_km2: river.cell_area_km2, cell_count: LOSS.book.buildings, periods: LOSS.years.map((y) => ({ label: String(y), start: y, end: y })),
            cells: { ids: Y.ids, values: Y.values }, geom: Y.ids.map((id) => river.geom[at.get(id)]) });
        }
        const opt = (f) => fetch(f).then((r) => (r.ok ? r.json() : null)).catch(() => null);
        const [CHOKWE, STORY, DSUM, DCELLS] = await Promise.all([opt("../forward/data/loss.json"), opt("../forward/data/story_future.json"), opt("../forward/data/decades.json"), opt("../forward/data/decades_cells.json")]);
        // the decade files are used only when they describe the river flood cells of country.json: same cells, order, climates and classes
        const rv = vars.get("crc:rflood"), same = (a, b) => a.length === b.length && a.every((x, j) => x === b[j]);
        const DEC = rv && DSUM && DCELLS && DCELLS.variable === rv.id && same(DCELLS.ids, rv.cells.ids) && same(DCELLS.periods.map((q) => q.start), rv.periods.map((q) => q.start)) && same(DCELLS.breaks, rv.breaks) && DCELLS.return_periods.includes(C.return_period)
          ? { return_periods: DCELLS.return_periods, periods: DCELLS.periods, footprint_m: DCELLS.footprint_m, classes: DCELLS.classes, joins: DCELLS.joins, rows: DSUM.by_return_period } : null;
        FWD = { C, LOSS, vars, CHOKWE, STORY, DEC };
        if (state.fy == null) state.fy = C.variables[0].periods[0].start;
        addForward();
      } catch (e) { FWD_ERR = e.message || String(e); }
      update();
    })();
    return FWD_LOADING;
  }
  function fKey(key) {
    const v = fvar(key);
    if (!v) return [["", FWD_ERR ? `Could not be loaded (${esc(FWD_ERR)}).` : FWD && !v ? "Not in the files." : "Loading…"]];
    const u = v.unit === "%" ? "%" : ` ${v.unit}`, n = (x) => String(Number(Number(x).toFixed(2)));
    const mode = fmodeOf(v);
    const rows = [["", `<b>${fwhatHtml(v, undefined, true)}${mode === "change" ? `: change since ${esc(v.periods[0].label)}` : mode === "shift" ? `: how often the level of ${esc(v.periods[0].label)} returns` : mode === "spread" ? `: where ${FWD.DEC.footprint_m} m or deeper spreads` : ""}</b>`]];
    if (mode === "spread") {
      const P = v.periods, m = FWD.DEC.footprint_m, now = P[fIndex(v)].label;
      rows.push([sw("--c1"), `${m} m or deeper in ${esc(P[0].label)} and in ${esc(now)}`]);
      for (let k = 1; k < P.length; k += 2) rows.push([sw(fJoinToken(k)), `first at ${m} m in ${esc(P[k].label)}${P[k + 1] ? ` or ${esc(P[k + 1].label)}` : ""}`]);
      rows.push([swSelf("--mute"), `${m} m or deeper in an earlier climate, shallower in ${esc(now)}`], [sw("--nodata"), "no value"]);
      return rows;
    }
    if (mode === "shift") {
      const b = v.shift_breaks;
      F_SHIFT.forEach((t, k) => rows.push([sw(t), k === 0 ? `more often than once in ${b[0]} years` : k === b.length ? `once in ${b[k - 1]} years (as in ${esc(v.periods[0].label)}) or more rarely` : `once in ${b[k - 1]} to ${b[k]} years`]));
      rows.push([sw("--nodata"), "no value"]);
      return rows;
    }
    if (mode === "change") {
      const b = v.change_breaks, cu = v.unit === "%" ? " points" : u;
      [2, 1, 0].forEach((k) => rows.push([sw(F_UP[k]), k === 2 ? `${n(b[2])}${cu} or more ${v.more}` : `${n(b[k])} to ${n(b[k + 1])}${cu} ${v.more}`]));
      rows.push([sw("--chg-same"), `within ${n(b[0])}${cu}`]);
      [0, 1, 2].forEach((k) => rows.push([sw(F_DOWN[k]), k === 2 ? `${n(b[2])}${cu} or more ${v.less}` : `${n(b[k])} to ${n(b[k + 1])}${cu} ${v.less}`]));
    } else {
      const b = v.breaks;
      F_LEVEL.forEach((t, k) => rows.push([sw(t), k === 0 ? `under ${n(b[0])}${u}` : k === b.length ? `${n(b[k - 1])}${u} and over` : `${n(b[k - 1])} to ${n(b[k])}${u}`]));
    }
    rows.push([sw("--nodata"), v.id === "loss" ? "cell left out of the book" : "no value"]);
    return rows;
  }
  function fAbout(key) {
    const v = fvar(key); if (!v) return "";
    const C = FWD.C, Lz = FWD.LOSS, close = `<button type="button" class="linkish" data-act="ftab">The Future tab has the figures and the limits</button>`;
    if (v.id === "loss") {
      const a = Lz.country[0], z = Lz.country[Lz.country.length - 1];
      return `A placeholder book [P]: one residential building at the centre of each of ${int(Lz.book.buildings)} river flood cells, each insured for ${esc(Lz.book.currency)} ${int(Lz.book.value_each)}, no deductible; ${int(Lz.book.cells_left_out)} cells are left out. ${LOSS_BIAS} `
        + `Climate Risk Commons simulates the yearly loss for each climate year with the same random draws, province by province. Across the country the book loses ${a.loss_cost_pct.toFixed(1)}% of its value in an average year in the ${a.year} climate and ${z.loss_cost_pct.toFixed(1)}% in ${z.year}. `
        + `The change is the result; the level is not a loss estimate: every building gets the one depth of its cell, with no dikes. ${close}.`;
    }
    return `Each hexagon is one cell exactly as CRC Open stores this variable: ${int(v.cell_count)} cells whose centre is inside a province. Climate pathway ${esc(C.scenario)} only; periods every ${C.step_years} years of the ${v.periods_in_release} the release holds. `
      + (v.label ? `CRC Open describes the variable as: “${esc(v.label)}” ` : "") + `Regional screening, not a forecast for a place. ${close}.`;
  }
  const fControls = (key) => {
    const v = fvar(key), k = fIndex(v), D = fDec(v), base = FWD.C.return_period, only = D && !fBase(v) ? ` (once in ${base} years only)` : "", off = only ? " disabled" : "";
    return `${D ? `<label class="ds-op">Flood once in <select data-act="frp" aria-label="Return period of ${esc(F_NAMES[key])}">${D.return_periods.map((t) => `<option value="${t}"${t === fRp(v) ? " selected" : ""}>${t}</option>`).join("")}</select> years</label>` : ""}
      <label class="ds-op">Period <input type="range" min="0" max="${v.periods.length - 1}" step="1" value="${k}" data-act="fy" data-key="${key}" aria-label="Climate period of ${esc(F_NAMES[key])}"></label>
      <label class="ds-op">Colour by <select data-act="fmode" aria-label="Colour the cells of ${esc(F_NAMES[key])} by"><option value="level"${fmodeOf(v) === "level" ? " selected" : ""}>level</option><option value="change"${fmodeOf(v) === "change" ? " selected" : ""}${off}>change since ${esc(v.periods[0].label)}${only}</option>${v.cells.shift ? `<option value="shift"${fmodeOf(v) === "shift" ? " selected" : ""}${off}>how often today's 1 in ${base} returns${only}</option>` : ""}${D ? `<option value="spread"${fmodeOf(v) === "spread" ? " selected" : ""}>where ${D.footprint_m} m or deeper spreads</option>` : ""}</select></label>`;
  };
  function fTip(key, i) {
    const v = fvar(key), k = fIndex(v), now = v.cells.values[i][k], first = v.cells.values[i][0];
    if (fDec(v) && (!fBase(v) || fmodeOf(v) === "spread")) { // by class: the decade file holds classes, not depths
      const w = fmodeOf(v) === "spread" ? fSpread(v, i, k) : null, m = FWD.DEC.footprint_m, P = v.periods;
      return `<b>${esc(fClassText(v, fClass(v, i, k)))}</b> ${fwhatHtml(v)}, ${esc(P[k].label)}${k ? `<br>${esc(P[0].label)}: ${esc(fClassText(v, fClass(v, i, 0)))}` : ""}`
        + (w === "both" ? `<br>${m} m or deeper in both` : w === "left" ? `<br>${m} m or deeper in an earlier climate` : typeof w === "number" ? `<br>first at ${m} m in ${esc(P[w].label)}` : "") + `<br>${esc(v.cells.ids[i])}`;
    }
    return `<b>${now == null ? "no value" : fnum(now, v)}</b> ${fwhatHtml(v)}, ${esc(v.periods[k].label)}${now != null && first != null && k ? `<br>${fdiff(now - first, v)} since ${esc(v.periods[0].label)}` : ""}${v.cells.shift && k && v.cells.shift[i][k] ? `<br>the level of ${esc(v.periods[0].label)} returns ${esc(fshiftText(v.cells.shift[i][k], v))}` : ""}<br>${esc(v.cells.ids[i])}`;
  }
  // a small chart of how often the first period's level returns, by period, on a log axis: pts[j] = { y, lo, hi } or
  // null; lo and hi draw a band. The first period's return period is the dashed line every series starts from
  function fShiftChart(v, pts, name) {
    const W = 340, H = 168, L = 40, R = 62, T = 12, B = 24, lo = v.shift_low, hi = v.shift_high, rp = FWD.C.return_period, n = v.periods.length;
    const x = (j) => L + ((W - L - R) * j) / (n - 1), y = (t) => T + ((H - T - B) * (Math.log(hi) - Math.log(Math.min(hi, Math.max(lo, t))))) / (Math.log(hi) - Math.log(lo));
    const has = pts.map((p, j) => (p && p.y ? j : -1)).filter((j) => j >= 0);
    if (has.length < 2) return "";
    const f = (z) => z.toFixed(1), end = has[has.length - 1];
    const runs = []; let run = [];
    for (let j = 0; j < n; j++) { if (pts[j] && pts[j].y) run.push(j); else if (run.length) { runs.push(run); run = []; } }
    if (run.length) runs.push(run);
    const band = has.every((j) => pts[j].lo && pts[j].hi) ? `<polygon class="band" points="${[...has.map((j) => `${f(x(j))},${f(y(pts[j].hi))}`), ...[...has].reverse().map((j) => `${f(x(j))},${f(y(pts[j].lo))}`)].join(" ")}"/>` : "";
    const ticks = [2, 5, 10, 20, 50, 100, 200, 500].filter((t) => t >= lo && t <= hi);
    return `<figure class="fchart" data-chart="${esc(name)}"><svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(upper(fwhat(v, rp)))}: how often the level that comes once in ${rp} years in ${esc(v.periods[0].label)} returns, by period; ${esc(fshiftText(pts[end].y, v))} in ${esc(v.periods[end].label)}">
      ${ticks.map((t) => `<line class="${t === rp ? "ref" : "grid"}" x1="${L}" x2="${W - R}" y1="${f(y(t))}" y2="${f(y(t))}"/><text class="tick" x="${L - 5}" y="${f(y(t) + 3.5)}" text-anchor="end">${t}</text>`).join("")}
      <text class="tick" x="${W - R + 5}" y="${f(y(rp) - 4)}">as in ${esc(String(v.periods[0].start))}</text>
      ${band}${runs.map((r) => `<polyline class="line" points="${r.map((j) => `${f(x(j))},${f(y(pts[j].y))}`).join(" ")}"/>`).join("")}
      ${has.map((j) => `<circle class="dot" cx="${f(x(j))}" cy="${f(y(pts[j].y))}" r="${j === end ? 3.5 : 2.5}"><title>${esc(v.periods[j].label)}: ${esc(fshiftText(pts[j].y, v))}${pts[j].lo ? ` (5th to 95th percentile of the cells: ${pts[j].lo} to ${pts[j].hi})` : ""}</title></circle>`).join("")}
      <text class="end" x="${f(x(end) + 7)}" y="${f(y(pts[end].y) + 4)}">1 in ${pts[end].y <= lo ? `${lo} or less` : pts[end].y >= hi ? `${hi}+` : pts[end].y}</text>
      <text class="tick" x="${L}" y="${H - 6}">${esc(v.periods[0].label)}</text><text class="tick" x="${W - R}" y="${H - 6}" text-anchor="end">${esc(v.periods[n - 1].label)}</text>
    </svg></figure>`;
  }
  // one cell's depth class for every return period (rows) and climate (columns) of the decade file; the box is the
  // return period and the climate the map shows
  function fGrid(v, i, k) {
    const D = fDec(v), tok = (c) => (c === "-" ? "--nodata" : c === "0" ? "" : F_LEVEL[Number(c) - 1]);
    return `<h3>River flood depth by return period and climate</h3><p class="fchart-cap">This cell's depth class; the box is what the map shows.</p>
      <div class="tscroll"><table class="fgrid" data-here="fc-grid"><thead><tr><th scope="col">Once in</th>${D.periods.map((q) => `<th scope="col">${esc(q.label)}</th>`).join("")}</tr></thead><tbody>${D.return_periods.map((rp) => `<tr><th scope="row">${rp} years</th>${D.periods.map((q, j) => { const c = fClass(v, i, j, rp), t = tok(c);
        return `<td${rp === fRp(v) && j === k ? ' class="at"' : ""}${t ? ` style="--sw:var(${t})"` : ""} title="Once in ${rp} years, ${esc(q.label)}: ${esc(fClassText(v, c))}"><span class="vh">${esc(fClassText(v, c))}</span></td>`; }).join("")}</tr>`).join("")}</tbody></table></div>
      <ul class="fgrid-key">${F_LEVEL.map((t, c) => `<li>${sw(t)}<span>${esc(fClassText(v, String(c + 1)))}</span></li>`).join("")}<li><span class="sw none"></span><span>no flood</span></li></ul>`;
  }
  // the Here tab: the CRC Open cell of each variable that holds the clicked point, with every period
  function fHere(lng, lat) {
    if (!FWD) return `<h3>Future climate</h3><p class="muted" data-here="fc-off">Switch on a Future climate dataset in the catalogue to read CRC Open's cells here.</p>`;
    const parts = []; let pick = null;
    for (const [key, id] of Object.entries(FKEYS)) {
      const v = FWD.vars.get(id); if (!v) continue;
      const i = fCellAt(v, lng, lat); if (i < 0) continue;
      if (!pick || state.on.has(key)) pick = pick && !state.on.has(key) ? pick : v.geom[i];
      const vals = v.cells.values[i], k = fIndex(v);
      const graph = v.cells.shift ? fShiftChart(v, v.cells.shift[i].map((y) => (y ? { y } : null)), key) : "";
      parts.push(`<h3>${fwhatHtml(v, FWD.C.return_period, true)}</h3><p class="muted" data-here="${key}">Cell ${esc(v.cells.ids[i])} · H3 resolution ${v.resolution} · about ${farea(v)} km²</p>`
        + (graph ? `<p class="fchart-cap">Years between returns of the level that comes once in ${FWD.C.return_period} years in ${esc(v.periods[0].label)}, in this cell (log scale; lower is more often).</p>${graph}` : "")
        + htable(["Climate of", esc(v.unit === "%" ? "% of value" : v.unit), `Since ${esc(v.periods[0].label)}`, ...(v.cells.shift ? [`The level of ${esc(v.periods[0].label)} returns`] : [])], v.periods.map((p, j) => [esc(p.label), vals[j] == null ? "no value" : fnum(vals[j], v).replace(/ [a-z]+$|%$/, ""), j && vals[j] != null && vals[0] != null ? fdiff(vals[j] - vals[0], v).replace(/ [a-z]+$/, "") : "",
          ...(v.cells.shift ? [esc(fshiftText(v.cells.shift[i][j], v))] : [])]), { mark: (j) => j === k })
        + (fDec(v) ? fGrid(v, i, k) : ""));
    }
    if (map && map.getSource("fc-pick")) map.getSource("fc-pick").setData(pick ? { type: "Feature", properties: {}, geometry: pick } : { type: "FeatureCollection", features: [] });
    const prov = provinceAt(lng, lat), pl = FWD.LOSS && prov && FWD.LOSS.provinces.find((x) => x.name === prov);
    if (pl) { const a = pl.years[0], z = pl.years[pl.years.length - 1];
      parts.push(`<p data-here="fc-prov">In ${esc(prov)}, the placeholder book ${P_BOOK} of ${int(pl.buildings)} buildings loses <b>${a.loss_cost_pct.toFixed(1)}%</b> of its value in an average year in the ${a.year} climate and <b>${z.loss_cost_pct.toFixed(1)}%</b> in ${z.year}${a.return_period_loss_pct ? `; once in 100 years, ${a.return_period_loss_pct["100"].toFixed(1)}% and ${z.return_period_loss_pct["100"].toFixed(1)}%` : ` (run in ${pl.pieces} pieces, so no once-in-100-years figure)`}.</p>`); }
    return `<h2 class="here-fc">Future climate (CRC Open, ${esc(FWD.C.scenario)}, trial)</h2>` + (parts.length ? parts.join("") : `<p class="muted" data-here="fc-none">No CRC Open cell here.</p>`);
  }

  // ---------- the catalogue ----------
  const gridKey = (breaks, tokens, unit) => tokens.map((t, i) => [sw(t), i === 0 ? `under ${int(breaks[0])} ${unit}` : i === tokens.length - 1 ? `${int(breaks[i - 1])} ${unit} and over` : `${int(breaks[i - 1])} to ${int(breaks[i])} ${unit}`]);
  const classKey = (classes) => classes.map((c) => [sw(c.token), esc(c.label)]);
  const OSM = { short: "OpenStreetMap, via OpenMapTiles and OpenFreeMap", licence: "ODbL (OpenStreetMap contributors); OpenMapTiles", note: "Drawn from the background map's own vector tiles; restyled or hidden by the page." };
  const GROUPS = [["hazard", "Hazard"], ["sea", "Sea flood (screening)"], ["future", "Future climate (trial)"], ["exposure", "Exposure"], ["obs", "Observations"], ["ref", "Reference"]];
  // the sea's legend: the country map has the four placeholder classes, the Beira maps add a fifth (over 5 m)
  const seaKey = (all) => (all ? C.legend.classes : C.legend.classes.slice(0, C.depth_classes.labels.length)).map((c, i) => [sw(c.token), `${esc(all ? c.label : C.depth_classes.labels[i])} ${P}`]);
  const seaAbout = (id, extra) => { const s2 = csrc(id); return `${extra}${s2.cite ? ` Cite: ${esc(s2.cite)}.` : ""}${s2.url ? ` ${ext(s2.url, "Publisher's files")}` : ""} ${esc(C.depth_classes.note)}`; };
  const DS = [
    { key: "depth", group: "hazard", name: "Flood depth", rp: true, src: "jrc-flood-maps", res: "about 1 km (deepest 90 m pixel in each square); 90 m in the Chókwè box", key_: () => classKey(DEPTH.classes), about: () => esc(DEPTH.source_note || "") },
    { key: "water", group: "hazard", name: "Permanent water", src: "jrc-flood-maps", res: "about 1 km; 90 m in the Chókwè box", key_: () => classKey(WATER.classes), about: () => "The publisher's permanent-water mask. Land figures leave it out." },
    { key: "extent", group: "hazard", name: "Flood extent", rp: true, src: "jrc-flood-maps", res: layer("extent").title, key_: () => [[sw("--c0"), "Land the flood reaches"]], about: () => "The same map as flood depth, in one colour." },
    { key: "chokwe90", group: "hazard", name: `${CHOKWE}, 90 m`, src: "jrc-flood-maps", res: layer("depth-chokwe").title, key_: () => [[`<span class="sw edge ink"></span>`, "Edge of the 90 m box"]], about: () => "Inside the box, flood depth and permanent water show every 90 m pixel; outside it, about 1 km squares." },
    { key: "population", group: "exposure", name: "People per km²", src: "ghsl-pop", res: layer("population").title, key_: () => classKey(POP.classes), about: () => "" },
    { key: "grid-people", group: "exposure", name: "People on flooded land, 20 km grid", rp: true, src: "crc-lab-story", res: `squares about ${S.people.cell_km} km across`, need: () => GRID,
      key_: () => gridKey(GRID.people, ["--people-0", "--people-1", "--people-2", "--people-3", "--people-4"], "people"),
      about: () => `Squares with fewer than ${int(S.people.min_people)} people on flooded land are not in the files and are left blank. Classes: fifths of the squares at ${L.default_period} years, computed by the page. Click a square to see every period.` },
    { key: "grid-crop", group: "exposure", name: `Cropland on flooded land, 20 km grid (${CROP.period} years)`, src: "crc-lab-story", res: `squares about ${S.people.cell_km} km across`, need: () => GRID,
      key_: () => gridKey(GRID.crop, ["--crop-0", "--crop-1", "--crop-2", "--crop-3"], "ha"),
      about: () => `Squares with less than ${int(CROP.min_ha)} ha are not in the file: ${int(CROP.dropped_ha)} ha in ${int(CROP.dropped_cells)} squares. Classes: quarters of the squares, computed by the page.` },
    { key: "rice", group: "exposure", name: `Rice screen (${CROP.period} years)`, src: "crc-lab-story", res: layer("rice-screen-country").title, key_: () => classKey(layer("rice-screen-country").legend.classes), about: () => esc(R.what) },
    { key: "rice90", group: "exposure", name: `Rice screen at ${CHOKWE}, 90 m`, src: "crc-lab-story", res: layer("rice-screen-chokwe").title, key_: () => classKey(layer("rice-screen-chokwe").legend.classes), about: () => esc(layer("rice-screen-chokwe").legend.title) },
    { key: "provfill", group: "exposure", name: `Provinces by people on flooded land (${PV.period} years)`, src: "crc-lab-story", res: "provinces (COD-AB)", key_: () => PV.tokens.map((t, i) => [sw(t), esc(PV.labels[i])]), about: () => esc(PV.note) },
    { key: "closeups", group: "exposure", name: `Place close-ups, 90 m (${HP} years)`, src: "crc-lab-story", res: "90 m inside each place's window",
      key_: () => [...classKey(H.legend.people), ...classKey(H.legend.depth), [sw(H.legend.water.token), "Permanent water"]], about: () => "People on flooded land over flood depth, every 90 m pixel. Switch flood depth off to see the close-ups alone." },
    { key: "satellite", group: "obs", name: `Satellite check (map ${SAT.period} years)`, src: "copernicus-ems", res: "pixels of the published map, scored against the outline", key_: () => SAT.image.legend.map((x) => [sw(x.token), esc(x.label)]), about: () => `${esc(SAT.service)}, product ${esc(SAT.product)}.` },
    { key: "observed", group: "obs", name: E26 ? `Observed water, ${day(E26.date)}` : "Observed water", src: "copernicus-ems", res: layer("observed-2026").title, key_: () => [[sw("--obs", "obs"), "Water seen by the satellite"]], about: () => (E26 ? `${esc(E26.sensors.join(", "))}; ${esc(E26.source)}.` : "") },
    { key: "coverage", group: "obs", name: "Edge of the satellite image", src: "copernicus-ems", res: layer("coverage-2026").title, key_: () => [[`<span class="sw edge"></span>`, "Water beyond it was not imaged"]], about: () => "" },
    { key: "provlines", group: "ref", name: "Province outlines", src: "cod-ab-moz", res: "simplified", key_: () => [[`<span class="sw line"></span>`, "Province outline"]], about: () => "" },
    { key: "provnames", group: "ref", name: "Province names", src: "cod-ab-moz", res: "", key_: () => [], about: () => "" },
    { key: "rings", group: "ref", name: "Places circled", src: "crc-lab-story", res: "", key_: () => [[`<span class="sw ring"></span>`, `The ${HOT.length} places and ${esc(CHOKWE)}`]], about: () => esc(H.rule) },
    { key: "osm-rivers", group: "ref", name: "Rivers and streams, emphasised", src: "osm", res: "vector tiles", key_: () => [[`<span class="sw line river"></span>`, "River or stream"]], about: () => OSM.note },
    { key: "osm-roads", group: "ref", name: "Roads and railways", src: "osm", res: "vector tiles", key_: () => [], about: () => OSM.note },
    { key: "osm-places", group: "ref", name: "Towns and place names", src: "osm", res: "vector tiles", key_: () => [], about: () => OSM.note },
    { key: "osm-buildings", group: "ref", name: "Buildings (close zoom)", src: "osm", res: "vector tiles", key_: () => [], about: () => OSM.note },
    ...(C ? [
      { key: "sea", group: "sea", name: "Sea flood depth, whole coast", sea: true, src: "wri-aqueduct-floods-coastal", res: "about 1 km (30 arc seconds); drawn as dots below zoom 8, where the squares are thinner than a screen pixel",
        key_: () => seaKey(false), about: () => seaAbout("wri-aqueduct-floods-coastal", `${esc(C.disclaimer)} `) },
      ...BEIRA_DS.map(([key, id]) => ({ key, group: "sea", name: `Sea flood depth at Beira, ${mapTitle(id)} (${C.beira.return_period} years)`, beira: true,
        src: id.startsWith("aqueduct") ? "wri-aqueduct-floods-coastal" : "deltares-global-flood-maps", res: `${mapTitle(id).split(", ").slice(1).join(", ")}, inside the Beira box only`,
        key_: () => [...seaKey(true), [`<span class="sw edge ink"></span>`, "Edge of the Beira box"]],
        about: () => seaAbout(id.startsWith("aqueduct") ? "wri-aqueduct-floods-coastal" : "deltares-global-flood-maps", `${km(BEIRA[id].wet_land_km2)} km² of wet land in the box; ${pct1(BEIRA[id].share_over_5m)} of it deeper than 5 m, a depth not plausible for a storm surge. `) })),
    ] : []),
    ...Object.keys(FKEYS).map((key) => ({ key, group: "future", fy: true, get rp() { const v = fvar(key); return !!(v && fDec(v)); }, src: "crc-open", name: F_NAMES[key], need: () => !FWD || fvar(key), key_: () => fKey(key), about: () => fAbout(key),
      get res() { const v = fvar(key); return v ? `H3 resolution ${v.resolution}, cells of about ${farea(v)} km²` : ""; } })),
  ];
  const DSK = new Map(DS.map((d) => [d.key, d]));
  // headings in Title Case (design.js), the catalogue's groups once
  const titled = (text) => { const e = document.createElement("span"); e.textContent = text; MozDesign.titleCase(e); return e.textContent; };
  const TITLES = new Map(GROUPS.map(([, t]) => [t, titled(t)]));
  const CRC_OPEN = () => ({ title: FWD ? `CRC Open, release ${FWD.C.crc_open.release}` : "CRC Open (Climate Risk Commons)", provider: "RiskThinking", licence: FWD ? `${FWD.C.crc_open.licence} (non-commercial), attribution ${FWD.C.crc_open.attribution}` : "CC BY-NC 4.0 (non-commercial)",
    caveats: ["Draft, forward trial: one climate pathway from one source.", "One value per cell: regional screening."] });
  const srcOf = (d) => (d.src === "crc-open" ? CRC_OPEN() : d.src === "osm" ? { title: OSM.short, provider: "OpenStreetMap contributors", licence: OSM.licence, caveats: [] }
    : d.group === "sea" ? { ...csrc(d.src), caveats: C.limits } : sources.get(d.src));
  // the extra lines of a sea row: its period (own list) or why nothing is drawn; a Beira row's "Zoom to Beira"
  const seaRowExtra = (d) => {
    if (d.sea) {
      const r = seaRp();
      return `<label class="ds-op">Sea map once in <select data-act="sea-rp" aria-label="Return period of the sea map">
          <option value=""${state.seaRp == null ? " selected" : ""}>${esc(`as the toolbar (${state.rp})`)}</option>${SEA_RPS.map((t) => `<option value="${t}"${state.seaRp === t ? " selected" : ""}>${t}</option>`).join("")}</select> years</label>
        ${r == null ? `<p class="ds-none" data-fig="sea-none">No sea map for once in ${state.rp} years, so nothing is drawn. The sea maps are for ${esc(list(SEA_RPS.map(String)))} years: pick one above.</p>` : ""}`;
    }
    return d.beira ? `<p class="ds-op"><button type="button" class="btn-s" data-act="zoom-beira">Zoom to Beira</button></p>` : "";
  };
  const opOf = (k) => (state.op[k] ?? 100) / 100;
  const openAbout = new Set();
  function catalogue() {
    const q = $("cat-filter").value.trim().toLowerCase();
    $("cat-body").innerHTML = GROUPS.map(([g, title]) => {
      const rows = DS.filter((d) => d.group === g && (!d.need || d.need()) && (!q || `${d.name} ${srcOf(d).title}`.toLowerCase().includes(q)));
      if (!rows.length) return "";
      return `<section class="cat-group"><h3>${esc(TITLES.get(title))}</h3><ul>${rows.map((d) => {
        const on = state.on.has(d.key), s = srcOf(d), k = d.key_();
        return `<li class="ds${on ? " on" : ""}" data-key="${d.key}">
          <div class="ds-row"><label><input type="checkbox" data-act="toggle" data-key="${d.key}"${on ? " checked" : ""}><span class="ds-name">${esc(d.name)}</span>${d.rp ? `<span class="ds-rp" title="Changes with the return period">${state.rp}y</span>` : ""}${d.sea ? `<span class="ds-rp sea" title="The sea map's return period">${seaRp() == null ? "none" : `${seaRp()}y`}</span>` : ""}${d.fy && on && fvar(d.key) ? `<span class="ds-rp" data-fy="${d.key}" title="Changes with the climate period">${esc(fvar(d.key).periods[fIndex(fvar(d.key))].label)}</span>` : ""}</label>
          <button type="button" class="ds-info" data-act="about" data-key="${d.key}" aria-expanded="${openAbout.has(d.key)}" aria-label="About ${esc(d.name)}">i</button></div>
          ${on && d.group === "sea" ? seaRowExtra(d) : ""}
          ${on && k.length ? `<ul class="ds-key">${k.map(([s2, label]) => `<li>${s2}<span>${label}</span></li>`).join("")}</ul>` : ""}
          ${on && !d.key.startsWith("osm-") && d.key !== "provnames" ? `<label class="ds-op">Opacity <input type="range" min="0" max="100" step="5" value="${Math.round(opOf(d.key) * 100)}" data-act="opacity" data-key="${d.key}" aria-label="Opacity of ${esc(d.name)}"></label>` : ""}
          ${on && d.fy && fvar(d.key) ? fControls(d.key) : ""}
          ${openAbout.has(d.key) ? `<div class="ds-about"><p><b>${esc(s.title)}</b>, ${esc(s.provider)}.</p>${d.res ? `<p>Resolution: ${esc(d.res)}.</p>` : ""}
            ${s.added ? `<p>Data added ${esc(day(s.added))}${s.updated && s.updated !== s.added ? `, updated ${esc(day(s.updated))}` : ""}.</p>` : ""}<p>Licence: ${esc(s.licence)}.</p>
            ${d.about() ? `<p>${d.about()}</p>` : ""}${(s.caveats || []).length ? `<ul>${s.caveats.map((c) => `<li>${esc(c)}</li>`).join("")}</ul>` : ""}</div>` : ""}
        </li>`;
      }).join("")}</ul></section>`;
    }).join("") || `<p class="muted">No dataset matches.</p>`;
  }
  $("cat-filter").addEventListener("input", catalogue);
  $("cat-body").addEventListener("click", (e) => { if (e.target.closest('[data-act="ftab"]')) setTab("future"); });
  $("cat-body").addEventListener("change", (e) => {
    const t = e.target, k = t.dataset.key;
    if (t.dataset.act === "toggle") { if (t.checked) state.on.add(k); else state.on.delete(k); if (t.checked && FKEYS[k]) loadForward(); update(); }
    if (t.dataset.act === "sea-rp") { state.seaRp = t.value === "" ? null : Number(t.value); update(); }
    if (t.dataset.act === "fy") update();
    if (t.dataset.act === "fmode") { state.fmode = F_MODES.includes(t.value) ? t.value : "level"; update(); }
    if (t.dataset.act === "frp") setRp(Number(t.value));
  });
  $("cat-body").addEventListener("input", (e) => {
    const t = e.target;
    if (t.dataset.act === "opacity") { state.op[t.dataset.key] = Number(t.value); paint(); saveHash(); }
    // while the period slider moves, only the map and the labels change; the catalogue is drawn again when it is released
    if (t.dataset.act === "fy") { const v = fvar(t.dataset.key); state.fy = v.periods[Number(t.value)].start; paint(); status(); saveHash();
      for (const el of document.querySelectorAll("[data-fy]")) { const w = fvar(el.dataset.fy); if (w) el.textContent = w.periods[fIndex(w)].label; } }
  });
  $("cat-body").addEventListener("click", (e) => {
    if (e.target.closest("[data-act=zoom-beira]")) { flyBox(C.beira.box); return; }
    const b = e.target.closest("[data-act=about]"); if (!b) return;
    const k = b.dataset.key; if (openAbout.has(k)) openAbout.delete(k); else openAbout.add(k);
    catalogue(); $("cat-body").querySelector(`[data-act=about][data-key="${k}"]`)?.focus();
  });

  // ---------- the toolbar ----------
  function toolbar() {
    $("rp-seg").innerHTML = PERIODS.map((rp) => `<button type="button" data-rp="${rp}"${rp <= state.rp ? ' class="on"' : ""} aria-pressed="${state.rp === rp}" aria-label="Once in ${rp} years">${rp}</button>`).join("");
    $("rp-down").disabled = state.rp === PERIODS[0]; $("rp-up").disabled = state.rp === PERIODS.at(-1);
  }
  $("rp-seg").onclick = (e) => { const b = e.target.closest("button"); if (b) setRp(Number(b.dataset.rp)); };
  $("rp-seg").onkeydown = (e) => { const d = { ArrowRight: 1, ArrowLeft: -1 }[e.key]; if (!d) return; e.preventDefault(); step(d); $("rp-seg").querySelector("[aria-pressed=true]").focus(); };
  const step = (d) => setRp(PERIODS[Math.max(0, Math.min(PERIODS.length - 1, PERIODS.indexOf(state.rp) + d))]);
  $("rp-down").onclick = () => step(-1); $("rp-up").onclick = () => step(1);
  function setRp(rp) { if (!PERIODS.includes(rp)) return; state.rp = rp; update(); }
  $("goto").innerHTML = `<option value="">Go to a place…</option><optgroup label="Views"><option value="view:country">${esc(L.views.country.title)}</option><option value="view:chokwe">${esc(CHOKWE)} (90 m)</option>${C ? `<option value="view:beira">Beira (sea flood)</option>` : ""}</optgroup>`
    + `<optgroup label="Places">${HOT.map((p) => `<option value="hot:${p.rank}">${p.rank} · ${esc(p.name)}</option>`).join("")}</optgroup>`
    + `<optgroup label="Provinces">${[...M.provinces.names].sort((a, b) => a.localeCompare(b)).map((n) => `<option value="prov:${esc(n)}">${esc(n)}</option>`).join("")}</optgroup>`;
  $("goto").onchange = (e) => { const [kind, v] = e.target.value.split(/:(.*)/); e.target.value = ""; if (kind === "view") flyBox(v === "beira" ? C.beira.box : L.views[v].bounds); else if (kind === "hot") pickPlace(v); else if (kind === "prov") pickProvince(v, true); };
  const BASES = [["relief", "Blue relief"], ["streets", "Streets"], ["satellite", "Sentinel-2 satellite, 2016"], ["plain", "Plain"]];
  const baseLabel = (t) => `Basemap: ${t}`;
  $("basemap").innerHTML = BASES.map(([v, t]) => `<option value="${v}">${esc(baseLabel(t))}</option>`).join("");
  $("basemap").onchange = (e) => { state.base = e.target.value; basemap(); saveHash(); status(); };
  $("reset-view").onclick = () => flyBox(L.views.country.bounds);
  $("share").onclick = async () => { saveHash(); try { await navigator.clipboard.writeText(location.href); $("share").textContent = "Link copied"; } catch { $("share").textContent = "Link in the address bar"; } setTimeout(() => ($("share").textContent = "Copy link"), 2000); };
  const side = (which, open) => { document.body.classList.toggle(`${which}-open`, open); $(which === "cat" ? "toggle-cat" : "toggle-insp").setAttribute("aria-expanded", String(open));
    if (open && narrow()) side(which === "cat" ? "insp" : "cat", false); setTimeout(() => map && map.resize(), 220); };
  $("toggle-cat").onclick = () => side("cat", !document.body.classList.contains("cat-open"));
  // a drawer's own Close, and Escape, close it where the sides lie over the map
  for (const b of document.querySelectorAll("[data-close]")) b.onclick = () => { side(b.dataset.close, false); $(b.dataset.close === "cat" ? "toggle-cat" : "toggle-insp").focus(); };
  document.addEventListener("keydown", (e) => { if (e.key !== "Escape" || !narrow()) return; for (const w of ["cat", "insp"]) if (document.body.classList.contains(`${w}-open`)) side(w, false); });
  $("toggle-insp").onclick = () => side("insp", !document.body.classList.contains("insp-open"));

  // ---------- the inspector ----------
  const TABS = [["summary", "Summary"], ["here", "Here"], ["provinces", "Provinces"], ["places", "Places"], ["check", "Check"], ...(C ? [["coast", "Coast"]] : []), ["future", "Future"], ["tables", "Tables"], ["method", "Method"]];
  $("tabs").innerHTML = TABS.map(([id, t]) => `<button type="button" role="tab" id="tab-${id}" data-tab="${id}" aria-selected="false">${t}</button>`).join("");
  $("tabs").onclick = (e) => { const b = e.target.closest("[data-tab]"); if (b) setTab(b.dataset.tab); };
  $("tabs").onkeydown = (e) => { const d = { ArrowRight: 1, ArrowLeft: -1 }[e.key]; if (!d) return; const i = TABS.findIndex(([id]) => id === state.tab); setTab(TABS[(i + d + TABS.length) % TABS.length][0]); $(`tab-${state.tab}`).focus(); };
  function setTab(t) { state.tab = t; inspector(); saveHash(); if (narrow()) side("insp", true); }

  const tiles = (rows) => `<ul class="tiles">${rows.map(([n, k, attr = ""]) => `<li><span class="n"${attr}>${n}</span><span class="k">${k}</span></li>`).join("")}</ul>`;
  const htable = (head, rows, o = {}) => `<div class="tscroll"><table class="dt"><thead><tr>${head.map((h, i) => `<th scope="col"${o.sort ? ` data-sort="${i}"` : ""}>${h}</th>`).join("")}</tr></thead><tbody>`
    + rows.map((r, i) => `<tr${o.mark && o.mark(i) ? ' class="on"' : ""}${o.rowAttr ? o.rowAttr(i) : ""}><th scope="row">${r[0]}</th>${r.slice(1).map((c) => `<td>${c}</td>`).join("")}</tr>`).join("") + `</tbody></table></div>`;
  // small bar chart across the periods; a bar sets the period
  const mini = (title, value, fig) => {
    const vals = PERIODS.map(value), max = Math.max(...vals);
    return `<figure class="mini"><figcaption>${title}</figcaption><div class="mini-bars" role="group" aria-label="${esc(title)}">${PERIODS.map((rp, i) => `<button type="button" data-act="rp" data-rp="${rp}" aria-pressed="${state.rp === rp}" title="Once in ${rp} years: ${int(vals[i])}">`
      + `<span class="bar" style="height:${Math.max(2, Math.round((vals[i] / max) * 100))}%"></span><span class="t">${rp}</span></button>`).join("")}</div>`
      + `<p class="mini-v"${fig ? ` data-fig="${fig}"` : ""}>${int(value(state.rp))}</p></figure>`;
  };

  // every table of the data files, for the Tables tab and CSV
  function tables() {
    const T = [];
    const ex = M.exposure.items.filter((x) => x.values);
    T.push({ id: "periods", title: "Return periods: land, water, people and cropland", head: ["Once in … years", "Land under water, km²", "With permanent water, km²", "Permanent water given a depth, km²", "Squares of about 1 km with water", "Wet 90 m pixels", `Land under water in the ${CHOKWE} box, km²`, ...ex.map((x) => `${x.label} on flooded land`)],
      rows: PERIODS.map((rp) => [rp, per(rp).land_km2, per(rp).area_km2, per(rp).area_in_permanent_water_km2, per(rp).wet_cells_1km, per(rp).wet_pixels, per(rp).chokwe_land_km2, ...ex.map((x) => x.values[String(rp)])]),
      note: `${M.exposure.items.filter((x) => !x.values).map((x) => `${x.label}: ${x.note || x.status}`).join(" ")}` });
    T.push({ id: "provinces", title: `Provinces: people on flooded land, once in ${PV.period} years`, head: ["Province", "People on flooded land"], rows: [...PV.ranked.map((r) => [r.name, r.people]), ["Mozambique", PV.national]], note: PV.note });
    T.push({ id: "places", title: `Places: people and cropland on flooded land, once in ${HP} years`, head: ["Place", "Rank", "District", "Province", "People on flooded land", "Cropland, ha", "West", "South", "East", "North"],
      rows: [...HOT.map((p) => [p.name, p.rank, p.district, p.province, p.people, p.cropland_ha, ...p.cell.bounds]), [H.chokwe.name, "", "", "", H.chokwe.people, H.chokwe.cropland_ha, ...H.chokwe.bounds]], note: H.rule });
    if (GRID) {
      const cs = [...GRID.cells.values()].sort((a, b) => a.row - b.row || a.col - b.col);
      T.push({ id: "grid", title: `People and cropland on flooded land by ${S.people.cell_km} km square`, head: ["Square", "Row", "Column", ...PERIODS.map((rp) => `People, ${rp} years`), `Cropland ha, ${CROP.period} years`, "West", "South", "East", "North"],
        rows: cs.map((c) => [c.id, c.row, c.col, ...PERIODS.map((rp) => c[`p${rp}`] ?? ""), c.ha ?? "", ...cellBox(c.row, c.col).map((v) => Number(v.toFixed(4)))]),
        note: `Empty: under ${int(S.people.min_people)} people or ${int(CROP.min_ha)} ha, not in the files.` });
    }
    const s = SAT.scores, iv = SAT.intervals;
    T.push({ id: "check", title: `Satellite check: map once in ${SAT.period} years against ${day(SAT.acquired)}`, head: ["Score", "Value", "95% low", "95% high"],
      rows: [...Object.keys(s).map((k) => [k, s[k], iv[k]?.low ?? "", iv[k]?.high ?? ""]), ["csi of the terrain-only guess", SAT.terrain_fill.csi, SAT.terrain_fill.interval.low, SAT.terrain_fill.interval.high],
        ["csi difference, map less terrain-only guess", SAT.paired_csi_difference.value, SAT.paired_csi_difference.interval.low, SAT.paired_csi_difference.interval.high]] });
    T.push({ id: "events", title: `Floods at ${CHOKWE}`, head: ["Flood", "State", "Date", "Observed water, km²", "Share of the box imaged", "Source"],
      rows: EV.map((e) => [`${e.month} ${e.year}`, e.note || e.state, e.date || "", e.observed_km2 ?? "", e.share_of_box ?? "", e.source || ""]) });
    if (RC) T.push({ id: "rice", title: `Rice screen checked against FAO's rice map at ${CHOKWE}`, head: ["Figure", "Value"],
      rows: Object.entries(RC).filter(([, v]) => typeof v === "number").map(([k, v]) => [words(k), v]), note: RC.how });
    if (C) {
      const SR = C.sea_vs_river_rp100, CAT = ["sea_only", "both", "river_only"], cols = ["area_km2", "people", "buildings", "cropland_ha"];
      T.push({ id: "coast-periods", title: "Sea flood (screening): land, people, buildings and cropland by return period", head: ["Once in … years", "Land, km²", "People", "Buildings", "Cropland, ha"],
        rows: C.national.map((r) => [r.return_period, ...cols.map((k) => r[k])]), note: C.disclaimer });
      T.push({ id: "coast-provinces", title: "Sea flood (screening): provinces by return period", head: ["Province", "Once in … years", "Land, km²", "People", "Buildings", "Cropland, ha"],
        rows: C.provinces.flatMap((p) => SEA_RPS.map((t) => [p.province, t, ...cols.map((k) => p.by_period[String(t)][k])])) });
      T.push({ id: "coast-sea-river", title: "Sea against river, once in 100 years: land, people, buildings and cropland by what floods them", head: ["Where", "Flooded by", "Land, km²", "People", "Buildings", "Cropland, ha"],
        rows: [...CAT.map((c) => ["Mozambique", SR.categories[c], ...cols.map((k) => SR.national[c][k])]), ...SR.provinces.flatMap((p) => CAT.map((c) => [p.province, SR.categories[c], ...cols.map((k) => p[c][k])]))], note: SR.how });
      T.push({ id: "coast-beira", title: `Beira: three sea flood maps, once in ${C.beira.return_period} years`, head: ["Map", "Wet land, km²", "Share over 5 m", "Median depth, m", "90th percentile, m", "99th percentile, m", "Deepest, m", ...C.legend.classes.map((c) => `${c.label}, km²`)],
        rows: C.beira.maps.map((m) => [mapTitle(m.id), m.wet_land_km2, m.share_over_5m, m.depth_m.median, m.depth_m.p90, m.depth_m.p99, m.depth_m.max, ...C.legend.classes.map((c) => m.km2_by_class[c.label])]), note: C.beira.how });
      T.push({ id: "coast-csi", title: "Beira: agreement of the sea maps, pair by pair (critical success index)", head: ["First map", "Second map", "Agreement (CSI)", "Both, km²", "First only, km²", "Second only, km²"],
        rows: C.beira.csi.map((x) => [mapTitle(x.pair[0]), mapTitle(x.pair[1]), x.csi, x.both_km2, x.first_only_km2, x.second_only_km2]) });
    }
    T.push({ id: "versions", title: "Versions", head: ["What", "Version"], rows: Object.entries(M.versions) });
    T.push({ id: "parameters", title: "Parameters of the generator", head: ["Parameter", "Value"], rows: Object.entries(M.parameters).map(([k, v]) => [k, Array.isArray(v) ? v.join(" ") : v]) });
    T.push({ id: "how", title: "How each figure was computed", head: ["Figure", "How"], rows: Object.entries(M.computed.how) });
    T.push({ id: "record", title: `Read from record ${M.record.id.toUpperCase()}`, head: ["Name", "Path", "Value"], rows: M.from_record.map((x) => [x.name, x.path, x.value]) });
    T.push({ id: "checks", title: "Checks at build: people on flooded land", head: ["Once in … years", "Here", "Record"], rows: Object.entries(S.checks.people_in_water).map(([k, v]) => [k, v.here, v.record]) });
    T.push({ id: "sources", title: "Sources", head: ["Id", "Title", "Provider", "Licence", "Added", "Updated"], rows: L.sources.map((x) => [x.id, x.title, x.provider, x.licence, x.added || "", x.updated || ""]) });
    T.push({ id: "files", title: "Data files", head: ["File", "Bytes"], rows: Object.entries(M.bytes) });
    return T;
  }
  const TABLES = tables();
  const cellText = (v) => (typeof v === "number" ? (Number.isInteger(v) ? int(v) : String(v)) : esc(v));
  const csv = (id) => { const t = TABLES.find((x) => x.id === id); const q = (v) => (/[",\n]/.test(String(v)) ? `"${String(v).replace(/"/g, '""')}"` : String(v)); return [t.head, ...t.rows].map((r) => r.map(q).join(",")).join("\n") + "\n"; };
  const csvLink = (id) => `<a class="btn-s" download="mozambique-${id}.csv" href="data:text/csv;charset=utf-8,${encodeURIComponent(csv(id))}" data-csv="${id}">Download CSV</a> <button type="button" class="btn-s" data-act="copy" data-csv="${id}">Copy CSV</button>`;

  const SEC = {
    summary() {
      const p = per(state.rp), cmp = areaSaid(p.land_km2), ppl = item("people"), bld = item("buildings"), crop = item("cropland");
      return `<h2>Once in ${state.rp} years</h2><p class="muted">A flood with a 1 in ${state.rp} chance of being reached or exceeded in any year. Click a bar to change the period.</p>
        ${tiles([[int(p.land_km2), "km² of land under water", ` data-fig="land"`], [int(peopleAt(state.rp).total), "people on flooded land", ` data-fig="people"`],
          ...(bld ? [[int(bld.values[String(state.rp)]), "buildings on flooded land"]] : []), ...(crop ? [[int(crop.values[String(state.rp)]), "ha of cropland on flooded land", ` data-fig="crop"`]] : []),
          [int(p.chokwe_land_km2), `km² of land under water in the ${esc(CHOKWE)} box`], [int(p.wet_cells_1km), "squares of about 1 km with water"]])}
        ${cmp ? `<p data-fig="compare" data-area="${esc(cmp.id)}">The land under water is about ${esc(cmp.say)} (${ext(cmp.url, esc(cmp.source))}).</p>` : ""}
        <div class="minis">${mini("Land under water, km²", (rp) => per(rp).land_km2)}${mini("People on flooded land", (rp) => ppl.values[String(rp)])}
          ${bld ? mini("Buildings on flooded land", (rp) => bld.values[String(rp)]) : ""}${crop ? mini("Cropland on flooded land, ha", (rp) => crop.values[String(rp)]) : ""}</div>
        <p class="muted">Bars start at zero. ${M.exposure.items.filter((x) => !x.values).map((x) => `${esc(x.label)}: ${esc(x.note || x.status)}`).join(" ")}</p>
        <h3>Across the country</h3>
        ${tiles([[int(S.population.total), `people in Mozambique (${esc(sources.get("ghsl-pop").short)}, modelled)`], [int(R.total_ha), `ha in the rice screen (${CROP.period} years)`],
          [int(p.area_in_permanent_water_km2), "km² of permanent water also given a depth"], [int(GRID ? GRID.cells.size : 0), `${S.people.cell_km} km squares in the grid files`]])}
        <details class="more"><summary>Limits of these counts</summary><ul class="bul">${[...(M.exposure.caveats || []), `Publisher's spurious-depth areas: ${M.exposure.spurious_depth_mask}.`, `Clipped to ${S.clipped_to}.`].map((l) => `<li>${esc(l)}</li>`).join("")}</ul>
          <p class="muted">From stage ${esc(M.exposure.stage)}: ${ext(M.exposure.report, "how the counts were made")}</p></details>
        <p>${csvLink("periods")}</p>`;
    },
    here() {
      if (!state.at) return `<h2>Here</h2><p class="muted">Click the map to inspect a point: the flood depth there for every return period, the ${S.people.cell_km} km square with its people and cropland on flooded land, the province and the place.</p>`;
      return `<h2>Here</h2><div id="here-body"><p class="muted">Reading the maps…</p></div>`;
    },
    provinces() {
      const k = state.sort.key, d = state.sort.dir;
      const rows = [...PV.ranked].sort((a, b) => (k === "name" ? a.name.localeCompare(b.name) : a.people - b.people) * d);
      const max = PV.ranked[0].people;
      return `<h2>Provinces</h2><p class="muted">People on land that floods once in ${PV.period} years. Click a province to outline it and fly there; click a heading to sort.</p>
        <div class="tscroll"><table class="dt prov"><thead><tr><th scope="col"><button type="button" class="sort" data-act="sort" data-key="name">Province${k === "name" ? (d > 0 ? " ▲" : " ▼") : ""}</button></th>
          <th scope="col"><button type="button" class="sort" data-act="sort" data-key="people">People on flooded land${k === "people" ? (d > 0 ? " ▲" : " ▼") : ""}</button></th></tr></thead><tbody>
          ${rows.map((r) => `<tr class="${state.province === r.name ? "on" : ""}"><th scope="row"><button type="button" class="linkish" data-act="prov" data-name="${esc(r.name)}" aria-pressed="${state.province === r.name}">${sw(PV.tokens[r.class])} ${esc(r.name)}</button></th>
            <td><span class="hb"><span style="width:${Math.max(1, Math.round((100 * r.people) / max))}%"></span></span>${int(r.people)}</td></tr>`).join("")}
          <tr><th scope="row">Mozambique</th><td data-fig="national">${int(PV.national)}</td></tr></tbody></table></div>
        <p class="muted">${esc(list(PV.top.names))} hold ${int(PV.top.people)} of the ${int(PV.national)} (${pct(PV.top.share)}). ${esc(PV.note)}</p>
        <p>${csvLink("provinces")}</p>`;
    },
    places() {
      const rows = [...HOT.map((p) => ({ k: String(p.rank), rank: p.rank, name: p.name, people: p.people, ha: p.cropland_ha })), { k: "chokwe", rank: "·", name: H.chokwe.name, people: H.chokwe.people, ha: H.chokwe.cropland_ha }];
      return `<h2>Places</h2><p class="muted">Squares about ${H.parameters.cell_km} km across with the most people on land that floods once in ${HP} years, one per ${esc(H.parameters.one_per)}; and ${esc(H.chokwe.name)}, ${esc(H.chokwe.why)}. Click one to fly there and show its 90 m close-up.</p>
        ${htable(["Place", "Rank", "People on flooded land", "Cropland, ha"], rows.map((r) => [`<button type="button" class="linkish" data-act="place" data-k="${r.k}">${esc(r.name)}</button>`, r.rank, `<span data-fig="hot-${r.k}">${int(r.people)}</span>`, int(r.ha)]))}
        <details class="more"><summary>How the places were picked</summary><p>${esc(H.rule)}</p>${htable(["Parameter", "Value"], Object.entries(H.parameters).map(([k, v]) => [esc(words(k)), esc(v)]))}</details>
        <p>${csvLink("places")}</p>`;
    },
    check() {
      const s = SAT.scores, iv = SAT.intervals, r = (x) => `${x.low.toFixed(2)}–${x.high.toFixed(2)}`, rp = (x) => `${pct(x.low)}–${pct(x.high)}`, acq = String(SAT.acquired);
      return `<h2>Satellite check at ${esc(CHOKWE)}</h2><p class="muted">The published map for a flood once in ${SAT.period} years, scored against the water a satellite saw on ${esc(day(acq))}, where it imaged the box. 1 is perfect agreement.</p>
        <p><button type="button" class="btn-s" data-act="show-check">Show the check on the map</button></p>
        ${tiles([[s.csi.toFixed(2), `agreement (critical success index); 95% range ${r(iv.csi)}`, ` data-fig="csi"`], [pct(s.hit_rate), `of the satellite's flood is on the map; ${rp(iv.hit_rate)}`],
          [pct(s.false_alarm_ratio), `of the map's flood was seen dry; ${rp(iv.false_alarm_ratio)}`], [s.bias.toFixed(2), `bias: map's flooded pixels over the satellite's; ${r(iv.bias)}`],
          [SAT.terrain_fill.csi.toFixed(2), `agreement of a terrain-only guess; ${r(SAT.terrain_fill.interval)}`], [`+${SAT.paired_csi_difference.value.toFixed(2)}`, `the map over that guess; ${r(SAT.paired_csi_difference.interval)}`]])}
        <p>The satellite saw <b>${int(SAT.observed_km2)} km²</b> of water; its image covers ${pct(SAT.share_of_box)} of the box. ${esc(SAT.sensors.join(", "))}, ${esc(day(acq))}, ${esc(acq.slice(11, 16))}.</p>
        <ul class="bul"><li>Agreement is the share of pixels flooded on both among those flooded on either.</li><li>Bias above 1: the map draws more water than the satellite saw.</li>
          <li>The ranges are 95% intervals. The image is used only to check the map, never to tune it.</li>${(sources.get("copernicus-ems").caveats || []).map((c) => `<li>${esc(c)}</li>`).join("")}</ul>
        <h3>Floods at ${esc(CHOKWE)}</h3>
        <ul class="bul">${[...EV].reverse().map((e) => `<li><b>${esc(e.month)} ${esc(e.year)}</b>: ${e.state === "shown" ? `outline shown${e.scored ? " and scored" : ""}` : esc(e.note || e.state)}</li>`).join("")}</ul>
        <p class="muted">${esc(SAT.service)}, product ${esc(SAT.product)}: ${ext(SAT.product_url, "the outline")} · ${ext(SAT.report, "the scoring report")} · ${ext(recordUrl(SAT.record.file), `record ${esc(SAT.record.id.toUpperCase())}`)}</p>
        <p>${csvLink("check")}</p>
        ${RC ? `<h3>Rice screen against FAO's rice map</h3>${tiles([[int(RC.fao_rice_ha), "ha of rice on FAO's map"], [int(RC.screen_ha), "ha the screen flags there"], [pct(RC.share_of_fao_rice_flagged), "of FAO's rice is flagged"], [pct(RC.share_of_screen_on_fao_rice), "of what is flagged is FAO's rice"]])}
          <p class="muted">Against the ${esc(RC.against)}, inside ${esc(RC.scheme)} (${int(RC.scheme_km2)} km²). ${esc(upper(RC.how))}. ${ext(RC.source_url, "FAO's map")}</p>
          <p class="muted"><span class="p" title="Placeholder: not a sourced value">[P]</span> The ${esc(R.depth_m)} m depth of the screen is a ${esc(R.depth_status)}.</p>` : ""}`;
    },
    coast() {
      const r = seaRp(), SR = C.sea_vs_river_rp100, CAT = ["sea_only", "both", "river_only"];
      const rowTable = (head, rows, o) => htable(head, rows, o);
      const provRows = r == null ? [] : [...C.provinces].filter((p) => p.by_period[String(r)].area_km2 > 0).sort((a, b) => b.by_period[String(r)].area_km2 - a.by_period[String(r)].area_km2);
      const A = BEIRA.aqueduct_1km, D90 = BEIRA.deltares_90m, pair = (a, b) => C.beira.csi.find((x) => x.pair[0] === a && x.pair[1] === b);
      const share = SR.national.both.area_km2 / (SR.national.both.area_km2 + SR.national.sea_only.area_km2);
      return `<h2>Sea flood (screening)</h2><p class="muted">${esc(C.disclaimer)} The sea's depth classes are placeholders ${P}.</p>
        <h3>By return period</h3>
        <p class="muted">Land the sea floods in Mozambique, and the people, buildings and cropland on it. Click a period to draw its sea map.</p>
        ${rowTable(["Once in … years", "Land, km²", "People", "Buildings", "Cropland, ha"], C.national.map((x) => [`<button type="button" class="linkish" data-act="sea-rp" data-rp="${x.return_period}" aria-pressed="${r === x.return_period}">${x.return_period}</button>`,
          `<span data-fig="coast-land-${x.return_period}">${km(x.area_km2)}</span>`, int(x.people), int(x.buildings), int(x.cropland_ha)]), { mark: (i) => C.national[i].return_period === r })}
        <p>${csvLink("coast-periods")}</p>
        <h3>Provinces${r == null ? "" : `, once in ${r} years`}</h3>
        ${r == null ? `<p class="muted" data-fig="coast-prov-none">No sea map for once in ${state.rp} years. The sea maps are for ${esc(list(SEA_RPS.map(String)))} years: pick one above or in the dataset's row.</p>`
          : `${rowTable(["Province", "Land, km²", "People", "Buildings", "Cropland, ha"], provRows.map((p) => { const v = p.by_period[String(r)]; return [esc(p.province), `<span data-fig="coast-prov-${esc(p.province)}">${km(v.area_km2)}</span>`, int(v.people), int(v.buildings), int(v.cropland_ha)]; }))}
          <p class="muted">Provinces with no sea-flooded land are left out of this list; the CSV has every province and period.</p>`}
        <p>${csvLink("coast-provinces")}</p>
        <h3>Sea against river, once in 100 years</h3>
        <p><b data-fig="coast-both-share">${pct(share)}</b> of the land the sea floods is also flooded by the rivers.</p>
        ${rowTable(["Flooded by", "Land, km²", "People", "Buildings", "Cropland, ha"], CAT.map((c) => [esc(upper(SR.categories[c])), `<span data-fig="coast-sr-${c}">${km(SR.national[c].area_km2)}</span>`, int(SR.national[c].people), int(SR.national[c].buildings), int(SR.national[c].cropland_ha)]))}
        <p class="muted">${esc(SR.how)}</p>
        <p>${csvLink("coast-sea-river")}</p>
        <h3>Beira: three published maps, once in ${C.beira.return_period} years</h3>
        <p>${esc(mapTitle(D90.id))} floods <b data-fig="coast-beira-d90">${km(D90.wet_land_km2)} km²</b> of land in the Beira box, against <b data-fig="coast-beira-aq">${km(A.wet_land_km2)} km²</b> on ${esc(mapTitle(A.id))}: <b data-fig="coast-beira-ratio">${(D90.wet_land_km2 / A.wet_land_km2).toFixed(1)}</b> times as much. Their agreement is <b data-fig="coast-csi">${pair(A.id, D90.id).csi.toFixed(2)}</b>, where 1 is perfect.</p>
        <p class="muted">Agreement (critical success index) is the land flooded on both maps as a share of the land flooded on either.</p>
        ${rowTable(["Map", "Wet land, km²", "Over 5 m", "Median, m", "99th pct, m", "Deepest, m", ""], C.beira.maps.map((m) => [esc(mapTitle(m.id)), km(m.wet_land_km2), pct1(m.share_over_5m), m.depth_m.median.toFixed(2), m.depth_m.p99.toFixed(2), m.depth_m.max.toFixed(2),
          `<button type="button" class="btn-s" data-act="show-beira" data-key="${BEIRA_DS.find(([, id]) => id === m.id)[0]}">Show</button>`]))}
        ${rowTable(["Pair", "Agreement", "Both, km²", "First only", "Second only"], C.beira.csi.map((x) => [`${esc(mapTitle(x.pair[0]))} / ${esc(mapTitle(x.pair[1]))}`, x.csi.toFixed(2), km(x.both_km2), km(x.first_only_km2), km(x.second_only_km2)]))}
        <p class="muted">${esc(C.beira.how)} ${esc(C.legend.note.split(". ").slice(1).join(". "))}</p>
        <p>${csvLink("coast-beira")} ${csvLink("coast-csi")}</p>
        <details class="more"><summary>Depth is not water level</summary><p>${esc(C.water_level_check.note)} ${esc(C.water_level_check.why)}</p>
          <p>Observed high-water marks near Beira after Idai: ${C.water_level_check.idai_marks_m_amsl.estuary.toFixed(1)} m in the estuary and ${C.water_level_check.idai_marks_m_amsl.open_coast.toFixed(1)} m on the open coast, above mean sea level (${esc(C.water_level_check.idai_marks_m_amsl.source.split(/,\s*via\s/)[0])}). Levels, not depths: not compared.</p></details>
        <h3>How it was computed</h3><ul class="bul">${C.how_computed.map((x) => `<li>${esc(x)}</li>`).join("")}</ul>
        <h3>Limits</h3><ul class="bul" data-fig="coast-limits">${C.limits.map((x) => `<li>${esc(x)}</li>`).join("")}</ul>
        <h3>Sources</h3><ul class="srcs">${C.sources.filter((x) => x.provider).map((x) => `<li><b>${esc(x.title)}</b>, ${esc(x.provider)}. Licence: ${esc(x.licence)}. ${esc(upper(x.use))}.${x.url ? ` ${ext(x.url, "Files")}` : ""}</li>`).join("")}</ul>
        <p class="muted">${ext(repoBase + C.report, `Report ${esc(C.stage)}`)} · ${ext(recordUrl(C.record), "record")}</p>`;
    },
    tables() {
      const t = TABLES.find((x) => x.id === state.table) || TABLES[0];
      return `<h2>Tables</h2><label class="field">Table <select data-act="table" aria-label="Table">${TABLES.map((x) => `<option value="${x.id}"${x.id === t.id ? " selected" : ""}>${esc(x.title)}</option>`).join("")}</select></label>
        <p>${csvLink(t.id)} <span class="muted">${t.rows.length} rows</span></p>
        <div class="tscroll tall"><table class="dt" data-table="${t.id}"><thead><tr>${t.head.map((h) => `<th scope="col">${esc(h)}</th>`).join("")}</tr></thead><tbody>
          ${t.rows.map((r) => `<tr><th scope="row">${cellText(r[0])}</th>${r.slice(1).map((c) => `<td>${cellText(c)}</td>`).join("")}</tr>`).join("")}</tbody></table></div>
        ${t.note ? `<p class="muted">${esc(t.note)}</p>` : ""}`;
    },
    method() {
      const files = Object.entries(M.bytes), mb = files.reduce((a, [, b]) => a + b, 0) / 1e6, created = M.from_record.find((x) => x.name === "record_created_at");
      return `<h2>Method and data</h2><p class="muted">Every figure here is read from the study's records by the page generator; none is typed by hand.</p>
        ${tiles([[esc(day(M.built_at)), "built", ` data-fig="built"`], [`${esc(M.seconds)} s`, "to build"], [`${mb.toFixed(1)} MB`, `in ${files.length} files`], [int(M.crc.matched_pixels), "pixels matched by crc-sdk"]])}
        <h3>Built with Climate Risk Commons</h3>
        <p>crc-sdk ${esc(M.crc.sdk_version)} reads the ${esc(JRC.short)} with this call (<code>${esc(M.crc.file)}</code>, <code>${esc(M.crc.function)}</code>, lines ${esc(M.crc.lines.join("–"))}):</p>
        <pre class="code"><code>${esc(M.crc.call)}</code></pre>
        <p>Checked on ${esc(day(M.crc.checked_on))}: the ${int(M.crc.matched_pixels)} pixels it returned in the test box (${esc(M.crc.box.join(", "))}) were compared with ${esc(M.crc.compared_with)}. Reading the whole country through the call is slow, so the images, areas and charts are drawn from the same published files by that reader. ${ext("https://github.com/RiskThinking/crc-sdk", "crc-sdk on GitHub")}</p>
        <h3>Versions</h3>${htable(["What", "Version"], Object.entries(M.versions).map(([k, v]) => [esc(k), esc(v)]))}
        <h3>How each figure was computed</h3>${htable(["Figure", "How"], Object.entries(M.computed.how).map(([k, v]) => [`<code>${esc(k)}</code>`, esc(v)]))}
        <details class="more"><summary>Parameters, the record and the checks at build</summary>
          ${htable(["Parameter", "Value"], Object.entries(M.parameters).map(([k, v]) => [esc(words(k)), esc(Array.isArray(v) ? v.join(", ") : v)]))}
          ${htable(["Read from record " + esc(M.record.id.toUpperCase()), "Value"], M.from_record.map((x) => [`<code>${esc(x.name)}</code>`, cellText(x.value)]))}
          <p class="muted">Reference: <code>${esc(M.reference.name)}</code> = ${int(M.reference.value)}, ${esc(M.reference.how)}. ${esc(S.checks.rice_screen_ha.note)}.</p></details>
        <h3>Sources</h3>
        <ul class="srcs">${L.sources.map((s) => `<li><b>${esc(s.title)}</b>, ${esc(s.provider)}. Licence: ${esc(s.licence)}. Data added ${esc(day(s.added))}${s.updated !== s.added ? `, updated ${esc(day(s.updated))}` : ""}.${s.status === "draft" ? ` <span class="badge">Draft</span>` : ""}${(s.caveats || []).length ? `<ul class="bul">${s.caveats.map((c) => `<li>${esc(c)}</li>`).join("")}</ul>` : ""}</li>`).join("")}
          <li><b>${esc(OSM.short)}</b>: background map, rivers, roads, places, buildings. ${esc(OSM.licence)}.</li>
          <li><b>Sentinel-2 cloudless 2016</b>, EOX IT Services GmbH: the satellite basemap. CC BY 4.0.</li>
          <li><b>Mapzen Terrain Tiles</b> (AWS open data): the heights of the blue relief basemap, a background from which no figure is read. ${ext("https://github.com/tilezen/joerd/blob/master/docs/attribution.md", "Attribution")}</li></ul>
        <h3>Limits</h3><ul class="bul" data-fig="limits">${M.limitations.map((l) => `<li>${esc(l)}</li>`).join("")}</ul>
        <p data-fig="method-loss-bias">Future climate, loss on the placeholder book ${P_BOOK}: ${LOSS_BIAS}</p>
        <h3>Records and reports</h3>
        <ul class="bul"><li>${ext(M.how_computed, "How computed")}: the flood maps, record ${esc(M.record.id.toUpperCase())} of ${esc(day(created ? created.value : M.built_at))} (${ext(recordUrl(M.record.file), "record")})</li>
          <li>${ext(M.exposure.report, "People and cropland")}: record ${esc(M.exposure.record.id.toUpperCase())} (${ext(recordUrl(M.exposure.record.file), "record")})</li>
          <li>${ext(SAT.report, "The satellite check")}: record ${esc(SAT.record.id.toUpperCase())} (${ext(recordUrl(SAT.record.file), "record")})</li>
          <li>${ext(M.generator, "The page generator")} · <a href="../../flood/tests/">Test gallery</a> · <a href="../story/">The story</a></li></ul>
        <p class="credit" data-fig="credit">Design: <a href="https://sandy.tayts.com" target="_blank" rel="noopener">Sandy Tayts</a>.</p>`;
    },
  };
  // the Future tab: the forward trial's figures for the country (its files load when the tab or a dataset is first opened)
  SEC.future = () => {
    if (!FWD) { loadForward(); return `<h2>Future climate (trial)</h2><p class="muted" data-fig="future-wait">${FWD_ERR ? `Could not be loaded (${esc(FWD_ERR)}).` : "Loading CRC Open's cells…"}</p>`; }
    const Cf = FWD.C, Lz = FWD.LOSS, CK = FWD.CHOKWE, rp = Cf.return_period, p1 = (x) => `${x.toFixed(1)}%`;
    const keyOf = (id) => Object.keys(FKEYS).find((k) => FKEYS[k] === id);
    const vs = [...FWD.vars.values()].filter((v) => v.shift_summary), rain = FWD.vars.get("crc:rx1day"), river = FWD.vars.get("crc:rflood");
    const last = (v) => v.periods[v.periods.length - 1].label;
    const show = (v, mode, text) => `<button type="button" class="linkish" data-act="fshow" data-key="${keyOf(v.id)}" data-mode="${mode}">${esc(text)}</button>`;
    const shiftRow = (v) => { const q = v.shift_summary; return [`${esc(v.title)}<br>${show(v, "shift", "Show on the map")}`, `${esc(v.periods[0].label)} → ${esc(last(v))}`, int(q.cells_with_a_shift),
      q.median == null ? "–" : `<b>${q.median <= v.shift_low ? `${v.shift_low} or less` : q.median}</b>`, q.p5 == null ? "–" : `${q.p5 <= v.shift_low ? `${v.shift_low} or less` : q.p5} to ${q.p95}`, int(q.cells_more_often), int(q.cells_less_often), int(q.cells_dry_today), int(q.cells_without_a_value)]; };
    const a = Lz && Lz.country[0], z = Lz && Lz.country[Lz.country.length - 1];
    return `<h2>Future climate (trial)</h2>
      <p class="muted">One source, one pathway: CRC Open release <code>${esc(Cf.crc_open.release)}</code> (${esc(Cf.crc_open.attribution)}, ${esc(Cf.crc_open.licence)}, non-commercial), ${esc(Cf.scenario)}, read through crc-sdk ${esc(Cf.versions["crc-sdk"])}. Draft. Each figure is for the source's own cells; the datasets are under “Future climate (trial)” in the catalogue.</p>
      ${tiles([...(rain ? [[`1 in ${rain.shift_summary.median}`, `years: how often today's 1 in ${rp} wettest day returns in ${esc(last(rain))} (median cell)`, ` data-fig="future-rain-shift"`]] : []),
        ...(river ? [[`1 in ${river.shift_summary.median}`, `years: the same for river flood depth in ${esc(last(river))} (median of the cells with a flood today)`, ` data-fig="future-river-shift"`]] : []),
        ...(Lz ? [[`${p1(a.loss_cost_pct)} → ${p1(z.loss_cost_pct)}`, `of value lost in an average year, placeholder book ${P_BOOK}, ${a.year} → ${z.year}`, ` data-fig="future-loss"`]] : [])])}
      <h3>How often today's 1 in ${rp} returns</h3>
      <p>“Today” is the first period the source holds (it has no historical baseline). For each cell, the level that comes once in ${rp} years in that period is looked up on the curve of the last period: the return period it has there is the figure. Below ${rp}, the level comes more often.</p>
      ${htable(["Quantity", "Periods", "Cells", "Median, years", "5th to 95th percentile", "Cells more often", "Cells less often", "No flood today", "No value"], vs.map(shiftRow))}
      <div class="fcharts" data-fig="future-shift-charts">${vs.filter((v) => v.shift_by_period).map((v) => { const g = fShiftChart(v, v.shift_by_period.map((q) => (q.median ? { y: q.median, lo: q.p5, hi: q.p95 } : null)), keyOf(v.id)); return g ? `<div><h4>${esc(v.title)}</h4>${g}</div>` : ""; }).join("")}</div>
      <p class="muted">The graphs: years between returns of today's 1 in ${rp} level, by period, on a log scale; lower is more often. Line: the median cell; band: the 5th to 95th percentile of the cells; dashed: once in ${rp} years, as today. On the map: switch a Future climate dataset on, choose “how often today's 1 in ${rp} returns” under Colour by and move Period; click a cell and open Here for that cell's graph.</p>
      <p class="muted">Read from each curve at a set of return periods between ${vs[0].shift_low} and ${vs[0].shift_high} years and interpolated; nothing is fitted or extrapolated, so a figure cannot fall below ${vs[0].shift_low} or rise above ${vs[0].shift_high}. A cell with no flood today has no level to follow.</p>
      ${FWD.DEC && river ? `<h3>River flood by return period and decade</h3>
      <p>For each return period and climate, the area of the source's cells where the river flood is ${FWD.DEC.footprint_m} m or deeper [P], in km². On the map: switch “${esc(F_NAMES["fc-rflood"])}” on, pick the return period in the toolbar or in its row, and move Period; “where ${FWD.DEC.footprint_m} m or deeper spreads” under Colour by marks the cells by the climate in which they first reach that depth. Click a cell and open Here for its depth class at every return period and climate.</p>
      ${htable(["Once in … years", ...river.periods.map((q) => esc(q.label)), "Cells that join", "Cells that leave", ""], FWD.DEC.rows.map((r) => [String(r.return_period), ...r.km2_deep.map(int), int(r.joined), int(r.left_by_last),
        `<button type="button" class="linkish nw" data-act="fshow" data-key="fc-rflood" data-mode="spread" data-rp="${r.return_period}" aria-label="Show once in ${r.return_period} years on the map">Show</button>`]), { mark: (j) => FWD.DEC.rows[j].return_period === fRp(river) })}
      <p class="muted" data-fig="future-decades">Join: under ${FWD.DEC.footprint_m} m in ${esc(river.periods[0].label)} and at ${FWD.DEC.footprint_m} m or deeper in a later climate. Leave: at ${FWD.DEC.footprint_m} m or deeper in ${esc(river.periods[0].label)} and under it in ${esc(last(river))}. A cell is about ${farea(river)} km² and holds one depth, so this is regional screening, not an outline of a flood.</p>` : ""}
      ${Lz ? `<h3>Loss on a placeholder book</h3>
      <p>One identical residential building [P] at the centre of each of ${int(Lz.book.buildings)} river flood cells, each insured for ${esc(Lz.book.currency)} ${int(Lz.book.value_each)}; ${int(Lz.book.cells_left_out)} cells could not be run. The level is not a loss estimate; the change between climates is the result. ${show(FWD.vars.get("loss"), "change", "Show the change on the map")}</p>
      <p data-fig="future-loss-bias">${LOSS_BIAS}</p>
      ${htable(["Climate of", "Average year, share of value", `Since ${a.year}, points`], Lz.country.map((r, i) => [String(r.year), p1(r.loss_cost_pct), i ? fdiff(r.change_pct_points, { digits: 1, unit: "%" }).replace(" points", "") : ""]))}
      ${htable(["Province", "Buildings", String(a.year), String(z.year), "Change, points", `Once in ${rp} years, ${a.year} → ${z.year}`], [...Lz.provinces].sort((x, y) => y.years[y.years.length - 1].change_pct_points - x.years[x.years.length - 1].change_pct_points).map((p) => { const f = p.years[0], l = p.years[p.years.length - 1];
        return [esc(p.name), int(p.buildings), p1(f.loss_cost_pct), p1(l.loss_cost_pct), fdiff(l.change_pct_points, { digits: 1, unit: "%" }).replace(" points", ""), f.return_period_loss_pct ? `${p1(f.return_period_loss_pct[String(rp)])} → ${p1(l.return_period_loss_pct[String(rp)])}` : `run in ${p.pieces} pieces`]; }))}
      ${CK ? `<p data-fig="future-chokwe">Round Chókwè (${int(CK.book.buildings)} buildings, run as one book): ${p1(CK.years[0].loss_cost_pct)} of value in an average year in ${CK.years[0].year} and ${p1(CK.years[CK.years.length - 1].loss_cost_pct)} in ${CK.years[CK.years.length - 1].year}; once in ${rp} years, ${p1(CK.years[0].return_period_loss_pct[String(rp)])} and ${p1(CK.years[CK.years.length - 1].return_period_loss_pct[String(rp)])}.
        Damage: ${esc(CK.damage.model)} (${esc(CK.damage.region)}, ${esc(CK.damage.asset_type)}); ${int(CK.simulation.trials)} simulated years for each climate, the same draws in each.</p>` : ""}
      <p class="muted">${esc(upper(Lz.run_by))}: ${Lz.pieces} runs. An average year's loss adds up over runs; a loss that comes once in ${rp} years does not, so it is given only where a province ran as one book.</p>` : ""}
      ${FWD.STORY ? `<h3>Limits</h3><ul class="bul" data-fig="future-limits">${FWD.STORY.limits.map((l) => `<li>${esc(l)}</li>`).join("")}</ul>` : ""}
      <p><a href="../story/#future">The chapter “The future” in the story</a></p>`;
  };
  function inspector() {
    for (const b of $("tabs").children) b.setAttribute("aria-selected", String(b.dataset.tab === state.tab));
    $("insp-body").innerHTML = SEC[state.tab]();
    $("insp-body").dataset.tab = state.tab;
    for (const h of $("insp-body").querySelectorAll("h2, h3")) MozDesign.titleCase(h);
    $("insp-body").scrollTop = 0;
    if (state.tab === "here" && state.at) here();
  }
  $("insp-body").addEventListener("click", async (e) => {
    const b = e.target.closest("[data-act]"); if (!b) return;
    const a = b.dataset.act;
    if (a === "rp") setRp(Number(b.dataset.rp));
    else if (a === "prov") pickProvince(b.dataset.name, true);
    else if (a === "sort") { const k = b.dataset.key; state.sort = { key: k, dir: state.sort.key === k ? -state.sort.dir : k === "name" ? 1 : -1 }; inspector(); }
    else if (a === "place") pickPlace(b.dataset.k);
    else if (a === "fshow") { const v = fvar(b.dataset.key); state.on.add(b.dataset.key); state.fmode = b.dataset.mode; if (v) state.fy = v.periods[v.periods.length - 1].start;
      if (b.dataset.rp) setRp(Number(b.dataset.rp)); else if (b.dataset.mode !== "spread" && v && !fBase(v)) setRp(FWD.C.return_period); else update(); }
    else if (a === "show-check") {
      // the check alone, over the background and the reference layers: everything that would cover it is switched off
      state.on = new Set([...[...state.on].filter((k) => DSK.get(k).group === "ref"), "water", "chokwe90", "satellite", "coverage"]);
      setRp(SAT.period); flyBox(L.views.chokwe.bounds);
    }
    else if (a === "sea-rp") { state.seaRp = Number(b.dataset.rp); state.on.add("sea"); update(); }
    else if (a === "show-beira") { state.on.add(b.dataset.key); update(); flyBox(C.beira.box); }
    else if (a === "copy") { try { await navigator.clipboard.writeText(csv(b.dataset.csv)); b.textContent = "Copied"; } catch { b.textContent = "Copy failed: use Download"; } setTimeout(() => (b.textContent = "Copy CSV"), 2000); }
  });
  $("insp-body").addEventListener("change", (e) => { if (e.target.dataset.act === "table") { state.table = e.target.value; inspector(); saveHash(); } });

  function pickProvince(name, fly) {
    state.province = state.province === name && !fly ? null : name;
    update();
    const b = provinceBox(name); if (fly && b) flyBox(b);
  }
  function pickPlace(k) {
    for (const x of ["closeups", "rings"]) state.on.add(x);
    setRp(HP);
    flyBox(k === "chokwe" ? H.chokwe.bounds : HOT.find((p) => String(p.rank) === String(k)).window);
  }

  // ---------- Here: what lies under a clicked point ----------
  const canvases = new Map(), prefixes = new Map();
  const loadCanvas = (url) => new Promise((res, rej) => { const img = new Image(); img.onload = () => { const c = document.createElement("canvas"); c.width = img.width; c.height = img.height;
    const ctx = c.getContext("2d", { willReadFrequently: true }); ctx.drawImage(img, 0, 0); res({ ctx, w: img.width, h: img.height }); }; img.onerror = rej; img.src = url; });
  async function pixel(l, file, lng, lat, dir = DATA) {
    const [w, s, e, n] = l.bounds; if (lng < w || lng > e || lat < s || lat > n) return null;
    if (!canvases.has(file)) canvases.set(file, loadCanvas(dir + file));
    const { ctx, w: W } = await canvases.get(file);
    if (!prefixes.has(l.id)) { const p = [0]; for (const r of l.grid.row_repeats) p.push(p.at(-1) + Number(r)); prefixes.set(l.id, p); }
    const g = l.grid, row = Math.min(g.rows - 1, Math.floor((n - lat) / g.row_deg)), x = Math.min(W - 1, Math.floor(((lng - w) / (e - w)) * W));
    return ctx.getImageData(x, prefixes.get(l.id)[row], 1, 1).data;
  }
  const hex = (h) => { const m = h.replace("#", ""); return [0, 2, 4].map((i) => parseInt(m.slice(i, i + 2), 16)); };
  const classOf = (px, classes) => { if (!px || px[3] === 0) return null; let best = null, bd = Infinity;
    for (const c of classes) { const [r, g, b] = hex(rootCss(c.token)); const d = (px[0] - r) ** 2 + (px[1] - g) ** 2 + (px[2] - b) ** 2; if (d < bd) { bd = d; best = c; } } return best; };
  function inspect(lng, lat) {
    state.at = [Number(lng.toFixed(4)), Number(lat.toFixed(4))];
    const c = cellOf(...state.at);
    if (map && map.getLayer("grid-pick")) map.setFilter("grid-pick", ["==", ["get", "id"], cellId(c.row, c.col)]);
    state.tab = "here"; inspector(); saveHash();
    if (narrow()) side("insp", true);
  }
  async function here() {
    const [lng, lat] = state.at, c = cellOf(lng, lat), id = cellId(c.row, c.col), cell = GRID && GRID.cells.get(id);
    const inBox = (b) => lng >= b[0] && lng <= b[2] && lat >= b[1] && lat <= b[3];
    const dc = layer("depth-country"), d90 = layer("depth-chokwe"), in90 = inBox(L.views.chokwe.bounds);
    const depthText = async (l, rp) => { const px = await pixel(l, l.files[String(rp)], lng, lat); const k = classOf(px, l.legend.classes); return k ? esc(k.label) : "dry"; };
    const waterAt = async (l) => !!classOf(await pixel(l, l.file, lng, lat), l.legend.classes);
    try {
      const inCountry = inBox(L.views.country.bounds);
      const water1 = inCountry && await waterAt(layer("water-country")), water90 = in90 && await waterAt(layer("water-chokwe"));
      const rows = inCountry ? await Promise.all(PERIODS.map(async (rp) => [rp, await depthText(dc, rp), ...(in90 ? [await depthText(d90, rp)] : [])])) : [];
      const pop = inCountry ? classOf(await pixel(layer("population"), layer("population").file, lng, lat), POP.classes) : null;
      const satL = { bounds: [SAT.image.coordinates[0][0], SAT.image.coordinates[2][1], SAT.image.coordinates[1][0], SAT.image.coordinates[0][1]] };
      const satPx = inBox(satL.bounds) ? await (async () => { const img = await (canvases.get(SAT.image.file) || (canvases.set(SAT.image.file, loadCanvas(DATA + SAT.image.file)), canvases.get(SAT.image.file)));
        const x = Math.min(img.w - 1, Math.floor(((lng - satL.bounds[0]) / (satL.bounds[2] - satL.bounds[0])) * img.w)), y = Math.min(img.h - 1, Math.floor(((satL.bounds[3] - lat) / (satL.bounds[3] - satL.bounds[1])) * img.h));
        return img.ctx.getImageData(x, y, 1, 1).data; })() : null;
      const sat = classOf(satPx, SAT.image.legend);
      // the sea: the class of the country map at the sea's period, and of the three Beira maps inside their box
      const seaAt = async (img) => { if (!img) return null; const l = { id: img.file, bounds: img.bounds, grid: img.grid }; const px = await pixel(l, img.file, lng, lat, COAST); return px ? classOf(px, C.legend.classes) : undefined; };
      const sr = C ? seaRp() : null;
      const seaHere = C ? { country: sr == null ? null : await seaAt(seaImg("country", "aqueduct_1km", sr)), beira: inBox(C.beira.box) ? await Promise.all(C.beira.maps.map(async (m) => [m.id, await seaAt(seaImg("beira", m.id, C.beira.return_period))])) : null } : null;
      const prov = provinceAt(lng, lat), pr = prov && PV.ranked.find((r) => r.name === prov), rank = pr ? PV.ranked.indexOf(pr) + 1 : null;
      const place = HOT.find((p) => inBox(p.window));
      const max = cell ? Math.max(...PERIODS.map((rp) => cell[`p${rp}`] || 0)) : 0;
      const body = `<p class="muted">${Math.abs(lat).toFixed(4)}° ${lat < 0 ? "S" : "N"}, ${lng.toFixed(4)}° E${in90 ? ` · inside the ${esc(CHOKWE)} box` : ""}</p>
        ${!inCountry ? `<p>Outside the area of the flood maps.</p>` : `
        <h3>Flood depth here</h3>
        <p class="muted">${water1 || water90 ? `Permanent water here (${esc(WATER.classes[0].label)}). ` : ""}The class of the published map at this point${in90 ? "" : "; each square is about 1 km and shows its deepest pixel"}.</p>
        ${htable(["Once in … years", "About 1 km square", ...(in90 ? ["90 m pixel"] : [])], rows.map((r) => r.map(String)), { mark: (i) => PERIODS[i] === state.rp })}
        ${pop ? `<p>People per km² here: <b>${esc(pop.label)}</b> (${esc(sources.get("ghsl-pop").short)}, modelled).</p>` : ""}
        ${sat ? `<p>Satellite check (map once in ${SAT.period} years): <b>${esc(sat.label)}</b>.</p>` : ""}
        <h3>The ${S.people.cell_km} km square ${esc(id)}</h3>
        ${cell ? `<div class="here-chart" role="img" aria-label="People on flooded land in this square for every return period">${PERIODS.map((rp) => { const v = cell[`p${rp}`]; return `<button type="button" data-act="rp" data-rp="${rp}" aria-pressed="${state.rp === rp}"><span class="lab">${rp}</span><span class="hb"><span style="width:${v ? Math.max(1, Math.round((100 * v) / max)) : 0}%"></span></span><span class="v" data-here="p${rp}">${v != null ? int(v) : "–"}</span></button>`; }).join("")}</div>
          <p class="muted">People on flooded land in the square, by return period in years. – : under ${int(S.people.min_people)}, not in the file.</p>
          <p>Cropland on flooded land (${CROP.period} years): <b data-here="ha">${cell.ha != null ? `${int(cell.ha)} ha` : `under ${int(CROP.min_ha)} ha (not in the file)`}</b></p>`
          : `<p class="muted" data-here="none">No figures for this square: under ${int(S.people.min_people)} people and ${int(CROP.min_ha)} ha of cropland on flooded land, or outside the country.</p>`}`}
        ${seaHere ? `<h3>Sea flood (screening)</h3>
          <p data-here="sea">${sr == null ? `No sea map for once in ${state.rp} years.` : `Sea map once in ${sr} years: <b>${seaHere.country ? `${esc(C.depth_classes.labels[seaHere.country.index - 1] || seaHere.country.label)} ${P}` : seaHere.country === null ? "dry" : "outside the map"}</b> (each square about 1 km).`}</p>
          ${seaHere.beira ? `<ul class="bul">${seaHere.beira.map(([id, k]) => `<li>${esc(mapTitle(id))}, ${C.beira.return_period} years: <b>${k ? `${esc(k.label)} ${P}` : "dry"}</b></li>`).join("")}</ul>` : ""}` : ""}
        ${prov ? `<h3>Province: ${esc(prov)}</h3><p><b data-here="prov">${int(pr.people)}</b> people on land that floods once in ${PV.period} years, ${rank} of ${PV.ranked.length} provinces. <button type="button" class="btn-s" data-act="prov" data-name="${esc(prov)}">Outline it</button></p>` : ""}
        ${place ? `<h3>Place ${place.rank} of ${HOT.length}: ${esc(place.name)}</h3><p>In its ${H.parameters.cell_km} km square: ${int(place.people)} people and ${int(place.cropland_ha)} ha of cropland on flooded land (${HP} years).</p>` : ""}
        ${in90 ? `<h3>${esc(H.chokwe.name)}</h3><p>${int(H.chokwe.people)} people and ${int(H.chokwe.cropland_ha)} ha of cropland on flooded land in the box (${HP} years); ${esc(H.chokwe.why)}.</p>` : ""}`;
      if (state.tab === "here" && $("here-body")) { $("here-body").innerHTML = body + fHere(lng, lat); for (const h of $("here-body").querySelectorAll("h2, h3")) MozDesign.titleCase(h); }
    } catch (err) {
      if ($("here-body")) $("here-body").innerHTML = `<p class="muted">The map images could not be read here (${esc(err.message || err)}).</p>`;
    }
  }

  // ---------- map ----------
  let map = null, BASE = [];
  const pad = () => (narrow() ? 24 : 40);
  const box = (b) => [[b[0], b[1]], [b[2], b[3]]];
  function flyBox(b) { if (!map) return; const cam = map.cameraForBounds(box(b), { padding: pad() }); if (!cam) return; if (reducedMotion.matches) map.jumpTo(cam); else map.flyTo({ ...cam, duration: FLY_MS, essential: false }); }
  const ring = (props, b) => {
    const cx = (b[0] + b[2]) / 2, cy = (b[1] + b[3]) / 2, k = Math.cos((cy * Math.PI) / 180), r = Math.hypot((b[2] - b[0]) * k, b[3] - b[1]) / 2;
    const line = [...Array(65).keys()].map((i) => { const a = (2 * Math.PI * i) / 64; return [cx + (r * Math.cos(a)) / k, cy + r * Math.sin(a)]; });
    return [{ type: "Feature", properties: props, geometry: { type: "LineString", coordinates: line } }, { type: "Feature", properties: { ...props, label: true }, geometry: { type: "Point", coordinates: [cx, cy + r] } }];
  };
  const imageUrl = (id) => { const l = layer(id); return DATA + (l.files ? l.files[String(state.rp)] : l.file); };
  const frameUrl = (id) => { const l = layer(id); return DATA + (l.frame_files ? l.frame_files[String(state.rp)] : l.frame_file); };
  const OPACITY = {}, KIND = {};
  const PROPS = { raster: ["raster-opacity"], fill: ["fill-opacity"], line: ["line-opacity"], icon: ["icon-opacity"], text: ["text-opacity"], circle: ["circle-opacity"] };
  // the sea's country map as dots below this zoom: at about 1 km its squares are thinner than a screen pixel at the
  // whole-country view and the image drops most of them; each wet square's centre and class are read from the same image
  const SEA_DOTS_UNTIL = 8;
  async function seaDots(img) {
    const { ctx, w: W, h: Hh } = await loadCanvas(COAST + img.file);
    const px = ctx.getImageData(0, 0, W, Hh).data, G = img.grid, [w, , , n] = img.bounds, features = [];
    for (let r = 0, y = 0; r < G.rows; y += Number(G.row_repeats[r]), r++) for (let x = 0; x < W; x++) {
      const at = (y * W + x) * 4; if (px[at + 3] === 0) continue;
      const k = classOf(px.subarray(at, at + 4), C.legend.classes);
      features.push({ type: "Feature", properties: { k: k ? k.index : 0 }, geometry: { type: "Point", coordinates: [w + (x + 0.5) * G.col_deg, n - (r + 0.5) * G.row_deg] } });
    }
    return { type: "FeatureCollection", features };
  }
  const seaDotsCache = new Map();
  let seaShown = null;
  async function showSea(rp) {
    if (!map || !map.getSource("sea-country") || rp == null || seaShown === rp) return;
    seaShown = rp;
    const img = seaImg("country", "aqueduct_1km", rp);
    IMG["sea-country"] = COAST + img.file;
    if (state.visible.includes("sea-country")) syncImage("sea-country");
    if (!seaDotsCache.has(rp)) seaDotsCache.set(rp, seaDots(img).catch(() => ({ type: "FeatureCollection", features: [] })));
    const fc = await seaDotsCache.get(rp);
    if (seaShown === rp) map.getSource("sea-country-dots").setData(fc);
  }
  // The image layers, in the design's colours (design.js): each holds the file it should show (IMG); a layer's file is
  // repainted and handed to the map when the layer is drawn, so the colours drawn are the key's. Until then it holds an
  // empty picture.
  const BLANK = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR4nGNgYGBgAAAABQABpfZFQAAAAABJRU5ErkJggg==";
  const IMG = {}, shownFile = {}, asked = {};
  function syncImage(id) {
    const file = IMG[id];
    if (!file || shownFile[id] === file || asked[id] === file) return;
    asked[id] = file;
    PT.repaint(file).then((url) => { if (IMG[id] !== file || !map.getSource(id)) return; map.getSource(id).updateImage({ url }); shownFile[id] = file; })
      .catch(() => { if (asked[id] === file) asked[id] = null; });
  }
  const addImage = (id, url, coordinates, opacity, before) => {
    IMG[id] = url;
    map.addSource(id, { type: "image", url: BLANK, coordinates });
    map.addLayer({ id, type: "raster", source: id, layout: { visibility: "none" }, paint: { "raster-resampling": "nearest", "raster-fade-duration": 0, "raster-opacity": 0 } }, before);
    OPACITY[id] = opacity; KIND[id] = "raster";
  };
  const managed = (id, kind, opacity) => { OPACITY[id] = opacity; KIND[id] = kind; };
  let ORIGINAL_RIVER = null, ORIGINAL_BASE = null;
  const RELIEF = ["relief-height", "relief-shade", "mask", "islands"];
  async function makeMap(view) {
    const link = document.createElement("link"); link.rel = "stylesheet"; link.href = LIB_CSS;
    const cssReady = new Promise((res) => { link.onload = res; link.onerror = res; setTimeout(res, 5000); });
    document.head.appendChild(link);
    let lib;
    try { lib = await import(LIB); } catch (e) { return false; }
    await cssReady;
    const maplibregl = lib.default || lib;
    const opts = view ? { center: [view[2], view[1]], zoom: view[0] } : { bounds: box(L.views.country.bounds), fitBoundsOptions: { padding: pad() } };
    map = new maplibregl.Map({ container: "map", style: STYLE, ...opts, dragRotate: false, pitchWithRotate: false, touchPitch: false,
      attributionControl: { compact: true, customAttribution: `Flood depth: JRC / Copernicus EMS global river flood maps ${M.versions.jrc_maps} · Population: GHSL · Cropland: ESA WorldCover · Boundaries: OCHA COD-AB · Satellite outline: Copernicus EMS (© European Union)${C ? ` · Sea flood: ${C.sources.filter((x) => x.provider && /aqueduct|deltares/.test(x.id)).map((x) => esc(x.provider)).join(", ")}` : ""}` } });
    map.touchZoomRotate.disableRotation();
    map.addControl(new maplibregl.NavigationControl({ showCompass: false }), "top-right");
    map.addControl(new maplibregl.ScaleControl({ maxWidth: 120, unit: "metric" }), "bottom-left");
    const ok = await new Promise((res) => { map.on("load", () => res(true)); map.on("error", () => {}); setTimeout(() => res(map.loaded()), 15000); });
    if (!ok) return false;
    document.querySelector(".maplibregl-ctrl-attrib.maplibregl-compact-show")?.classList.remove("maplibregl-compact-show");
    BASE = map.getStyle().layers.map((l) => ({ id: l.id, type: l.type, sl: l["source-layer"] || "" }));
    const firstAfterBg = BASE.find((l) => l.type !== "background");
    map.addSource("eox", { type: "raster", tiles: [EOX.tiles], tileSize: 256, maxzoom: 14, attribution: EOX.attribution });
    map.addLayer({ id: "eox", type: "raster", source: "eox", layout: { visibility: "none" } }, firstAfterBg && firstAfterBg.id);
    const wl = map.getLayer("waterway") ? "waterway" : null;
    if (wl) ORIGINAL_RIVER = { color: map.getPaintProperty(wl, "line-color"), width: map.getPaintProperty(wl, "line-width") };
    // the blue relief (the Story's atlas plate): the country in relief, its neighbours without light, a clean sea, names in
    // the design's colours. Built once, under the basemap's water; basemap() shows it or the basemap's own colours
    const paintOf = (id, prop) => (map.getLayer(id) ? map.getPaintProperty(id, prop) : undefined);
    ORIGINAL_BASE = { background: paintOf("background", "background-color"), water: paintOf("water", "fill-color"), boundary: paintOf("boundary_2", "line-color"),
      names: BASE.filter((l) => l.type === "symbol").map((l) => [l.id, paintOf(l.id, "text-color"), paintOf(l.id, "text-halo-color")]),
      roads: BASE.filter((l) => l.type === "line" && ["transportation", "aeroway"].includes(l.sl)).map((l) => [l.id, paintOf(l.id, "line-color")]) };
    const under = map.getLayer("water") ? "water" : firstAfterBg && firstAfterBg.id;
    if (PROV) {
      const holes = MozDesign.countryRings(PROV);
      map.addSource("mask", { type: "geojson", data: { type: "Feature", properties: {}, geometry: { type: "Polygon", coordinates: [[[-180, -85], [180, -85], [180, 85], [-180, 85], [-180, -85]], holes[0]] } } });
      map.addSource("islands", { type: "geojson", data: { type: "Feature", properties: {}, geometry: { type: "MultiPolygon", coordinates: holes.slice(1).map((r) => [r]) } } });
      map.addLayer({ id: "mask", type: "fill", source: "mask", layout: { visibility: "none" }, paint: { "fill-color": css("--neighbour"), "fill-antialias": false } }, under);
      map.addLayer({ id: "islands", type: "fill", source: "islands", layout: { visibility: "none" }, paint: { "fill-color": css("--land"), "fill-antialias": false } }, under);
    }
    MozDesign.addRelief(map, map.getLayer("mask") ? "mask" : under, css);
    for (const id of ["relief-height", "relief-shade"]) map.setLayoutProperty(id, "visibility", "none");
    const before = (map.getStyle().layers.find((l) => l.type === "symbol") || {}).id;
    BEFORE = before;
    for (const [id, frame] of [["depth-country"], ["water-country"], ["depth-frame", "depth-country"], ["water-frame", "water-country"], ["depth-chokwe"], ["water-chokwe"]]) {
      const l = layer(frame || id); addImage(id, frame ? frameUrl(frame) : imageUrl(id), l.coordinates, id.startsWith("depth") ? 0.9 : 0.85, before);
    }
    addImage("population", imageUrl("population"), layer("population").coordinates, 0.85, before);
    addImage("extent", imageUrl("extent"), layer("extent").coordinates, Math.max(0.6, layer("extent").opacity ?? S.extent.opacity), before);
    for (const id of ["rice-screen-country", "rice-screen-chokwe", "observed-2026"]) addImage(id, imageUrl(id), layer(id).coordinates, id === "observed-2026" ? 1 : 0.95, before);
    for (const p of HOT) addImage(`hotspot-${p.rank}`, imageUrl(`hotspot-${p.rank}`), layer(`hotspot-${p.rank}`).coordinates, 0.95, before);
    addImage("hotspot-chokwe", imageUrl("hotspot-chokwe"), layer("hotspot-chokwe").coordinates, 0.95, before);
    addImage("satellite", DATA + SAT.image.file, SAT.image.coordinates, 0.95, before);
    // the sea (coastal.json): the country map (image from zoom SEA_DOTS_UNTIL, dots below it) and the three Beira maps
    if (C) {
      const first = seaImg("country", "aqueduct_1km", seaRp() ?? C.beira.return_period);
      addImage("sea-country", COAST + first.file, first.coordinates, 0.95, before);
      map.setLayerZoomRange("sea-country", SEA_DOTS_UNTIL, 24);
      map.addSource("sea-country-dots", { type: "geojson", data: { type: "FeatureCollection", features: [] } });
      map.addLayer({ id: "sea-country-dots", type: "circle", source: "sea-country-dots", maxzoom: SEA_DOTS_UNTIL, layout: { visibility: "none" },
        paint: { "circle-color": ["match", ["get", "k"], ...C.legend.classes.flatMap((c) => [c.index, css(c.token)]), css(C.legend.classes[0].token)],
          "circle-radius": ["interpolate", ["linear"], ["zoom"], 4, 1.8, SEA_DOTS_UNTIL, 2.6], "circle-opacity": 0 } }, before);
      managed("sea-country-dots", "circle", 0.95);
      for (const [key, id] of BEIRA_DS) { const img = seaImg("beira", id, C.beira.return_period); addImage(key, COAST + img.file, img.coordinates, 0.95, before); }
      const bb = C.beira.box;
      map.addSource("beira-box", { type: "geojson", data: { type: "Feature", properties: {}, geometry: { type: "LineString", coordinates: [[bb[0], bb[1]], [bb[2], bb[1]], [bb[2], bb[3]], [bb[0], bb[3]], [bb[0], bb[1]]] } } });
      map.addLayer({ id: "beira-box", type: "line", source: "beira-box", layout: { visibility: "none" }, paint: { "line-color": css("--ink"), "line-width": 1.5, "line-dasharray": [3, 2], "line-opacity": 0 } });
      managed("beira-box", "line", 1);
    }
    // provinces
    if (PROV) {
      map.addSource("provinces", { type: "geojson", data: PROV });
      const fill = ["match", ["get", "name"]]; for (const r of PV.ranked) fill.push(r.name, css(PV.tokens[r.class])); fill.push("rgba(0,0,0,0)");
      map.addLayer({ id: "provinces-fill", type: "fill", source: "provinces", filter: ["==", ["get", "kind"], "outline"], layout: { visibility: "none" }, paint: { "fill-color": fill, "fill-opacity": 0 } }, before);
      managed("provinces-fill", "fill", 0.8);
      map.addLayer({ id: "provinces", type: "line", source: "provinces", filter: ["==", ["get", "kind"], "outline"], layout: { visibility: "none" }, paint: { "line-color": css("--name-province"), "line-width": 1, "line-opacity": 0 } });
      managed("provinces", "line", 0.7);
      map.addLayer({ id: "province-pick", type: "line", source: "provinces", filter: ["==", ["get", "name"], ""], layout: { visibility: "none" }, paint: { "line-color": css("--ink"), "line-width": 3, "line-opacity": 0 } });
      managed("province-pick", "line", 1);
      map.addLayer({ id: "province-names", type: "symbol", source: "provinces", filter: ["==", ["get", "kind"], "label"], layout: { visibility: "none", "text-field": ["get", "name"], "text-font": ["Noto Sans Bold"], "text-size": 12 },
        paint: { "text-color": css("--ink"), "text-halo-color": css("--halo"), "text-halo-width": 1.5, "text-opacity": 0 } });
      managed("province-names", "text", 1);
    }
    // the 20 km grids
    if (GRID) {
      map.addSource("grid", { type: "geojson", data: GRID.fc });
      map.addLayer({ id: "grid-people", type: "fill", source: "grid", layout: { visibility: "none" }, paint: { "fill-opacity": 0, "fill-outline-color": "rgba(255,255,255,0.6)" } }, before);
      managed("grid-people", "fill", 0.7);
      map.addLayer({ id: "grid-crop", type: "fill", source: "grid", filter: ["has", "ha"], layout: { visibility: "none" }, paint: { "fill-opacity": 0, "fill-outline-color": "rgba(255,255,255,0.6)",
        "fill-color": ["step", ["get", "ha"], css("--crop-0"), GRID.crop[0], css("--crop-1"), GRID.crop[1], css("--crop-2"), GRID.crop[2], css("--crop-3")] } }, before);
      managed("grid-crop", "fill", 0.7);
      map.addLayer({ id: "grid-pick", type: "line", source: "grid", filter: ["==", ["get", "id"], ""], paint: { "line-color": css("--ink"), "line-width": 2.5 } });
    }
    const cov = layer("coverage-2026");
    map.addSource("coverage-2026", { type: "geojson", data: DATA + cov.file });
    map.addLayer({ id: "coverage-2026", type: "line", source: "coverage-2026", layout: { visibility: "none" }, paint: { "line-color": css(cov.colour), "line-width": 1.5, "line-dasharray": [3, 2], "line-opacity": 0 } });
    managed("coverage-2026", "line", 1);
    const b = L.views.chokwe.bounds;
    map.addSource("chokwe-box", { type: "geojson", data: { type: "Feature", properties: {}, geometry: { type: "LineString", coordinates: [[b[0], b[1]], [b[2], b[1]], [b[2], b[3]], [b[0], b[3]], [b[0], b[1]]] } } });
    map.addLayer({ id: "chokwe-box", type: "line", source: "chokwe-box", layout: { visibility: "none" }, paint: { "line-color": css("--ink"), "line-width": 1.5, "line-dasharray": [3, 2], "line-opacity": 0 } });
    managed("chokwe-box", "line", 1);
    const font = (map.getStyle().layers.find((l) => l.layout && l.layout["text-font"]) || { layout: { "text-font": ["Noto Sans Regular"] } }).layout["text-font"];
    map.addSource("rings", { type: "geojson", data: { type: "FeatureCollection", features: [...ring({ name: CHOKWE }, L.views.chokwe.bounds), ...HOT.flatMap((p) => ring({ name: `${p.rank} · ${p.district}` }, p.window))] } });
    map.addLayer({ id: "rings", type: "line", source: "rings", filter: ["!", ["has", "label"]], layout: { visibility: "none" }, paint: { "line-color": css("--ink"), "line-width": 2, "line-opacity": 0 } });
    map.addLayer({ id: "rings-label", type: "symbol", source: "rings", filter: ["has", "label"], layout: { visibility: "none", "text-field": ["get", "name"], "text-font": font, "text-size": 13, "text-anchor": "bottom", "text-allow-overlap": true },
      paint: { "text-color": css("--ink"), "text-halo-color": css("--halo"), "text-halo-width": 2, "text-opacity": 0 } });
    managed("rings", "line", 1); managed("rings-label", "text", 1);
    for (const id of Object.keys(OPACITY)) for (const p of PROPS[KIND[id]]) map.setPaintProperty(id, `${p}-transition`, { duration: reducedMotion.matches ? 0 : FADE_MS, delay: 0 });
    // inspect, hover, the view in the address, the cursor position
    map.on("click", (e) => inspect(e.lngLat.lng, e.lngLat.lat));
    map.on("mousemove", (e) => {
      $("status-pos") && ($("status-pos").textContent = `${Math.abs(e.lngLat.lat).toFixed(3)}° ${e.lngLat.lat < 0 ? "S" : "N"}, ${e.lngLat.lng.toFixed(3)}° E`);
      const ids = [...Object.keys(FKEYS), "grid-people", "grid-crop", "provinces-fill"].filter((id) => map.getLayer(id) && map.getLayoutProperty(id, "visibility") === "visible");
      const f = ids.length ? map.queryRenderedFeatures(e.point, { layers: ids })[0] : null;
      const tip = $("tip");
      if (!f) { tip.hidden = true; return; }
      const p = f.properties;
      tip.innerHTML = FKEYS[f.layer.id] ? fTip(f.layer.id, p.i) : f.layer.id === "provinces-fill" ? `<b>${esc(p.name)}</b><br>${int((PV.ranked.find((r) => r.name === p.name) || {}).people || 0)} people on flooded land (${PV.period} years)`
        : f.layer.id === "grid-crop" ? `<b>Square ${esc(p.id)}</b><br>${int(p.ha)} ha of cropland on flooded land (${CROP.period} years)`
        : `<b>Square ${esc(p.id)}</b><br>${p[`p${state.rp}`] != null ? int(p[`p${state.rp}`]) : "–"} people on flooded land (${state.rp} years)`;
      tip.hidden = false; tip.style.left = `${e.point.x + 14}px`; tip.style.top = `${e.point.y + 14}px`;
    });
    map.on("mouseout", () => { $("tip").hidden = true; });
    map.on("moveend", saveHash);
    addForward();
    return true;
  }
  // the future-climate cell layers, added when their file has arrived and the map is ready (whichever comes last)
  function addForward() {
    if (!map || !FWD || !map.getSource("depth-country")) return;
    for (const key of Object.keys(FKEYS)) {
      if (!fvar(key) || map.getSource(key)) continue;
      // tolerance 0: at country zoom a cell is a pixel or two, and simplifying would drop it; below zoom 7.5 the outline takes the cell's own colour
      map.addSource(key, { type: "geojson", tolerance: 0, data: { type: "FeatureCollection", features: [] } });
      map.addLayer({ id: key, type: "fill", source: key, layout: { visibility: "none" }, paint: { "fill-color": ["get", "colour"], "fill-opacity": 0, "fill-outline-color": ["step", ["zoom"], ["get", "colour"], 7.5, "rgba(60,60,60,0.45)"] } }, BEFORE);
      managed(key, "fill", 0.8);
      map.setPaintProperty(key, "fill-opacity-transition", { duration: reducedMotion.matches ? 0 : FADE_MS, delay: 0 });
    }
    if (!map.getSource("fc-pick")) {
      map.addSource("fc-pick", { type: "geojson", data: { type: "FeatureCollection", features: [] } });
      map.addLayer({ id: "fc-pick", type: "line", source: "fc-pick", paint: { "line-color": css("--ink"), "line-width": 2.5 } });
    }
  }

  // the map layers the reader's choice draws, each with the dataset that owns it (for its opacity)
  function visible() {
    const on = (k) => state.on.has(k), out = new Map(), add = (k, ...ids) => ids.forEach((id) => out.set(id, k));
    const c90 = on("chokwe90");
    if (on("depth")) add("depth", ...(c90 ? ["depth-frame", "depth-chokwe"] : ["depth-country"]));
    if (on("water")) add("water", ...(c90 ? ["water-frame", "water-chokwe"] : ["water-country"]));
    if (on("extent")) add("extent", "extent");
    if (on("population")) add("population", "population");
    if (on("rice")) add("rice", "rice-screen-country");
    if (on("rice90")) add("rice90", "rice-screen-chokwe");
    if (on("closeups")) add("closeups", ...HOT.map((p) => `hotspot-${p.rank}`), "hotspot-chokwe");
    if (on("satellite")) add("satellite", "satellite");
    if (on("observed")) add("observed", "observed-2026");
    if (on("coverage")) add("coverage", "coverage-2026");
    if (on("provfill")) add("provfill", "provinces-fill");
    if (on("grid-people") && GRID) add("grid-people", "grid-people");
    if (on("grid-crop") && GRID) add("grid-crop", "grid-crop");
    for (const k of Object.keys(FKEYS)) if (on(k) && fvar(k)) add(k, k);
    if (c90) add("chokwe90", "chokwe-box");
    if (on("provlines")) add("provlines", "provinces");
    if (state.province) add("provlines", "province-pick");
    if (on("provnames")) add("provnames", "province-names");
    if (on("rings")) add("rings", "rings", "rings-label");
    if (C) {
      if (on("sea") && seaRp() != null) add("sea", "sea-country", "sea-country-dots");
      for (const [key] of BEIRA_DS) if (on(key)) add(key, key);
      if (BEIRA_DS.some(([key]) => on(key))) add(BEIRA_DS.find(([key]) => on(key))[0], "beira-box");
    }
    return out;
  }
  let shownRp = null;
  const fading = {};
  function paint() {
    const vis = visible();
    state.visible = [...vis.keys()];
    if (!map || !map.getSource("depth-country")) return;
    if (FWD) for (const key of Object.keys(FKEYS)) {
      const v = fvar(key); if (!v || !vis.has(key) || !map.getSource(key)) continue;
      const sig = `${fIndex(v)}/${fmodeOf(v)}/${fRp(v)}`;
      if (F_SHOWN[key] !== sig) { map.getSource(key).setData(fFeatures(v)); F_SHOWN[key] = sig; }
    }
    if (shownRp !== state.rp) {
      for (const id of ["depth-country", "depth-chokwe", "extent"]) IMG[id] = imageUrl(id);
      IMG["depth-frame"] = frameUrl("depth-country");
      if (map.getLayer("grid-people")) {
        const k = `p${state.rp}`, t = ["--people-0", "--people-1", "--people-2", "--people-3", "--people-4"].map(css);
        map.setFilter("grid-people", ["has", k]);
        map.setPaintProperty("grid-people", "fill-color", ["step", ["get", k], t[0], GRID.people[0], t[1], GRID.people[1], t[2], GRID.people[2], t[3], GRID.people[3], t[4]]);
      }
      shownRp = state.rp;
    }
    if (C) showSea(seaRp());
    if (map.getLayer("province-pick")) map.setFilter("province-pick", ["==", ["get", "name"], state.province || ""]);
    for (const id of Object.keys(OPACITY)) {
      if (!map.getLayer(id)) continue;
      const shown = map.getLayoutProperty(id, "visibility") === "visible";
      if (vis.has(id)) {
        if (KIND[id] === "raster") syncImage(id);
        clearTimeout(fading[id]);
        if (!shown) map.setLayoutProperty(id, "visibility", "visible");
        for (const p of PROPS[KIND[id]]) map.setPaintProperty(id, p, OPACITY[id] * opOf(vis.get(id)));
      } else if (shown) {
        for (const p of PROPS[KIND[id]]) map.setPaintProperty(id, p, 0);
        clearTimeout(fading[id]);
        fading[id] = setTimeout(() => { if (!state.visible.includes(id)) map.setLayoutProperty(id, "visibility", "none"); }, reducedMotion.matches ? 0 : FADE_MS + 20);
      }
    }
    osm();
  }
  // the background map: basemap choice and the OpenStreetMap layers inside its tiles
  function basemap() {
    $("basemap").value = state.base;
    if (!map || !BASE.length) return;
    const relief = state.base === "relief", set = (id, p, v) => { if (map.getLayer(id) && v !== undefined) map.setPaintProperty(id, p, v); };
    const fills = BASE.filter((l) => (l.type === "fill" && l.sl !== "building") || l.type === "background" || l.type === "raster");
    for (const l of fills) if (map.getLayer(l.id)) map.setLayoutProperty(l.id, "visibility", state.base === "streets" || (l.type === "background" && state.base !== "satellite") || (relief && l.id === "water") ? "visible" : "none");
    map.setLayoutProperty("eox", "visibility", state.base === "satellite" ? "visible" : "none");
    for (const id of RELIEF) if (map.getLayer(id)) map.setLayoutProperty(id, "visibility", relief ? "visible" : "none");
    const O = ORIGINAL_BASE;
    set("background", "background-color", relief ? css("--land") : O.background);
    set("water", "fill-color", relief ? css("--sea") : O.water);
    set("boundary_2", "line-color", relief ? css("--border") : O.boundary);
    for (const [id, text, halo] of O.names) { set(id, "text-color", relief ? css("--name") : text); set(id, "text-halo-color", relief ? css("--halo") : halo); }
    // roads and railways, when shown, stay quiet on the relief: thin lines in the panel's line colour
    for (const [id, colour] of O.roads) set(id, "line-color", relief ? css("--line") : colour);
    osm();
  }
  function osm() {
    if (!map || !BASE.length) return;
    const set = (pred, on) => { for (const l of BASE.filter(pred)) if (map.getLayer(l.id)) map.setLayoutProperty(l.id, "visibility", on ? "visible" : "none"); };
    set((l) => ["transportation", "transportation_name", "aeroway"].includes(l.sl), state.on.has("osm-roads"));
    set((l) => ["place", "aerodrome_label", "water_name"].includes(l.sl), state.on.has("osm-places"));
    set((l) => l.sl === "building", state.on.has("osm-buildings"));
    set((l) => l.sl === "boundary", state.base !== "plain");
    if (map.getLayer("waterway") && ORIGINAL_RIVER) {
      const em = state.on.has("osm-rivers");
      map.setPaintProperty("waterway", "line-color", em ? css("--c4") : state.base === "relief" ? css("--river") : ORIGINAL_RIVER.color);
      map.setPaintProperty("waterway", "line-width", em ? ["interpolate", ["linear"], ["zoom"], 4, 0.8, 8, 1.6, 12, 3] : ORIGINAL_RIVER.width);
      set((l) => l.sl === "waterway", state.base === "streets" || state.base === "relief" || em);
    }
  }

  // ---------- the line that says what the map shows ----------
  function status() {
    const names = DS.filter((d) => state.on.has(d.key) && !d.key.startsWith("osm-") && !["provlines", "provnames", "chokwe90"].includes(d.key))
      .map((d) => esc(d.name) + (d.rp ? ` (${state.rp} years)` : d.sea ? (seaRp() == null ? ` (no map for ${state.rp} years)` : ` (${seaRp()} years)`) : "") + (d.fy && fvar(d.key) ? ` (${esc(fvar(d.key).periods[fIndex(fvar(d.key))].label)})` : ""));
    $("status").innerHTML = `<span class="status-what"><b>On the map:</b> ${names.length ? names.join(" · ") : "background only"}${state.province ? ` · ${esc(state.province)} outlined` : ""} · Basemap: ${esc(BASES.find(([v]) => v === state.base)[1])}</span><span class="status-pos" id="status-pos"></span>`;
  }

  // ---------- the address: period, layers, opacity, tab, table, basemap, province, point, map view ----------
  let hashTimer = null;
  function saveHash() {
    clearTimeout(hashTimer);
    hashTimer = setTimeout(() => {
      const p = new URLSearchParams();
      p.set("rp", state.rp); p.set("on", [...state.on].join(","));
      const ops = Object.entries(state.op).filter(([k, v]) => v !== 100 && state.on.has(k)); if (ops.length) p.set("op", ops.map(([k, v]) => `${k}:${v}`).join(","));
      p.set("tab", state.tab); if (state.tab === "tables") p.set("table", state.table);
      if (state.seaRp != null) p.set("sea", state.seaRp);
      if (state.base !== "relief") p.set("base", state.base);
      if (state.province) p.set("prov", state.province);
      if (state.at) p.set("at", state.at.join(","));
      if (state.fy != null && [...state.on].some((k) => FKEYS[k])) { p.set("fy", state.fy); if (state.fmode !== "level") p.set("fmode", state.fmode); }
      if (map) { const c = map.getCenter(); p.set("map", `${map.getZoom().toFixed(2)}/${c.lat.toFixed(4)}/${c.lng.toFixed(4)}`); }
      // only the #part: the address's ?theme= stays, and the switch in the header keeps the view
      history.replaceState(null, "", `#${p.toString().replace(/%2C/g, ",").replace(/%3A/g, ":").replace(/%2F/g, "/")}`);
      MozDesign.themeLinks();
    }, 150);
  }
  function loadHash() {
    const p = new URLSearchParams(location.hash.slice(1));
    if (p.has("rp") && PERIODS.includes(Number(p.get("rp")))) state.rp = Number(p.get("rp"));
    if (p.has("on")) state.on = new Set(p.get("on").split(",").filter((k) => DSK.has(k)));
    if (p.has("op")) for (const x of p.get("op").split(",")) { const [k, v] = x.split(":"); if (DSK.has(k) && !Number.isNaN(Number(v))) state.op[k] = Math.max(0, Math.min(100, Number(v))); }
    if (TABS.some(([id]) => id === p.get("tab"))) state.tab = p.get("tab");
    if (p.has("sea") && SEA_RPS.includes(Number(p.get("sea")))) state.seaRp = Number(p.get("sea"));
    if (TABLES.some((t) => t.id === p.get("table"))) state.table = p.get("table");
    if (BASES.some(([v]) => v === p.get("base"))) state.base = p.get("base");
    if (PV.ranked.some((r) => r.name === p.get("prov"))) state.province = p.get("prov");
    if (p.has("at")) { const a = p.get("at").split(",").map(Number); if (a.length === 2 && a.every(Number.isFinite)) state.at = a; }
    if (p.has("fy") && Number.isFinite(Number(p.get("fy")))) state.fy = Number(p.get("fy"));
    if (F_MODES.includes(p.get("fmode"))) state.fmode = p.get("fmode");
    if (p.has("map")) { const v = p.get("map").split("/").map(Number); if (v.length === 3 && v.every(Number.isFinite)) return v; }
    return null;
  }

  function update() { toolbar(); catalogue(); status(); paint(); if (["summary", "here", "provinces", "coast", "future"].includes(state.tab)) inspector(); saveHash(); }

  // ---------- the smoke test's count: coloured cells of one image, one output row per grid row ----------
  async function countWet(view = "country", rp = L.default_period) {
    const l = layer(`depth-${view}`), url = DATA + l.files[String(rp)];
    const { ctx, w, h } = await loadCanvas(url);
    const px = ctx.getImageData(0, 0, w, h).data;
    let n = 0, row = 0;
    for (const r of l.grid.row_repeats) { for (let x = 0, at = row * w * 4; x < w; x++, at += 4) if (px[at + 3] > 0) n++; row += Number(r); }
    return n;
  }

  // ---------- for the smoke test: the colours a layer draws and the colours of a dataset's key ----------
  const rgbText = (c) => { const e = document.createElement("i"); e.style.color = c; document.body.append(e); const v = getComputedStyle(e).color; e.remove(); return v; };
  async function drawnColours(id) {
    const out = new Set();
    if (KIND[id] === "raster") {
      if (!IMG[id]) return [];
      const img = await PT.picture(await PT.repaint(IMG[id]));
      const c = document.createElement("canvas"); c.width = img.naturalWidth; c.height = img.naturalHeight;
      const g = c.getContext("2d"); g.drawImage(img, 0, 0); const d = g.getImageData(0, 0, c.width, c.height).data;
      for (let i = 0; i < d.length; i += 4) if (d[i + 3] > 200) out.add(`rgb(${d[i]}, ${d[i + 1]}, ${d[i + 2]})`);
    } else if (id === "sea-country-dots" && map && map.getSource(id)) {
      // the dots: the colour of each class that has a dot
      const used = new Set(map.getSource(id).serialize().data.features.map((f) => f.properties.k));
      for (const c of C.legend.classes) if (used.has(c.index)) out.add(rgbText(css(c.token)));
    } else if (map && map.getLayer(id)) {
      const p = map.getPaintProperty(id, KIND[id] === "circle" ? "circle-color" : "fill-color");
      for (const v of JSON.stringify(p).match(/#[0-9a-f]{6}/gi) || []) out.add(rgbText(v));
    }
    return [...out];
  }
  const keyColours = (key) => [...document.querySelectorAll(`.ds[data-key="${key}"] .ds-key .sw`)].filter((e) => !/\b(edge|line|ring|obs)\b/.test(e.className)).map((e) => getComputedStyle(e).backgroundColor);

  // ---------- start ----------
  const view = loadHash();
  if (narrow()) { document.body.classList.remove("cat-open", "insp-open"); $("toggle-cat").setAttribute("aria-expanded", "false"); $("toggle-insp").setAttribute("aria-expanded", "false"); }
  toolbar(); catalogue(); status(); inspector();
  const ok = await makeMap(view);
  if (!ok) $("map-msg").textContent = "The map could not be loaded: the map library or the background map did not answer. The catalogue, figures and tables work without it.";
  basemap(); paint();
  if ([...state.on].some((k) => FKEYS[k])) loadForward();
  if (state.at && map && map.getLayer("grid-pick")) { const c = cellOf(...state.at); map.setFilter("grid-pick", ["==", ["get", "id"], cellId(c.row, c.col)]); }

  window.__mozambique = { forward: () => FWD, loadForward, setFy: (y) => { state.fy = y; update(); }, setFmode: (m) => { state.fmode = m; update(); }, state, setRp, coast: C, seaRp, setTab, inspect, pickProvince, pickPlace, update, visible: () => [...visible().keys()], layers: L, meta: M, map: () => map, countWet, csv, tables: TABLES, grid: G, cellOf,
    imageUrl: () => IMG["depth-country"] || imageUrl("depth-country"), shownFile: (id) => shownFile[id] || null, theme: MozDesign.theme, drawnColours, keyColours,
    opacityOf: (id) => (map && map.getLayer(id) ? map.getPaintProperty(id, PROPS[KIND[id]][0]) : null) };
  document.body.dataset.ready = "1";
})();
