// Flood, "my building" page. Data: ../data/mine/ (python -m flood_lab.page_mine); calculations: calc.js.
// Live requests: the address search (GeoSearch, NYC Planning Labs) and the city's building elevation table (bsin-59hv).
(() => {
  "use strict";
  const K = window.MineCalc;
  const PAGE_VERSION = "mine-1";
  const GEOSEARCH = "https://geosearch.planninglabs.nyc/v2";
  const BES = "https://data.cityofnewyork.us/resource/bsin-59hv.json";
  const DATA = "../data/mine/";
  const NEAR_MATCH_M = 30;
  const $ = (id) => document.getElementById(id);
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const NA = '<span class="na">not available</span>';

  let META, CURVES;
  const shards = new Map();
  const state = { place: null, record: null, rec: null, match: "", inputs: {}, pub: {} };

  // --- network, with retries (the city's API answers 503 now and then) ---
  async function getJson(url, tries = 5, timeoutMs = 20000, onRetry = null) {
    let last;
    for (let i = 0; i < tries; i++) {
      if (i > 0 && onRetry) onRetry(i + 1, tries);
      try {
        const r = await fetch(url, { signal: AbortSignal.timeout(timeoutMs) });
        if (r.ok) return await r.json();
        last = new Error(`HTTP ${r.status}`);
        if (r.status < 500) break;
      } catch (e) { last = e; }
      await new Promise((res) => setTimeout(res, 400 * (i + 1)));
    }
    throw last;
  }

  // --- units ---
  const M_PER_FT = K.FOOT_M;
  function ftIn(m) {
    if (m == null || !isFinite(m)) return null;
    const totalIn = Math.round(Math.abs(m) / M_PER_FT * 12);
    const ft = Math.floor(totalIn / 12), inch = totalIn % 12;
    const s = ft === 0 ? `${inch} in` : inch === 0 ? `${ft} ft` : `${ft} ft ${inch} in`;
    return m < 0 ? `−${s}` : s;
  }
  const pct = (r) => (r == null ? null : `${(r * 100).toFixed(r < 0.1 ? 1 : 0)}%`);
  const usd = (v) => `$${Math.round(v).toLocaleString("en-US")}`;
  const normalBin = (v) => { const n = Math.trunc(Number(v)); return Number.isFinite(n) && n > 0 ? String(n) : ""; };
  const isMillionBin = (b) => b.length === 7 && b.slice(1) === "000000";
  const measured = (v) => (v == null || v === "" || Number(v) === 0 || !isFinite(Number(v)) ? null : Number(v)); // 0 = not measured

  // --- address search ---
  let hits = [], active = -1, timer = null, seq = 0;
  function showHits(list) {
    hits = list; active = -1;
    const ul = $("hits");
    ul.innerHTML = list.map((f, i) => `<li role="option" id="hit-${i}" data-i="${i}">${esc(f.properties.label)}</li>`).join("");
    ul.hidden = list.length === 0;
    $("q").setAttribute("aria-expanded", String(list.length > 0));
  }
  async function suggest(text) {
    const n = ++seq;
    try {
      const j = await getJson(`${GEOSEARCH}/autocomplete?text=${encodeURIComponent(text)}`, 1);
      if (n === seq) showHits((j.features || []).slice(0, 6));
    } catch { /* suggestions are optional; "Look up" reports a failure */ }
  }
  // --- progress: one line under the search box names the step under way ---
  function busy(text) {
    $("progress-text").textContent = text;
    $("progress").hidden = false;
    $("go").disabled = true;
    $("result").classList.add("busy"); $("result").setAttribute("aria-busy", "true");
  }
  function idle() {
    $("progress").hidden = true;
    $("go").disabled = false;
    $("result").classList.remove("busy"); $("result").removeAttribute("aria-busy");
  }
  // the city's API often answers 503 for a while: say so instead of waiting in silence
  const slow = (what) => (n, of) => busy(`${what} is slow to answer; trying again (${n} of ${of})…`);

  async function lookUp(text) {
    $("search-msg").textContent = "";
    busy("Finding the address…");
    try {
      const j = await getJson(`${GEOSEARCH}/search?text=${encodeURIComponent(text)}&size=1`);
      const f = (j.features || [])[0];
      if (!f) { idle(); $("search-msg").textContent = "No New York City address found. Check the spelling and add the borough."; state.done = (state.done || 0) + 1; return; }
      await choose(f);
    } catch {
      idle();
      $("search-msg").textContent = "The address search service did not answer. Try again in a minute.";
      state.done = (state.done || 0) + 1;
    }
  }

  // --- building ---
  async function shard(bin) {
    const p = bin.slice(0, META.prefix);
    if (!META.shards.includes(p)) return {};
    if (!shards.has(p)) shards.set(p, getJson(`${DATA}b/${p}.json`));
    return shards.get(p);
  }
  function distM(a, b) {
    const R = 6371008.8, rad = Math.PI / 180;
    const x = (b.lon - a.lon) * rad * Math.cos(((a.lat + b.lat) / 2) * rad), y = (b.lat - a.lat) * rad;
    return Math.hypot(x, y) * R;
  }
  async function besByBin(bin) {
    const rows = await getJson(`${BES}?bin=${encodeURIComponent(bin)}`, 5, 20000, slow("The city's building table"));
    return rows[0] || null;
  }
  async function besNear(lat, lon) {
    const rows = await getJson(`${BES}?$where=${encodeURIComponent(`within_circle(the_geom, ${lat}, ${lon}, ${NEAR_MATCH_M})`)}&$limit=50`, 5, 20000, slow("The city's building table"));
    const here = { lat, lon };
    const ok = rows.filter((r) => { const b = normalBin(r.bin); return b && !isMillionBin(b) && r.latitude && r.longitude; });
    ok.sort((a, b) => distM(here, { lat: +a.latitude, lon: +a.longitude }) - distM(here, { lat: +b.latitude, lon: +b.longitude }));
    return ok[0] ? { row: ok[0], dist: distM(here, { lat: +ok[0].latitude, lon: +ok[0].longitude }) } : null;
  }

  async function choose(f) {
    showHits([]);
    $("q").value = f.properties.label;
    $("search-msg").textContent = "";
    const pad = (f.properties.addendum || {}).pad || {};
    const [lon, lat] = f.geometry.coordinates;
    const place = { label: f.properties.label, borough: f.properties.borough, bin: normalBin(pad.bin), bbl: pad.bbl || "", lat, lon };
    state.place = place;
    let record = null, match = "", recordMsg = "", failed = false;
    busy("Reading the city's building record…");
    try {
      if (place.bin && !isMillionBin(place.bin)) {
        record = await besByBin(place.bin);
        if (record) match = "bin";
      }
      if (!record) {
        busy("No record under this building number; looking for the nearest building…");
        const near = await besNear(lat, lon);
        if (near) { record = near.row; match = `location:${Math.round(near.dist)}`; }
      }
    } catch {
      failed = true;
      recordMsg = "The city's building elevation table did not answer; the record below comes from the page's own copy where it has one.";
    }
    const bin = record ? normalBin(record.bin) : place.bin && !isMillionBin(place.bin) ? place.bin : "";
    let rec = null;
    busy("Loading the flood data for this building…");
    try { rec = bin ? (await shard(bin))[bin] || null : null; } catch { recordMsg += " The page's flood data could not be loaded."; }
    if (!record && rec) { record = { bin, bbl: rec.bbl, z_grade: rec.zg, z_floor: rec.zf, subgrade: rec.sg }; match = match || "copy"; }
    let spDoc = null;
    if (rec && rec.sp) {
      busy("Loading storm-tide levels…");
      try { spDoc = await getJson(`${DATA}coastal/${rec.sp}.json`); } catch { recordMsg += " The page's storm-tide data could not be loaded."; }
    }
    state.spDoc = spDoc;
    state.record = record; state.rec = rec; state.match = match; state.bin = bin;
    state.recordMsg = recordMsg; state.failed = failed;
    idle();
    setInputs();
    render();
    $("result").hidden = false;
    complaints(lat, lon, place);
    const at = record && record.latitude && record.longitude ? { lat: +record.latitude, lon: +record.longitude } : { lat, lon };
    if (window.MineMap) window.MineMap.show($("map-wrap"), at.lat, at.lon).catch(() => {});
    const u = new URL(location.href); u.searchParams.set("q", place.label); history.replaceState(null, "", u);
    state.done = (state.done || 0) + 1;
  }

  // --- 311: street flooding and sewer backup reports nearby (both naming schemes, facts nyc-311) ---
  const SR = "https://data.cityofnewyork.us/resource/erm2-nwe9.json";
  const SR_RADIUS_M = 200;
  const SR_KIND = { "Street Flooding (SJ)": "street flooding", "Flooding on Street": "street flooding", "Sewer Backup (Use Comments) (SA)": "sewer backup", "Backup": "sewer backup" };
  async function complaints(lat, lon, token) {
    const el = $("complaints");
    el.textContent = "Counting 311 flooding reports nearby…";
    el.classList.add("working");
    const where = `within_circle(location, ${lat}, ${lon}, ${SR_RADIUS_M}) AND ((complaint_type='Sewer' AND descriptor in('Street Flooding (SJ)','Sewer Backup (Use Comments) (SA)')) OR (complaint_type='Sewer Maintenance' AND descriptor in('Flooding on Street','Backup')))`;
    const q = new URLSearchParams({ $select: "descriptor, count(*) as n, max(created_date) as last", $where: where, $group: "descriptor" });
    try {
      const rows = await getJson(`${SR}?${q}`, 5, 20000, (n, of) => { if (token === state.place) el.textContent = `Counting 311 flooding reports nearby: the city's API is slow to answer; trying again (${n} of ${of})…`; });
      if (token !== state.place) return;
      el.classList.remove("working");
      const n = { "street flooding": 0, "sewer backup": 0 };
      let last = "";
      for (const r of rows) { n[SR_KIND[r.descriptor]] += Number(r.n); if (r.last > last) last = r.last; }
      el.textContent = `311 reports within ${SR_RADIUS_M} m since January 2020: ${n["street flooding"]} of street flooding, ${n["sewer backup"]} of sewer backup${last ? ` (latest ${last.slice(0, 10)})` : ""}. A report is a call, not a measured flood, and no report does not mean no flooding.`;
    } catch {
      if (token === state.place) { el.classList.remove("working"); el.textContent = "311 reports nearby: the city's API did not answer."; }
    }
  }

  // --- inputs: public values, then what the reader types ---
  function setInputs() {
    const r = state.record || {}, rec = state.rec || {};
    const zg = measured(r.z_grade), zf = measured(r.z_floor);
    const ffhM = zg != null && zf != null ? (zf - zg) * M_PER_FT : null;
    state.pub = {
      ffh_ft: ffhM == null ? null : +(ffhM / M_PER_FT).toFixed(2),
      basement: rec.bs || (r.subgrade === "Y" || r.subgrade === "N" ? r.subgrade : ""),
      storeys: rec.st ?? null,
      occupancy: rec.occ || "",
      basement_use: "", boiler: "", panel: "", value_usd: null,
    };
    state.inputs = { ...state.pub };
  }

  const FIELDS = [
    { key: "ffh_ft", label: "Lowest floor above ground (ft)", kind: "number", step: "0.1", unit: "ft" },
    { key: "basement", label: "Basement or cellar", kind: "select", options: [["", "Not known"], ["Y", "Yes"], ["N", "No"]], unit: "" },
    { key: "storeys", label: "Number of floors", kind: "number", step: "1", min: "1", unit: "floors" },
    { key: "occupancy", label: "What the building is", kind: "occ", unit: "Hazus occupancy" },
    { key: "basement_use", label: "Basement used as", kind: "select", options: [["", "—"], ["none", "No basement use"], ["storage", "Storage"], ["living", "Living space"], ["mechanical", "Boiler and mechanical"]], unit: "", unused: true },
    { key: "boiler", label: "Boiler is in the", kind: "select", options: [["", "—"], ["basement", "Basement"], ["ground", "Ground floor"], ["above", "Above the ground floor"]], unit: "", unused: true },
    { key: "panel", label: "Electrical panel is in the", kind: "select", options: [["", "—"], ["basement", "Basement"], ["ground", "Ground floor"], ["above", "Above the ground floor"]], unit: "", unused: true },
    { key: "value_usd", label: "Building value ($)", kind: "number", step: "1000", min: "0", unit: "USD" },
  ];
  function fieldHtml(fd) {
    const v = state.inputs[fd.key];
    let ctl;
    if (fd.kind === "number") ctl = `<input id="f-${fd.key}" type="number" inputmode="decimal" step="${fd.step}" ${fd.min ? `min="${fd.min}"` : ""} value="${v ?? ""}">`;
    else {
      const opts = fd.kind === "occ" ? [["", "Not known"], ...Object.entries(CURVES.occupancy).map(([k, name]) => [k, `${name} (${k})`])] : fd.options;
      ctl = `<select id="f-${fd.key}">${opts.map(([k, t]) => `<option value="${esc(k)}"${k === (v ?? "") ? " selected" : ""}>${esc(t)}</option>`).join("")}</select>`;
    }
    const p = state.pub[fd.key];
    const was = fd.unused ? "recorded, not yet used in the estimate" : p == null || p === "" ? "city record: not known" : `city record: ${fd.kind === "occ" ? CURVES.occupancy[p] || p : fd.key === "basement" ? (p === "Y" ? "yes" : "no") : p}`;
    const src = sourceOf(fd.key);
    return `<div class="field" id="w-${fd.key}"><label for="f-${fd.key}">${esc(fd.label)}</label>${ctl}<span class="was">${esc(was)}${src ? ` · ${esc(src)}` : ""}</span></div>`;
  }
  function sourceOf(key) {
    const rec = state.rec || {};
    if (key === "occupancy") return rec.cls ? `from PLUTO building class ${rec.cls}` : "";
    if (key === "storeys") return rec.st == null ? "" : rec.stl ? "PLUTO, the lot's tallest building" : "PLUTO";
    if (key === "basement") return rec.bsp ? `PLUTO basement code ${rec.bsp}` : state.pub.basement ? "city subgrade flag" : "";
    if (key === "ffh_ft") return state.pub.ffh_ft != null ? "city table: lowest floor less ground" : "";
    return "";
  }
  function readInputs() {
    for (const fd of FIELDS) {
      const el = $(`f-${fd.key}`); if (!el) continue;
      const raw = el.value;
      state.inputs[fd.key] = fd.kind === "number" ? (raw === "" ? null : Number(raw)) : raw;
      const pub = state.pub[fd.key];
      $(`w-${fd.key}`).classList.toggle("changed", !same(state.inputs[fd.key], pub));
    }
  }
  const same = (a, b) => (a == null || a === "" ? b == null || b === "" : String(a) === String(b));

  // --- rendering ---
  function render() {
    const r = state.record, p = state.place, rec = state.rec;
    const m = state.match;
    $("match").innerHTML = !r && state.failed ? "The city's table did not answer and the page's copy has no record for this building. Try again in a minute."
      : !r ? `No building found in the city's elevation table at this address or within ${NEAR_MATCH_M} m of it.`
      : m === "bin" ? `Matched by building number (BIN) from the address search: <b>${esc(p.label)}</b>.`
      : m === "copy" ? `From the page's copy of the city's table (BIN ${esc(state.bin)}).`
      : `Matched by location: the nearest building in the city's table, ${esc(m.split(":")[1])} m from the address point. Check that it is yours.`;
    const zg = r && measured(r.z_grade), zf = r && measured(r.z_floor);
    const ffhM = zg != null && zf != null ? (zf - zg) * M_PER_FT : null;
    const rows = r ? [
      ["Address in the table", r.address ? esc(r.address) : NA],
      ["BIN (building number)", esc(normalBin(r.bin)) || NA],
      ["BBL (tax lot)", r.bbl ? esc(String(r.bbl).replace(/\.0+$/, "")) : NA],
      ["Ground elevation", zg != null ? `${zg.toFixed(2)} ft above sea level (NAVD88)` : `${NA} (0 in the table means not measured)`],
      ["Lowest floor elevation", zf != null ? `${zf.toFixed(2)} ft above sea level (NAVD88)` : NA],
      ["Lowest floor above ground", ffhM != null ? `${ftIn(ffhM)} <span class="small">(lowest floor less ground)</span>` : NA],
      ["Space below street level", r.subgrade === "Y" ? "Yes, with a door or window water could enter by" : r.subgrade === "N" ? "None seen from the street" : NA],
      ...["notes1", "notes2", "notes3"].filter((k) => r[k]).map((k, i) => [`Note ${i + 1}`, esc(r[k])]),
    ] : [];
    $("record").innerHTML = rows.map(([k, v]) => `<dt>${esc(k)}</dt><dd>${v}</dd>`).join("");
    $("record-msg").textContent = state.recordMsg || "";

    // tier and depth
    const detailed = rec && rec.sa === 1;
    $("tier").className = `tier${detailed ? " detailed" : ""}`;
    $("tier").innerHTML = !state.bin ? "No flood data: the building has no usable BIN."
      : detailed ? `Detailed model available: this building is in the Brooklyn waterfront study area. <a href="../analyse/">Open the detailed analysis ↗</a>`
      : "Screening estimate from the city's stormwater flood maps";
    $("depths").innerHTML = META.scenarios.map((s, k) => {
      const c = rec ? rec.c[k] : 0, t = rec && rec.t ? rec.t[k] === 1 : false;
      const label = !state.bin ? NA : c === 0 ? "No flooding mapped" : esc(META.labels[String(c)]);
      return `<li><span class="sc">${esc(s.title)}</span><span class="cl"><span class="sw${c ? ` c${c}` : ""}"></span>${label}</span>${t ? `<span class="tidal">Future high tides mapped within ${META.near_m} m: tidal flooding, not rain. It is not in the estimate below.</span>` : ""}</li>`;
    }).join("");
    $("depth-rule").textContent = `A building takes the deepest class mapped within ${META.near_m} m of its point in the city's table, because the point is not the whole building and water at the edge of a building still gets in. The city's maps give classes, not depths: "nuisance" is 4 inches to under 1 foot of water on the ground, "deep and contiguous" is 1 foot or more, with no upper figure.`;

    renderCoastalDepth();
    $("fields").innerHTML = FIELDS.map(fieldHtml).join("");
    for (const fd of FIELDS) $(`f-${fd.key}`).addEventListener("input", () => { readInputs(); renderCost(); });
    readInputs();
    renderCost();
  }

  function groundM() {
    const r = state.record || {};
    const zg = measured(r.z_grade);
    return zg == null ? null : zg * M_PER_FT;
  }
  function zoneLine(rec) {
    return rec.fz === 1
      ? `FEMA flood zone ${esc(rec.fzz)}: the 1% annual-chance flood area${rec.bfe ? `, base flood elevation ${esc(rec.bfe)} ft above sea level (NAVD88)` : ""}.${/^V/.test(rec.fzz || "") ? " Zone VE is FEMA's coastal high-hazard area, where its flood levels include waves. The estimate below is still water only and leaves waves out, so in this zone it can understate the damage even where it overstates how far the water reaches." : ""}`
      : "FEMA's 0.2% annual-chance flood area (zone X, shaded).";
  }
  function renderCoastalDepth() {
    const rec = state.rec, el = $("coastal"), C = META.coastal;
    if (!state.bin) { el.innerHTML = `<p>${NA}</p>`; return; }
    if (!rec || !rec.fz) {
      el.innerHTML = `<p class="small">Not within ${META.near_m} m of FEMA's 1% or 0.2% annual-chance flood areas (preliminary maps): no storm-tide estimate. The sea is not mapped as reaching this building.</p>`;
      return;
    }
    if (!state.spDoc) { el.innerHTML = `<p>${zoneLine(rec)}</p><p>${NA}</p>`; return; }
    const g = groundM();
    const L = currentCoastal();
    const items = L.rows.map((r) => {
      const c = r.depth.central, h = r.depth.high;
      const txt = g == null ? NA
        : c >= 0.05 ? `${ftIn(c)} of water on the ground (up to ${ftIn(h)})`
        : h >= 0.05 ? `stays below the ground at the central level; up to ${ftIn(h)} at the high level`
        : "stays below the ground";
      return `<li><span class="sc">1 in ${r.t} years</span><span class="cl">${txt}</span></li>`;
    }).join("");
    el.innerHTML = `<p>${zoneLine(rec)}</p><ul class="depths">${items}</ul>
      <p class="small">Still-water level of the sea at the nearest point of the US Army Corps of Engineers' Coastal Hazards System (NACCS save point ${esc(rec.sp)}, ${esc(rec.spd)} m away), at 2026 sea level, less the city's ground elevation at the building${g == null ? " (not measured for this building)" : ` (${(g / M_PER_FT).toFixed(1)} ft)`}. Central is the study's expected level, "up to" its 95% upper limit. Water is taken to stand at the sea's level wherever FEMA maps it reaching: no walls, no waves, no time for water to travel, so this is an upper bound.</p>`;
  }
  function currentCoastal() {
    const i = state.inputs;
    return K.coastalLoss(CURVES, META.coastal, state.spDoc, groundM(), {
      occ: i.occupancy, storeys: i.storeys, basement: i.basement,
      ffhM: i.ffh_ft == null ? null : i.ffh_ft * M_PER_FT,
    });
  }
  function renderCoastalCost(hasValue, v) {
    const rec = state.rec, tbl = $("coastal-cost"), note = $("coastal-note");
    if (!rec || !rec.fz || !state.spDoc) {
      tbl.innerHTML = ""; note.textContent = !rec || !rec.fz ? "No storm-tide estimate: the building is outside FEMA's mapped flood areas." : "";
      return;
    }
    const L = currentCoastal();
    const share = (x) => (x == null ? NA : pct(x));
    const money = (x) => (x == null ? NA : usd(x * v));
    const head = `<tr><th>Storm tide</th><th class="num">Damage, share of value</th><th class="num">Up to</th>${hasValue ? '<th class="num">Damage</th><th class="num">Up to</th>' : ""}</tr>`;
    const rows = L.rows.map((r) => `<tr data-t="${r.t}"><td>1 in ${r.t} years</td><td class="num big">${share(r.ratio.central)}</td><td class="num">${share(r.ratio.high)}</td>${hasValue ? `<td class="num">${money(r.ratio.central)}</td><td class="num">${money(r.ratio.high)}</td>` : ""}</tr>`).join("");
    const eal = `<tr class="eal"><td>Expected loss a year</td><td class="num big">${share(L.eal.central)}</td><td class="num">${share(L.eal.high)}</td>${hasValue ? `<td class="num">${money(L.eal.central)}</td><td class="num">${money(L.eal.high)}</td>` : ""}</tr>`;
    tbl.innerHTML = head + rows + eal;
    note.innerHTML = (L.why ? `Not available: ${esc(L.why)}. ` : "")
      + (L.pick.curve ? `Damage curve: Hazus ${esc(L.pick.soid)} from FEMA FAST's ${esc(L.pick.table)} table (curve ${esc(L.pick.ddf)}: ${esc(L.pick.curve.description)}). ` : "")
      + `The expected loss a year averages the damage of each year's highest storm tide over all years; storms rarer than 1 in ${META.coastal.cap_y} years count at the 1-in-${META.coastal.cap_y} damage, so it is a lower bound on that side. Rain and storm tide are separate estimates and are not added.`;
  }

  function currentLoss() {
    const i = state.inputs;
    return K.lossRows(CURVES, META, state.bin ? state.rec : null, {
      occ: i.occupancy, storeys: i.storeys, basement: i.basement,
      ffhM: i.ffh_ft == null ? null : i.ffh_ft * M_PER_FT,
    });
  }
  function renderCost() {
    const rows = currentLoss(), v = state.inputs.value_usd;
    const hasValue = v != null && v > 0;
    $("cost-intro").textContent = hasValue
      ? "Damage to the structure if the storm happened today, as a share of the building's value and in dollars at the value you entered."
      : "Damage to the structure if the storm happened today, as a share of the building's value. Enter a building value above to see dollars.";
    const head = `<tr><th>Storm</th><th>Water on the ground</th><th class="num">Damage, share of value</th>${hasValue ? '<th class="num">Damage</th>' : ""}</tr>`;
    const body = rows.map((r) => {
      let depth, share, dollars;
      if (r.cls === 0) { depth = "None mapped"; share = "0%"; dollars = "$0"; }
      else {
        depth = r.depthHighM == null ? `${ftIn(r.depthLowM)} or more` : `${ftIn(r.depthLowM)} to under ${ftIn(r.depthHighM)}`;
        if (r.low == null) { share = `${NA} <span class="small">(${esc(r.why)})</span>`; dollars = NA; }
        else if (r.openEnded) { share = `at least ${pct(r.low)}`; dollars = `at least ${usd(r.low * v)}`; }
        else { share = r.low === r.high ? pct(r.low) : `${pct(r.low)} to ${pct(r.high)}`; dollars = r.low === r.high ? usd(r.low * v) : `${usd(r.low * v)} to ${usd(r.high * v)}`; }
      }
      return `<tr data-id="${r.id}"><td>${esc(r.title)}</td><td>${depth}</td><td class="num big">${share}</td>${hasValue ? `<td class="num">${dollars}</td>` : ""}</tr>`;
    }).join("");
    $("cost").innerHTML = head + body;
    renderCoastalCost(hasValue, v);
    if (state.spDoc) renderCoastalDepth();
    const i = state.inputs, pick = K.curveFor(CURVES, i.occupancy, i.storeys, i.basement);
    $("curve-note").innerHTML = pick.curve
      ? `Damage curve: Hazus ${esc(pick.soid)} (FEMA FAST riverine table, curve ${esc(pick.ddf)}: ${esc(pick.curve.occupancy)}, ${esc(pick.curve.description)}; source ${esc(pick.curve.source)}). Structure only: contents and equipment are not included. Per storm, not per year: the city's maps do not say how often each storm comes.`
      : `No damage curve yet: ${esc(pick.why)}. Fill in the field above.`;
  }

  // --- export ---
  function changes() {
    const out = [];
    for (const fd of FIELDS) {
      const a = state.pub[fd.key], b = state.inputs[fd.key];
      if (!same(b, a)) out.push({ field: fd.key, public: a ?? "", corrected: b ?? "", unit: fd.unit });
    }
    return out;
  }
  function csv() {
    const r = state.record || {};
    const base = {
      bin: state.bin, bbl: r.bbl ? String(r.bbl).replace(/\.0+$/, "") : state.place?.bbl || "",
      address: state.place?.label || "", timestamp_utc: new Date().toISOString().replace(/\.\d+Z$/, "Z"),
      source_note: $("source-note").value.trim(), tier: state.rec?.sa === 1 ? "detailed" : "screening", page_version: PAGE_VERSION,
    };
    return K.correctionCsv(base, changes());
  }
  function download() {
    const c = changes();
    if (c.length === 0) { $("download-msg").textContent = "You have not changed any field yet."; return; }
    const blob = new Blob([csv()], { type: "text/csv" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = `flood-correction-${state.bin || "building"}.csv`;
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
    $("download-msg").textContent = `${c.length} field${c.length > 1 ? "s" : ""} saved to the file.`;
  }

  function notes() {
    const s = META.sources, n = META.counts;
    const items = [
      `Flood depth: <a href="https://data.cityofnewyork.us/d/9i7c-xyvv">NYC Stormwater Flood Maps</a> (NYC Open Data 9i7c-xyvv), four storms of the city's planning scenarios, rain only. They do not include flooding from the sea or rivers.`,
      `Building record: <a href="https://data.cityofnewyork.us/d/bsin-59hv">Building Elevation and Subgrade</a> (NYC Open Data bsin-59hv), read from street-level imagery in 2021–2022; "none seen" means no space below street level was visible from outside. The page's copy for flood classes was fetched ${esc(s["bsin-59hv"].fetched_at.slice(0, 10))} (${n.rows_read.toLocaleString("en-US")} buildings).`,
      `Storm tide: still-water levels of the <a href="https://chs.erdc.dren.mil/">US Army Corps of Engineers' Coastal Hazards System</a> (North Atlantic Coast Comprehensive Study, ${esc(META.coastal.counts.save_points_complete)} points around the city), moved to 2026 sea level (+${esc(META.coastal.shift_m)} m from 1992), and <a href="https://hazards.fema.gov/femaportal/prelimdownload/">FEMA's preliminary flood maps</a> for where the sea reaches. The same rule as the Brooklyn coastal study's site figures: level of the sea less the ground. Its low curve exists only for the study's site, so here there is no low figure.`,
      `Building type, floors and basement where known: <a href="https://data.cityofnewyork.us/d/64uk-42ks">PLUTO</a> (64uk-42ks), which describes tax lots: on a lot with several buildings the floors are those of the tallest. Matched to Hazus occupancy classes with the rules of the Brooklyn study.`,
      `Damage: FEMA Hazus depth-damage curves for the structure, chosen by occupancy, floors and basement as FEMA's FAST tool does, read at the water depth above the lowest floor. Below the curve's lowest point a building with a basement takes the curve's lowest value, one without takes none.`,
      `What is sent where: the address you type goes to the <a href="https://geosearch.planninglabs.nyc/">NYC Planning Labs address search</a>, and the building number or location goes to NYC Open Data, as ordinary requests. This site has no server: nothing you type is stored or sent to us.`,
      `How the Brooklyn study was checked: <a href="../tests/">the test gallery ↗</a>. Detailed analysis for the Brooklyn waterfront: <a href="../analyse/">Analyse ↗</a>.`,
    ];
    $("notes").innerHTML = items.map((t) => `<li>${t}</li>`).join("");
  }

  async function init() {
    [META, CURVES] = await Promise.all([getJson(`${DATA}meta.json`), getJson(`${DATA}curves.json`)]);
    notes();
    const q = $("q");
    q.addEventListener("input", () => { clearTimeout(timer); const t = q.value.trim(); if (t.length < 3) { showHits([]); return; } timer = setTimeout(() => suggest(t), 250); });
    q.addEventListener("keydown", (e) => {
      if ($("hits").hidden) return;
      if (e.key === "ArrowDown" || e.key === "ArrowUp") {
        e.preventDefault();
        active = (active + (e.key === "ArrowDown" ? 1 : -1) + hits.length) % hits.length;
        [...$("hits").children].forEach((li, i) => li.setAttribute("aria-selected", String(i === active)));
        q.setAttribute("aria-activedescendant", `hit-${active}`);
      } else if (e.key === "Escape") showHits([]);
    });
    $("hits").addEventListener("mousedown", (e) => { const li = e.target.closest("li"); if (li) { e.preventDefault(); choose(hits[+li.dataset.i]); } });
    $("search").addEventListener("submit", (e) => { e.preventDefault(); if (active >= 0 && hits[active]) choose(hits[active]); else if (q.value.trim()) lookUp(q.value.trim()); });
    $("download").addEventListener("click", download);
    window.__mine = { state, currentLoss, currentCoastal, csv, changes, choose, lookUp };
    idle();
    document.body.dataset.ready = "1";
    const start = new URLSearchParams(location.search).get("q");
    if (start) { q.value = start; await lookUp(start); }
  }
  init().catch((e) => {
    document.body.dataset.error = String(e && e.message || e);
    $("progress").hidden = true;
    $("search-msg").textContent = "The page's own data could not be loaded. Reload the page.";
  });
})();
