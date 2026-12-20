// Mozambique river flood, story v2: "a story told with maps" (docs/flood/work-items/mozambique-story-maps-design.md).
// Reads ../data/layers.json and ../data/meta.json (written by python -m flood_lab.page_mozambique) and types no number.
// The words come from story-text.html, filled by story-text.js (shared with the illustrated article, illustrated/);
// this file inserts them, then runs the title card, the map and the interactive charts. The page computes only date
// text, bar lengths and mark sizes (circle radius and square side from the factors in meta.json).
// URL flags: the cards are see-through glass by default; ?cards=solid gives the earlier white cards;
// ?still=1 hides the cards, the chip and the controls and centres the map, for the stills of the illustrated article
// (capture-stills.mjs, which sets each still with window.__mozambiqueStory.still().
// ?places=long: the first places chapter, one step per place, then Chókwè. By default (owner, 18 Dec 2026) it is one map
// of the three places and a list. The steps come from story-text.js, which reads the flag, so the illustrated article
// follows it too.
// Steps carry data-place (country | chokwe | places | hotspot-<n>), data-layer (what the map shows) and data-rp
// ("min" | "default" | "max" | "sat"). The camera moves only when the place changes; within a place, layers crossfade
// over 400 ms (instant under reduced motion).
"use strict";
(async () => {
  const LIB = "https://cdn.jsdelivr.net/npm/maplibre-gl@6.16.0/dist/maplibre-gl.mjs";
  const LIB_CSS = "https://cdn.jsdelivr.net/npm/maplibre-gl@6.16.0/dist/maplibre-gl.css";
  const STYLE = "https://tiles.openfreemap.org/styles/positron";
  const DATA = "../data/";
  const FADE_MS = 400, FLY_MS = 1200;

  const $ = (id) => document.getElementById(id);
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
  const int = (v) => Number(v).toLocaleString("en-GB");
  const css = (name) => getComputedStyle(document.documentElement).getPropertyValue(name).trim();
  const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  const day = (iso) => { const d = new Date(`${String(iso).slice(0, 10)}T00:00:00Z`); return `${d.getUTCDate()} ${MONTHS[d.getUTCMonth()]} ${d.getUTCFullYear()}`; };
  const narrow = () => matchMedia("(max-width: 760px)").matches;
  const reducedMotion = matchMedia("(prefers-reduced-motion: reduce)");

  const FLAGS = new URLSearchParams(location.search);
  const GLASS = FLAGS.get("cards") !== "solid", STILL = FLAGS.has("still");
  document.body.classList.toggle("cards-glass", GLASS);
  document.body.classList.toggle("still", STILL);
  let L, M, T;
  try {
    T = await MozStoryText.load("./");
    ({ L, M } = T);
  } catch (e) {
    document.body.dataset.error = "data";
    $("hero-text").insertAdjacentHTML("afterbegin", `<p class="hero-note">The story's data did not load (${esc(e.message)}). Run python -m flood_lab.page_mozambique.</p>`);
    return;
  }
  // the words: title card, steps, chapter 8, and the credits and CRC link at the end, all from story-text.html
  $("hero-text").prepend(...T.part("hero").childNodes);
  document.querySelector(".scrolly-steps").append(...T.steps());
  $("beat-8").append(...T.part("after").childNodes);
  $("end").append(...T.part("end").childNodes);
  T.fill(document);
  const S = M.story;
  const per = (rp) => M.computed.periods[String(rp)];
  const SAT = M.satellite;
  const RP = { min: L.periods[0], default: L.default_period, max: L.periods[L.periods.length - 1], sat: SAT.period };
  const rpOf = (which) => RP[which] ?? Number(which);
  const layer = (id) => L.layers.find((l) => l.id === id);
  const layerOf = (group, view) => L.layers.find((l) => l.group === group && (l.view == null || l.view === view));
  const peopleAt = (rp) => S.people.by_period[String(rp)];
  const HOT = S.hotspots.places, CH = S.hotspots.chokwe;
  const EV = S.events, SHOWN = EV.filter((e) => e.state === "shown");
  const E26 = SHOWN[SHOWN.length - 1];
  const PV = S.provinces, CROP = S.cropland;
  const state = { rp: RP.default, place: "country", layer: null, province: null, event: E26 ? E26.id : null };

  // ---------- title card: the flood for every return period, in turn ----------
  const hero = $("hero-img");
  const heroFiles = M.story_hero_files;
  const heroUrl = (rp) => DATA + heroFiles[String(rp)];
  const heroState = { rp: RP.default, playing: false, stopped: false, paused: false, onScreen: true };
  const FRAME_MS = 1600;
  let heroTimer = null, heroFade = null;
  function showHero(rp) {
    heroState.rp = rp;
    hero.src = heroUrl(rp);
    hero.alt = `Mozambique with the once-in-${rp}-years river flood drawn in light blue; lakes in grey`;
    $("hero-rp").innerHTML = `<b>Once in ${rp} years</b> · ${int(per(rp).land_km2)} km² of land under water`;
  }
  function heroStep() {
    const next = L.periods[(L.periods.indexOf(heroState.rp) + 1) % L.periods.length];
    if (reducedMotion.matches) { showHero(next); return; }
    hero.classList.add("fading");
    clearTimeout(heroFade);
    heroFade = setTimeout(() => { showHero(next); hero.classList.remove("fading"); }, 250);
  }
  function heroRun() {
    const go = !heroState.stopped && !heroState.paused && heroState.onScreen && !document.hidden;
    if (go && !heroTimer) heroTimer = setInterval(heroStep, FRAME_MS);
    if (!go && heroTimer) { clearInterval(heroTimer); heroTimer = null; }
    heroState.playing = !!heroTimer;
  }
  const STOP_ON = ["pointerdown", "keydown", "wheel", "touchstart", "scroll"];
  function heroStop(e) {
    if (e && e.target && e.target.closest && e.target.closest("#hero-pause")) return;
    heroState.stopped = true; heroRun();
    clearTimeout(heroFade); hero.classList.remove("fading");
    if (heroState.rp !== RP.default) showHero(RP.default);
    $("hero-pause").hidden = true;
    for (const t of STOP_ON) removeEventListener(t, heroStop, { capture: true });
  }
  showHero(RP.default);
  for (const rp of L.periods) new Image().src = heroUrl(rp);
  for (const t of STOP_ON) addEventListener(t, heroStop, { capture: true, passive: true });
  new IntersectionObserver((es) => { heroState.onScreen = es.some((x) => x.isIntersecting); heroRun(); }).observe(document.querySelector(".hero"));
  document.addEventListener("visibilitychange", heroRun);
  {
    const pause = $("hero-pause");
    pause.hidden = !reducedMotion.matches;
    pause.onclick = () => { heroState.paused = !heroState.paused; pause.textContent = heroState.paused ? "Play" : "Pause"; pause.setAttribute("aria-pressed", String(heroState.paused)); heroRun(); };
  }
  heroRun();

  // ---------- 4. people per return period ----------
  function bars() {
    const max = Math.max(...L.periods.map((rp) => peopleAt(rp).total));
    $("bars").innerHTML = L.periods.map((rp) => {
      const v = peopleAt(rp).total, h = Math.max(2, Math.round((v / max) * 86));
      return `<button type="button" data-rp="${rp}" aria-pressed="${state.rp === rp}" aria-label="Once in ${rp} years: ${int(v)} people">`
        + `<span class="v">${int(v)}</span><span class="bar" style="height:${h}px"></span><span class="t">${rp}</span></button>`;
    }).join("");
  }
  $("bars").onclick = (e) => { const b = e.target.closest("button"); if (b) { state.rp = Number(b.dataset.rp); bars(); paint(); } };

  // ---------- 4b. provinces ----------
  function provinceBars() {
    const max = PV.ranked[0].people;
    $("province-bars").innerHTML = PV.ranked.map((r) => `<button type="button" data-name="${esc(r.name)}" aria-pressed="${state.province === r.name}">`
      + `<span class="n">${esc(r.name)}</span><span class="track"><span class="bar" style="width:${Math.max(1, Math.round((100 * r.people) / max))}%;--sw:var(${esc(PV.tokens[r.class])})"></span></span>`
      + `<span class="v">${int(r.people)}</span></button>`).join("");
  }
  $("province-bars").onclick = (e) => { const b = e.target.closest("button"); if (!b) return; state.province = state.province === b.dataset.name ? null : b.dataset.name; provinceBars(); paint(); };

  // ---------- 5. places ----------
  const hotOf = (k) => (k === "chokwe" ? null : HOT.find((p) => String(p.rank) === String(k)));
  const placeSteps = () => [...document.querySelectorAll(".scrolly-step.hot")];
  for (const box of document.querySelectorAll(".places")) {
    const mine = box.closest(".scrolly-step").dataset.hot;
    box.innerHTML = placeSteps().map((st) => {
      const k = st.dataset.hot, p = hotOf(k);
      return `<button type="button" data-hot="${esc(k)}" aria-pressed="${k === mine}">${p ? `${p.rank} · ${esc(p.district)}` : esc(CH.name)}</button>`;
    }).join("");
    box.onclick = (e) => { const b = e.target.closest("button"); if (!b || !scrolly) return; const i = scrolly.steps.findIndex((st) => st.dataset.hot === b.dataset.hot); if (i >= 0) scrolly.goTo(i); };
  }
  // in the default places chapter only Chókwè is a place step, and one button would lead nowhere
  if (placeSteps().length < 2) for (const box of document.querySelectorAll(".places")) box.remove();

  // captions are open on wide screens and folded on phones, where a card must stay under 75% of the screen
  if (!narrow()) for (const d of document.querySelectorAll(".scrolly-card details.context, .scrolly-card details.caption")) d.open = true;

  // ---------- map ----------
  let map = null, stage = null, scrolly = null, fitZoom = 6;
  let stillPad = { top: 32, bottom: 32, left: 32, right: 32 }, stillOnly = null; // set by still(), below
  const pad = () => {
    if (STILL) return stillPad;
    if (narrow()) return { top: 56, left: 16, right: 16, bottom: Math.round(innerHeight * 0.5) };
    const card = Math.min(440, innerWidth * 0.4);
    // glass cards: the map runs under the left half of the card, so something shows through it
    if (GLASS) return { top: 56, bottom: 32, right: 64, left: Math.round(innerWidth * 0.06 + card * 0.4) };
    return { top: 56, bottom: 32, right: 64, left: Math.round(innerWidth * 0.06 + card + 32) };
  };
  const box = (b) => [[b[0], b[1]], [b[2], b[3]]];
  const PLACES = { country: box(L.views.country.bounds), chokwe: box(L.views.chokwe.bounds) };
  for (const p of HOT) PLACES[`hotspot-${p.rank}`] = box(p.cell.bounds.map((v, i) => v + [-1, -1, 1, 1][i] * 0.6 * (p.cell.bounds[2] - p.cell.bounds[0])));
  // the three places together (the default places chapter): their windows, with three more windows of margin, so the circles of
  // people stay about the size they have on the country map
  {
    const w = HOT.map((p) => p.window), m = 3 * (w[0][2] - w[0][0]);
    PLACES.places = box([Math.min(...w.map((x) => x[0])) - m, Math.min(...w.map((x) => x[1])) - m, Math.max(...w.map((x) => x[2])) + m, Math.max(...w.map((x) => x[3])) + m]);
  }
  // rings: Chókwè (chapter 1, round the box of the detailed model) and the three places (default places chapter, round each
  // place's window); a ring is drawn on the ground, its radius half the diagonal of the box or of the square
  const ring = (props, b) => {
    const cx = (b[0] + b[2]) / 2, cy = (b[1] + b[3]) / 2, k = Math.cos((cy * Math.PI) / 180);
    const r = Math.hypot((b[2] - b[0]) * k, b[3] - b[1]) / 2;
    const line = [...Array(65).keys()].map((i) => { const a = (2 * Math.PI * i) / 64; return [cx + (r * Math.cos(a)) / k, cy + r * Math.sin(a)]; });
    return [{ type: "Feature", properties: props, geometry: { type: "LineString", coordinates: line } },
      { type: "Feature", properties: { ...props, label: true }, geometry: { type: "Point", coordinates: [cx, cy + r] } }];
  };
  const RINGS = { type: "FeatureCollection", features: [
    ...ring({ kind: "chokwe", name: "Chókwè" }, L.views.chokwe.bounds),
    ...HOT.flatMap((p) => ring({ kind: "place", name: `${p.rank} · ${p.district}` }, p.window)),
  ] };
  const imageUrl = (view, group) => { const l = layerOf(group, view); return DATA + (l.files ? l.files[String(state.rp)] : l.file); };
  const frameUrl = (group) => { const l = layerOf(group, "country"); return DATA + (l.frame_files ? l.frame_files[String(state.rp)] : l.frame_file); };
  // target opacity of every map layer, and the paint property that carries it
  const OPACITY = {};
  const KIND = {};
  const addImage = (id, url, coordinates, opacity, before) => {
    map.addSource(id, { type: "image", url, coordinates });
    map.addLayer({ id, type: "raster", source: id, layout: { visibility: "none" },
      paint: { "raster-resampling": "nearest", "raster-fade-duration": 0, "raster-opacity": 0 } }, before);
    OPACITY[id] = opacity; KIND[id] = "raster";
  };
  async function makeMap() {
    const link = document.createElement("link"); link.rel = "stylesheet"; link.href = LIB_CSS;
    const cssReady = new Promise((res) => { link.onload = res; link.onerror = res; setTimeout(res, 5000); });
    document.head.appendChild(link);
    let lib;
    try { lib = await import(LIB); } catch (e) { return false; }
    await cssReady;
    const maplibregl = lib.default || lib;
    map = new maplibregl.Map({ container: "map", style: STYLE, bounds: PLACES.country, fitBoundsOptions: { padding: pad() },
      scrollZoom: false, dragRotate: false, cooperativeGestures: true,
      attributionControl: { compact: true, customAttribution: `Flood depth: JRC / Copernicus EMS global river flood maps ${M.versions.jrc_maps} · Population: GHSL · Cropland: ESA WorldCover · Boundaries: OCHA COD-AB · Satellite outline: Copernicus EMS (© European Union)` } });
    if (!STILL) map.addControl(new maplibregl.NavigationControl({ showCompass: false }), "top-right");
    const ok = await new Promise((res) => { map.on("load", () => res(true)); map.on("error", () => {}); setTimeout(() => res(map.loaded()), 15000); });
    if (!ok) return false;
    document.querySelector(".maplibregl-ctrl-attrib.maplibregl-compact-show")?.classList.remove("maplibregl-compact-show");
    fitZoom = map.cameraForBounds(PLACES.country, { padding: pad() }).zoom;
    const before = (map.getStyle().layers.find((l) => l.type === "symbol") || {}).id;
    // model depth and permanent water: country, the country less the Chókwè box (frame), Chókwè at 90 m
    for (const view of ["country", "frame", "chokwe"]) for (const group of ["depth", "water"]) {
      const l = layerOf(group, view === "frame" ? "country" : view);
      addImage(`${group}-${view}`, view === "frame" ? frameUrl(group) : imageUrl(view, group), l.coordinates, group === "depth" ? 0.9 : 0.85, before);
    }
    const pop = layer("population");
    addImage("population", DATA + pop.file, pop.coordinates, 0.9, before);
    const ext = layer("extent");
    addImage("extent", DATA + ext.files[String(state.rp)], ext.coordinates, ext.opacity, before);
    for (const id of ["rice-screen-country", "rice-screen-chokwe", "hotspot-chokwe", "observed-2026"]) {
      const l = layer(id); addImage(id, DATA + l.file, l.coordinates, id === "observed-2026" ? 1 : 0.95, before);
    }
    for (const p of HOT) {
      const l = layer(`hotspot-${p.rank}`);
      addImage(`hotspot-${p.rank}-frame`, DATA + l.frame_file, layerOf("depth", "country").coordinates, 0.9, before);
      addImage(`hotspot-${p.rank}`, DATA + l.file, l.coordinates, 0.95, before);
    }
    addImage("satellite", DATA + SAT.image.file, SAT.image.coordinates, 0.95, before);
    // provinces: shading (4b), outlines (always), the province picked
    const geo = await fetch(DATA + layerOf("provinces").file).then((r) => r.json());
    map.addSource("provinces", { type: "geojson", data: geo });
    const fill = ["match", ["get", "name"]];
    for (const r of PV.ranked) fill.push(r.name, css(PV.tokens[r.class]));
    fill.push("rgba(0,0,0,0)");
    map.addLayer({ id: "provinces-fill", type: "fill", source: "provinces", filter: ["==", ["get", "kind"], "outline"], layout: { visibility: "none" },
      paint: { "fill-color": fill, "fill-opacity": 0, "fill-outline-color": css("--surface") } }, before);
    OPACITY["provinces-fill"] = 0.85; KIND["provinces-fill"] = "fill";
    map.addLayer({ id: "provinces", type: "line", source: "provinces", filter: ["==", ["get", "kind"], "outline"],
      paint: { "line-color": css("--ink-2"), "line-width": 1, "line-opacity": 0.5 } }, before);
    map.addLayer({ id: "province-pick", type: "line", source: "provinces", filter: ["==", ["get", "name"], ""], layout: { visibility: "none" },
      paint: { "line-color": css("--ink"), "line-width": 3, "line-opacity": 0 } });
    OPACITY["province-pick"] = 1; KIND["province-pick"] = "line";
    // marks of about 20 km squares: circle area and square area grow with the value (design §3), scaled with zoom
    const scaled = (factor, prop, min) => ["interpolate", ["exponential", 2], ["zoom"],
      fitZoom - 4, ["max", min, ["*", factor / 16, ["sqrt", ["get", prop]]]],
      fitZoom + 8, ["max", min, ["*", factor * 256, ["sqrt", ["get", prop]]]]];
    map.addSource("people-cells", { type: "geojson", data: DATA + peopleAt(state.rp).file });
    map.addLayer({ id: "people-cells", type: "circle", source: "people-cells", layout: { visibility: "none" },
      paint: { "circle-radius": scaled(S.people.circle_factor, "people", S.people.min_radius_px), "circle-color": css(S.people.colour), "circle-opacity": 0,
        "circle-stroke-color": "#ffffff", "circle-stroke-width": 1.2, "circle-stroke-opacity": 0 } });
    OPACITY["people-cells"] = layer("people-cells").opacity; KIND["people-cells"] = "circle";
    {
      const n = 64, c = document.createElement("canvas"); c.width = c.height = n;
      const g = c.getContext("2d"); g.fillStyle = "#ffffff"; g.fillRect(0, 0, n, n); g.fillStyle = css(CROP.colour); g.fillRect(3, 3, n - 6, n - 6);
      map.addImage("crop-square", g.getImageData(0, 0, n, n));
      map.addSource("crop-cells", { type: "geojson", data: DATA + CROP.file });
      map.addLayer({ id: "crop-cells", type: "symbol", source: "crop-cells", layout: { visibility: "none", "icon-image": "crop-square",
        "icon-size": scaled(CROP.square_factor / n, "ha", 3 / n), "icon-allow-overlap": true, "icon-ignore-placement": true, "symbol-sort-key": ["-", ["get", "ha"]] },
        paint: { "icon-opacity": 0 } });
      OPACITY["crop-cells"] = layer("crop-cells").opacity; KIND["crop-cells"] = "icon";
    }
    const cov = layer("coverage-2026");
    map.addSource("coverage-2026", { type: "geojson", data: DATA + cov.file });
    map.addLayer({ id: "coverage-2026", type: "line", source: "coverage-2026", layout: { visibility: "none" },
      paint: { "line-color": css(cov.colour), "line-width": 1.5, "line-dasharray": [3, 2], "line-opacity": 0 } });
    OPACITY["coverage-2026"] = 1; KIND["coverage-2026"] = "line";
    const b = L.views.chokwe.bounds;
    map.addSource("chokwe-box", { type: "geojson", data: { type: "Feature", properties: {}, geometry: { type: "LineString",
      coordinates: [[b[0], b[1]], [b[2], b[1]], [b[2], b[3]], [b[0], b[3]], [b[0], b[1]]] } } });
    map.addLayer({ id: "chokwe-box", type: "line", source: "chokwe-box", layout: { visibility: "none" }, paint: { "line-color": css("--ink"), "line-width": 1.5, "line-dasharray": [3, 2], "line-opacity": 0 } });
    OPACITY["chokwe-box"] = 1; KIND["chokwe-box"] = "line";
    // rings and their names, on top of everything
    const font = (map.getStyle().layers.find((l) => l.layout && l.layout["text-font"]) || { layout: { "text-font": ["Noto Sans Regular"] } }).layout["text-font"];
    map.addSource("rings", { type: "geojson", data: RINGS });
    for (const kind of ["chokwe", "place"]) {
      map.addLayer({ id: `ring-${kind}`, type: "line", source: "rings", filter: ["all", ["==", ["get", "kind"], kind], ["!", ["has", "label"]]], layout: { visibility: "none" },
        paint: { "line-color": css("--ink"), "line-width": 2, "line-opacity": 0 } });
      map.addLayer({ id: `ring-${kind}-label`, type: "symbol", source: "rings", filter: ["all", ["==", ["get", "kind"], kind], ["has", "label"]],
        layout: { visibility: "none", "text-field": ["get", "name"], "text-font": font, "text-size": 14, "text-anchor": "bottom", "text-offset": [0, -0.3],
          "text-allow-overlap": true, "text-ignore-placement": true },
        paint: { "text-color": css("--ink"), "text-halo-color": "#ffffff", "text-halo-width": 2, "text-opacity": 0 } });
      OPACITY[`ring-${kind}`] = 1; KIND[`ring-${kind}`] = "line";
      OPACITY[`ring-${kind}-label`] = 1; KIND[`ring-${kind}-label`] = "text";
    }
    for (const id of Object.keys(OPACITY)) setTransition(id);
    stage = ScrollyMapLibre.create(map, { padding: pad, duration: FLY_MS });
    return true;
  }
  const PROPS = { raster: ["raster-opacity"], fill: ["fill-opacity"], line: ["line-opacity"], circle: ["circle-opacity", "circle-stroke-opacity"], icon: ["icon-opacity"], text: ["text-opacity"] };
  function setTransition(id) {
    const duration = reducedMotion.matches ? 0 : FADE_MS;
    for (const p of PROPS[KIND[id]]) map.setPaintProperty(id, `${p}-transition`, { duration, delay: 0 });
  }

  // what each data-layer shows, and the chip that names it
  const where = () => (state.place === "country" ? "whole country" : state.place === "chokwe" ? L.views.chokwe.title : state.place === "places" ? "three places" : (hotOf(state.place.split("-")[1]) || {}).name);
  const SHOW = {
    project: () => ["ring-chokwe", "ring-chokwe-label"],
    "project-extent": () => ["extent", "ring-chokwe", "ring-chokwe-label"],
    places: () => ["extent", "people-cells", "ring-place", "ring-place-label"],
    observed: () => ["observed-2026", "coverage-2026"],
    population: () => ["population"],
    depth: () => ["depth-country", "water-country"],
    people: () => ["extent", "people-cells"],
    provinces: () => ["provinces-fill", ...(state.province ? ["province-pick"] : [])],
    hotspot: () => (state.place === "chokwe" ? ["depth-frame", "water-frame", "hotspot-chokwe", "chokwe-box"] : [`${state.place}-frame`, state.place]),
    crop: () => ["extent", "crop-cells"],
    screen: () => ["extent", "rice-screen-country"],
    "screen-chokwe": () => ["rice-screen-chokwe", "chokwe-box"],
    "screen-observed": () => ["rice-screen-chokwe", "observed-2026", "coverage-2026"],
    satellite: () => ["satellite", "water-chokwe", "chokwe-box"],
  };
  const CHIP = {
    project: () => `<b>Mozambique</b> · ${esc(L.views.chokwe.title)} circled`,
    "project-extent": () => `<b>Model flood extent</b> · 1 in ${state.rp} years · ${esc(where())}`,
    places: () => `<b>People on flooded land</b> · 1 in ${state.rp} years · ${esc(where())}`,
    observed: () => `<b>Observed water</b> · ${E26 ? esc(day(E26.date)) : "[P]"} · ${esc(where())}`,
    population: () => `<b>People per km²</b> · ${esc(where())} · about 1 km`,
    depth: () => `<b>Flood depth</b> · 1 in ${state.rp} years · ${esc(where())}`,
    people: () => `<b>People on flooded land</b> · 1 in ${state.rp} years · ${esc(where())}`,
    provinces: () => `<b>People on flooded land by province</b> · 1 in ${PV.period} years`,
    hotspot: () => `<b>${esc(where())}</b> · people and depth · 90 m inside, about 1 km outside`,
    crop: () => `<b>Cropland on flooded land</b> · 1 in ${CROP.period} years · ${esc(where())}`,
    screen: () => `<b>Rice screen</b> · 1 in ${CROP.period} years · ${esc(where())}`,
    "screen-chokwe": () => `<b>Rice screen</b> · ${esc(where())} · 90 m`,
    "screen-observed": () => `<b>Rice screen and observed water</b> · ${esc(where())}`,
    satellite: () => `<b>Model 1 in ${SAT.period} years vs ${esc(day(SAT.acquired))}</b> · ${esc(where())}`,
  };
  let shownRp = null;
  const fading = {};
  function paint() {
    const kind = state.layer || "depth";
    $("stage-chip").innerHTML = (CHIP[kind] || CHIP.depth)();
    state.visible = (SHOW[kind] || SHOW.depth)();
    if (stillOnly) state.visible = state.visible.filter((id) => stillOnly.includes(id));
    if (!map || !map.getSource("depth-country")) return;
    if (shownRp !== state.rp) {
      for (const view of ["country", "chokwe"]) map.getSource(`depth-${view}`).updateImage({ url: imageUrl(view, "depth") });
      map.getSource("depth-frame").updateImage({ url: frameUrl("depth") });
      map.getSource("extent").updateImage({ url: DATA + layer("extent").files[String(state.rp)] });
      map.getSource("people-cells").setData(DATA + peopleAt(state.rp).file);
      shownRp = state.rp;
    }
    map.setFilter("province-pick", ["==", ["get", "name"], state.province || ""]);
    const on = new Set(state.visible);
    for (const id of Object.keys(OPACITY)) {
      if (!map.getLayer(id)) continue;
      const visible = map.getLayoutProperty(id, "visibility") === "visible";
      if (on.has(id)) {
        clearTimeout(fading[id]);
        if (!visible) map.setLayoutProperty(id, "visibility", "visible");
        for (const p of PROPS[KIND[id]]) map.setPaintProperty(id, p, OPACITY[id]);
      } else if (visible) {
        for (const p of PROPS[KIND[id]]) map.setPaintProperty(id, p, 0);
        clearTimeout(fading[id]);
        fading[id] = setTimeout(() => { if (!new Set(state.visible).has(id)) map.setLayoutProperty(id, "visibility", "none"); }, reducedMotion.matches ? 0 : FADE_MS + 20);
      }
    }
  }
  function moveTo(place, info) {
    if (!map || !PLACES[place]) return;
    const cam = map.cameraForBounds(PLACES[place], { padding: pad() });
    if (!cam) return;
    if (info.reduced) map.jumpTo(cam);
    else map.flyTo({ ...cam, duration: FLY_MS, essential: false });
  }
  function onStep(i, el, info) {
    state.rp = rpOf(el.dataset.rp || "default");
    state.layer = el.dataset.layer || null;
    const place = el.dataset.place || "country", moved = place !== state.place;
    state.place = place;
    bars(); paint();
    if (stage && (moved || i === 0)) moveTo(place, info);
    document.body.dataset.step = String(i);
  }

  // ---------- progress bar ----------
  const progressBar = $("progress-bar");
  const progress = () => { const h = document.documentElement.scrollHeight - innerHeight; progressBar.style.width = `${h > 0 ? (100 * scrollY) / h : 0}%`; };
  addEventListener("scroll", progress, { passive: true }); progress();

  bars(); provinceBars(); paint();
  const ok = await makeMap();
  if (!ok) $("stage-msg").textContent = "The map could not be loaded: the map library or the background map did not answer. The story's text and figures work without it.";
  reducedMotion.addEventListener?.("change", () => { if (map) for (const id of Object.keys(OPACITY)) setTransition(id); });
  scrolly = Scrolly.create({ root: document.querySelector(".scrolly"), onStep });
  paint();
  addEventListener("resize", () => { const cam = map && PLACES[state.place] && map.cameraForBounds(PLACES[state.place], { padding: pad() }); if (cam) map.jumpTo(cam); });
  // ---------- ?still=1: one calm still per chapter for the illustrated article ----------
  // still({ only, labels, bounds, pad }) sets the map of the current step for a still: only = the step's layers to keep
  // (the rest are hidden); labels = a pattern of the basemap label layers to keep (for example "city|town"; "" keeps
  // none), and roads, railways and buildings are hidden; bounds = [w, s, e, n] or a place key; fit = a GeoJSON layer
  // of layers.json to frame instead; pad = padding in px.
  // Called by capture-stills.mjs with the options of each still (tools/mozambique-illustrated-capture.json).
  const ROADS = /road|highway|street|path|rail|tunnel|bridge|aeroway|transit|ferry|building/i;
  // the bounds of a GeoJSON source of the story (fit: "coverage-2026" frames a still on what the satellite imaged)
  async function geoBounds(id) {
    const data = await fetch(DATA + layer(id).file).then((r) => r.json());
    const b = [180, 90, -180, -90];
    const walk = (c) => { if (typeof c[0] === "number") { b[0] = Math.min(b[0], c[0]); b[1] = Math.min(b[1], c[1]); b[2] = Math.max(b[2], c[0]); b[3] = Math.max(b[3], c[1]); } else c.forEach(walk); };
    for (const f of data.features || [data]) walk(f.geometry.coordinates);
    return box(b);
  }
  async function still(o = {}) {
    if (!STILL || !map) return false;
    stillOnly = o.only || null;
    if (o.pad != null) stillPad = typeof o.pad === "number" ? { top: o.pad, bottom: o.pad, left: o.pad, right: o.pad } : o.pad;
    const keep = o.labels == null ? null : new RegExp(o.labels || "^$", "i");
    for (const l of map.getStyle().layers) {
      if (OPACITY[l.id] || ["provinces", "province-pick"].includes(l.id) || l.type === "background") continue;
      const hide = ROADS.test(l.id) || (keep && l.type === "symbol" && !keep.test(l.id));
      map.setLayoutProperty(l.id, "visibility", hide ? "none" : "visible");
    }
    paint();
    const target = o.fit ? await geoBounds(o.fit) : o.bounds ? (typeof o.bounds === "string" ? PLACES[o.bounds] : box(o.bounds)) : PLACES[state.place];
    const cam = target && map.cameraForBounds(target, { padding: stillPad });
    if (cam) map.jumpTo(cam);
    return true;
  }
  if (STILL) $("stage-msg").insertAdjacentHTML("afterend", `<p class="still-credit">© OpenStreetMap contributors · OpenMapTiles · OpenFreeMap</p>`);

  window.__mozambiqueStory = { still, state, showHero, heroStop: () => heroStop(),
    setRp: (rp) => { state.rp = rp; bars(); paint(); }, goPlace: (place) => { state.place = place; moveTo(place, { reduced: false }); },
    meta: M, layers: L, map: () => map, scrolly, hero: heroState, heroFrameMs: FRAME_MS, fadeMs: FADE_MS, flyMs: FLY_MS, places: PLACES, managed: () => Object.keys(OPACITY) };
  document.body.dataset.ready = "1";
})();
