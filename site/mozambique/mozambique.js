// Mozambique river flood, the Explorer: a notebook on the map (design of 20 Dec 2026). Same shell as the story
// (story/story.css): the map fills the screen, the panel on the left holds one section at a time, the strip along the
// bottom is a tab bar (and the left and right keys; #<section> in the address). A layer control on the map lets the
// reader combine layers freely; choosing a section sets its defaults.
//
// Reads data/layers.json and data/meta.json (written by python -m flood_lab.page_mozambique) and types no number. The
// page computes only date text, bar lengths, the sum of the file sizes and, for its smoke test, the count of coloured
// cells in one image (countWet). Map code copied from story/story.js (image layers, rings, crop squares, provinces,
// crossfades) and from the earlier map page (the 90 m view when zoomed in near Chókwè). The population circles
// (people-cells) are not drawn: the 1 km population map replaced them (owner).
"use strict";
(async () => {
  const LIB = "https://cdn.jsdelivr.net/npm/maplibre-gl@6.16.0/dist/maplibre-gl.mjs";
  const LIB_CSS = "https://cdn.jsdelivr.net/npm/maplibre-gl@6.16.0/dist/maplibre-gl.css";
  const STYLE = "https://tiles.openfreemap.org/styles/positron";
  const DATA = "data/";
  const FADE_MS = 300, FLY_MS = 1200;

  const $ = (id) => document.getElementById(id);
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
  const int = (v) => Number(v).toLocaleString("en-GB");
  const pct = (x) => `${Math.round(100 * x)}%`;
  const css = (name) => getComputedStyle(document.documentElement).getPropertyValue(name).trim();
  const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  const day = (iso) => { const d = new Date(`${String(iso).slice(0, 10)}T00:00:00Z`); return `${d.getUTCDate()} ${MONTHS[d.getUTCMonth()]} ${d.getUTCFullYear()}`; };
  const list = (xs) => xs.length < 2 ? xs.join("") : `${xs.slice(0, -1).join(", ")} and ${xs[xs.length - 1]}`;
  const upper = (s) => s.charAt(0).toUpperCase() + s.slice(1);
  const words = (k) => upper(String(k).replace(/_/g, " "));
  const narrow = () => matchMedia("(max-width: 760px)").matches;
  const reducedMotion = matchMedia("(prefers-reduced-motion: reduce)");
  const ext = (href, text) => `<a href="${esc(href)}" target="_blank" rel="noopener">${text} ↗</a>`;
  const sw = (token, cls = "") => `<span class="sw ${cls}" style="--sw:var(${esc(token)})"></span>`;
  const ramp = (classes) => classes.map((c) => sw(c.token)).join("");
  const span = (classes) => `lightest ${esc(classes[0].label)}, darkest ${esc(classes.at(-1).label)}`;

  let L, M;
  try {
    [L, M] = await Promise.all(["layers.json", "meta.json"].map((f) => fetch(DATA + f).then((r) => { if (!r.ok) throw new Error(f); return r.json(); })));
  } catch (e) {
    document.body.dataset.error = "data";
    $("loading").textContent = `The page's data did not load (${e.message}). Run python -m flood_lab.page_mozambique.`;
    return;
  }

  // ---------- the data, by name ----------
  const S = M.story, SAT = M.satellite, PV = S.provinces, CROP = S.cropland, R = S.rice_screen, RC = R.check, H = S.hotspots;
  const HOT = H.places, HP = H.parameters.period, CHOKWE = L.views.chokwe.title;
  const EV = S.events, SHOWN = EV.filter((e) => e.state === "shown"), E26 = SHOWN[SHOWN.length - 1];
  const sources = new Map(L.sources.map((s) => [s.id, s]));
  const JRC = sources.get("jrc-flood-maps");
  const layer = (id) => L.layers.find((l) => l.id === id);
  const layerOf = (group, view) => L.layers.find((l) => l.group === group && (l.view == null || l.view === view));
  const per = (rp) => M.computed.periods[String(rp)];
  const peopleAt = (rp) => S.people.by_period[String(rp)];
  const item = (id) => M.exposure.items.find((x) => x.id === id);
  const DEPTH = layerOf("depth", "country").legend, WATER = layerOf("water", "country").legend;
  const POP = S.population.legend;
  const recordUrl = (file) => `../${String(file).replace(/^site\//, "")}`;
  $("disclaimer").textContent = M.disclaimer;

  // ---------- state ----------
  // on: the layers the reader has switched on (keys of LAYERS); place: where the camera goes for the section or the
  // place picked; detail: the camera is zoomed in on the Chókwè box, so the 90 m layers show there; hot: the place
  // whose 90 m close-up is shown; view: the view chip picked inside a section.
  const state = { section: -1, rp: L.default_period, on: new Set(), place: "country", detail: false, hot: null, province: null, view: null };

  // ---------- layers the reader can switch ----------
  const rice = () => (state.detail ? layer("rice-screen-chokwe") : layer("rice-screen-country")).legend;
  const LAYERS = [
    { key: "depth", name: "Flood depth", swatch: () => ramp(DEPTH.classes),
      key_: () => [[ramp(DEPTH.classes), `${esc(DEPTH.title)}, once in ${state.rp} years: ${span(DEPTH.classes)}`],
        [sw(WATER.classes[0].token), `${esc(WATER.title)}: ${esc(WATER.classes[0].label)}`]] },
    { key: "extent", name: "Flood extent", swatch: () => sw("--c0", "faint"), key_: () => [[sw("--c0", "faint"), `Model flood extent, once in ${state.rp} years`]] },
    { key: "population", name: "People per km²", swatch: () => ramp(POP.classes),
      key_: () => [[ramp(POP.classes), `${esc(POP.title)} (${esc(sources.get("ghsl-pop").short)}): ${span(POP.classes)}`]] },
    { key: "crop", name: "Cropland squares", swatch: () => sw(CROP.colour, "square"),
      key_: () => [[sw(CROP.colour, "square"), `Cropland on land that floods once in ${CROP.period} years, per square about ${S.people.cell_km} km across; area grows with hectares`]] },
    { key: "rice", name: "Rice screen", swatch: () => ramp(layer("rice-screen-country").legend.classes),
      key_: () => [[ramp(rice().classes), `Rice screen, once in ${CROP.period} years. ${esc(rice().title)}: ${span(rice().classes)}`]] },
    { key: "provinces", name: "Provinces by people", swatch: () => ramp(PV.tokens.map((token) => ({ token }))),
      key_: () => PV.tokens.map((t, i) => [sw(t), `${esc(PV.labels[i])} people on flooded land (province, once in ${PV.period} years)`]) },
    { key: "satellite", name: "Satellite check", swatch: () => ramp(SAT.image.legend),
      key_: () => SAT.image.legend.map((x) => [sw(x.token), `${esc(x.label)} (map once in ${SAT.period} years)`]) },
    { key: "observed", name: "Observed water", swatch: () => sw("--obs", "obs"),
      key_: () => [[sw("--obs", "obs"), `Water seen by the satellite, ${E26 ? esc(day(E26.date)) : "[P]"}`], [`<span class="sw edge"></span>`, "Edge of the satellite image"]] },
    { key: "closeup", name: "Place close-up, 90 m", swatch: () => ramp(H.legend.people),
      key_: () => [[ramp(H.legend.people), `People per km² on flooded land, once in ${HP} years, 90 m: ${span(H.legend.people)}`],
        ...(state.on.has("depth") ? [] : [[ramp(H.legend.depth), `Depth under them: ${span(H.legend.depth)}`], [sw(H.legend.water.token), "Permanent water"]])] },
    { key: "rings", name: "Places circled", swatch: () => `<span class="sw ring"></span>`, key_: () => [[`<span class="sw ring"></span>`, `The ${HOT.length} places and ${esc(CHOKWE)}`]] },
  ];
  const LKEY = new Map(LAYERS.map((x) => [x.key, x]));

  // ---------- sections ----------
  const SECTIONS = [
    { id: "flood", title: "Flood", place: "country", on: ["depth"] },
    { id: "people", title: "People", place: "country", on: ["population", "extent"] },
    { id: "crop", title: "Cropland and rice", place: "country", on: ["extent", "crop"], rp: CROP.period, view: "crop" },
    { id: "places", title: "Places", place: "places", on: ["population", "extent", "rings"], rp: HP },
    { id: "check", title: "Satellite check", place: "chokwe", on: ["satellite"], rp: SAT.period, view: "satellite" },
    { id: "method", title: "Method and data", place: "country", on: ["depth"], rp: L.default_period },
  ];

  const keyHTML = () => {
    const rows = LAYERS.filter((x) => state.on.has(x.key)).flatMap((x) => x.key_());
    rows.push([`<span class="sw line"></span>`, "Province outline"]);
    if (state.province) rows.push([`<span class="sw line strong"></span>`, `${esc(state.province)}, outlined`]);
    return `<ul class="key">${rows.map(([s, label]) => `<li>${s}<span>${label}</span></li>`).join("")}</ul>`;
  };
  const tiles = (rows) => `<ul class="tiles">${rows.map(([n, k, attr = ""]) => `<li><span class="n"${attr}>${n}</span><span class="k">${k}</span></li>`).join("")}</ul>`;
  const table = (head, rows, mark = () => false) => `<div class="tscroll"><table class="ex-table"><thead><tr>${head.map((h) => `<th scope="col">${h}</th>`).join("")}</tr></thead><tbody>`
    + rows.map((r, i) => `<tr${mark(i) ? ' class="on"' : ""}><th scope="row">${r[0]}</th>${r.slice(1).map((c) => `<td>${c}</td>`).join("")}</tr>`).join("") + `</tbody></table></div>`;
  const details = (k, summary, body, cls = "values") => `<details class="${cls}" data-k="${k}"><summary>${summary}</summary>${body}</details>`;
  const bars = (value, label) => {
    const max = Math.max(...L.periods.map(value));
    return `<div class="bars ex-bars" role="group" aria-label="Pick a return period">` + L.periods.map((rp) => {
      const v = value(rp), h = Math.max(2, Math.round((v / max) * 86));
      return `<button type="button" data-act="rp" data-rp="${rp}" aria-pressed="${state.rp === rp}" aria-label="Once in ${rp} years: ${int(v)} ${label}">`
        + `<span class="v">${int(v)}</span><span class="bar" style="height:${h}px"></span><span class="t">${rp}</span></button>`;
    }).join("") + `</div>`;
  };
  const chips = (opts) => `<div class="chips" role="group" aria-label="What the map shows">${opts.map(([v, label]) => `<button type="button" class="chip" data-act="view" data-view="${v}" aria-pressed="${state.view === v}">${esc(label)}</button>`).join("")}</div>`;
  const rpNote = (period) => (state.rp !== period ? `<p class="fine ex-note">These figures are for a flood once in ${period} years; the map shows once in ${state.rp} years.</p>` : "");

  const SEC = {
    flood() {
      const p = per(state.rp), A = M.reference_area;
      return `<h2>${int(p.land_km2)} km² of land under water, once in ${state.rp} years</h2>
        <p class="lede">Blue is the modelled depth of a river flood that comes once in ${state.rp} years on average: a 1 in ${state.rp} chance of being reached or exceeded in any year. Pick another return period on the chart or on the map.</p>
        ${keyHTML()}
        ${bars((rp) => per(rp).land_km2, "km² of land under water")}
        <p class="fine">Land under water, km², by return period in years. Bars start at zero.</p>
        <button type="button" class="btn" data-act="closer">${state.detail ? "Back to the whole country" : `Look closer: ${esc(CHOKWE)} at 90 m`}</button>
        ${tiles([[int(p.land_km2), "km² of land under water", ` data-fig="land"`], [int(p.area_in_permanent_water_km2), "km² of permanent lakes and rivers also given a depth"],
          [int(p.wet_cells_1km), "squares of about 1 km with water"], [int(p.chokwe_land_km2), `km² of land under water in the ${esc(CHOKWE)} box`]])}
        ${A && p.reference_ratio != null ? `<p data-fig="compare">About <b>${esc(p.reference_ratio)}</b> times the area of ${esc(A.name)} (${ext(A.source_url, esc(A.source_title))}).</p>` : ""}
        ${details("flood-table", "All return periods", table(["Once in … years", "Land under water, km²", "With permanent water, km²", "Squares of about 1 km with water", `Land under water in the ${esc(CHOKWE)} box, km²`],
          L.periods.map((rp) => [rp, int(per(rp).land_km2), int(per(rp).area_km2), int(per(rp).wet_cells_1km), int(per(rp).chokwe_land_km2)]), (i) => L.periods[i] === state.rp))}
        ${details("flood-about", "What the map shows, and what it leaves out", `<div class="cap">
          <p><b>Map:</b> modelled river flood depth in the publisher's ${DEPTH.classes.length} classes, and permanent water in grey. Each square is about 1 km and shows the deepest water in it; zoomed in on the ${esc(CHOKWE)} box, every 90 m pixel. A model, not an observation.</p>
          <ul class="limits">${JRC.caveats.map((c) => `<li>${esc(c)}</li>`).join("")}</ul></div>`, "caption")}`;
    },
    people() {
      const rp = state.rp, it = (id) => item(id);
      const counts = M.exposure.items.map((x) => x.values ? [int(x.values[String(rp)]), `${esc(x.label)} on flooded land`] : [`–`, `${esc(x.label)}: ${esc(x.status || "not computed")}`]);
      const maxP = PV.ranked[0].people;
      const limits = [...(M.exposure.caveats || []), ...M.exposure.items.filter((x) => x.note).map((x) => x.note),
        `Publisher's spurious-depth areas: ${M.exposure.spurious_depth_mask}.`, `Clipped to ${S.clipped_to}.`];
      return `<h2>${int(peopleAt(rp).total)} people live on land that floods once in ${rp} years</h2>
        <p class="lede">Orange is people per km² in squares of about 1 km; faint blue is the land the flood reaches. Where the two meet, people live on flooded land. Screening, not a forecast.</p>
        ${keyHTML()}
        ${bars((r) => peopleAt(r).total, "people on flooded land")}
        <p class="fine">People on flooded land, by return period in years. Bars start at zero.</p>
        ${tiles([[int(peopleAt(rp).total), "people on flooded land", ` data-fig="people"`], ...counts.slice(1), [int(S.population.total), `people in Mozambique (${esc(sources.get("ghsl-pop").short)}, modelled)`]])}
        <h3>By province, once in ${PV.period} years</h3>
        <p class="fine">Pick a province to outline it on the map.</p>
        <div class="hbars" role="group" aria-label="People on flooded land by province">${PV.ranked.map((r) => `<button type="button" data-act="province" data-name="${esc(r.name)}" aria-pressed="${state.province === r.name}">`
          + `<span class="n">${esc(r.name)}</span><span class="track"><span class="bar" style="width:${Math.max(1, Math.round((100 * r.people) / maxP))}%;--sw:var(${esc(PV.tokens[r.class])})"></span></span>`
          + `<span class="v">${int(r.people)}</span></button>`).join("")}</div>
        <p class="fine">${esc(PV.top.names.length)} provinces, ${esc(list(PV.top.names))}, hold ${int(PV.top.people)} of the ${int(PV.national)} (${pct(PV.top.share)}).</p>
        ${rpNote(PV.period)}
        ${details("people-table", "All return periods", table(["Once in … years", ...M.exposure.items.filter((x) => x.values).map((x) => esc(x.label))],
          L.periods.map((r) => [r, ...M.exposure.items.filter((x) => x.values).map((x) => int(x.values[String(r)]))]), (i) => L.periods[i] === rp))}
        ${details("people-provinces", "Province values", table(["Province", "People on flooded land"], [...PV.ranked.map((r) => [esc(r.name), int(r.people)]), ["Mozambique", int(PV.national)]])
          + `<p class="fine">${esc(PV.note)}</p>`)}
        ${details("people-limits", "Limits of these counts", `<ul class="limits">${limits.map((l) => `<li>${esc(l)}</li>`).join("")}</ul>
          <p class="fine">From stage ${esc(M.exposure.stage)} of the study: ${ext(M.exposure.report, "how the counts were made")}</p>`, "caption")}`;
    },
    crop() {
      const crop = item("cropland");
      return `<h2>${int(CROP.total_ha)} ha of cropland on land that floods once in ${CROP.period} years</h2>
        <p class="lede">Green squares add up the cropland on flooded land in squares about ${S.people.cell_km} km across; the bigger the square, the more hectares. The rice screen marks cropland under deep water.</p>
        ${chips([["crop", "Cropland squares"], ["rice", "Rice screen"], ["rice-chokwe", `Rice screen at ${CHOKWE}, 90 m`]])}
        ${keyHTML()}
        ${tiles([[int(CROP.total_ha), "ha of cropland on flooded land", ` data-fig="crop"`], [int(R.total_ha), `ha under ${esc(R.depth_m)} m of water or more (the rice screen)`],
          [pct(R.share_of_cropland_in_water), "of the cropland on flooded land is in the screen"], [int(CROP.cells), "squares drawn on the map"]])}
        ${rpNote(CROP.period)}
        ${crop && crop.values ? details("crop-table", "Cropland on flooded land, every return period", table(["Once in … years", esc(crop.label)], L.periods.map((r) => [r, int(crop.values[String(r)])]), (i) => L.periods[i] === CROP.period)) : ""}
        <h3>The rice screen</h3>
        <p>${esc(R.what)}</p>
        <p class="fine"><span class="p" title="Placeholder: not a sourced value">[P]</span> The ${esc(R.depth_m)} m depth is a ${esc(R.depth_status)}.</p>
        ${RC ? `<h3>Checked against a rice map at ${esc(CHOKWE)}</h3>
          ${tiles([[int(RC.fao_rice_ha), "ha of rice on FAO's map", ` data-fig="fao"`], [int(RC.screen_ha), "ha the screen flags there"],
            [pct(RC.share_of_fao_rice_flagged), "of FAO's rice is flagged by the screen"], [pct(RC.share_of_screen_on_fao_rice), "of what the screen flags is FAO's rice"]])}
          <p class="fine">Against the ${esc(RC.against)}, inside ${esc(RC.scheme)} (${int(RC.scheme_km2)} km²). ${pct(RC.share_of_fao_rice_on_cropland)} of FAO's rice lies on pixels the land-cover map calls cropland. ${esc(upper(RC.how))}. ${ext(RC.source_url, "FAO's map")}</p>` : `<p>The screen has not been checked against a rice map yet.</p>`}
        ${details("crop-dropped", "Squares not drawn", `<p class="fine">Squares under ${int(CROP.min_ha)} ha are not drawn: ${int(CROP.dropped_ha)} ha in ${int(CROP.dropped_cells)} squares. The totals include them.</p>`, "caption")}`;
    },
    places() {
      const picked = state.hot;
      const rows = HOT.map((p) => ({ k: String(p.rank), rank: p.rank, name: p.name, people: p.people, ha: p.cropland_ha }));
      rows.push({ k: "chokwe", rank: "·", name: H.chokwe.name, people: H.chokwe.people, ha: H.chokwe.cropland_ha });
      const pickedRow = rows.find((r) => r.k === picked);
      const about = !pickedRow ? "" : picked === "chokwe"
        ? `<p class="ex-pick"><b>${esc(H.chokwe.name)}</b>: not picked by the rule; ${esc(H.chokwe.why)}. ${int(H.chokwe.people)} people and ${int(H.chokwe.cropland_ha)} ha of cropland on land that floods once in ${HP} years in the box.</p>`
        : `<p class="ex-pick"><b>${esc(pickedRow.name)}</b>: place ${pickedRow.rank} of ${HOT.length}. In this square, about ${H.parameters.cell_km} km across, ${int(pickedRow.people)} people and ${int(pickedRow.ha)} ha of cropland lie on land that floods once in ${HP} years. The close-up shows every 90 m pixel inside the window around it.</p>`;
      return `<h2>${HOT.length} places where many people live on flooded land</h2>
        <p class="lede">Squares about ${H.parameters.cell_km} km across with the most people on land that floods once in ${HP} years, one per ${esc(H.parameters.one_per)}; and ${esc(H.chokwe.name)}, ${esc(H.chokwe.why)}. Pick one to fly there and see it at 90 m.</p>
        ${keyHTML()}
        <div class="tscroll"><table class="ex-table places-table"><thead><tr><th scope="col">#</th><th scope="col">Place</th><th scope="col">People on flooded land</th><th scope="col">Cropland, ha</th></tr></thead><tbody>
          ${rows.map((r) => `<tr${r.k === picked ? ' class="on"' : ""}><td>${r.rank}</td><th scope="row"><button type="button" class="linkish" data-act="hot" data-hot="${r.k}" aria-pressed="${r.k === picked}">${esc(r.name)}</button></th><td data-fig="hot-${r.k}">${int(r.people)}</td><td>${int(r.ha)}</td></tr>`).join("")}
        </tbody></table></div>
        ${about}
        ${picked ? `<button type="button" class="btn" data-act="places-all">Back to all places</button>` : ""}
        ${rpNote(HP)}
        ${details("places-rule", "How the places were picked", `<div class="cap"><p>${esc(H.rule)}</p>${table(["Parameter", "Value"], Object.entries(H.parameters).map(([k, v]) => [esc(words(k)), esc(v)]))}</div>`, "caption")}`;
    },
    check() {
      const s = SAT.scores, iv = SAT.intervals, r = (x) => `${x.low.toFixed(2)}–${x.high.toFixed(2)}`, rp = (x) => `${pct(x.low)}–${pct(x.high)}`;
      const acquired = String(SAT.acquired);
      return `<h2>Agreement ${s.csi.toFixed(2)} with the water a satellite saw on ${esc(day(acquired))}</h2>
        <p class="lede">The published map for a flood once in ${SAT.period} years, scored against the satellite's flood outline at ${esc(CHOKWE)}, where the satellite imaged the box. On this scale 1 is perfect agreement.</p>
        ${chips([["satellite", "Map against satellite"], ["observed", "Observed water only"]])}
        ${keyHTML()}
        ${tiles([[s.csi.toFixed(2), `agreement (critical success index); 95% range ${r(iv.csi)}`, ` data-fig="csi"`],
          [pct(s.hit_rate), `of the satellite's flood is on the map; range ${rp(iv.hit_rate)}`],
          [pct(s.false_alarm_ratio), `of the map's flood was seen dry; range ${rp(iv.false_alarm_ratio)}`],
          [s.bias.toFixed(2), `times as many pixels flooded on the map as seen flooded (bias); range ${r(iv.bias)}`],
          [SAT.terrain_fill.csi.toFixed(2), `agreement of a terrain-only guess; range ${r(SAT.terrain_fill.interval)}`],
          [`+${SAT.paired_csi_difference.value.toFixed(2)}`, `the map's agreement over the terrain-only guess; range ${r(SAT.paired_csi_difference.interval)}`]])}
        <p>The satellite saw <b>${int(SAT.observed_km2)} km²</b> of water. Its image covers ${pct(SAT.share_of_box)} of the ${esc(CHOKWE)} box. Sensor: ${esc(SAT.sensors.join(", "))}; image of ${esc(day(acquired))}, ${esc(acquired.slice(11, 16))}.</p>
        <h3>What the scores mean</h3>
        <ul class="limits">
          <li>Agreement (critical success index) is the share of pixels flooded on both among those flooded on either.</li>
          <li>Bias above 1 means the map draws more water than the satellite saw.</li>
          <li>For comparison, a terrain-only guess is scored the same way.</li>
          <li>The ranges are 95% intervals. The image is used only to check the map, never to tune it.</li>
          ${(sources.get("copernicus-ems").caveats || []).map((c) => `<li>${esc(c)}</li>`).join("")}
        </ul>
        <h3>Floods at ${esc(CHOKWE)}</h3>
        <ul class="limits">${[...EV].reverse().map((e) => `<li><b>${esc(e.month)} ${esc(e.year)}</b>: ${e.state === "shown" ? `outline shown${e.scored ? " and scored" : ""} (${esc(e.source)})` : esc(e.note || e.state)}</li>`).join("")}</ul>
        <p class="fine">${esc(SAT.service)}, product ${esc(SAT.product)}: ${ext(SAT.product_url, "the outline")} · ${ext(SAT.report, "the scoring report")} · ${ext(recordUrl(SAT.record.file), `record ${esc(SAT.record.id.toUpperCase())}`)}</p>`;
    },
    method() {
      const files = Object.entries(M.bytes), mb = files.reduce((a, [, b]) => a + b, 0) / 1e6;
      const created = M.from_record.find((x) => x.name === "record_created_at");
      const checks = S.checks.people_in_water;
      return `<h2>How the map was made</h2>
        <p class="lede">Every figure on this page is read from the study's records by the page generator; none is typed by hand.</p>
        ${keyHTML()}
        ${tiles([[esc(day(M.built_at)), "built", ` data-fig="built"`], [`${esc(M.seconds)} s`, "to build"], [`${mb.toFixed(1)} MB`, `in ${files.length} files`], [int(M.crc.matched_pixels), "pixels matched by crc-sdk"]])}
        <h3>Built with Climate Risk Commons</h3>
        <p>crc-sdk ${esc(M.crc.sdk_version)} reads the ${esc(JRC.short)} with this call (<code>${esc(M.crc.file)}</code>, <code>${esc(M.crc.function)}</code>, lines ${esc(M.crc.lines.join("–"))}):</p>
        <pre class="code"><code>${esc(M.crc.call)}</code></pre>
        <p>Checked on ${esc(day(M.crc.checked_on))}: the ${int(M.crc.matched_pixels)} pixels it returned in the test box (${esc(M.crc.box.join(", "))}) were compared with ${esc(M.crc.compared_with)}. Reading the whole country through the call is slow, so the images, areas and charts are drawn from the same published files by that reader.</p>
        <p class="crc-close">${ext("https://github.com/RiskThinking/crc-sdk", "crc-sdk on GitHub")}</p>
        <h3>Versions</h3>
        ${table(["What", "Version"], Object.entries(M.versions).map(([k, v]) => [esc(k), esc(v)]))}
        <h3>How each figure was computed</h3>
        ${table(["Figure", "How"], Object.entries(M.computed.how).map(([k, v]) => [`<code>${esc(k)}</code>`, esc(v)]))}
        ${details("method-params", "Parameters of the generator", table(["Parameter", "Value"], Object.entries(M.parameters).map(([k, v]) => [esc(words(k)), esc(Array.isArray(v) ? v.join(", ") : v)])))}
        ${details("method-record", `Read from record ${esc(M.record.id.toUpperCase())}`, table(["Name", "Value"], M.from_record.map((x) => [`<code>${esc(x.name)}</code>`, esc(typeof x.value === "number" ? int(x.value) : x.value)])))}
        ${details("method-checks", "Checks at build", table(["Once in … years", "People on flooded land, here", "In the record"], Object.entries(checks).map(([k, v]) => [esc(k), int(Math.round(v.here)), int(Math.round(v.record))]))
          + `<p class="fine">Reference: <code>${esc(M.reference.name)}</code> = ${int(M.reference.value)}, ${esc(M.reference.how)}. ${esc(S.checks.rice_screen_ha.note)}.</p>`)}
        <h3>Sources</h3>
        <ul class="ex-sources">${L.sources.map((s) => `<li><b>${esc(s.title)}</b>, ${esc(s.provider)}. <span class="fine">Licence: ${esc(s.licence)}. Data added ${esc(day(s.added))}${s.updated !== s.added ? `, updated ${esc(day(s.updated))}` : ""}.</span>`
          + `${s.status === "draft" ? ` <span class="ex-status" title="Not reviewed yet">Draft</span>` : ""}${(s.caveats || []).length ? `<ul class="limits">${s.caveats.map((c) => `<li>${esc(c)}</li>`).join("")}</ul>` : ""}</li>`).join("")}</ul>
        <h3>Limits</h3>
        <ul class="limits" data-fig="limits">${M.limitations.map((l) => `<li>${esc(l)}</li>`).join("")}</ul>
        <h3>Records and reports</h3>
        <ul class="limits">
          <li>${ext(M.how_computed, "How computed")}: the flood maps, record ${esc(M.record.id.toUpperCase())} of ${esc(day(created ? created.value : M.built_at))} (${ext(recordUrl(M.record.file), "record")})</li>
          <li>${ext(M.exposure.report, "People and cropland")}: record ${esc(M.exposure.record.id.toUpperCase())} (${ext(recordUrl(M.exposure.record.file), "record")})</li>
          <li>${ext(SAT.report, "The satellite check")}: record ${esc(SAT.record.id.toUpperCase())} (${ext(recordUrl(SAT.record.file), "record")})</li>
          <li>${ext(M.generator, "The page generator")}</li>
          <li><a href="../flood/tests/">Test gallery</a> · <a href="story/">The story</a></li>
        </ul>`;
    },
  };

  // ---------- panel ----------
  const host = $("sections");
  function render() {
    const sec = SECTIONS[state.section];
    const open = new Set([...host.querySelectorAll("details[data-k]")].filter((d) => d.open).map((d) => d.dataset.k));
    const top = $("panel").scrollTop;
    host.innerHTML = `<section class="chapter ex-sec" data-sec="${sec.id}"><article class="item is-active">${SEC[sec.id]()}</article></section>`;
    for (const d of host.querySelectorAll("details[data-k]")) d.open = open.has(d.dataset.k);
    $("panel").scrollTop = top;
    layerbox();
    paint();
  }
  host.addEventListener("click", (e) => {
    const b = e.target.closest("[data-act]");
    if (!b) return;
    const act = b.dataset.act;
    if (act === "rp") setRp(Number(b.dataset.rp));
    else if (act === "province") { state.province = state.province === b.dataset.name ? null : b.dataset.name; render(); }
    else if (act === "closer") { const to = state.detail ? "country" : "chokwe"; state.place = to; moveTo(to); if (!map) { state.detail = to === "chokwe"; render(); } }
    else if (act === "hot") pickHot(b.dataset.hot);
    else if (act === "places-all") { state.hot = null; state.on.delete("closeup"); state.place = "places"; render(); moveTo("places"); }
    else if (act === "view") setView(b.dataset.view);
  });
  function setRp(rp) { state.rp = rp; render(); }
  function pickHot(k) {
    state.hot = k; state.rp = HP;
    for (const x of ["closeup", "depth"]) state.on.add(x);
    for (const x of ["population", "extent"]) state.on.delete(x);
    state.place = k === "chokwe" ? "chokwe" : `hotspot-${k}`;
    render(); moveTo(state.place);
  }
  function setView(v) {
    state.view = v;
    const sets = { crop: ["extent", "crop"], rice: ["extent", "rice"], "rice-chokwe": ["rice"], satellite: ["satellite"], observed: ["observed"] };
    state.on = new Set(sets[v]);
    const place = v === "rice-chokwe" || v === "satellite" || v === "observed" ? "chokwe" : "country";
    const moved = place !== state.place; state.place = place;
    render(); if (moved) moveTo(place);
  }

  // ---------- the layer control ----------
  function layerbox() {
    $("rp-seg").innerHTML = L.periods.map((rp) => `<button type="button" data-rp="${rp}" aria-pressed="${state.rp === rp}" aria-label="Once in ${rp} years">${rp}</button>`).join("");
    $("lb-list").innerHTML = LAYERS.map((x) => `<li><label><input type="checkbox" data-key="${x.key}"${state.on.has(x.key) ? " checked" : ""}><span class="lb-sw">${x.swatch()}</span><span>${esc(x.name)}</span></label></li>`).join("");
  }
  $("rp-seg").onclick = (e) => { const b = e.target.closest("button"); if (b) setRp(Number(b.dataset.rp)); };
  $("lb-list").onchange = (e) => {
    const k = e.target.dataset.key; if (!k) return;
    if (e.target.checked) state.on.add(k); else state.on.delete(k);
    if (k === "closeup" && e.target.checked && !state.hot) state.hot = String(HOT[0].rank);
    state.view = null;
    render();
  };

  // ---------- sections from the strip, the keys and the address ----------
  const strip = $("strip");
  strip.innerHTML = SECTIONS.map((s, i) => `<button type="button" data-i="${i}"><span class="num"></span><span class="name">${esc(s.title)}</span></button>`).join("");
  strip.onclick = (e) => { const b = e.target.closest("button"); if (b) go(Number(b.dataset.i)); };
  function go(i, o = {}) {
    i = Math.max(0, Math.min(SECTIONS.length - 1, i));
    if (i === state.section && !o.force) return;
    const sec = SECTIONS[i];
    state.section = i;
    state.on = new Set(sec.on);
    if (sec.rp != null) state.rp = sec.rp;
    state.view = sec.view || null;
    state.hot = null; state.province = null;
    state.place = sec.place;
    $("kicker").textContent = `Explorer · ${sec.title}`;
    for (const b of strip.children) { const on = Number(b.dataset.i) === i; b.setAttribute("aria-current", on ? "step" : "false"); if (on) b.scrollIntoView({ block: "nearest", inline: "nearest" }); }
    document.body.dataset.section = sec.id;
    $("panel").scrollTop = 0;
    render();
    moveTo(sec.place, o.jump);
    if (!o.quiet && location.hash.slice(1) !== sec.id) history.replaceState(null, "", i ? `#${sec.id}` : location.pathname + location.search);
  }
  const fromHash = () => Math.max(0, SECTIONS.findIndex((s) => s.id === location.hash.slice(1)));
  addEventListener("hashchange", () => go(fromHash(), { quiet: true }));
  addEventListener("keydown", (e) => {
    if (e.altKey || e.ctrlKey || e.metaKey || e.target.closest?.("input, textarea, select, .rp-seg, .bars")) return;
    if (e.key === "ArrowRight") { go(state.section + 1); e.preventDefault(); }
    else if (e.key === "ArrowLeft") { go(state.section - 1); e.preventDefault(); }
  });

  // ---------- map (copied from story/story.js, with the 90 m view of the earlier map page) ----------
  let map = null;
  const pad = () => {
    if (narrow()) return { top: 56, left: 16, right: 16, bottom: Math.round(innerHeight * 0.5) };
    const p = $("panel").getBoundingClientRect(), lb = $("layerbox").getBoundingClientRect();
    return { top: 64, bottom: 88, right: Math.round(Math.max(88, lb.width + 40)), left: Math.round(p.right + 48) };
  };
  const box = (b) => [[b[0], b[1]], [b[2], b[3]]];
  const PLACES = { country: box(L.views.country.bounds), chokwe: box(L.views.chokwe.bounds) };
  for (const p of HOT) PLACES[`hotspot-${p.rank}`] = box(p.window);
  {
    const w = HOT.map((p) => p.window), m = 3 * (w[0][2] - w[0][0]);
    PLACES.places = box([Math.min(...w.map((x) => x[0])) - m, Math.min(...w.map((x) => x[1])) - m, Math.max(...w.map((x) => x[2])) + m, Math.max(...w.map((x) => x[3])) + m]);
  }
  const ring = (props, b) => {
    const cx = (b[0] + b[2]) / 2, cy = (b[1] + b[3]) / 2, k = Math.cos((cy * Math.PI) / 180);
    const r = Math.hypot((b[2] - b[0]) * k, b[3] - b[1]) / 2;
    const line = [...Array(65).keys()].map((i) => { const a = (2 * Math.PI * i) / 64; return [cx + (r * Math.cos(a)) / k, cy + r * Math.sin(a)]; });
    return [{ type: "Feature", properties: props, geometry: { type: "LineString", coordinates: line } },
      { type: "Feature", properties: { ...props, label: true }, geometry: { type: "Point", coordinates: [cx, cy + r] } }];
  };
  const RINGS = { type: "FeatureCollection", features: [
    ...ring({ kind: "chokwe", name: CHOKWE }, L.views.chokwe.bounds),
    ...HOT.flatMap((p) => ring({ kind: "place", name: `${p.rank} · ${p.district}` }, p.window)),
  ] };
  const imageUrl = (view, group) => { const l = layerOf(group, view); return DATA + (l.files ? l.files[String(state.rp)] : l.file); };
  const frameUrl = (group) => { const l = layerOf(group, "country"); return DATA + (l.frame_files ? l.frame_files[String(state.rp)] : l.frame_file); };
  const OPACITY = {}, KIND = {};
  const addImage = (id, url, coordinates, opacity, before) => {
    map.addSource(id, { type: "image", url, coordinates });
    map.addLayer({ id, type: "raster", source: id, layout: { visibility: "none" },
      paint: { "raster-resampling": "nearest", "raster-fade-duration": 0, "raster-opacity": 0 } }, before);
    OPACITY[id] = opacity; KIND[id] = "raster";
  };
  let detailZoom = Infinity;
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
      attributionControl: { compact: true, customAttribution: `Flood depth: JRC / Copernicus EMS global river flood maps ${M.versions.jrc_maps} · Population: GHSL · Cropland: ESA WorldCover · Boundaries: OCHA COD-AB · Satellite outline: Copernicus EMS (© European Union)` } });
    map.touchZoomRotate.disableRotation();
    map.addControl(new maplibregl.NavigationControl({ showCompass: false }), "bottom-right");
    const ok = await new Promise((res) => { map.on("load", () => res(true)); map.on("error", () => {}); setTimeout(() => res(map.loaded()), 15000); });
    if (!ok) return false;
    document.querySelector(".maplibregl-ctrl-attrib.maplibregl-compact-show")?.classList.remove("maplibregl-compact-show");
    const fitZoom = map.cameraForBounds(PLACES.country, { padding: pad() }).zoom;
    const before = (map.getStyle().layers.find((l) => l.type === "symbol") || {}).id;
    for (const view of ["country", "frame", "chokwe"]) for (const group of ["depth", "water"]) {
      const l = layerOf(group, view === "frame" ? "country" : view);
      addImage(`${group}-${view}`, view === "frame" ? frameUrl(group) : imageUrl(view, group), l.coordinates, group === "depth" ? 0.9 : 0.85, before);
    }
    const pop = layer("population");
    addImage("population", DATA + pop.file, pop.coordinates, 0.9, before);
    const ex = layer("extent");
    addImage("extent", DATA + ex.files[String(state.rp)], ex.coordinates, ex.opacity ?? S.extent.opacity, before);
    for (const id of ["rice-screen-country", "rice-screen-chokwe", "hotspot-chokwe", "observed-2026"]) {
      const l = layer(id); addImage(id, DATA + l.file, l.coordinates, id === "observed-2026" ? 1 : 0.95, before);
    }
    for (const p of HOT) {
      const l = layer(`hotspot-${p.rank}`);
      addImage(`hotspot-${p.rank}-frame`, DATA + l.frame_file, layerOf("depth", "country").coordinates, 0.9, before);
      addImage(`hotspot-${p.rank}`, DATA + l.file, l.coordinates, 0.95, before);
    }
    addImage("satellite", DATA + SAT.image.file, SAT.image.coordinates, 0.95, before);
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
    // the 90 m layers take over once the Chókwè box fills about half the screen or more (earlier map page)
    const setDetailZoom = () => { const cam = map.cameraForBounds(PLACES.chokwe, { padding: pad() }); detailZoom = cam ? cam.zoom - 1 : Infinity; };
    setDetailZoom(); map.on("resize", setDetailZoom);
    map.on("moveend", (e) => {
      if (e.originalEvent) $("reset").hidden = false;
      const d = detailFromCamera();
      if (d !== state.detail) { state.detail = d; render(); }
    });
    return true;
  }
  function detailFromCamera() {
    const c = map.getCenter(), b = L.views.chokwe.bounds, m = 0.5;
    const near = c.lng > b[0] - m && c.lng < b[2] + m && c.lat > b[1] - m && c.lat < b[3] + m;
    return map.getZoom() >= detailZoom && near;
  }
  const PROPS = { raster: ["raster-opacity"], fill: ["fill-opacity"], line: ["line-opacity"], icon: ["icon-opacity"], text: ["text-opacity"] };
  function setTransition(id) {
    const duration = reducedMotion.matches ? 0 : FADE_MS;
    for (const p of PROPS[KIND[id]]) map.setPaintProperty(id, `${p}-transition`, { duration, delay: 0 });
  }

  // the map layers the reader's choice draws
  function visible() {
    const on = state.on, out = [];
    const hot = on.has("closeup") ? state.hot : null;
    if (on.has("depth")) {
      if (hot === "chokwe") out.push("depth-frame", "water-frame");
      else if (hot && state.rp === HP) out.push(`hotspot-${hot}-frame`);
      else if (state.detail) out.push("depth-frame", "water-frame", "depth-chokwe", "water-chokwe", "chokwe-box");
      else out.push("depth-country", "water-country");
    }
    if (on.has("population")) out.push("population");
    if (on.has("extent")) out.push("extent");
    if (on.has("rice")) out.push(...(state.detail ? ["rice-screen-chokwe", "chokwe-box"] : ["rice-screen-country"]));
    if (hot) out.push(hot === "chokwe" ? "hotspot-chokwe" : `hotspot-${hot}`, ...(hot === "chokwe" ? ["chokwe-box"] : []));
    if (on.has("satellite")) out.push("satellite", "water-chokwe", "chokwe-box");
    if (on.has("observed")) out.push("observed-2026", "coverage-2026");
    if (on.has("provinces")) out.push("provinces-fill");
    if (state.province) out.push("province-pick");
    if (on.has("crop")) out.push("crop-cells");
    if (on.has("rings")) out.push("ring-chokwe", "ring-chokwe-label", "ring-place", "ring-place-label");
    return [...new Set(out)];
  }
  function chip() {
    const names = LAYERS.filter((x) => state.on.has(x.key)).map((x) => x.name);
    const rpDep = ["depth", "extent"].some((k) => state.on.has(k));
    const where = state.on.has("closeup") && state.hot ? (state.hot === "chokwe" ? H.chokwe.name : HOT.find((p) => String(p.rank) === state.hot).name)
      : state.detail ? `${CHOKWE}, 90 m` : "";
    $("stage-chip").innerHTML = names.length
      ? `<b>${esc(names.join(" + "))}</b>${rpDep ? ` · 1 in ${state.rp} years` : ""}${where ? ` · ${esc(where)}` : ""}`
      : "<b>Background map only</b> · switch layers on at the right";
  }
  let shownRp = null;
  const fading = {};
  function paint() {
    chip();
    state.visible = visible();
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
      const vis = map.getLayoutProperty(id, "visibility") === "visible";
      if (on.has(id)) {
        clearTimeout(fading[id]);
        if (!vis) map.setLayoutProperty(id, "visibility", "visible");
        for (const p of PROPS[KIND[id]]) map.setPaintProperty(id, p, OPACITY[id]);
      } else if (vis) {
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
    $("reset").hidden = true;
    if (jump || reducedMotion.matches) map.jumpTo(cam);
    else map.flyTo({ ...cam, duration: FLY_MS, essential: false });
  }
  $("reset").onclick = () => { moveTo(state.place); $("reset").hidden = true; };

  // ---------- the smoke test's count: coloured cells of one image, one output row per grid row ----------
  async function countWet(view = "country", rp = L.default_period) {
    const l = layerOf("depth", view), url = DATA + l.files[String(rp)];
    const img = new Image();
    await new Promise((res, rej) => { img.onload = res; img.onerror = rej; img.src = url; });
    const c = document.createElement("canvas"); c.width = img.width; c.height = img.height;
    const ctx = c.getContext("2d", { willReadFrequently: true }); ctx.drawImage(img, 0, 0);
    const px = ctx.getImageData(0, 0, img.width, img.height).data;
    let n = 0, row = 0;
    for (const r of l.grid.row_repeats) {
      for (let x = 0, at = row * img.width * 4; x < img.width; x++, at += 4) if (px[at + 3] > 0) n++;
      row += Number(r);
    }
    return n;
  }

  if (narrow()) $("layerbox").open = false;
  go(fromHash(), { quiet: true, jump: true, force: true });
  const ok = await makeMap();
  if (!ok) $("stage-msg").textContent = "The map could not be loaded: the map library or the background map did not answer. The figures and tables work without it.";
  reducedMotion.addEventListener?.("change", () => { if (map) for (const id of Object.keys(OPACITY)) setTransition(id); });
  paint();
  addEventListener("resize", () => { if ($("reset").hidden) moveTo(state.place, true); });

  window.__mozambique = { state, go, setRp, pickHot, setView, sections: SECTIONS, layers: L, meta: M, map: () => map, countWet, visible,
    imageUrl: () => map && map.getSource("depth-country") ? map.getSource("depth-country").url : imageUrl("country", "depth"), fadeMs: FADE_MS, flyMs: FLY_MS };
  document.body.dataset.ready = "1";
})();
