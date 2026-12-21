// Mozambique river flood, the story: cards on the left, one map beside them, chapters stepped through sideways
// (design of 20 Dec 2026, owner).
// Reads ../data/layers.json and ../data/meta.json (written by python -m flood_lab.page_mozambique) and types no number.
// The words come from story-text.html, filled by story-text.js; this file lays them out as chapters, runs the map and
// the charts. The page computes only date text and bar lengths.
//
// A chapter (<section class="chapter">) is one screen. Its items (<article class="item">) are its headlines: the item
// picked sets the map through data-place (country | chokwe | places | hotspot-<n>), data-layer (what the map shows) and
// data-rp ("min" | "default" | "max" | "sat"). The camera moves when the chapter or the place changes; within a place,
// layers crossfade over 400 ms (instant under reduced motion). The reader can zoom and drag the map at any time;
// "Reset the map" returns to the item's view.
// Address: #<chapter>, so a chapter can be linked.
// The chapter "The coast" also reads ../coastal/coastal.json (stage M15a, through story-text.js): its sea flood images
// (place "beira" is that file's Beira box). Without the file the chapter is not shown and the rest works as before.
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

  let L, M, T;
  try {
    T = await MozStoryText.load("./");
    ({ L, M } = T);
  } catch (e) {
    document.body.dataset.error = "data";
    $("chapters").innerHTML = `<p class="lede">The story's data did not load (${esc(e.message)}). Run python -m flood_lab.page_mozambique.</p>`;
    return;
  }
  $("chapters").replaceChildren(...T.chapters());
  T.fill(document);
  const S = M.story;
  const SAT = M.satellite;
  const C = T.C, K = T.coast;
  const RP = { min: L.periods[0], default: L.default_period, max: L.periods[L.periods.length - 1], sat: SAT.period, coastcmp: K ? Number(K.sr.rp) : L.default_period };
  const rpOf = (which) => RP[which] ?? Number(which);
  const layer = (id) => L.layers.find((l) => l.id === id);
  const layerOf = (group, view) => L.layers.find((l) => l.group === group && (l.view == null || l.view === view));
  const peopleAt = (rp) => S.people.by_period[String(rp)];
  const HOT = S.hotspots.places;
  const EV = S.events, SHOWN = EV.filter((e) => e.state === "shown");
  const E26 = SHOWN[SHOWN.length - 1];
  const PV = S.provinces, CROP = S.cropland;
  const state = { rp: RP.default, place: "country", layer: null, province: null, chapter: -1, item: null, visible: [] };

  // ---------- chapters and their headlines ----------
  const CHAPTERS = [...document.querySelectorAll("#chapters > section.chapter")];
  const itemsOf = (ch) => [...ch.querySelectorAll(":scope > .item")];
  let uid = 0;
  for (const ch of CHAPTERS) {
    ch.hidden = true;
    for (const item of itemsOf(ch)) {
      const h = item.querySelector(":scope > h2"), more = item.querySelector(":scope > .more");
      if (!h) continue; // the cover: no headline to pick, nothing folded
      const head = document.createElement("button");
      head.type = "button"; head.className = "head";
      head.append(...h.childNodes); h.append(head);
      head.onclick = () => { const was = state.item === item; pick(item); if (more) open(item, was ? !item.classList.contains("is-open") : true); };
      if (more) {
        more.id ||= `more-${++uid}`; more.hidden = true;
        const dots = document.createElement("button");
        dots.type = "button"; dots.className = "dots"; dots.setAttribute("aria-controls", more.id);
        dots.onclick = () => { pick(item); open(item, !item.classList.contains("is-open")); };
        item.insertBefore(dots, more);
        open(item, false);
      }
    }
  }
  function open(item, on) {
    const more = item.querySelector(":scope > .more"), dots = item.querySelector(":scope > .dots");
    if (!more) return;
    // one item open at a time, so the panel stays short
    if (on) for (const other of itemsOf(item.parentElement)) if (other !== item) open(other, false);
    item.classList.toggle("is-open", on); more.hidden = !on;
    dots.setAttribute("aria-expanded", String(on));
    dots.textContent = on ? "Show less" : "…";
    dots.setAttribute("aria-label", on ? "Show less" : "Show more");
  }
  function pick(item, o = {}) {
    const moved = item.dataset.place !== state.place || o.chapter;
    for (const other of itemsOf(item.parentElement)) other.classList.toggle("is-active", other === item);
    state.item = item;
    state.rp = rpOf(item.dataset.rp || "default");
    state.layer = item.dataset.layer || null;
    state.place = item.dataset.place || "country";
    bars(); paint();
    if (moved) moveTo(state.place, o.jump);
    $("reset").hidden = true;
  }
  const strip = $("strip");
  strip.innerHTML = CHAPTERS.map((ch, i) => `<button type="button" data-i="${i}"><span class="num">${i || ""}</span><span class="name">${esc(ch.dataset.title)}</span></button>`).join("");
  strip.onclick = (e) => { const b = e.target.closest("button"); if (b) go(Number(b.dataset.i)); };
  function go(i, o = {}) {
    i = Math.max(0, Math.min(CHAPTERS.length - 1, i));
    if (i === state.chapter) return;
    state.chapter = i;
    CHAPTERS.forEach((ch, k) => { ch.hidden = k !== i; });
    const ch = CHAPTERS[i];
    $("kicker").textContent = i ? `Chapter ${i} of ${CHAPTERS.length - 1} · ${ch.dataset.title}` : "";
    $("kicker").hidden = !i;
    for (const b of strip.children) { const on = Number(b.dataset.i) === i; b.setAttribute("aria-current", on ? "step" : "false"); if (on) b.scrollIntoView({ block: "nearest", inline: "nearest" }); }
    $("prev").disabled = i === 0; $("next").disabled = i === CHAPTERS.length - 1;
    for (const item of itemsOf(ch)) open(item, false);
    pick(itemsOf(ch)[0], { chapter: true, jump: o.jump });
    $("panel").scrollTop = 0;
    document.body.dataset.chapter = ch.dataset.chapter;
    if (!o.quiet && location.hash.slice(1) !== ch.dataset.chapter) history.replaceState(null, "", i ? `#${ch.dataset.chapter}` : location.pathname + location.search);
  }
  const fromHash = () => Math.max(0, CHAPTERS.findIndex((ch) => ch.dataset.chapter === location.hash.slice(1)));
  $("prev").onclick = () => go(state.chapter - 1);
  $("next").onclick = () => go(state.chapter + 1);
  addEventListener("hashchange", () => go(fromHash(), { quiet: true }));
  addEventListener("keydown", (e) => {
    if (e.altKey || e.ctrlKey || e.metaKey || e.target.closest("input, textarea, select")) return;
    if (e.key === "ArrowRight" || e.key === "PageDown") { go(state.chapter + 1); e.preventDefault(); }
    else if (e.key === "ArrowLeft" || e.key === "PageUp") { go(state.chapter - 1); e.preventDefault(); }
    else if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      // up and down step through the chapter's headlines
      const items = itemsOf(CHAPTERS[state.chapter]).filter((x) => x.querySelector(".head"));
      const k = items.indexOf(state.item) + (e.key === "ArrowDown" ? 1 : -1);
      if (items[k]) { pick(items[k]); items[k].querySelector(".head").focus({ preventScroll: true }); items[k].scrollIntoView({ block: "nearest" }); e.preventDefault(); }
    }
  });
  // a sideways swipe on the panel steps a chapter
  {
    let t0 = null;
    $("panel").addEventListener("touchstart", (e) => { t0 = e.touches.length === 1 ? { x: e.touches[0].clientX, y: e.touches[0].clientY } : null; }, { passive: true });
    $("panel").addEventListener("touchend", (e) => {
      if (!t0) return;
      const dx = e.changedTouches[0].clientX - t0.x, dy = e.changedTouches[0].clientY - t0.y; t0 = null;
      if (Math.abs(dx) > 60 && Math.abs(dx) > 2 * Math.abs(dy)) go(state.chapter + (dx < 0 ? 1 : -1));
    }, { passive: true });
  }

  // ---------- people per return period ----------
  function bars() {
    const max = Math.max(...L.periods.map((rp) => peopleAt(rp).total));
    $("bars").innerHTML = L.periods.map((rp) => {
      const v = peopleAt(rp).total, h = Math.max(2, Math.round((v / max) * 86));
      return `<button type="button" data-rp="${rp}" aria-pressed="${state.rp === rp}" aria-label="Once in ${rp} years: ${int(v)} people">`
        + `<span class="v">${int(v)}</span><span class="bar" style="height:${h}px"></span><span class="t">${rp}</span></button>`;
    }).join("");
  }
  $("bars").onclick = (e) => { const b = e.target.closest("button"); if (b) { state.rp = Number(b.dataset.rp); bars(); paint(); } };

  // ---------- provinces ----------
  function provinceBars() {
    const max = PV.ranked[0].people;
    $("province-bars").innerHTML = PV.ranked.map((r) => `<button type="button" data-name="${esc(r.name)}" aria-pressed="${state.province === r.name}">`
      + `<span class="n">${esc(r.name)}</span><span class="track"><span class="bar" style="width:${Math.max(1, Math.round((100 * r.people) / max))}%;--sw:var(${esc(PV.tokens[r.class])})"></span></span>`
      + `<span class="v">${int(r.people)}</span></button>`).join("");
  }
  $("province-bars").onclick = (e) => { const b = e.target.closest("button"); if (!b) return; state.province = state.province === b.dataset.name ? null : b.dataset.name; provinceBars(); paint(); };

  // ---------- map ----------
  let map = null;
  // the map has its own part of the screen, beside the cards; the padding keeps its subject clear of the arrows and the chip
  const pad = () => (narrow() ? { top: 48, left: 24, right: 24, bottom: 24 } : { top: 64, bottom: 40, left: 88, right: 88 });
  const box = (b) => [[b[0], b[1]], [b[2], b[3]]];
  const PLACES = { country: box(L.views.country.bounds), chokwe: box(L.views.chokwe.bounds) };
  if (C) PLACES.beira = box(C.beira.box);
  // the coastal images: the whole country at the chapter's period, and the three Beira maps
  const seaImage = (view, mapId, rp) => C && C.images.find((x) => x.view === view && x.map === mapId && x.return_period === rp);
  const SEA = C ? { country: seaImage("country", "aqueduct_1km", Number(K.rp)), "beira-aqueduct": seaImage("beira", "aqueduct_1km", C.beira.return_period),
    "beira-deltares90": seaImage("beira", "deltares_90m", C.beira.return_period) } : {};
  const SEA_DOTS_UNTIL = 8;
  // every coloured cell of a coastal image as a point with its class (the palette index: the class whose token colour it is)
  async function seaDots(img) {
    const el = new Image(); el.src = `../coastal/${img.file}`; await el.decode();
    const c = document.createElement("canvas"); c.width = el.width; c.height = el.height;
    const g = c.getContext("2d", { willReadFrequently: true }); g.drawImage(el, 0, 0);
    const px = g.getImageData(0, 0, c.width, c.height).data, G = img.grid, [w, , , n] = img.bounds;
    const tok = C.legend.classes.map((k) => [k.index, css(k.token).replace("#", "").match(/../g).map((h) => parseInt(h, 16))]);
    const features = [];
    let y = 0;
    for (let r = 0; r < G.rows; y += Number(G.row_repeats[r]), r++) for (let x = 0; x < c.width; x++) {
      const at = (y * c.width + x) * 4; if (px[at + 3] === 0) continue;
      const k = tok.reduce((b, t) => { const d = (px[at] - t[1][0]) ** 2 + (px[at + 1] - t[1][1]) ** 2 + (px[at + 2] - t[1][2]) ** 2; return d < b[1] ? [t[0], d] : b; }, [0, Infinity])[0];
      features.push({ type: "Feature", properties: { k }, geometry: { type: "Point", coordinates: [w + (x + 0.5) * G.col_deg, n - (r + 0.5) * G.row_deg] } });
    }
    return { type: "FeatureCollection", features };
  }
  for (const p of HOT) PLACES[`hotspot-${p.rank}`] = box(p.cell.bounds.map((v, i) => v + [-1, -1, 1, 1][i] * 0.6 * (p.cell.bounds[2] - p.cell.bounds[0])));
  // the three places together: their windows, with three more windows of margin
  {
    const w = HOT.map((p) => p.window), m = 3 * (w[0][2] - w[0][0]);
    PLACES.places = box([Math.min(...w.map((x) => x[0])) - m, Math.min(...w.map((x) => x[1])) - m, Math.max(...w.map((x) => x[2])) + m, Math.max(...w.map((x) => x[3])) + m]);
  }
  // rings: Chókwè (round the box of the detailed model) and the three places (round each place's window); a ring is
  // drawn on the ground, its radius half the diagonal of the box or of the square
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
    map = new maplibregl.Map({ container: "map", style: STYLE, bounds: PLACES[state.place] || PLACES.country, fitBoundsOptions: { padding: pad() },
      dragRotate: false, pitchWithRotate: false, touchPitch: false, keyboard: false,
      attributionControl: { compact: true, customAttribution: `Flood depth: JRC / Copernicus EMS global river flood maps ${M.versions.jrc_maps} · Population: GHSL · Cropland: ESA WorldCover · Boundaries: OCHA COD-AB · Satellite outline: Copernicus EMS (© European Union)${C ? ` · Sea flood: ${C.sources.filter((x) => x.provider && /aqueduct|deltares/.test(x.id)).map((x) => esc(x.provider)).join(", ")}` : ""}` } });
    map.touchZoomRotate.disableRotation();
    map.addControl(new maplibregl.NavigationControl({ showCompass: false }), "top-right");
    const ok = await new Promise((res) => { map.on("load", () => res(true)); map.on("error", () => {}); setTimeout(() => res(map.loaded()), 15000); });
    if (!ok) return false;
    document.querySelector(".maplibregl-ctrl-attrib.maplibregl-compact-show")?.classList.remove("maplibregl-compact-show");
    const fitZoom = map.cameraForBounds(PLACES.country, { padding: pad() }).zoom;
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
    // the sea, over the river extent (added after it, so drawn above it)
    for (const [k, img] of Object.entries(SEA)) if (img) addImage(`sea-${k}`, `../coastal/${img.file}`, img.coordinates, 0.95, before);
    if (C && SEA.country) {
      // at about 1 km the sea's squares are thinner than a screen pixel at the whole-country view, and the image drops
      // most of them; below zoom SEA_DOTS_UNTIL each wet square is drawn as a dot instead (its centre and class read from
      // the same image), above it the image itself
      map.setLayerZoomRange("sea-country", SEA_DOTS_UNTIL, 24);
      SEA.dots = await seaDots(SEA.country).catch(() => ({ type: "FeatureCollection", features: [] }));
      map.addSource("sea-country-dots", { type: "geojson", data: SEA.dots });
      map.addLayer({ id: "sea-country-dots", type: "circle", source: "sea-country-dots", maxzoom: SEA_DOTS_UNTIL, layout: { visibility: "none" },
        paint: { "circle-color": ["match", ["get", "k"], ...C.legend.classes.flatMap((c) => [c.index, css(c.token)]), css(C.legend.classes[0].token)],
          "circle-radius": ["interpolate", ["linear"], ["zoom"], 4, 1.8, SEA_DOTS_UNTIL, 2.6], "circle-opacity": 0, "circle-stroke-width": 0 } }, before);
      OPACITY["sea-country-dots"] = 0.95; KIND["sea-country-dots"] = "circle";
    }
    if (C) {
      const bb = C.beira.box;
      map.addSource("beira-box", { type: "geojson", data: { type: "Feature", properties: {}, geometry: { type: "LineString",
        coordinates: [[bb[0], bb[1]], [bb[2], bb[1]], [bb[2], bb[3]], [bb[0], bb[3]], [bb[0], bb[1]]] } } });
      map.addLayer({ id: "beira-box", type: "line", source: "beira-box", layout: { visibility: "none" }, paint: { "line-color": css("--ink"), "line-width": 1.5, "line-dasharray": [3, 2], "line-opacity": 0 } });
      OPACITY["beira-box"] = 1; KIND["beira-box"] = "line";
    }
    // provinces: shading, outlines (always), the province picked
    const geo = await fetch(DATA + layerOf("provinces").file).then((r) => r.json());
    // the central coast (place "coast-centre"): the sea's wet squares in the two provinces with the most sea-flooded land
    if (SEA.dots && SEA.dots.features.length) {
      const two = [...C.provinces].sort((a, b) => b.by_period[K.rp].area_km2 - a.by_period[K.rp].area_km2).slice(0, 2).map((p) => p.province);
      const boxes = geo.features.filter((f) => f.properties.kind === "outline" && two.includes(f.properties.name)).map((f) => {
        const pts = (f.geometry.type === "Polygon" ? [f.geometry.coordinates] : f.geometry.coordinates).flat(2);
        return [Math.min(...pts.map((q) => q[0])), Math.min(...pts.map((q) => q[1])), Math.max(...pts.map((q) => q[0])), Math.max(...pts.map((q) => q[1]))]; });
      const inside = SEA.dots.features.map((f) => f.geometry.coordinates).filter(([x, y]) => boxes.some((b) => x >= b[0] && x <= b[2] && y >= b[1] && y <= b[3]));
      if (inside.length) PLACES["coast-centre"] = box([Math.min(...inside.map((q) => q[0])), Math.min(...inside.map((q) => q[1])), Math.max(...inside.map((q) => q[0])), Math.max(...inside.map((q) => q[1]))]);
    }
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
    // cropland in squares of about 20 km: a square's area grows with the value, scaled with zoom
    const scaled = (factor, prop, min) => ["interpolate", ["exponential", 2], ["zoom"],
      fitZoom - 4, ["max", min, ["*", factor / 16, ["sqrt", ["get", prop]]]],
      fitZoom + 8, ["max", min, ["*", factor * 256, ["sqrt", ["get", prop]]]]];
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
        layout: { visibility: "none", "text-field": ["get", "name"], "text-font": font, "text-size": 15, "text-anchor": "bottom", "text-offset": [0, -0.3],
          "text-allow-overlap": true, "text-ignore-placement": true },
        paint: { "text-color": css("--ink"), "text-halo-color": "#ffffff", "text-halo-width": 2, "text-opacity": 0 } });
      OPACITY[`ring-${kind}`] = 1; KIND[`ring-${kind}`] = "line";
      OPACITY[`ring-${kind}-label`] = 1; KIND[`ring-${kind}-label`] = "text";
    }
    for (const id of Object.keys(OPACITY)) setTransition(id);
    // the reader moved the map: offer the way back to the item's view
    const moved = () => { $("reset").hidden = false; };
    for (const t of ["dragstart", "wheel", "dblclick", "touchmove"]) map.on(t, moved);
    for (const b of document.querySelectorAll(".maplibregl-ctrl-zoom-in, .maplibregl-ctrl-zoom-out")) b.addEventListener("click", moved);
    return true;
  }
  const PROPS = { raster: ["raster-opacity"], fill: ["fill-opacity"], line: ["line-opacity"], icon: ["icon-opacity"], text: ["text-opacity"], circle: ["circle-opacity"] };
  function setTransition(id) {
    const duration = reducedMotion.matches ? 0 : FADE_MS;
    for (const p of PROPS[KIND[id]]) map.setPaintProperty(id, `${p}-transition`, { duration, delay: 0 });
  }

  // what each data-layer shows, and the chip that names it
  const hotOf = (k) => HOT.find((p) => String(p.rank) === String(k));
  const where = () => (state.place === "country" ? "whole country" : state.place === "chokwe" ? L.views.chokwe.title : state.place === "places" ? "three places" : state.place === "beira" ? "Beira" : state.place === "coast-centre" ? "central coast" : (hotOf(state.place.split("-")[1]) || {}).name);
  const SHOW = {
    project: () => ["ring-chokwe", "ring-chokwe-label"],
    "project-extent": () => ["extent", "ring-chokwe", "ring-chokwe-label"],
    places: () => ["population", "extent", "ring-place", "ring-place-label"],
    observed: () => ["observed-2026", "coverage-2026"],
    population: () => ["population"],
    depth: () => ["depth-country", "water-country"],
    people: () => ["population", "extent"],
    provinces: () => ["provinces-fill", ...(state.province ? ["province-pick"] : [])],
    hotspot: () => (state.place === "chokwe" ? ["depth-frame", "water-frame", "hotspot-chokwe", "chokwe-box"] : [`${state.place}-frame`, state.place]),
    crop: () => ["extent", "crop-cells"],
    screen: () => ["extent", "rice-screen-country"],
    "screen-chokwe": () => ["rice-screen-chokwe", "chokwe-box"],
    "screen-observed": () => ["rice-screen-chokwe", "observed-2026", "coverage-2026"],
    satellite: () => ["satellite", "water-chokwe", "chokwe-box"],
    sea: () => ["sea-country", "sea-country-dots"],
    "sea-river": () => ["extent", "sea-country", "sea-country-dots"],
    "sea-beira": () => ["sea-beira-aqueduct", "beira-box"],
    "sea-beira-deltares": () => ["sea-beira-deltares90", "beira-box"],
  };
  const CHIP = {
    project: () => `<b>Mozambique</b> · ${esc(L.views.chokwe.title)} circled`,
    "project-extent": () => `<b>Model flood extent</b> · 1 in ${state.rp} years · ${esc(where())}`,
    places: () => `<b>People and flooded land</b> · 1 in ${state.rp} years · ${esc(where())}`,
    observed: () => `<b>Observed water</b> · ${E26 ? esc(day(E26.date)) : "[P]"} · ${esc(where())}`,
    population: () => `<b>People per km²</b> · ${esc(where())} · about 1 km`,
    depth: () => `<b>Flood depth</b> · 1 in ${state.rp} years · ${esc(where())}`,
    people: () => `<b>People and flooded land</b> · 1 in ${state.rp} years · ${esc(where())}`,
    provinces: () => `<b>People on flooded land by province</b> · 1 in ${PV.period} years`,
    hotspot: () => `<b>${esc(where())}</b> · people and depth · 90 m inside, about 1 km outside`,
    crop: () => `<b>Cropland on flooded land</b> · 1 in ${CROP.period} years · ${esc(where())}`,
    screen: () => `<b>Rice screen</b> · 1 in ${CROP.period} years · ${esc(where())}`,
    "screen-chokwe": () => `<b>Rice screen</b> · ${esc(where())} · 90 m`,
    "screen-observed": () => `<b>Rice screen and observed water</b> · ${esc(where())}`,
    satellite: () => `<b>Model 1 in ${SAT.period} years vs ${esc(day(SAT.acquired))}</b> · ${esc(where())}`,
    sea: () => `<b>Sea flood depth</b> · screening · 1 in ${K.rp} years · ${esc(where())} · about 1 km`,
    "sea-river": () => `<b>Sea over river flood extent</b> · screening · 1 in ${K.sr.rp} years · ${esc(where())}`,
    "sea-beira": () => `<b>Sea flood depth, ${esc(K.beira.a_title)}</b> · screening · 1 in ${K.beira.rp} years · ${esc(where())}`,
    "sea-beira-deltares": () => `<b>Sea flood depth, ${esc(K.beira.d90_title)}</b> · screening · 1 in ${K.beira.rp} years · ${esc(where())}`,
  };
  let shownRp = null;
  const fading = {};
  function paint() {
    const kind = state.layer || "depth";
    $("stage-chip").innerHTML = (CHIP[kind] || CHIP.depth)();
    state.visible = (SHOW[kind] || SHOW.depth)();
    if (!map || !map.getSource("depth-country")) return;
    if (shownRp !== state.rp) {
      for (const view of ["country", "chokwe"]) map.getSource(`depth-${view}`).updateImage({ url: imageUrl(view, "depth") });
      map.getSource("depth-frame").updateImage({ url: frameUrl("depth") });
      map.getSource("extent").updateImage({ url: DATA + layer("extent").files[String(state.rp)] });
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
  function moveTo(place, jump) {
    if (!map || !PLACES[place]) return;
    const cam = map.cameraForBounds(PLACES[place], { padding: pad() });
    if (!cam) return;
    if (jump || reducedMotion.matches) map.jumpTo(cam);
    else map.flyTo({ ...cam, duration: FLY_MS, essential: false });
  }
  $("reset").onclick = () => { moveTo(state.place); $("reset").hidden = true; };

  provinceBars();
  go(fromHash(), { quiet: true, jump: true });
  const ok = await makeMap();
  if (!ok) $("stage-msg").textContent = "The map could not be loaded: the map library or the background map did not answer. The story's text and figures work without it.";
  reducedMotion.addEventListener?.("change", () => { if (map) for (const id of Object.keys(OPACITY)) setTransition(id); });
  paint();
  addEventListener("resize", () => { if ($("reset").hidden) moveTo(state.place, true); });

  window.__mozambiqueStory = { state, go, pick, open, chapters: CHAPTERS,
    setRp: (rp) => { state.rp = rp; bars(); paint(); }, meta: M, layers: L, map: () => map, fadeMs: FADE_MS, flyMs: FLY_MS, places: PLACES, managed: () => Object.keys(OPACITY) };
  document.body.dataset.ready = "1";
})();
