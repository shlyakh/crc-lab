// story-text.js: the story's words (story-text.html), filled from the data files, for the story page
// (index.html + story.js). Types no number: every figure comes from
// ../data/meta.json and ../data/layers.json (python -m flood_lab.page_mozambique); outside context only from
// sources.json, entries checked "S" (docs/research/mozambique-story-context-checked.md).
//
//   const T = await MozStoryText.load("./");      // base: the story folder, relative to the page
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
  // An area said by comparison with a place the reader knows, one per audience in areas.json (US places only since
  // 20 Dec 2026, owner), from the reference areas of areas.json (each read at its source: docs/research/mozambique-area-comparisons-checked.md).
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
    const both = [...new Set(ok.map((x) => x.audience))].map((a) => sizeOf(km2, ok.filter((x) => x.audience === a))).filter(Boolean);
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
  // the coastal screening, stage M15a (../coastal/coastal.json, written by flood_lab.checks.m15a_coastal): every figure
  // from that file. The page computes only: areas rounded to whole km², shares, the ratio of the two Beira maps said in
  // words, and the leading provinces (largest sea-flooded land first). The sea and river maps are compared, never added.
  const NUM = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"];
  const timesAsMuch = (r) => (r < 1.25 ? "about as much" : r < 1.75 ? "about one and a half times as much" : r < 2.5 ? "about twice as much"
    : r < 10.5 ? `about ${NUM[Math.round(r)]} times as much` : `about ${int(Math.round(r))} times as much`);
  const km = (v) => int(Math.round(v));
  const pct1 = (x) => `${(100 * x).toFixed(1)}%`;
  function coastValues(C, L) {
    const rp = C.return_periods.includes(L.default_period) ? L.default_period : C.beira.return_period;
    const row = (t) => C.national.find((r) => r.return_period === t);
    const nat = row(rp), lo = row(C.return_periods[0]), hi = row(C.return_periods.at(-1));
    const srKey = Object.keys(C).find((k) => /^sea_vs_river_rp\d+$/.test(k)), SR = C[srKey], N = SR.national;
    const lead = [...C.provinces].sort((a, b) => b.by_period[String(rp)].area_km2 - a.by_period[String(rp)].area_km2).slice(0, 4);
    const B = C.beira, map = (id) => B.maps.find((m) => m.id === id), A = map("aqueduct_1km"), D1 = map("deltares_1km"), D90 = map("deltares_90m");
    const csi = (a, b) => B.csi.find((x) => x.pair[0] === a && x.pair[1] === b);
    const title = (m) => m.title.replace(/^[A-Z]\.\s*/, "");
    const src = (id) => C.sources.find((x) => x.id === id) || {};
    const AQ = src("wri-aqueduct-floods-coastal"), DL = src("deltares-global-flood-maps");
    const WL = C.water_level_check, mk = WL.idai_marks_m_amsl;
    const short = (m) => title(m).split(",")[0];
    return {
      rp: String(rp), land: km(nat.area_km2), people: int(nat.people), buildings: int(nat.buildings), crop: int(nat.cropland_ha),
      rp_min: String(lo.return_period), land_min: km(lo.area_km2), rp_max: String(hi.return_period), land_max: km(hi.area_km2),
      lead: list(lead.map((p) => p.province)), lead2: list(lead.slice(0, 2).map((p) => p.province)), lead_share: pct(lead.reduce((a, p) => a + p.by_period[String(rp)].area_km2, 0) / nat.area_km2),
      disclaimer: C.disclaimer, classes_note: C.depth_classes.note,
      aq: { title: AQ.title, provider: AQ.provider, licence: AQ.licence, cite: AQ.cite },
      dl: { title: DL.title, provider: DL.provider, licence: DL.licence, cite: DL.cite },
      sr: { rp: String(srKey.match(/\d+$/)[0]), both_share: pct(N.both.area_km2 / (N.both.area_km2 + N.sea_only.area_km2)),
        both_land: km(N.both.area_km2), sea_land: km(N.sea_only.area_km2), sea_total: km(N.both.area_km2 + N.sea_only.area_km2), river_land: km(N.river_only.area_km2),
        both_people: int(N.both.people), sea_people: int(N.sea_only.people), river_people: int(N.river_only.people), how: SR.how },
      beira: { rp: String(B.return_period), a_short: short(A), d_short: short(D90), a_title: title(A), d1_title: title(D1), d90_title: title(D90),
        a_land: km(A.wet_land_km2), d1_land: km(D1.wet_land_km2), d90_land: km(D90.wet_land_km2), times: timesAsMuch(D90.wet_land_km2 / A.wet_land_km2),
        a_median: A.depth_m.median.toFixed(2), a_max: A.depth_m.max.toFixed(2),
        csi_a_d90: csi(A.id, D90.id).csi.toFixed(2), csi_a_d1: csi(A.id, D1.id).csi.toFixed(2), csi_d1_d90: csi(D1.id, D90.id).csi.toFixed(2),
        both_a_d90: km(csi(A.id, D90.id).both_km2),
        over5_d90: pct1(D90.share_over_5m), over5_d1: pct1(D1.share_over_5m), over5_a: pct1(A.share_over_5m), how: B.how },
      wl: { note: WL.note, why: WL.why, estuary: mk.estuary.toFixed(1), open_coast: mk.open_coast.toFixed(1), cite: mk.source.split(/,\s*via\s/)[0] },
      credits: `sea flood depth, ${esc(AQ.title)}, ${esc(AQ.provider)} (${esc(AQ.licence)}), and ${esc(DL.title)}, ${esc(DL.provider)} (${esc(DL.licence)});`,
    };
  }
  // the forward trial, chapter "The future" (../forward/data/story_future.json, written by flood_lab.mozambique.story_future):
  // every figure from that file. The page only rounds: percentages and metres to one decimal, millimetres to whole numbers,
  // and the share of cells with more rain to a whole per cent.
  const signed = (x, d = 1) => `${x > 0 ? "+" : x < 0 ? "−" : ""}${Math.abs(x).toFixed(d)}`;
  function futureValues(F) {
    const R = F.rain, K = F.chokwe, Lo = F.loss, p1 = (x) => `${x.toFixed(1)}%`, top = Lo.provinces[0], wet = R.provinces[0];
    return {
      scenario: F.scenario, rp: String(F.return_period), source: F.source.title, provider: F.source.provider, release: F.source.release, licence: F.source.licence, sdk: F.versions["crc-sdk"],
      explorer: F.explorer, chokwe_link: F.explorer_chokwe,
      rain: { variable: R.variable, title: R.title, first: R.first, last: R.last, cells: int(R.cells), higher: int(R.cells_higher), lower: int(R.cells_lower), share: pct(R.cells_higher / R.cells),
        change: String(Math.round(R.median_change)), change_pct: p1(R.median_change_pct), rise: String(Math.round(R.largest_rise)), fall: String(Math.round(-R.largest_fall)),
        res: String(R.resolution), km2: int(Math.round(R.cell_km2)), how: R.how, reference: R.reference, wettest: wet.name, wettest_change: String(Math.round(wet.change)),
        shift: String(R.shift.median), shift_low: String(R.shift.p5), shift_high: String(R.shift.p95), shift_more: int(R.shift.cells_more_often), shift_less: int(R.shift.cells_less_often), shift_how: R.shift.how, shift_reference: R.shift.reference },
      chokwe: { variable: K.variable, first: K.first, last: K.last, d0: K.town_depth_first.toFixed(1), d1: K.town_depth_last.toFixed(1), cells: int(K.cells), wet0: int(K.cells_wet_first), wet1: int(K.cells_wet_last),
        deeper: int(K.cells_deeper), shallower: int(K.cells_shallower), none: int(K.cells_without_a_value), res: String(K.resolution), km2: String(Math.round(K.cell_km2)), label: K.publisher_label, town: K.town.name,
        country_cells: int(K.country_cells), shift: K.shift.town == null ? "" : K.shift.town <= K.shift.low ? `${K.shift.low} years or less` : `${Math.round(K.shift.town)} years`, shift_cells: int(K.shift.cells), shift_more: int(K.shift.cells_more_often) },
      sea: F.sea ? { variable: F.sea.variable, first: F.sea.first, last: F.sea.last, d0: F.sea.median_first.toFixed(1), d1: F.sea.median_last.toFixed(1), cells: int(F.sea.cells), both: int(F.sea.cells_with_both_years), none: int(F.sea.cells_without_a_value),
        deeper: int(F.sea.cells_deeper), shallower: int(F.sea.cells_shallower), km2: String(Math.round(F.sea.cell_km2)), label: F.sea.publisher_label, box_cells: int(F.sea.box_cells), lead: F.sea.provinces.slice(0, 2).map((p) => p.name).join(" and "),
        shift_low: String(F.sea.shift.low), shift_at_low: int(F.sea.shift.cells_at_the_low_end), shift_cells: int(F.sea.shift.cells) } : null,
      loss: { y0: String(Lo.first_year), y1: String(Lo.last_year), first: p1(Lo.country.first), last: p1(Lo.country.last), change: signed(Lo.country.change), buildings: int(Lo.country.buildings),
        left_out: int(Lo.country.cells_left_out), runs: String(Lo.country.runs), value: `${Lo.currency} ${int(Lo.value_each)}`, damage: Lo.damage, trials: int(Lo.trials), terms: Lo.terms,
        top: top.name, top_first: p1(top.first), top_last: p1(top.last), top_change: signed(top.change),
        ck_buildings: int(Lo.chokwe.buildings), ck_first: p1(Lo.chokwe.first), ck_last: p1(Lo.chokwe.last), ck_rp_first: p1(Lo.chokwe.rp100_first), ck_rp_last: p1(Lo.chokwe.rp100_last) },
      credits: `rain and river flood by period, ${esc(F.source.title)} release ${esc(F.source.release)}, ${esc(F.source.provider)} (${esc(F.source.licence)}, non-commercial);`,
    };
  }
  // the chapter "By decade" (../forward/data/decades.json, written by flood_lab.mozambique.forward_country): the heading's
  // figures are those of the forward trial's return period; the page only rounds the growth to a whole per cent
  function decadesValues(D, F) {
    const r = D.by_return_period.find((x) => x.return_period === F.return_period); if (!r) return null;
    const n = D.periods.length - 1, a = r.km2_deep[0], z = r.km2_deep[n];
    return { rp: String(r.return_period), m: String(D.footprint_m), first: D.periods[0].label, last: D.periods[n].label, km0: int(a), km1: int(z), growth: pct((z - a) / a),
      joined: int(r.joined), left: int(r.left_by_last), back: int(r.joined_and_outside_in_the_last), cells0: int(r.cells_deep[0]),
      same: r.same_size_in_the_last != null && r.same_size_in_the_last < r.return_period ? String(r.same_size_in_the_last) : "" };
  }
  const at = (V, path) => path.split(".").reduce((o, k) => (o == null ? undefined : o[k]), V);
  const present = (v) => v != null && v !== "" && v !== false;

  async function load(base = "./") {
    const story = new URL(base, location.href), data = new URL("../data/", story);
    const get = (u) => fetch(u).then((r) => { if (!r.ok) throw new Error(u.pathname.split("/").pop()); return u.pathname.endsWith(".html") ? r.text() : r.json(); });
    const textUrl = new URL("story-text.html", story);
    const [L, M, ledger, html, areas, C, F, D0, Z] = await Promise.all([get(new URL("layers.json", data)), get(new URL("meta.json", data)), get(new URL("sources.json", story)), get(textUrl),
      get(new URL("areas.json", story)).catch(() => null), // without the reference areas the story only loses its comparisons
      get(new URL("../coastal/coastal.json", story)).catch(() => null), // without the coastal screening the story loses its chapter "The coast"
      get(new URL("../forward/data/story_future.json", story)).catch(() => null), // without the forward trial's file, its chapter "The future"
      get(new URL("../forward/data/decades.json", story)).catch(() => null), // and without this one, its chapter "By decade"
      get(new URL("../forward/data/surfaces/surfaces.json", story)).catch(() => null)]); // the smooth maps of the forward trial's flood depths (flood_lab.mozambique.story_surfaces); "By decade" needs them
    const doc = new DOMParser().parseFromString(`<!doctype html><body>${html}</body>`, "text/html");
    if (!C) for (const s of doc.querySelectorAll('section.chapter[data-chapter="coast"]')) s.remove();
    if (!F) for (const s of doc.querySelectorAll('section.chapter[data-chapter="future"]')) s.remove();
    // links in the words are written relative to the story folder; make them work from any page
    for (const a of doc.querySelectorAll("a[href]")) { const h = a.getAttribute("href"); if (!/^(https?:|#|mailto:)/.test(h)) a.setAttribute("href", new URL(h, textUrl).href); }
    const V = values(M, L);
    V.coast = C ? coastValues(C, L, M) : null;
    V.future = F ? futureValues(F) : null;
    if (V.future) V.future.drawing = Z ? Z.how : "";
    V.decades = F && D0 && Z ? decadesValues(D0, F) : null;
    const D = V.decades ? D0 : null;
    if (!D) for (const s of doc.querySelectorAll('section.chapter[data-chapter="decades"]')) s.remove();
    return {
      L, M, V, C, F, D, Z, ledger, areas, data: data.href, util, coast: V.coast, future: V.future, decades: V.decades,
      chapters: () => [...doc.querySelectorAll("section.chapter")].map((s) => document.importNode(s, true)),
      fill: (root) => fill(root, { L, M, V, C, F, D, ledger, areas }),
    };
  }

  function fill(root, { L, M, V, C, F, D, ledger, areas }) {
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
        : kind === "population" ? int(S.population.total) : kind === "crop" ? int(CROP.total_ha) : kind === "cellkm" ? String(S.people.cell_km) : "";
    }
    for (const el of root.querySelectorAll("[data-v]")) { const v = at(V, el.dataset.v); if (present(v)) el.textContent = v; else el.innerHTML = P; }
    for (const el of root.querySelectorAll("[data-h]")) { const v = at(V, el.dataset.h); el.innerHTML = present(v) ? v : P; }
    for (const el of root.querySelectorAll("[data-href]")) { const v = at(V, el.dataset.href); if (present(v)) el.setAttribute("href", v); }
    // areas said by comparison: data-area="<which>:<unit>" (unit km2 or ha), the figure from the data files
    {
      const R = S.rice_screen, HS = S.hotspots;
      const AREA = { land: per(RP.default).land_km2, observed: E26 && E26.observed_km2, crop: CROP.total_ha, rice: R.total_ha, chokwe: HS.chokwe.cropland_ha };
      for (const p of HS.places) AREA[`hot${p.rank}`] = p.cropland_ha;
      if (C) AREA.sea = C.national.find((r) => String(r.return_period) === V.coast.rp).area_km2;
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
    if (C) fillCoast(root, C, V.coast, { key, ramp });
    if (F) fillFuture(root, F, { key });
    if (F && D) fillDecades(root, F, D, { key });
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

  // the chapter "The coast": keys, tables and lists from coastal.json
  function fillCoast(root, C, K, { key }) {
    const $ = (id) => root.querySelector(`#${id}`);
    const cls = C.legend.classes, n = C.depth_classes.labels.length;
    const P_ = `<span class="p" title="Placeholder: these depth classes are this study's choice, not from a source">[P]</span>`;
    // the country map has the four placeholder classes; the Beira maps add the fifth (over 5 m)
    const seaKey = (k) => [cls.slice(0, k).map((c) => sw(c.token)).join(""), `Sea flood depth: ${esc(k === n ? C.depth_classes.labels[0] : cls[0].label)} to ${esc(k === n ? C.depth_classes.labels[n - 1] : cls[k - 1].label)} ${P_}`];
    const box = [`<span class="sw box"></span>`, "The Beira box"];
    key("coast1-key", [seaKey(n)]);
    key("coast2-key", [seaKey(n), [sw("--c2"), `Land the rivers flood, once in ${esc(K.sr.rp)} years`]]);
    key("coast3-key", [seaKey(cls.length), box]);
    key("coast4-key", [seaKey(cls.length), box]);
    const table = (head, rows) => `<table><thead><tr>${head.map((h) => `<th scope="col">${h}</th>`).join("")}</tr></thead><tbody>`
      + rows.map((r) => `<tr><th scope="row">${r[0]}</th>${r.slice(1).map((c) => `<td>${c}</td>`).join("")}</tr>`).join("") + `</tbody></table>`;
    if ($("coast-periods-table")) $("coast-periods-table").innerHTML = table(["Once in … years", "Land, km²", "People", "Buildings", "Cropland, ha"],
      C.national.map((r) => [String(r.return_period), km(r.area_km2), int(r.people), int(r.buildings), int(r.cropland_ha)]));
    if ($("coast-prov-table")) {
      const rp = K.rp, rows = [...C.provinces].sort((a, b) => b.by_period[rp].area_km2 - a.by_period[rp].area_km2).slice(0, 4);
      $("coast-prov-table").innerHTML = table(["Province", "Land, km²", "People"], rows.map((p) => [esc(p.province), km(p.by_period[rp].area_km2), int(p.by_period[rp].people)]));
    }
    if ($("coast-sr-table")) {
      const N = C[`sea_vs_river_rp${K.sr.rp}`].national, cat = C[`sea_vs_river_rp${K.sr.rp}`].categories;
      $("coast-sr-table").innerHTML = table(["Flooded by", "Land, km²", "People"], ["sea_only", "both", "river_only"].map((k) => [esc(upper(cat[k])), km(N[k].area_km2), int(N[k].people)]));
    }
    if ($("coast-depths-table")) {
      const ids = ["aqueduct_1km", "deltares_1km", "deltares_90m"], maps = ids.map((id) => C.beira.maps.find((m) => m.id === id));
      $("coast-depths-table").innerHTML = table(["Map", "Wet land, km²", "Median depth, m", "99th percentile, m", "Deepest, m", "Over 5 m"],
        maps.map((m) => [esc(m.title.replace(/^[A-Z]\.\s*/, "")), km(m.wet_land_km2), m.depth_m.median.toFixed(2), m.depth_m.p99.toFixed(2), m.depth_m.max.toFixed(2), pct1(m.share_over_5m)]));
    }
    const lis = (id, xs) => { if ($(id)) $(id).innerHTML = xs.map((x) => `<li>${esc(x)}</li>`).join(""); };
    lis("coast-how", C.how_computed);
    lis("coast-limits", C.limits);
  }

  // the chapter "The future": keys, tables and limits from story_future.json
  function fillFuture(root, F, { key }) {
    const $ = (id) => root.querySelector(`#${id}`);
    const P_ = `<span class="p" title="Placeholder: these classes are this study's choice, not from a source">[P]</span>`;
    const table = (head, rows) => `<table><thead><tr>${head.map((h) => `<th scope="col">${h}</th>`).join("")}</tr></thead><tbody>${rows.map((r) => `<tr><th scope="row">${r[0]}</th>${r.slice(1).map((c) => `<td>${c}</td>`).join("")}</tr>`).join("")}</tbody></table>`;
    const R = F.rain, K = F.chokwe, Lo = F.loss, sws = (cls) => cls.map((c) => sw(c.token)).join("");
    const depth = [sws(K.classes), `River flood depth: ${esc(K.classes[0].label)} to ${esc(K.classes[K.classes.length - 1].label)}`];
    key("future1-key", [[sws(R.classes), `Change in the wettest day: ${esc(R.classes[0].label)} to ${esc(R.classes[R.classes.length - 1].label)}`]]);
    key("future3-key", [depth]);
    key("future1b-key", [[sws(R.shift.classes), `Today's wettest day in ${F.return_period} years comes back: ${esc(R.shift.classes[0].label)} to ${esc(R.shift.classes[R.shift.classes.length - 1].label)}`]]);
    if (F.sea) key("future-sea-key", [[sws(F.sea.classes), `Coastal flood depth: ${esc(F.sea.classes[0].label)} to ${esc(F.sea.classes[F.sea.classes.length - 1].label)} ${P_}`]]);
    key("future4-key", [[sws(Lo.classes), `Rise of the average year's loss: ${esc(Lo.classes[0].label)} to ${esc(Lo.classes[Lo.classes.length - 1].label)} ${P_}`]]);
    if ($("future-rain-table")) $("future-rain-table").innerHTML = table(["Province", `${esc(R.first)}, mm`, `${esc(R.last)}, mm`, "Change, mm"],
      R.provinces.map((p) => [esc(p.name), p.first.toFixed(0), p.last.toFixed(0), signed(p.change, 0)]));
    if ($("future-loss-table")) $("future-loss-table").innerHTML = table(["Province", "Buildings", `${Lo.first_year}`, `${Lo.last_year}`, "Change, points"],
      Lo.provinces.map((p) => [esc(p.name), int(p.buildings), `${p.first.toFixed(1)}%`, `${p.last.toFixed(1)}%`, signed(p.change)]));
    if ($("future-loss-years")) $("future-loss-years").innerHTML = table(["Climate of", "Average year's loss, share of value"], Lo.country.by_year.map((r) => [String(r.year), `${r.loss_cost_pct.toFixed(1)}%`]));
    if ($("future-limits")) $("future-limits").innerHTML = F.limits.map((l) => `<li>${esc(l)}</li>`).join("");
  }

  // the chapter "By decade": the two keys and the table behind its chart, from decades.json
  const DECADE_JOIN_TOKENS = ["--chg-more-1", "--chg-more-2", "--chg-more-3", "--chg-more-4"];
  function fillDecades(root, F, D, { key }) {
    const $ = (id) => root.querySelector(`#${id}`), K = F.chokwe.classes, n = D.periods.length - 1;
    key("decades1-key", [[K.map((c) => sw(c.token)).join(""), `River flood depth: ${esc(K[0].label)} to ${esc(K[K.length - 1].label)}`]]);
    key("decades2-key", [[sw("--c1"), `${D.footprint_m} m or deeper in ${esc(D.periods[0].label)}`], [DECADE_JOIN_TOKENS.map((t) => sw(t)).join(""), `Joins later: by ${esc(D.periods[Math.min(2, n)].label)} to by ${esc(D.periods[n].label)}`]]);
    if ($("decades-table")) $("decades-table").innerHTML = `<table><thead><tr><th scope="col">Climate of</th>${D.return_periods.map((rp) => `<th scope="col">${rp}</th>`).join("")}</tr></thead><tbody>`
      + D.periods.map((p, k) => `<tr><th scope="row">${esc(p.label)}</th>${D.by_return_period.map((r) => `<td>${int(r.km2_deep[k])}</td>`).join("")}</tr>`).join("") + `</tbody></table><p class="fine">km² of cells at ${D.footprint_m} m or deeper; columns are return periods in years.</p>`;
  }

  global.MozStoryText = { load, values, fill, util, DECADE_JOIN_TOKENS };
})(window);
