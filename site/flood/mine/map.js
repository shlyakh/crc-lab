// Flood, "my building" page: a small map of the flood maps around the building.
// Tiles: ../data/mine/map/<col>_<row>.json and index.json (python -m flood_lab.page_mine_map), plain GeoJSON
// cut on a fixed longitude-latitude grid. Properties: {k:"r", s:<scenario>, c:<code>} for the city's
// stormwater maps (1 nuisance, 2 deep, 3 future high tides), {k:"f", a:"1"|"2"} for FEMA's preliminary
// 1% and 0.2% annual-chance areas. MapLibre and the basemap are those of the explorer (site/shared/sources.js,
// site/layers.json). Colours come from site/shared/tokens.css. Nothing here computes a flood class.
// Use: await window.MineMap.show(containerEl, lat, lon); window.MineMap.state is for tests.
(function () {
  "use strict";
  const LIB = "https://cdn.jsdelivr.net/npm/maplibre-gl@6.16.0/dist/maplibre-gl.mjs";
  const LIB_CSS = "https://cdn.jsdelivr.net/npm/maplibre-gl@6.16.0/dist/maplibre-gl.css";
  const STYLE = "https://tiles.openfreemap.org/styles/positron";
  const ATTRIBUTION = "Basemap © OpenFreeMap, © OpenMapTiles, data © OpenStreetMap contributors · Flood: NYC Stormwater Flood Maps; FEMA preliminary flood zones";
  const DATA = new URL("../data/mine/map/", document.currentScript ? document.currentScript.src : location.href).href;
  const ZOOM = 16, MIN_TILE_ZOOM = 13;
  const FAIL = "The map could not be loaded: the map library or the background map did not answer. Everything else on this page works without it.";

  const state = { loaded: [], scenario: 0, scenarioId: null, rain: true, fema: true, ready: false, failed: false, pending: 0 };
  let lib = null, index = null, map = null, marker = null, host = null, ui = null, cells = null;
  const tiles = new Map(); // cell -> Promise<features[]>
  let busy = null;

  const token = (name, fallback) => (getComputedStyle(document.documentElement).getPropertyValue(name).trim() || fallback);
  const short = (text) => String(text).split(" (")[0];

  let cssReady = null;
  // MapLibre's stylesheet sizes the canvas: the map is made once it has loaded (or failed; then 5 s at most)
  function injectCss() {
    if (!cssReady) {
      let link = document.querySelector(`link[href="${LIB_CSS}"]`);
      cssReady = new Promise((resolve) => {
        if (link && link.sheet) { resolve(); return; }
        if (!link) { link = document.createElement("link"); link.rel = "stylesheet"; link.href = LIB_CSS; document.head.appendChild(link); }
        link.addEventListener("load", resolve); link.addEventListener("error", resolve); setTimeout(resolve, 5000);
      });
    }
    if (document.getElementById("minemap-css")) return;
    const st = document.createElement("style"); st.id = "minemap-css";
    st.textContent = `
.mm { max-width: 100%; min-width: 0; font-family: var(--font-ui); }
.mm-bar { display: flex; flex-wrap: wrap; gap: var(--s2) var(--s4); align-items: center; margin: 0 0 var(--s2); font-size: var(--t-s); }
.mm-storms { display: flex; flex-wrap: wrap; gap: var(--s1); min-width: 0; }
.mm .mm-storms button { padding: 4px var(--s2); font-size: var(--t-s); font-weight: 500; background: var(--surface); color: var(--accent); border: 1px solid var(--accent); }
.mm .mm-storms button[aria-pressed="true"] { background: var(--accent); color: var(--surface); }
.mm-toggles { display: flex; flex-wrap: wrap; gap: var(--s1) var(--s3); }
.mm-toggles label { display: inline-flex; align-items: center; gap: var(--s1); cursor: pointer; }
.mm-legend { display: flex; flex-wrap: wrap; gap: var(--s1) var(--s3); list-style: none; margin: 0 0 var(--s2); padding: 0; font-size: var(--t-xs); color: var(--ink-2); }
.mm-legend i { display: inline-block; width: 12px; height: 12px; margin-right: 5px; vertical-align: -2px; border: 1px solid var(--rule-2); border-radius: 2px; }
.mm-map { position: relative; width: 100%; height: 320px; border: 1px solid var(--rule); border-radius: var(--radius); overflow: hidden; background: var(--hover); }
.mm-msg { margin: var(--s1) 0 0; font-size: var(--t-xs); color: var(--mute); min-height: 1em; }
`;
    document.head.appendChild(st);
  }

  function colours() {
    return {
      c1: token("--c1", "#5598e7"), c3: token("--c3", "#1c5cab"), tide: token("--c2", "#2a78d6"),
      f1: token("--ink", "#0b0b0b"), f2: token("--mute", "#6f6d68"), marker: token("--ink", "#0b0b0b"),
    };
  }

  // a diagonal hatch as an image for fill-pattern; dir 1 = "/", -1 = "\"
  function hatch(colour, step, width, dir) {
    const r = 2, s = step * r, c = document.createElement("canvas"); c.width = c.height = s;
    const g = c.getContext("2d"); g.strokeStyle = colour; g.lineWidth = width * r; g.lineCap = "square";
    for (const o of [-s, 0, s]) { g.beginPath(); if (dir > 0) { g.moveTo(o, s); g.lineTo(o + s, 0); } else { g.moveTo(o, 0); g.lineTo(o + s, s); } g.stroke(); }
    return { image: g.getImageData(0, 0, s, s), css: `repeating-linear-gradient(${dir > 0 ? -45 : 45}deg, ${colour} 0 ${width}px, transparent ${width}px ${step / Math.SQRT2}px)` };
  }

  function buildUi(container) {
    container.innerHTML = "";
    const root = document.createElement("div"); root.className = "mm";
    const k = colours();
    const sc = index ? index.scenarios : [];
    const label = (t) => { const [a, b = ""] = String(t).split("), "); return `${a.split(" ")[0]}, ${b.replace(/ sea levels?( rise)?$/, "")}`; };
    const codes = index ? index.rain_codes : {}, areas = index ? index.fema_areas : {};
    const tideCss = hatch(k.tide, 9, 1, 1).css, f1Css = hatch(k.f1, 6, 1, -1).css, f2Css = hatch(k.f2, 10, 1, -1).css;
    root.innerHTML = `
<div class="mm-bar">
  <div class="mm-storms" role="group" aria-label="Storm">${sc.map((s, i) => `<button type="button" data-s="${i}" aria-pressed="${i === state.scenario}" title="${s.title}">${label(s.title)}</button>`).join("")}</div>
  <div class="mm-toggles"><label><input type="checkbox" data-g="rain"${state.rain ? " checked" : ""}> Rain flooding</label><label><input type="checkbox" data-g="fema"${state.fema ? " checked" : ""}> FEMA coastal zones</label></div>
</div>
<ul class="mm-legend">
  <li><i style="background:${k.c1}"></i>${short(codes["1"] || "Nuisance flooding")}</li>
  <li><i style="background:${k.c3}"></i>${short(codes["2"] || "Deep and contiguous flooding")}</li>
  <li><i style="background:${tideCss}"></i>${short(codes["3"] || "Future high tides")}</li>
  <li><i style="background:${f1Css}"></i>FEMA ${short(areas["1"] || "1% annual chance")}</li>
  <li><i style="background:${f2Css}"></i>FEMA ${short(areas["2"] || "0.2% annual chance")}</li>
</ul>
<div class="mm-map"></div>
<p class="mm-msg" role="status"></p>`;
    container.appendChild(root);
    root.querySelectorAll(".mm-storms button").forEach((b) => b.addEventListener("click", () => setScenario(+b.dataset.s)));
    root.querySelectorAll(".mm-toggles input").forEach((cb) => cb.addEventListener("change", () => { state[cb.dataset.g] = cb.checked; applyVisibility(); }));
    return { root, mapEl: root.querySelector(".mm-map"), msg: root.querySelector(".mm-msg") };
  }

  function fail(container) {
    state.failed = true; state.ready = false;
    try { if (map) map.remove(); } catch (e) { /* nothing more to do */ }
    map = null; marker = null; host = null; ui = null;
    container.innerHTML = ""; const p = document.createElement("p"); p.className = "small"; p.textContent = FAIL; container.appendChild(p);
  }

  const RAIN = [["mm-rain-1", 1], ["mm-rain-2", 2], ["mm-rain-3", 3]];
  const FEMA = [["mm-fema-2", "2"], ["mm-fema-1", "1"]];

  function rainFilter(c) { return ["all", ["==", ["get", "s"], state.scenario], ["==", ["get", "c"], c]]; }

  function addLayers() {
    const k = colours();
    for (const [name, h] of [["mm-tide", hatch(k.tide, 9, 1, 1)], ["mm-f1", hatch(k.f1, 6, 1, -1)], ["mm-f2", hatch(k.f2, 10, 1, -1)]]) {
      if (!map.hasImage(name)) map.addImage(name, h.image, { pixelRatio: 2 });
    }
    const empty = { type: "FeatureCollection", features: [] };
    map.addSource("mm-rain", { type: "geojson", data: empty });
    map.addSource("mm-fema", { type: "geojson", data: empty });
    const firstSymbol = (map.getStyle().layers || []).find((l) => l.type === "symbol");
    const before = firstSymbol ? firstSymbol.id : undefined;
    map.addLayer({ id: "mm-fema-2", type: "fill", source: "mm-fema", filter: ["==", ["get", "a"], "2"], paint: { "fill-pattern": "mm-f2", "fill-opacity": 0.6, "fill-antialias": false } }, before);
    map.addLayer({ id: "mm-fema-1", type: "fill", source: "mm-fema", filter: ["==", ["get", "a"], "1"], paint: { "fill-pattern": "mm-f1", "fill-opacity": 0.35, "fill-antialias": false } }, before);
    map.addLayer({ id: "mm-rain-1", type: "fill", source: "mm-rain", filter: rainFilter(1), paint: { "fill-color": k.c1, "fill-opacity": 0.55, "fill-antialias": false } }, before);
    map.addLayer({ id: "mm-rain-2", type: "fill", source: "mm-rain", filter: rainFilter(2), paint: { "fill-color": k.c3, "fill-opacity": 0.7, "fill-antialias": false } }, before);
    map.addLayer({ id: "mm-rain-3", type: "fill", source: "mm-rain", filter: rainFilter(3), paint: { "fill-pattern": "mm-tide", "fill-opacity": 0.45, "fill-antialias": false } }, before);
    applyVisibility();
  }

  function applyVisibility() {
    if (!map || !map.getLayer("mm-rain-1")) return;
    for (const [id] of RAIN) map.setLayoutProperty(id, "visibility", state.rain ? "visible" : "none");
    for (const [id] of FEMA) map.setLayoutProperty(id, "visibility", state.fema ? "visible" : "none");
  }

  function setScenario(i) {
    if (!index || !index.scenarios[i]) return;
    state.scenario = i; state.scenarioId = index.scenarios[i].id;
    if (ui) ui.root.querySelectorAll(".mm-storms button").forEach((b) => b.setAttribute("aria-pressed", String(+b.dataset.s === i)));
    if (map && map.getLayer("mm-rain-1")) for (const [id, c] of RAIN) map.setFilter(id, rainFilter(c));
  }

  function cellsInView() {
    const g = index.grid, o = g.origin, d = g.cell_deg, b = map.getBounds();
    const c0 = Math.floor((b.getWest() - o[0]) / d), c1 = Math.floor((b.getEast() - o[0]) / d);
    const r0 = Math.floor((b.getSouth() - o[1]) / d), r1 = Math.floor((b.getNorth() - o[1]) / d);
    const out = [];
    for (let c = c0; c <= c1; c++) for (let r = r0; r <= r1; r++) { const n = `${c}_${r}`; if (cells.has(n)) out.push(n); }
    return out;
  }

  function fetchTile(name) {
    if (!tiles.has(name)) {
      tiles.set(name, fetch(DATA + name + ".json").then((r) => (r.ok ? r.json() : Promise.reject(new Error(String(r.status)))))
        .then((fc) => { state.loaded.push(name); return fc.features; })
        .catch(() => { tiles.delete(name); return null; }));
    }
    return tiles.get(name);
  }

  async function refresh() {
    if (!map || !index || !ui) return;
    if (map.getZoom() < MIN_TILE_ZOOM) { ui.msg.textContent = "Zoom in to see the flood maps."; return; }
    const want = cellsInView();
    state.pending++;
    if (want.some((n) => !tiles.has(n))) ui.msg.textContent = "Loading flood maps…";
    const got = await Promise.all(want.map(fetchTile));
    state.pending--;
    if (!map) return;
    const rain = [], fema = [];
    for (const p of tiles.values()) {
      const feats = await p;
      if (feats) for (const f of feats) (f.properties.k === "f" ? fema : rain).push(f);
    }
    map.getSource("mm-rain").setData({ type: "FeatureCollection", features: rain });
    map.getSource("mm-fema").setData({ type: "FeatureCollection", features: fema });
    ui.msg.textContent = got.some((f) => f === null) ? "Part of the flood maps did not load; move the map to try again." : "";
  }

  async function create(container, lat, lon) {
    injectCss();
    await cssReady;
    if (!index) {
      try { const r = await fetch(DATA + "index.json"); if (r.ok) index = await r.json(); } catch (e) { index = null; }
      if (index) { cells = new Set(index.cells); state.scenarioId = index.scenarios[state.scenario].id; }
    }
    if (!lib) {
      try { lib = await import(LIB); } catch (e) { fail(container); return; }
    }
    const maplibregl = lib.default || lib;
    ui = buildUi(container); host = container;
    if (!index) ui.msg.textContent = "The flood maps could not be loaded; the background map is shown alone.";
    await new Promise((resolve) => {
      let done = false;
      const finish = (ok) => { if (done) return; done = true; if (!ok) fail(container); resolve(); };
      try {
        map = new maplibregl.Map({
          container: ui.mapEl, style: STYLE, center: [lon, lat], zoom: ZOOM, minZoom: 10, maxZoom: 19,
          attributionControl: { compact: true, customAttribution: ATTRIBUTION }, cooperativeGestures: false,
          // a flat map: no tilt, no turn (right-drag, ctrl-drag, two-finger twist or tilt, keyboard)
          maxPitch: 0, pitchWithRotate: false, dragRotate: false, touchPitch: false,
        });
        map.touchZoomRotate.disableRotation(); map.keyboard.disableRotation();
      } catch (e) { finish(false); return; }
      map.addControl(new maplibregl.NavigationControl({ showCompass: false }), "top-right");
      marker = new maplibregl.Marker({ color: colours().marker }).setLngLat([lon, lat]).addTo(map);
      // an error before the style arrived means no map; later ones (one basemap tile) leave it usable
      let styled = false;
      map.on("style.load", () => { styled = true; });
      map.on("error", () => { if (!styled) finish(false); });
      // the compact attribution opens expanded and would cover a third of a small map: start it collapsed
      const collapse = () => { const el = ui && ui.mapEl.querySelector(".maplibregl-ctrl-attrib"); if (el) { el.classList.remove("maplibregl-compact-show"); el.removeAttribute("open"); } };
      if (window.ResizeObserver) new ResizeObserver(() => { if (map) map.resize(); }).observe(ui.mapEl);
      map.on("load", () => {
        state.ready = true; collapse(); map.resize();
        if (index) { addLayers(); map.on("moveend", refresh); refresh(); }
        finish(true);
      });
      setTimeout(() => finish(false), 20000);
    });
  }

  async function show(container, lat, lon) {
    const prev = busy;
    busy = (async () => {
      try { await prev; } catch (e) { /* the previous call already reported */ }
      try {
        if (map && host === container && container.contains(map.getContainer())) {
          map.jumpTo({ center: [lon, lat], zoom: ZOOM }); marker.setLngLat([lon, lat]);
          return;
        }
        if (map) { try { map.remove(); } catch (e) { /* replaced below */ } map = null; }
        state.failed = false; state.ready = false;
        await create(container, lat, lon);
      } catch (e) { fail(container); }
    })();
    return busy;
  }

  // for the smoke test: the view after a gesture
  const view = () => (map ? { pitch: map.getPitch(), bearing: map.getBearing(), maxPitch: map.getMaxPitch() } : null);
  window.MineMap = { show, state, setScenario, view };
})();
