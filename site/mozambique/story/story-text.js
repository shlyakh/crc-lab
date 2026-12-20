// story-text.js: the story's words (story-text.html), filled from the data files, for the story page
// (index.html + story.js). Types no number: every figure comes from
// ../data/meta.json and ../data/layers.json (python -m flood_lab.page_mozambique); outside context only from
// sources.json, entries checked "S" (docs/research/mozambique-story-context-checked.md).
//
//   const T = await MozStoryText.load("./");      // base: the story folder, relative to the page
//   MozStoryText.load("../", { text: "article/article-text.html" })  // another text on the same engine (an illustrated article)
//   T.chapters()                                   // the <section class="chapter"> elements, cloned, in order
//   T.fill(root)                                   // fill everything under root (after inserting the parts)
"use strict";
(function (global) {
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
  const int = (v) => Number(v).toLocaleString("en-GB");
  const pct = (x) => `${Math.round(100 * x)}%`;
  const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  const day = (iso) => { const d = new Date(`${String(iso).slice(0, 10)}T00:00:00Z`); return `${d.getUTCDate()} ${MONTHS[d.getUTCMonth()]} ${d.getUTCFullYear()}`; };
  const list = (xs) => xs.length < 2 ? xs.join("") : `${xs.slice(0, -1).join(", ")} and ${xs[xs.length - 1]}`;
  const upper = (s) => s.charAt(0).toUpperCase() + s.slice(1);
  const sw = (token, cls = "") => `<span class="sw ${cls}" style="--sw:var(${esc(token)})"></span>`;
  const P = `<span class="p" title="Placeholder: the generator has not written this number yet">[P]</span>`;
  // An area said by comparison with a place the reader knows, one for a UK reader and one for a US reader, from the
  // reference areas of areas.json (each read at its source: docs/research/mozambique-area-comparisons-checked.md).
  // For each audience: the reference closest in size, a multiple preferred to a fraction and nothing under a fifth.
  // Returns "" when there is no reference to compare with.
  const TIMES = [[1.5, "one and a half times"], [2, "twice"], [2.5, "two and a half times"], [3, "three times"]];
  const PARTS = [[0.25, "a quarter"], [1 / 3, "a third"], [0.5, "half"], [2 / 3, "two-thirds"], [0.75, "three-quarters"]];
  const nearest = (xs, r) => xs.reduce((a, b) => (Math.abs(b[0] - r) < Math.abs(a[0] - r) ? b : a));
  function sizeOf(km2, refs) {
    const score = (x) => { const r = km2 / x.km2; return r < 0.2 ? Infinity : Math.abs(Math.log(r)) + (r < 0.85 ? 0.3 : 0); };
    const fit = refs.filter((x) => Number.isFinite(score(x))).sort((a, b) => score(a) - score(b))[0];
    if (!fit) return null;
    const r = km2 / fit.km2;
    const how = r >= 0.85 && r <= 1.2 ? "" : r < 0.85 ? nearest(PARTS, r)[1] : r < 3.25 ? nearest(TIMES, r)[1] : `${int(r < 20 ? Math.round(r) : Number(r.toPrecision(2)))} times`;
    return { id: fit.id, ratio: r, how, name: fit.name };
  }
  function areaPhrase(km2, areas) {
    if (!(km2 > 0) || !areas) return "";
    const ok = areas.filter((x) => x.checked === "S");
    const both = [sizeOf(km2, ok.filter((x) => x.audience === "UK")), sizeOf(km2, ok.filter((x) => x.audience === "US"))].filter(Boolean);
    if (!both.length) return "";
    const say = (x) => `${x.how} the size of ${x.name}`.trim();
    const same = both.length === 2 && both[0].how === both[1].how;
    return ` (about ${same ? `${say(both[0])} or ${both[1].name}` : both.map(say).join(", or ")})`;
  }
  const util = { esc, int, pct, day, list, upper, sw, P, areaPhrase, sizeOf };

  // every value the words refer to (data-v, data-h, data-href, data-if), from the data files only
  function values(M, L) {
    const S = M.story, sources = new Map(L.sources.map((s) => [s.id, s]));
    const src = (id) => { const s = sources.get(id); return `${s.title}, ${s.provider}`; };
    const jrc = sources.get("jrc-flood-maps");
    const EV = S.events, SHOWN = EV.filter((e) => e.state === "shown"), E26 = SHOWN[SHOWN.length - 1];
    const later = EV.filter((e) => e.state !== "shown").map((e) => String(e.year));
    const PV = S.provinces, CROP = S.cropland, R = S.rice_screen, RC = R.check, SAT = M.satellite;
    const d = S.people.by_period[String(L.default_period)];
    const swOf = (id) => { const x = SAT.image.legend.find((l) => l.id === id); return x ? sw(x.token, "inline") : ""; };
    const hot = { count: String(S.hotspots.places.length), period: String(S.hotspots.parameters.period), rule: S.hotspots.rule,
      key: `<span class="minikey">${S.hotspots.legend.people.map((c) => sw(c.token)).join("")} people per km² on flooded land · `
        + `${S.hotspots.legend.depth.map((c) => sw(c.token)).join("")} depth · ${sw(S.hotspots.legend.water.token)} permanent water</span>` };
    for (const p of S.hotspots.places) hot[p.rank] = { name: p.name, district: p.district, rank: String(p.rank), people: int(p.people), cropland: int(p.cropland_ha) };
    // the places as one list (the default places chapter)
    hot.list = S.hotspots.places.map((p) => `<li><b>${esc(p.name)}</b>: ${int(p.people)} people and ${int(p.cropland_ha)} ha of cropland</li>`).join("");
    return {
      events: { count_words: S.events_summary.count_words, first_year: String(S.events_summary.first_year), later: list(later), years: list(EV.map((e) => String(e.year))) },
      e26: E26 ? { day: day(E26.date), km2: int(E26.observed_km2), sensors: E26.sensors.join(", "), share: pct(E26.share_of_box), source: E26.source, product_url: E26.product_url } : null,
      depth: { classes: String(L.layers.find((l) => l.group === "depth" && (l.view == null || l.view === "country")).legend.classes.length) },
      jrc: { version: M.versions.jrc_maps, short: jrc.short, provider: jrc.provider, caveat0: jrc.caveats[0], caveat1: jrc.caveats[1] },
      src: { jrc: src("jrc-flood-maps"), ghsl: src("ghsl-pop"), cod: src("cod-ab-moz") },
      links: { how: M.how_computed, counts: M.exposure.report, generator: M.generator },
      people: { min: int(S.people.min_people), dropped: int(d.dropped), dropped_cells: int(d.dropped_cells) },
      crop: { period: String(CROP.period), min_ha: int(CROP.min_ha), dropped_ha: int(CROP.dropped_ha), dropped_cells: int(CROP.dropped_cells) },
      exposure: { stage: M.exposure.stage },
      variant: S.variant,
      provinces: { count_words: upper(PV.top.count_words), words: PV.top.words, period: String(PV.period), names: list(PV.top.names),
        people: int(PV.top.people), national: int(PV.national), note: PV.note, variant: PV.variant },
      hot,
      chokwe: { name: S.hotspots.chokwe.name, why: S.hotspots.chokwe.why, people: int(S.hotspots.chokwe.people), cropland: int(S.hotspots.chokwe.cropland_ha) },
      rice: { depth_m: String(R.depth_m), total_ha: int(R.total_ha), share: pct(R.share_of_cropland_in_water), what: R.what },
      rc: RC ? { fao_rice_ha: int(RC.fao_rice_ha), screen_ha: int(RC.screen_ha), share_fao_flagged: upper(pct(RC.share_of_fao_rice_flagged)),
        share_screen_on_fao: pct(RC.share_of_screen_on_fao_rice), against: RC.against, scheme: RC.scheme, scheme_km2: int(RC.scheme_km2),
        share_fao_on_crop: pct(RC.share_of_fao_rice_on_cropland), source_url: RC.source_url } : null,
      sat: { period: String(SAT.period), csi: SAT.scores.csi.toFixed(2), day: day(SAT.acquired), product_url: SAT.product_url, service: SAT.service,
        product: SAT.product, report: SAT.report, sw_miss: swOf("miss"), sw_false_alarm: swOf("false_alarm") },
      crc: { call: M.crc.call, sdk: M.crc.sdk_version },
    };
  }
  const at = (V, path) => path.split(".").reduce((o, k) => (o == null ? undefined : o[k]), V);
  const present = (v) => v != null && v !== "" && v !== false;

  async function load(base = "./", opts = {}) {
    const story = new URL(base, location.href), data = new URL("../data/", story);
    const get = (u) => fetch(u).then((r) => { if (!r.ok) throw new Error(u.pathname.split("/").pop()); return u.pathname.endsWith(".html") ? r.text() : r.json(); });
    const textUrl = new URL(opts.text || "story-text.html", story);
    const [L, M, ledger, html, areas] = await Promise.all([get(new URL("layers.json", data)), get(new URL("meta.json", data)), get(new URL("sources.json", story)), get(textUrl),
      get(new URL("areas.json", story)).catch(() => null)]); // without the reference areas the story only loses its comparisons
    const doc = new DOMParser().parseFromString(`<!doctype html><body>${html}</body>`, "text/html");
    // links in the words are written relative to the story folder; make them work from any page
    for (const a of doc.querySelectorAll("a[href]")) { const h = a.getAttribute("href"); if (!/^(https?:|#|mailto:)/.test(h)) a.setAttribute("href", new URL(h, textUrl).href); }
    const V = values(M, L);
    return {
      L, M, V, ledger, areas, data: data.href, util,
      chapters: () => [...doc.querySelectorAll("section.chapter")].map((s) => document.importNode(s, true)),
      fill: (root) => fill(root, { L, M, V, ledger, areas }),
    };
  }

  function fill(root, { L, M, V, ledger, areas }) {
    const S = M.story, $ = (id) => root.querySelector(`#${id}`);
    const per = (rp) => M.computed.periods[String(rp)];
    const RP = { min: L.periods[0], default: L.default_period, max: L.periods[L.periods.length - 1], sat: M.satellite.period };
    const rpOf = (which) => RP[which] ?? Number(which);
    const peopleAt = (rp) => S.people.by_period[String(rp)];
    const layer = (id) => L.layers.find((l) => l.id === id);
    const layerOf = (group, view) => L.layers.find((l) => l.group === group && (l.view == null || l.view === view));
    const CROP = S.cropland, PV = S.provinces, SAT = M.satellite;
    const EV = S.events, SHOWN = EV.filter((e) => e.state === "shown"), E26 = SHOWN[SHOWN.length - 1];

    // conditions first, so nothing is filled that is then removed
    for (const el of root.querySelectorAll("[data-if]")) if (!present(at(V, el.dataset.if))) el.remove();
    for (const el of root.querySelectorAll("[data-if-not]")) if (present(at(V, el.dataset.ifNot))) el.remove();
    for (const el of root.querySelectorAll("[data-n]")) {
      const [kind, which] = el.dataset.n.split(":");
      const rp = rpOf(which);
      el.textContent = kind === "rp" ? String(rp) : kind === "land" ? int(per(rp).land_km2) : kind === "people" ? int(peopleAt(rp).total)
        : kind === "population" ? int(S.population.total) : kind === "crop" ? int(CROP.total_ha) : kind === "cellkm" ? String(S.people.cell_km)
        : kind === "chokweland" ? int(per(rp).chokwe_land_km2) : "";
    }
    for (const el of root.querySelectorAll("[data-v]")) { const v = at(V, el.dataset.v); if (present(v)) el.textContent = v; else el.innerHTML = P; }
    for (const el of root.querySelectorAll("[data-h]")) { const v = at(V, el.dataset.h); el.innerHTML = present(v) ? v : P; }
    for (const el of root.querySelectorAll("[data-href]")) { const v = at(V, el.dataset.href); if (present(v)) el.setAttribute("href", v); }
    // areas said by comparison: data-area="<which>:<unit>" (unit km2 or ha), the figure from the data files
    {
      const R = S.rice_screen, HS = S.hotspots;
      const AREA = { land: per(RP.default).land_km2, observed: E26 && E26.observed_km2, crop: CROP.total_ha, rice: R.total_ha, chokwe: HS.chokwe.cropland_ha };
      for (const p of HS.places) AREA[`hot${p.rank}`] = p.cropland_ha;
      for (const el of root.querySelectorAll("[data-area]")) {
        const [which, unit] = el.dataset.area.split(":");
        el.textContent = areaPhrase(unit === "ha" ? AREA[which] / 100 : AREA[which], areas);
      }
    }
    const disclaimer = $("disclaimer"); if (disclaimer) disclaimer.textContent = M.disclaimer;

    // keys: legends live in the card, never over the map
    const key = (id, items) => { const el = $(id); if (el) el.innerHTML = items.map(([sws, label]) => `<li>${sws}<span>${label}</span></li>`).join(""); };
    const ramp = (legend) => legend.classes.map((c) => sw(c.token)).join("");
    const depthLegend = layerOf("depth", "country").legend, waterLegend = layerOf("water", "country").legend;
    const extentKey = [sw("--c0", "faint"), `Model flood extent, once in ${RP.default} years`];
    const obsKey = [sw("--obs", "obs"), `Water seen by the satellite, ${E26 ? esc(day(E26.date)) : P}`];
    const edgeKey = [`<span class="sw edge"></span>`, "Edge of the satellite image"];
    const ringKey = [`<span class="sw ring"></span>`, `${esc(S.hotspots.chokwe.name)}: the area of the detailed model`];
    key("b0b-key", [extentKey, ringKey]);
    const popKey = [ramp(S.population.legend), `${esc(S.population.legend.title)}: ${esc(S.population.legend.classes[0].label)} to ${esc(S.population.legend.classes.at(-1).label)}`];
    key("b5s-key", [extentKey, popKey, [`<span class="sw ring"></span>`, "The three places"]]);
    key("b1-key", [obsKey, edgeKey]);
    key("b2-key", [popKey]);
    const depthKey = [[ramp(depthLegend), `Model flood depth: ${esc(depthLegend.classes[0].label)} to ${esc(depthLegend.classes.at(-1).label)}`],
      [sw(waterLegend.classes[0].token), `${esc(waterLegend.title)}`]];
    key("cover-key", depthKey);
    key("b3-key", [[ramp(depthLegend), `Model flood depth: ${esc(depthLegend.classes[0].label)} to ${esc(depthLegend.classes.at(-1).label)}`],
      [sw(waterLegend.classes[0].token), `${esc(waterLegend.title)}`]]);
    key("b4-key", [extentKey, popKey]);
    key("b6-key", [extentKey, [sw(CROP.colour, "square"), "Cropland on flooded land, per square"]]);
    const riceLegend = layer("rice-screen-country").legend;
    key("b6b-key", [extentKey, [ramp(riceLegend), `${esc(riceLegend.title)}: ${esc(riceLegend.classes[0].label)} to ${esc(riceLegend.classes.at(-1).label)}`]]);
    key("b6d-key", [[ramp(layer("rice-screen-chokwe").legend), "Cropland under deep water (the screen)"], obsKey]);
    key("sat-legend", SAT.image.legend.map((x) => [sw(x.token), esc(x.label)]));
    // the same keys by name, for a text that shows a view more than once: <ul class="key" data-key="depth extent">
    const riceChokweKey = [ramp(layer("rice-screen-chokwe").legend), "Cropland under deep water (the screen)"];
    const KEYS = { depth: depthKey, extent: [extentKey], population: [popKey], observed: [obsKey, edgeKey], chokwe: [ringKey],
      places: [[`<span class="sw ring"></span>`, "The three places"]], crop: [[sw(CROP.colour, "square"), "Cropland on flooded land, per square"]],
      rice: [[ramp(riceLegend), `${esc(riceLegend.title)}: ${esc(riceLegend.classes[0].label)} to ${esc(riceLegend.classes.at(-1).label)}`]],
      "rice-chokwe": [riceChokweKey], satellite: SAT.image.legend.map((x) => [sw(x.token), esc(x.label)]),
      provinces: [[PV.ranked.map((r) => r.class).filter((c, i, a) => a.indexOf(c) === i).map((c) => sw(PV.tokens[c])).join(""), `People on flooded land, by province, once in ${PV.period} years: darker is more`]] };
    for (const el of root.querySelectorAll("ul.key[data-key]")) el.innerHTML = el.dataset.key.split(/\s+/).flatMap((k) => KEYS[k] || []).map(([sws, label]) => `<li>${sws}<span>${label}</span></li>`).join("");

    // event chips (beat 1) and tabs (beat 7): the shown flood pressed, the others named with their state
    const shown = E26 ? E26.id : null;
    if ($("event-chips")) $("event-chips").innerHTML = [...EV].reverse().map((e) => {
      const label = `${e.month} ${e.year}` + (e.state === "in_preparation" ? " · outline in preparation" : e.state === "not_found" ? " · no satellite outline found" : "");
      return `<button type="button" class="chip ${e.state}" data-event="${esc(e.id)}" aria-pressed="${shown === e.id}"${e.state === "shown" ? "" : " disabled"}>${esc(label)}</button>`;
    }).join("");
    if ($("event-tabs")) $("event-tabs").innerHTML = [...EV].reverse().map((e) => `<button type="button" role="tab" class="chip ${e.state}" aria-selected="${shown === e.id}"${e.scored ? "" : " disabled"}>${esc(`${e.month} ${e.year}`)}${e.scored ? "" : " · in preparation"}</button>`).join("");

    // tables, tiles and lists
    if ($("bars-table")) $("bars-table").innerHTML = `<table><thead><tr><th scope="col">Once in … years</th><th scope="col">People on flooded land</th></tr></thead><tbody>`
      + L.periods.map((rp) => `<tr><th scope="row">${rp}</th><td>${int(peopleAt(rp).total)}</td></tr>`).join("") + `</tbody></table>`;
    if ($("province-table")) $("province-table").innerHTML = `<table><thead><tr><th scope="col">Province</th><th scope="col">People on flooded land</th></tr></thead><tbody>`
      + PV.ranked.map((r) => `<tr><th scope="row">${esc(r.name)}</th><td>${int(r.people)}</td></tr>`).join("")
      + `<tr><th scope="row">Mozambique</th><td>${int(PV.national)}</td></tr></tbody></table>`;
    const tiles = (rows) => rows.map(([n, k]) => `<li><span class="n">${esc(n)}</span><span class="k">${esc(k)}</span></li>`).join("");
    {
      const s = SAT.scores, iv = SAT.intervals;
      if ($("sat-tiles")) $("sat-tiles").innerHTML = tiles([
        [s.csi.toFixed(2), `agreement (critical success index; 95% range ${iv.csi.low.toFixed(2)}–${iv.csi.high.toFixed(2)})`],
        [SAT.terrain_fill.csi.toFixed(2), "agreement of a terrain-only guess, for comparison"],
        [pct(s.hit_rate), "of the satellite's flood is on the map"],
        [pct(s.false_alarm_ratio), "of the map's flood was seen dry"],
      ]);
    }
    if ($("limits")) $("limits").innerHTML = M.limitations.map((l) => `<li>${esc(l)}</li>`).join("");
    if ($("exposure-caveats")) $("exposure-caveats").insertAdjacentHTML("afterbegin", (M.exposure.caveats || []).map((l) => `<li>${esc(l)}</li>`).join(""));
    if ($("crc-tiles")) $("crc-tiles").innerHTML = tiles([["1", "call to crc-sdk"], [M.versions["crc-sdk (M1)"], "crc-sdk version"], [int(M.crc.matched_pixels), "pixels matched"], [day(M.crc.checked_on), "checked on"]]);
    // outside context: each sentence names its ledger entries in data-src (kept in the markup, not shown); a sentence
    // whose entry is missing or not checked "S" is marked, and the smoke test fails on it
    const byId = new Map(ledger.map((e) => [e.id, e]));
    const used = [];
    for (const el of root.querySelectorAll("[data-src]")) {
      const ids = el.dataset.src.split(/\s+/).filter(Boolean);
      for (const i of ids) if (!used.includes(i)) used.push(i);
      el.classList.add(ids.every((i) => byId.get(i)?.checked === "S") ? "ctx-src" : "src-unchecked");
    }
    return { used };
  }

  global.MozStoryText = { load, values, fill, util };
})(window);
