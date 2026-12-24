// Headless smoke test of the hail page and the Texas data explorer (Chrome DevTools protocol, no npm dependencies).
// Since V5 the site has a landing page (<url>), the hail project (<url>hail/) and the data explorer
// (<url>validation/explore/); tools/smoke-validation.mjs covers the assessments page.
//   python3 -m http.server 8770 --bind 127.0.0.1 --directory site   (in another shell)
//   node tools/smoke.mjs <out dir> [url] [width] [height]
// Covers the Risk tab, then every source of the Hail evidence tab and of the explorer (shared/sources.js),
// then the landing page and the forwarding of addresses from before the split.
// Exits 1 on any failed check, console message or script error; writes screenshots to <out dir>.
import { spawn } from "node:child_process";
import { mkdirSync, writeFileSync } from "node:fs";

const CHROME = process.env.CHROME || "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const [S, URL = "http://127.0.0.1:8770/", W = "1440", H = "900"] = process.argv.slice(2);
const HAIL = `${URL}hail/`, EXPLORE = `${URL}validation/explore/`;
const pageOf = (tab) => (tab === "crc" || tab === "crc-about" ? EXPLORE : HAIL);
const port = Number(process.env.CDP_PORT) || 9336; mkdirSync(S, { recursive: true });
const chrome = spawn(CHROME, ["--headless=new", "--disable-gpu", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--no-sandbox", `--remote-debugging-port=${port}`, `--user-data-dir=${S}/cdp-profile`, `--window-size=${W},${H}`, "about:blank"], { stdio: "ignore" });
process.on("exit", () => chrome.kill());
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let targets; for (let i = 0; i < 50 && !targets; i++) { try { targets = await (await fetch(`http://127.0.0.1:${port}/json`)).json(); } catch { await sleep(200); } }
const ws = new WebSocket(targets.find((t) => t.type === "page").webSocketDebuggerUrl); await new Promise((r) => (ws.onopen = r));
let id = 0; const pending = new Map(); const messages = [];
ws.onmessage = (ev) => { const m = JSON.parse(ev.data);
  if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); }
  if (m.method === "Runtime.consoleAPICalled" && m.params.type !== "debug") messages.push(`${m.params.type}: ${m.params.args.map((a) => a.value ?? a.description).join(" ").slice(0, 300)}`);
  if (m.method === "Runtime.exceptionThrown") messages.push((m.params.exceptionDetails.exception?.description || m.params.exceptionDetails.text).slice(0, 300));
  if (m.method === "Log.entryAdded" && m.params.entry.level === "error" && !/favicon/.test(m.params.entry.text + m.params.entry.url)) messages.push(`${m.params.entry.source}: ${m.params.entry.text} ${m.params.entry.url || ""}`); };
const send = (method, params = {}) => new Promise((r) => { const i = ++id; pending.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });
const ev = async (e) => { const r = await send("Runtime.evaluate", { expression: e, returnByValue: true, awaitPromise: true }); return r.result?.result?.value ?? r.result?.exceptionDetails?.exception?.description; };
await send("Runtime.enable"); await send("Page.enable"); await send("Log.enable"); await send("Network.enable"); await send("Network.setCacheDisabled", { cacheDisabled: true });
await send("Emulation.setDeviceMetricsOverride", { width: +W, height: +H, deviceScaleFactor: 1, mobile: false });
const shot = async (name) => { const s = await send("Page.captureScreenshot", { format: "png" }); writeFileSync(`${S}/${name}.png`, Buffer.from(s.result.data, "base64")); };
const open = async (url) => { await send("Page.navigate", { url }); for (let i = 0; i < 120; i++) { await sleep(250); const d = await ev("document.body ? (document.body.dataset.ready || document.body.dataset.error || (document.body.classList.contains('landing') ? 'landing' : '')) : ''"); if (d) break; } await sleep(2500); };
const failures = []; const check = (name, ok, got) => { console.log(`${ok ? "ok  " : "FAIL"} ${name}${ok ? "" : ` — got ${JSON.stringify(got)}`}`); if (!ok) failures.push(name); };
const data = async () => JSON.parse(await ev("JSON.stringify(document.body.dataset)"));

await open(HAIL);
// Default view: plants under 20 MW are hidden, and the page says so in the table head, the legend and the note.
{ const dd = JSON.parse(await ev("JSON.stringify(document.body.dataset)")); const small = await ev("__risk.data.plants.filter((p) => p.mw < 20).length");
  check("default hides plants under 20 MW", dd.minMw === "20" && Number(dd.hidden) === small && small > 0 && Number(dd.rows) === (await ev("__risk.data.plants.length")) - small, dd);
  const said = [await ev("document.getElementById('hidden-note').textContent"), await ev("document.getElementById('risk-legend').innerText"), await ev("document.getElementById('table-note').innerText"), await ev("document.getElementById('plant-count').textContent")];
  check("the hidden plants are mentioned on the display", said[0].includes(`${small} plants under 20 MW`) && /under 20 MW are not shown/.test(said[1]) && said[2].includes(`${small} smaller plants are hidden`) && / of /.test(said[3]), said); }
// The Risk table now opens with a capacity filter (#min-mw); the checks below are about all plants, so show them all.
await ev("(() => { const s = document.getElementById('min-mw'); if (s && s.value !== '0') { s.value = '0'; s.onchange(); } })()"); await sleep(400);
let d = await data();
check("page ready, Risk tab first", d.ready === "1" && d.tab === "risk" && !d.error, d);
check("table lists every plant", d.rows === String(await ev("__risk.data.totals.plants")), d.rows);
const legend = await ev("document.getElementById('risk-legend').innerText");
check("legend on the map has a unit and numeric ranges", /per year/.test(legend) && /<\s*[\d.]+/.test(legend) && /≥\s*[\d.]+/.test(legend) && /[\d.]+ – [\d.]+/.test(legend), legend);
check("legend names the v1 radar event set, regional screening, and the size scale", /Radar event set/.test(legend) && /regional screening/.test(legend) && /CAPACITY, MW AC/i.test(legend), legend);
// S-e: the tab opens on v1 (radar); the foot totals it and the note gives v1 first, then the v0 totals
{ const t = JSON.parse(await ev("JSON.stringify(__risk.data.totals)")); const f = await ev("document.querySelector('#plants tfoot').innerText"); const note = await ev("document.getElementById('table-note').innerText");
  check("opens on v1 (radar): foot total and note, v1 before v0", d.measure === "v1_usd" && f.includes((t.v1_usd / 1e6).toFixed(2)) && /v1 on the radar event set/.test(note) && note.indexOf("v1") < note.indexOf("v0") && /storm reports/.test(note), [d.measure, f, note]); }
check("scale bar present", (await ev("document.querySelector('.maplibregl-ctrl-scale')?.textContent || ''")).includes("km"));
await shot("n1-overview");

// select from the table: row, ring, circle, tags and detail agree
const first = d.first; await ev("document.querySelector('#plants tbody tr').click()"); await sleep(3000); d = await data();
check("table click selects the plant", d.selected === first, d.selected);
const layers = await ev("JSON.stringify(__risk.overlay._props.layers.map((l) => l.id))");
check("map draws ring, report circle and reports", ["sel-ring", "sel-circle", "sel-reports", "plants"].every((l) => layers.includes(l)), layers);
const tags = await ev("JSON.stringify([...document.querySelectorAll('.tag')].map((t) => t.textContent))");
const sel = JSON.parse(await ev(`JSON.stringify(__risk.data.plants.find((p) => p.id === '${first}'))`));
check("name tag and circle label on the map", tags.includes(sel.name) && /report circle r = [\d.]+ km · \d+ reports/.test(tags), tags);
check("circle label matches the plant's report count", tags.includes(`${sel.reports} reports`), tags);
const detail = await ev("document.getElementById('risk-detail').innerText");
check("detail shows the same plant with both bases", detail.includes(sel.name) && /as reported/i.test(detail) && /bias-corrected/i.test(detail), detail.slice(0, 200));
check("detail shows v1 first, v0 on the same events, the composite and the v1 assumptions", /v1, radar event set \(band /.test(detail) && detail.indexOf("v1, radar event set") < detail.indexOf("v0 on the same radar events") && detail.indexOf("v0 on the same radar events") < detail.indexOf("as reported") && /composite/i.test(detail) && /no hurricanes/i.test(detail) && /Assumptions behind the loss \(v1\)/i.test(detail) && /regional screening/i.test(detail), detail.slice(0, 600));
check("plant damage chart draws v1 with the v0 curve dashed", (await ev("document.querySelectorAll('#ch-curve path').length")) >= 2 && !!(await ev("document.querySelector('#ch-curve path[stroke-dasharray]')")) && /v1/.test(await ev("document.getElementById('ch-curve').innerText")), await ev("document.getElementById('ch-curve').innerText"));
check("selected row is marked", (await ev("document.querySelector('#plants tr.sel')?.dataset.id")) === first);
check("address carries the selection", (await ev("location.hash")).includes(`plant=${first}`));
await shot("n2-selected");

// select from the map: click the pixel of another plant
const other = JSON.parse(await ev("JSON.stringify((() => { const p = __risk.data.plants.find((q) => q.name.includes('Fighting Jays')); const xy = __risk.map.project([p.lon, p.lat]); const r = document.getElementById('risk-map').getBoundingClientRect(); return { id: p.id, x: r.left + xy.x, y: r.top + xy.y }; })())"));
await ev(`__risk.map.jumpTo({ center: __risk.map.getCenter() })`);
const pos = JSON.parse(await ev(`JSON.stringify((() => { const p = __risk.data.plants.find((q) => q.id === '${other.id}'); __risk.map.jumpTo({ center: [p.lon, p.lat], zoom: 9 }); const xy = __risk.map.project([p.lon, p.lat]); const r = document.getElementById('risk-map').getBoundingClientRect(); return { x: r.left + xy.x, y: r.top + xy.y }; })())`));
await sleep(1500);
for (const type of ["mouseMoved", "mousePressed", "mouseReleased"]) await send("Input.dispatchMouseEvent", { type, x: pos.x, y: pos.y, button: type === "mouseMoved" ? "none" : "left", clickCount: 1 });
await sleep(3000); d = await data();
check("map click selects the plant under the pointer", d.selected === other.id, d.selected);
await shot("n3-map-click");

// measure and basis: totals move from the as-reported to the bias-corrected total
await ev("(() => { const s = document.getElementById('measure'); s.value = 'loss_usd'; s.onchange(); })()"); await sleep(600);
const totals = JSON.parse(await ev("JSON.stringify(__risk.data.totals)"));
const foot = () => ev("document.querySelector('#plants tfoot').innerText");
check("loss total in the table foot, as reported", (await foot()).includes((totals.loss_usd / 1e6).toFixed(2)), await foot());
await ev("document.querySelector('#basis [data-basis=\"1\"]').click()"); await sleep(600); d = await data();
check("basis switch sets bias-corrected", d.basis === "1" && (await ev("document.querySelector('#basis [data-basis=\"1\"]').getAttribute('aria-checked')")) === "true", d.basis);
check("loss total in the table foot, bias-corrected", (await foot()).includes((totals.loss_usd_c / 1e6).toFixed(2)), await foot());
check("legend follows the measure and the basis, with the reports' period", /\$ million per year/.test(await ev("document.getElementById('risk-legend').innerText")) && /bias-corrected/.test(await ev("document.getElementById('risk-legend').innerText")) && /1996–\d{4}/.test(await ev("document.getElementById('risk-legend').innerText")) && /v0/.test(await ev("document.getElementById('risk-legend').innerText")));
const top = JSON.parse(await ev("JSON.stringify([...__risk.data.plants].sort((a, b) => (b.loss_usd_c ?? -1) - (a.loss_usd_c ?? -1))[0].id)"));
check("table sorted by the active basis, largest first", (await ev("document.querySelector('#plants tbody tr').dataset.id")) === top);
await ev("document.querySelector('#plants thead th[data-sort=\"name\"]').click()"); await sleep(300);
const names = JSON.parse(await ev("JSON.stringify([...document.querySelectorAll('#plants tbody tr')].slice(0, 3).map((r) => r.querySelector('td').childNodes[1].textContent))"));
check("sort by name", names.join("|") === [...names].sort((a, b) => a.toLowerCase() < b.toLowerCase() ? -1 : 1).join("|"), names);
await ev("(() => { const i = document.getElementById('plant-filter'); i.value = 'fort bend'; i.oninput({ target: i }); })()"); await sleep(300);
check("filter narrows the table", Number((await data()).rows) > 0 && Number((await data()).rows) < 20, (await data()).rows);
await ev("(() => { const s = document.getElementById('measure'); s.value = 'radar_days'; s.onchange(); })()"); await sleep(500);
check("radar measure disables the basis switch", (await ev("document.querySelector('#basis button').disabled")) === true && /days per year/.test(await ev("document.getElementById('risk-legend').innerText")));
await ev("document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' }))"); await sleep(400);
check("Escape clears the selection", ((await data()).selected || "") === "" && (await ev("document.querySelectorAll('.tag').length")) === 0);

// tabs: Hail evidence (hail page) and Texas data (explorer page) are the same viewer in a pane #tab-sources
const PANE = { risk: "tab-risk", evidence: "tab-sources", crc: "tab-sources", methods: "tab-methods" };
const srcReady = async () => { for (let i = 0; i < 240; i++) { await sleep(125); if (await ev("document.body.dataset.sourcesReady || document.body.dataset.sourcesError || document.body.dataset.error || ''")) break; } await sleep(700); };
const srcReset = () => ev("document.body.dataset.sourcesReady = ''");
// python's http.server now and then drops a connection Chrome wanted to reuse (net::ERR_SOCKET_NOT_CONNECTED) and a module import fails.
// That is the test server, not the page: say so, forget that one message and load once more. Anything else stays a failure.
let retries = 0;
const dropped = async () => { const k = messages.findIndex((m) => /ERR_SOCKET_NOT_CONNECTED/.test(m)); if (k < 0 || retries >= 2 || !/dynamically imported module/.test((await data()).error || "")) return false; retries++; console.log(`note retrying after a dropped connection: ${messages[k]}`); messages.splice(k, 1); return true; };
const onPage = async (page) => (await ev("location.href")).split("#")[0].split("?")[0] === page;
const openTabOnce = async (tab) => { if (!(await onPage(pageOf(tab)))) { await open(pageOf(tab)); if (pageOf(tab) === EXPLORE) await srcReady(); } const wait = (tab === "evidence" || tab === "crc") && (await ev("document.body.dataset.origin || ''")) !== { evidence: "crc-lab", crc: "crc-sdk" }[tab]; if (wait) await srcReset(); await ev(`document.querySelector('.tab[data-tab="${tab}"]').click()`); if (wait) await srcReady(); else await sleep(300); };
const openTab = async (tab) => { await openTabOnce(tab); if (await dropped()) { await open(pageOf(tab)); await openTabOnce(tab); } };
const openLink = async (url) => { await open(url); await srcReady(); if (await dropped()) { await open(url); await srcReady(); } };
for (const tab of ["evidence", "crc", "methods", "risk"]) { await openTab(tab); check(`tab ${tab} opens`, (await data()).tab === tab && (await ev(`!document.getElementById('${PANE[tab]}').classList.contains('hidden')`)) === true && !(await data()).error, await data()); }

// ---------- Hail evidence and CRC data: every source of each origin ----------
const registry = JSON.parse(await ev(`fetch('${URL}layers.json').then((r) => r.text())`));
const S_ = (expr) => ev(`(() => { const S = __sources; return ${expr}; })()`);
const J = async (expr) => JSON.parse(await ev(`JSON.stringify((() => { const S = __sources; return ${expr}; })())`));
const text = (id) => ev(`document.getElementById('${id}').innerText`);
const legendText = async () => (await text("src-legend")).replace(/\s+/g, " ");
const layerIds = async () => ((await data()).layers || "").split(" ");
const detailState = () => J(`({ open: !document.getElementById('detail').classList.contains('hidden'), empty: !document.getElementById('src-empty').classList.contains('hidden'), title: document.getElementById('detail-title').textContent, rows: document.querySelectorAll('#detail-meta tr').length, table: document.querySelectorAll('#detail-table tr').length, svg: !!document.querySelector('#chart svg'), picked: document.body.dataset.picked || '' })`);
const pickSource = async (id) => { if ((await data()).source !== id) { await srcReset(); await ev(`document.querySelector('#sources .src-row[data-id="${id}"]').click()`); await srcReady(); } };
const setValue = async (id, value, event = "change") => { await srcReset(); await ev(`(() => { const el = document.getElementById('${id}'); if (el.type === 'checkbox') el.checked = ${JSON.stringify(value)}; else el.value = ${JSON.stringify(String(value))}; el.dispatchEvent(new Event('${event}')); })()`); await srcReady(); };
const press = async (selector) => { await srcReset(); await ev(`document.querySelector('${selector}').click()`); await srcReady(); };
const mouse = async (type, x, y, extra = {}) => send("Input.dispatchMouseEvent", { type, x, y, button: type === "mouseMoved" ? "none" : "left", clickCount: 1, ...extra });
// move the pointer to a place on the sources map (optionally jumping there first), report the hover box, then click
const clickMap = async (lon, lat, zoom) => {
  const pos = await J(`(() => { ${zoom ? `S.map.jumpTo({ center: [${lon}, ${lat}], zoom: ${zoom} });` : ""} const xy = S.map.project([${lon}, ${lat}]); const r = document.getElementById('map').getBoundingClientRect(); return { x: r.left + xy.x, y: r.top + xy.y }; })()`);
  await sleep(1500); await mouse("mouseMoved", pos.x - 3, pos.y - 3); await sleep(150); await mouse("mouseMoved", pos.x, pos.y); await sleep(500);
  const hover = await J("({ shown: !document.getElementById('src-hover').classList.contains('hidden'), text: document.getElementById('src-hover').innerText })");
  await mouse("mousePressed", pos.x, pos.y); await mouse("mouseReleased", pos.x, pos.y); await sleep(1200);
  return hover;
};
const escape = async () => { await ev("document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' }))"); await sleep(700); };
const fits = () => J("({ page: document.documentElement.scrollWidth <= innerWidth && document.body.scrollWidth <= innerWidth, pane: (() => { const p = document.getElementById('tab-sources'); return p.scrollWidth <= p.clientWidth + 1; })(), cols: [...document.querySelectorAll('#tab-sources > .col')].every((c) => c.scrollWidth <= c.clientWidth + 1) })");
// every control of the selected source sits above the fold, without scrolling the column
const controlsVisible = () => J("(() => { const ctl = document.querySelector('#source-panel .ctl:not(.hidden)'); const els = [...ctl.querySelectorAll('input, select, button')].filter((e) => e.offsetParent && !e.closest('.list') && !e.closest('#events-types')); const bottom = Math.max(0, ...els.map((e) => e.getBoundingClientRect().bottom)); const lists = [...ctl.querySelectorAll('.list, #events-types')].filter((e) => e.offsetParent).map((e) => e.getBoundingClientRect().top); return { n: els.length, bottom: Math.round(bottom), listTop: Math.round(Math.max(0, ...lists)), h: innerHeight, scrolled: document.querySelector('.src-scroll').scrollTop }; })()");
const UNIT = { storm_events: /inches/, storm_curves: /\bmm\b/, hail_compare: /hail days per year/, wind_reports: /reports per year/, wind_stations: /m\/s/, gust_regions: /m\/s/, tornado: /a year/, joint: /events a year/, study_area: /km²/, ibtracs: /\bkt\b/, coops: /\bm\b/, ghcnh: /degC|°C/, era5: /°C/, crc_open: /°C/, jrc_flood: /\bm\b/, flood_evidence: /gauges/ };
const KIND = { storm_events: "events", storm_curves: "cells", hail_compare: "compare", wind_reports: "compare", wind_stations: "stations", gust_regions: "stations", tornado: "stations", joint: "stations", study_area: "areas", ibtracs: "tracks", coops: "stations", ghcnh: "stations", era5: "cells", crc_open: "cells", jrc_flood: "cells", flood_evidence: "stations" };
const walk = async (tab, origin) => {
  await openTab(tab);
  const want = registry.sources.filter((s) => s.origin === origin && s.id !== "solar_plants").map((s) => s.id);
  const rows = await J("[...document.querySelectorAll('#sources .src-row')].map((b) => b.dataset.id)");
  check(`${tab}: picker lists the ${want.length} sources of ${origin}, one line each, plants left out`, rows.join() === want.join() && (await J("[...document.querySelectorAll('#sources .src-row')].every((b) => b.offsetHeight <= 32 && /loaded|prototype|draft/.test(b.querySelector('.m').textContent))")), rows);
  // dates: every source that carries "updated" in the registry shows it in its row (site/layers.json, tools/stamp_updated.py)
  check(`${tab}: a dated source's row says when its data was updated`, await J("[...document.querySelectorAll('#sources .src-row')].every((b) => { const s = S.registry.sources.find((x) => x.id === b.dataset.id); return !s.updated || /updated \\d{1,2} [A-Z][a-z]{2}/.test(b.querySelector('.m').textContent); })"));
  check(`${tab}: one source is marked as selected`, (await ev("document.querySelectorAll('#sources .src-row[aria-selected=\"true\"]').length")) === 1 && want.includes((await data()).source), (await data()).source);
  for (const id of want) {
    const before = messages.length; await pickSource(id); const d = await data();
    check(`${id}: renders`, d.source === id && d.sourcesReady === "1" && !d.sourcesError && !d.error && (await layerIds()).length >= 2 && (await ev("document.querySelector('#sources .src-row[aria-selected=\"true\"]').dataset.id")) === id, d);
    check(`${id}: no console message or script error`, messages.length === before, messages.slice(before));
    const lg = await legendText();
    check(`${id}: legend on the map has numbers and a unit`, /\d/.test(lg) && UNIT[id].test(lg) && (/\d{4}/.test(lg) || /Static hazard map/.test(lg)), lg);
    if (KIND[id] === "cells" || KIND[id] === "compare" || id === "ibtracs") { const ticks = await J("[...document.querySelectorAll('#src-legend .ticks span')].map((t) => t.textContent)"); check(`${id}: colour ramp carries numeric ticks`, ticks.length >= 5 && ticks.every((t) => /\d/.test(t)) && /≥/.test(ticks[ticks.length - 1]), ticks); }
    check(`${id}: address carries the source`, (await ev("location.hash")).includes(`source=${id}`) && (await ev("location.hash")).includes(`tab=${tab}`), await ev("location.hash"));
    const f = await fits(); check(`${id}: no horizontal overflow at ${W}px`, f.page && f.pane && f.cols, f);
    const cv = await controlsVisible(); check(`${id}: controls are above the fold`, (cv.n > 0 ? cv.bottom <= cv.h : cv.listTop > 0) && cv.listTop < cv.h - 120 && cv.scrolled === 0, cv);
    check(`${id}: legend, scale bar and attribution do not cover each other`, await J("(() => { const r = (el) => el.getBoundingClientRect(); const hit = (a, b) => a.left < b.right && b.left < a.right && a.top < b.bottom && b.top < a.bottom; const w = document.getElementById('src-map-wrap'); const lg = r(document.getElementById('src-legend')), sc = r(w.querySelector('.maplibregl-ctrl-scale')), at = r(w.querySelector('.maplibregl-ctrl-attrib')), co = r(document.getElementById('src-coords')), m = r(w); return !hit(lg, sc) && !hit(lg, at) && !hit(sc, at) && !hit(co, sc) && !hit(co, at) && !hit(co, lg) && lg.top >= m.top && lg.bottom <= m.bottom && document.getElementById('src-legend').scrollHeight <= document.getElementById('src-legend').clientHeight + 1; })()"));
    check(`${id}: detail column shows its empty state`, (await detailState()).empty === true && (await text("src-empty-text")).length > 40);
    await sleep(600); await shot(`s-${tab}-${id}`);
    await perSource[id]();
  }
};
const cellClick = async (id, layerId) => {
  // a cell with a value near the middle of Texas
  const c = await J(`(() => { const p = [...S.files.entries()].find(([k]) => k.startsWith(S.hazard + '/'))[1]; const k = S.manifest.return_periods.indexOf(S.rp); let best = -1, bd = 1e9; p.cells.forEach((cell, i) => { if (p.values[i][k] === null) return; const [la, lo] = h3.cellToLatLng(cell); const dd = (la - 31.3) ** 2 + (lo + 99.2) ** 2; if (dd < bd) { bd = dd; best = i; } }); const [lat, lon] = h3.cellToLatLng(p.cells[best]); return { cell: p.cells[best], lat, lon }; })()`);
  const hover = await clickMap(c.lon, c.lat);
  check(`${id}: hover readout shows value and unit`, hover.shown && /\d/.test(hover.text) && UNIT[id].test(hover.text), hover);
  const d = await detailState(); const ids = await layerIds();
  check(`${id}: cell click fills the detail column`, d.open && !d.empty && d.rows >= 5 && d.table === 9 && d.svg && d.picked === "cell" && (await text("detail-meta")).includes(c.cell), d);
  check(`${id}: selected cell is outlined on the map`, ids.includes("sel-cell") && ids.indexOf("sel-cell") > ids.indexOf(layerId), ids);
  await shot(`s-${id}-cell`);
  await escape(); check(`${id}: Escape clears the selection`, (await detailState()).empty && !(await layerIds()).includes("sel-cell"), await layerIds());
};
const stationClick = async (id) => {
  const st = await J(`(() => { const f = S.files.get('geo:${id}').features[2]; return { lon: f.geometry.coordinates[0], lat: f.geometry.coordinates[1], label: f.properties.label }; })()`);
  const hover = await clickMap(st.lon, st.lat, 8);
  check(`${id}: hover readout names the station with value and unit`, hover.shown && hover.text.includes(st.label) && /\d/.test(hover.text) && UNIT[id].test(hover.text), hover);
  let d = await detailState(); let ids = await layerIds();
  check(`${id}: station click fills the detail column`, d.open && d.title === st.label && d.rows >= 3 && d.table > 3 && d.svg && d.picked === "point", d);
  check(`${id}: selected station is ringed on the map and marked in the list`, ids.includes("sel-ring") && (await ev("document.querySelector('#stations-list li.sel')?.textContent || ''")).includes(st.label), ids);
  await shot(`s-${id}-station`);
  await escape(); check(`${id}: Escape clears the selection`, (await detailState()).empty && !(await layerIds()).includes("sel-ring") && (await ev("document.querySelectorAll('#stations-list li.sel').length")) === 0);
  await ev("document.querySelector('#stations-list li').click()"); await sleep(1200); d = await detailState(); ids = await layerIds();
  check(`${id}: list click selects a station`, d.open && d.svg && ids.includes("sel-ring"), d);
  await escape(); await ev("document.getElementById('src-reset').click()"); await sleep(900);
};
const perSource = {
  wind_reports: async () => {
    check("wind_reports: empty state names its own records", /measured and estimated gust reports/.test(await text("src-empty-text")), await text("src-empty-text"));
    const lg = await legendText(); check("wind_reports: legend opens on measured gusts per year", /Measured gusts/.test(lg) && /2006–2025/.test(lg), lg);
    const cell = await J("(() => { const c = S.cmp; const v = c.data.sources.MG.values; let best = 0; v.forEach((x, i) => { if (x > v[best]) best = i; }); const [lat, lon] = h3.cellToLatLng(c.data.cells[best]); return { cell: c.data.cells[best], lat, lon }; })()");
    const hover = await clickMap(cell.lon, cell.lat);
    check("wind_reports: hover readout lists measured and estimated gusts with the unit", hover.shown && /reports per year/.test(hover.text) && /Estimated/.test(hover.text), hover);
    const d = await detailState(); const meta = await text("detail-meta");
    check("wind_reports: cell click fills the detail column with the largest measured gust", d.open && d.table === 3 && (await ev("document.querySelectorAll('#chart .bar').length")) === 2 && meta.includes(cell.cell) && /Largest measured gust/i.test(meta) && !/reporting rate/i.test(meta), { d, meta });
    check("wind_reports: the caveat says screening, unobserved and occurrence only", /Regional screening/.test(await text("detail-foot")) && /unobserved/.test(await text("detail-foot")) && /occurrence only/.test(await text("detail-foot")));
    await shot("s-wind_reports-cell");
    await escape(); await ev("document.getElementById('src-reset').click()"); await sleep(900);
  },
  study_area: async () => {
    const lg = await legendText(); check("study_area: legend names the study area, D1 and the pilot box with their extents and plant counts", /Study area: northern Texas: 31–36.5° N/.test(lg) && /D1 \(study area \+ 1°\)/.test(lg) && /Pilot box/.test(lg) && (await J("S.files.get('geo:study_area').features.length")) === 3, lg);
  },
  gust_regions: async () => {
    const lg = await legendText(); check("gust_regions: one compact legend lists the regions, and says which marker is a station and which a plant", /R1 /.test(lg) && /station \(circle/.test(lg) && /plant \(diamond\)/.test(lg) && (await ev("document.querySelectorAll('#src-legend h3').length")) === 1 && (await ev("document.querySelectorAll('#src-legend .row .diamond').length")) >= 1, lg);
    // the 18 regions sit in two columns and their labels wrap rather than being cut (2026-12-14: the one-column legend covered central Texas)
    const gl = await J("(() => { const L = document.getElementById('src-legend'), m = document.getElementById('src-map-wrap').getBoundingClientRect(), r = L.getBoundingClientRect(); const lbs = [...L.querySelectorAll('.grid .row .lb')]; return { rows: lbs.length, n: S.files.get('geo:gust_regions').features.length, cut: lbs.filter((x) => x.scrollWidth > x.clientWidth + 1).length, h: Math.round(r.height), mapH: Math.round(m.height) }; })()");
    check("gust_regions: legend lists every region in two columns, no label cut, under half the map's height", gl.rows === gl.n && gl.cut === 0 && gl.h < gl.mapH / 2, gl);
    const n = await J("(() => ({ regions: S.files.get('geo:gust_regions').features.length, stations: S.files.get('geo:gust_region_stations').features.length, plants: S.files.get('geo:gust_region_plants').features.length }))()");
    const cap = `${n.regions} regions · ${n.stations} stations · ${n.plants} plants`;
    check("gust_regions: captions count regions, stations and plants apart", (await text("stations-status")).startsWith(cap) && (await text("status")).includes(cap), [cap, await text("stations-status"), await text("status")]);
    check("gust_regions: regions, stations and plants are loaded", n.regions >= 1 && n.stations >= 21 && n.plants >= 40, n);
    const pl = await J("(() => { const f = S.files.get('geo:gust_region_plants').features[0]; return { lon: f.geometry.coordinates[0], lat: f.geometry.coordinates[1], label: f.properties.label }; })()");
    await clickMap(pl.lon, pl.lat, 7);
    const d = await detailState(); const meta = await text("detail-meta");
    check("gust_regions: a plant click keeps the zoom and rings the plant", Math.abs((await J("S.map.getZoom()")) - 7) < 0.01 && (await layerIds()).includes("sel-ring"), await J("S.map.getZoom()"));
    check("gust_regions: a plant's panel says how its value is made, with the station spread", d.open && d.title === pl.label && /region's (index-flood )?curve/i.test(meta) && /spread/i.test(meta) && d.svg, { d, meta: meta.slice(0, 300) });
    await shot("gust-regions-plant-v2");
    await escape();
    await ev("(() => { const li = [...document.querySelectorAll('#stations-list li')].find((x) => /^R1 /.test(x.textContent)); li.click(); })()"); await sleep(1200);
    const r = await detailState(); const rm = await text("detail-meta");
    const z = await J("S.map.getZoom()"); const bb = await J("(() => { const b = S.map.getBounds(); return [b.getWest(), b.getSouth(), b.getEast(), b.getNorth()]; })()");
    check("gust_regions: picking a region fits the map to its outline", z > 5 && z < 8 && bb[0] < -97 && bb[2] > -96, { z, bb });
    check("gust_regions: a region's panel gives its pooled curve, stations and spread", r.open && /^R1 /.test(r.title) && /Hosking-Wallis H1/i.test(rm) && /Stations in it/i.test(rm) && /Station spread/i.test(rm), { r, rm: rm.slice(0, 300) });
    await shot("gust-regions-region-v2");
    await escape(); await ev("document.getElementById('src-reset').click()"); await sleep(900);
  },
  joint: async () => {
    // counts and years are read from the loaded file, not typed here
    const t = await J("(() => { const d = S.files.get('geo:joint_stations'); const f = d.features[0]; return { n: d.features.length, inClasses: d.legend.classes.reduce((a, c) => a + c.n, 0), lon: f.geometry.coordinates[0], lat: f.geometry.coordinates[1], label: f.properties.label, hail: f.properties.hail_per_year }; })()");
    const lg = await legendText();
    check("joint: legend counts the stations, one row per colour class", lg.includes(`${t.n} gust stations`) && t.inClasses === t.n && (await ev("document.querySelectorAll('#src-legend .row').length")) === (await J("S.files.get('geo:joint_stations').legend.classes.length")), { lg, t });
    check("joint: the blurb says when the data was added and updated", /Data added \d{1,2} [A-Z][a-z]{2} \d{4}/.test(await text("source-blurb")), await text("source-blurb"));
    const hover = await clickMap(t.lon, t.lat, 8);
    check("joint: hover names the station", hover.shown && hover.text.includes(t.label), hover);
    const d = await detailState(); const meta = await text("detail-meta");
    check("joint: a station's panel gives the hail days and the wind-first and hail-first shares", d.open && d.title === t.label && /wind first/i.test(meta) && /hail first/i.test(meta) && meta.includes(t.hail), { d, meta: meta.slice(0, 400) });
    await shot("s-joint-station");
    await escape(); await ev("document.getElementById('src-reset').click()"); await sleep(900);
  },
  tornado: async () => {
    // counts and period are read from the loaded file, not typed here
    const t = await J("(() => { const d = S.files.get('geo:tornado_plants'); const f = d.features[0]; return { n: d.features.length, inClasses: d.legend.classes.reduce((a, c) => a + c.n, 0), period: (d.legend.unit.match(/\\d{4}–\\d{4}/) || [''])[0], lon: f.geometry.coordinates[0], lat: f.geometry.coordinates[1], label: f.properties.label, ef2: f.properties.ef2 }; })()");
    const lg = await legendText();
    check("tornado: legend says regional screening, the plant count and the period, one row per colour class", /regional screening/.test(lg) && lg.includes(`${t.n} plants`) && t.period && lg.includes(t.period) && t.inClasses === t.n && (await ev("document.querySelectorAll('#src-legend .row').length")) === (await J("S.files.get('geo:tornado_plants').legend.classes.length")), { lg, t });
    check("tornado: caption counts the plants", (await text("stations-status")).startsWith(`${t.n} plants`) && (await text("status")).includes(`${t.n} plants`), [await text("stations-status"), await text("status")]);
    const hover = await clickMap(t.lon, t.lat, 8);
    check("tornado: hover names the plant and its EF2 chance", hover.shown && hover.text.includes(t.label) && /EF2 or stronger: 1 in [\d,]+ years/.test(hover.text), hover);
    const d = await detailState(); const meta = await text("detail-meta");
    check("tornado: a plant's panel gives EF0 to EF4 with the empirical value beside them", d.open && d.title === t.label && [0, 1, 2, 3, 4].every((k) => meta.toLowerCase().includes(`ef${k} or stronger`)) && /empirical/i.test(meta) && meta.includes(t.ef2) && (await layerIds()).includes("sel-ring"), { d, meta: meta.slice(0, 400) });
    check("tornado: the caveat says regional screening", /Regional screening/.test(await text("detail-foot")), await text("detail-foot"));
    await shot("s-tornado-plant");
    await escape(); check("tornado: Escape clears the selection", (await detailState()).empty && !(await layerIds()).includes("sel-ring"));
    await ev("document.getElementById('src-reset').click()"); await sleep(900);
  },
  wind_stations: async () => {
    await stationClick("wind_stations");
  },
  storm_events: async () => {
    const lg = await legendText(); check("storm_events: legend lists the report types with counts", /Hail, inches [\d,]+/.test(lg) && /Thunderstorm Wind, knots [\d,]+/.test(lg), lg);
    await setValue("events-from", 2023);
    const e = await J("(() => { const ev = S.events; const hail = ev.index.types.indexOf('Hail'); for (let i = ev.n - 1; i >= 0; i--) if (ev.type[i] === hail && ev.year[i] === 2024 && ev.lon[i] === ev.lon[i] && ev.mag[i] >= 2) return { i, lon: ev.lon[i], lat: ev.lat[i], id: ev.id[i] }; })()");
    const hover = await clickMap(e.lon, e.lat, 11);
    check("storm_events: hover readout shows type, size and unit", hover.shown && /Hail|Wind/.test(hover.text) && /[\d.]+ (inches|knots)/.test(hover.text) && /UTC/.test(hover.text), hover);
    let d = await detailState(); let ids = await layerIds();
    check("storm_events: report click fills the detail column", d.open && /, 20\d\d$/.test(d.title) && d.rows === 7 && d.picked === "point" && /at NCEI/.test(await text("detail-meta")), d);
    check("storm_events: selected report is ringed on the map", ids.includes("sel-ring") && ids.indexOf("sel-ring") > ids.indexOf("events"), ids);
    await shot("s-storm_events-report");
    await escape(); check("storm_events: Escape clears the selection", (await detailState()).empty && !(await layerIds()).includes("sel-ring"));
    await ev("document.getElementById('src-reset').click()"); await sleep(900); await setValue("events-from", 1950);
    // the date window with the timeline
    await setValue("win-on", true); d = await data();
    check("storm_events: date window opens the time bar with a timeline", (await ev("!document.getElementById('timebar').classList.contains('hidden')")) === true && Number(d.timelineMarks) > 50 && Number(d.timelineRows) >= 2 && /2024-03-1[67]/.test(await text("time-clock")), { marks: d.timelineMarks, rows: d.timelineRows, clock: await text("time-clock") });
    const at = async (f) => { await ev(`document.dispatchEvent(new CustomEvent('crc:time', { detail: ${f} }))`); await sleep(350); return Number((await data()).shown); };
    const a = await at(0.1), b = await at(0.95);
    check("storm_events: moving the clock adds reports to the map", b > a && (await layerIds()).includes("window-events") && !(await layerIds()).includes("events"), { a, b });
    check("storm_events: legend names the window", /2024-03-14 \+ 3 days/.test(await legendText()), await legendText());
    await ev("(() => { const m = [...document.querySelectorAll('#timeline line.mark')].find((x) => !x.getAttribute('stroke-dasharray')); m.dispatchEvent(new MouseEvent('click', { bubbles: true })); })()"); await sleep(1200);
    d = await detailState(); check("storm_events: timeline mark opens the report and rings it", d.open && d.rows === 7 && (await layerIds()).includes("sel-ring"), d);
    const tb = await J("(() => { const t = document.getElementById('timebar').getBoundingClientRect(), m = document.getElementById('map').getBoundingClientRect(); return { top: t.top, bottom: t.bottom, h: innerHeight, mapH: m.height }; })()");
    check("storm_events: time bar sits under the map, inside the window", tb.bottom <= tb.h + 1 && tb.mapH > 250, tb);
    await setValue("win-days", 5); check("storm_events: window length changes the timeline", /\+ 5 days/.test(await legendText()) && (await text("timeline-note")).includes("2024-03-19"), await text("timeline-note"));
    await shot("s-storm_events-window");
    await setValue("win-days", 3); await escape(); await setValue("win-on", false);
    check("storm_events: window off hides the time bar", (await ev("document.getElementById('timebar').classList.contains('hidden')")) === true && (await layerIds()).includes("events"));
  },
  storm_curves: async () => {
    check("storm_curves: both curve layers are offered", (await ev("document.getElementById('hazard').options.length")) === 2);
    await cellClick("storm_curves", "cells");
    await setValue("hazard", "thunderstorm_gust"); check("storm_curves: gust layer renders with its unit", /m\/s|kt|knots|mph|km\/h/.test(await legendText()) && (await data()).sourcesReady === "1", await legendText());
    await setValue("hazard", "hail_size");
  },
  hail_compare: async () => {
    const c = () => J("({ mode: S.cmp.mode, a: S.cmp.a, b: S.cmp.b, ra: S.cmp.ra, rb: S.cmp.rb, own: S.cmp.ownScale, top: S.cmp.own[S.cmp.a], shared: S.cmp.shared })");
    let s = await c(); let lg = await legendText();
    check("hail_compare: one-source view opens on the source's own range", s.mode === "single" && s.own === true && (await ev("document.getElementById('cmp-own').checked")) === true && /own 98th percentile/.test(lg), s);
    check("hail_compare: summary table and signature chart are in the controls", (await ev("document.querySelectorAll('#cmp-summary tr').length")) === 5 && (await ev("document.querySelectorAll('#cmp-years rect').length")) > 20);
    await press('#cmp-mode [data-mode="swipe"]'); s = await c(); lg = await legendText();
    check("hail_compare: swipe view uses the shared scale", s.mode === "swipe" && s.own === false && (await ev("document.getElementById('cmp-own').checked")) === false && /One scale for all four/.test(lg) && /Left and right/.test(lg), lg);
    check("hail_compare: swipe line and its two labels are on the map", (await ev("!document.getElementById('swipe').classList.contains('hidden')")) === true && (await text("swipe-a")).length > 5 && (await text("swipe-b")).length > 5);
    const r = await J("(() => { const m = document.getElementById('map').getBoundingClientRect(); const sw = document.getElementById('swipe').getBoundingClientRect(); return [sw.left, m.top + m.height / 2, m.left + m.width * 0.3]; })()");
    const left0 = await ev("document.getElementById('swipe').style.left");
    await mouse("mouseMoved", r[0], r[1]); await mouse("mousePressed", r[0], r[1]); await mouse("mouseMoved", r[2], r[1], { button: "left", buttons: 1 }); await mouse("mouseReleased", r[2], r[1]); await sleep(500);
    const left1 = await ev("document.getElementById('swipe').style.left");
    check("hail_compare: dragging the swipe line moves the split", parseFloat(left0) === 50 && Math.abs(parseFloat(left1) - 30) < 2, { left0, left1 });
    await shot("s-hail_compare-swipe");
    await ev("document.dispatchEvent(new CustomEvent('crc:swipe', { detail: 0.5 }))"); await sleep(300);
    await press('#cmp-mode [data-mode="ratio"]'); s = await c(); lg = await legendText();
    check("hail_compare: ratio view opens on radar ÷ reports", s.mode === "ratio" && s.ra === "mrms" && s.rb === "reports" && (await ev("document.getElementById('cmp-a').value")) === "mrms" && (await ev("document.getElementById('cmp-b').value")) === "reports" && /MRMS.*÷.*Storm reports, hail/.test(lg), lg);
    check("hail_compare: ratio legend is a diverging scale with numeric ends", /≤ 1\/16/.test(lg) && /≥ 16/.test(lg) && /ratio/.test(lg) && (await ev("document.getElementById('swipe').classList.contains('hidden')")) === true, lg);
    await shot("s-hail_compare-ratio");
    await press('#cmp-preset [data-b="reports_corrected"]'); s = await c(); lg = await legendText();
    check("hail_compare: one button switches to radar ÷ bias-corrected reports", s.ra === "mrms" && s.rb === "reports_corrected" && /÷.*corrected/.test(lg) && (await ev("document.querySelector('#cmp-preset [data-b=\"reports_corrected\"]').getAttribute('aria-checked')")) === "true", lg);
    const cell = await J("(() => { let best = 0, bd = 1e9; S.cmp.data.cells.forEach((c, i) => { const [la, lo] = h3.cellToLatLng(c); const dd = (la - 31.3) ** 2 + (lo + 99.2) ** 2; if (dd < bd) { bd = dd; best = i; } }); const [lat, lon] = h3.cellToLatLng(S.cmp.data.cells[best]); return { cell: S.cmp.data.cells[best], lat, lon }; })()");
    const hover = await clickMap(cell.lon, cell.lat);
    check("hail_compare: hover readout lists the four sources with the unit", hover.shown && /hail days per year/.test(hover.text) && (hover.text.match(/\d\.\d|\d{2}/g) || []).length >= 4, hover);
    const d = await detailState(); const ids = await layerIds();
    check("hail_compare: cell click fills the detail column and outlines the cell", d.open && d.table === 5 && (await ev("document.querySelectorAll('#chart .bar').length")) === 4 && ids.includes("sel-cell") && (await text("detail-meta")).includes(cell.cell), d);
    await shot("s-hail_compare-cell");
    await press('#cmp-mode [data-mode="single"]'); s = await c();
    check("hail_compare: back in the one-source view the own range and the first pair return", s.mode === "single" && s.own === true && s.a === "reports", s);
    await escape();
  },
  ibtracs: async () => {
    await setValue("tracks-color", "category"); let lg = await legendText();
    check("ibtracs: category legend gives the wind range of each class", /category 1 64–82 kt/.test(lg) && /category 5 ≥ 137 kt/.test(lg) && /34 kt wind radius/.test(lg), lg);
    await setValue("tracks-color", "wind");
    // click a track on the map
    const t = await J("(() => { const s = S.tracks.storms.find((x) => x.name === 'Harvey' && x.season === 2017); const tb = S.tracks.texas_box; const k = s.points.findIndex((p) => p[0] >= tb[0] && p[0] <= tb[2] && p[1] >= tb[1] && p[1] <= tb[3]); const a = s.points[k + 1], b = s.points[k + 2]; return { sid: s.sid, label: s.label, lon: (a[0] + b[0]) / 2, lat: (a[1] + b[1]) / 2 }; })()");
    await setValue("tracks-name", "harvey", "input");
    check("ibtracs: name filter narrows the list", (await ev("document.querySelectorAll('#tracks-list li').length")) >= 1 && (await ev("document.querySelectorAll('#tracks-list li').length")) < 6);
    await srcReset(); const hover = await clickMap(t.lon, t.lat, 7); await srcReady();
    check("ibtracs: hover readout names the storm with wind in kt", hover.shown && /HARVEY/i.test(hover.text) && /\d+ kt/.test(hover.text), hover);
    let d = await detailState(); let ids = await layerIds();
    check("ibtracs: track click fills the detail column", d.open && d.title === t.label && d.rows === 11 && d.svg && d.picked === "storm" && (await J("S.storm")) === t.sid, d);
    check("ibtracs: selected track is emphasised and marked in the list", ids.includes("sel-track") && ids.includes("storm-marker") && (await ev("document.querySelector('#tracks-list li.sel')?.dataset.sid")) === t.sid, ids);
    // the storm player
    const dd = await data();
    check("ibtracs: storm player opens under the map with the timeline", (await ev("!document.getElementById('timebar').classList.contains('hidden')")) === true && Number(dd.timelineRows) >= 2 && /Storm player/i.test(await text("time-title")), { rows: dd.timelineRows });
    const at = async (f) => { await ev(`document.dispatchEvent(new CustomEvent('crc:time', { detail: ${f} }))`); await sleep(350); const x = await data(); return { now: x.now, marker: x.marker, shown: Number(x.shown) }; };
    const a = await at(0.1), b = await at(0.8);
    check("ibtracs: scrubbing moves the storm marker and adds reports", a.marker !== b.marker && a.now < b.now && b.shown > a.shown, { a, b });
    await at(0.2); await ev("document.getElementById('time-play').click()"); await sleep(2000); const p = await data();
    check("ibtracs: play advances the clock", p.playing === "1" && p.now > "2017-08" && Number(p.frameMs) >= 0 && (await at(0.2)).now < p.now, { now: p.now, playing: p.playing });
    check("ibtracs: scrubbing pauses the player", (await data()).playing === "" && (await text("time-play")) === "▶");
    // reports near the track only (the default), and the checkbox that brings all Texas reports back
    const nearEnd = await at(1); const nd = await data(); const rule = await text("near-note"); const note = await text("timeline-note");
    check("ibtracs: the player counts only reports near the track and says so", nd.near === "1" && Number(nd.timelineTotal) > 0 && Number(nd.timelineTotal) < Number(nd.timelineAll) && nearEnd.shown === Number(nd.timelineTotal) && / \d+ near track/.test(await text("time-clock")) && /reports near the track begin/.test(note) && /no point.*left out/.test(note), { total: nd.timelineTotal, all: nd.timelineAll, shown: nearEnd.shown, note });
    check("ibtracs: the rule for near the track is on screen with its distances", /34 kt wind radius/.test(rule) && /\d+–\d+ nmi, \d+–\d+ km/.test(rule) && /within \d+ nmi \(\d+ km\) of the track line/.test(rule) && /median 34 kt radius/.test(rule) && (await ev("(() => { const r = document.getElementById('near-row').getBoundingClientRect(), b = document.getElementById('timebar').getBoundingClientRect(); return r.height > 0 && r.top >= b.top && r.bottom <= b.bottom + 1; })()")) === true, rule);
    await ev("document.getElementById('near-all').click()"); await sleep(400); const allEnd = await at(1); const ad = await data();
    check("ibtracs: Show all Texas reports restores the larger count", ad.near === "" && Number(ad.timelineTotal) === Number(ad.timelineAll) && Number(ad.timelineTotal) > Number(nd.timelineTotal) && allEnd.shown > nearEnd.shown && /in all of Texas/.test(await text("timeline-note")) && / \d+ in Texas/.test(await text("time-clock")), { near: nearEnd.shown, all: allEnd.shown, timelineNear: nd.timelineTotal, timelineAll: ad.timelineTotal });
    console.log(`     Harvey 2017 reports: near the track ${nd.timelineTotal} on the timeline / ${nearEnd.shown} on the map; all Texas ${ad.timelineTotal} / ${allEnd.shown}; no point, left out ${nd.timelineNoPoint}`);
    await ev("document.getElementById('near-all').click()"); await sleep(400);
    check("ibtracs: unticking returns to near-track reports", (await data()).near === "1" && (await at(1)).shown === nearEnd.shown);
    await at(0.45); await sleep(500); await shot("s-ibtracs-player");
    await escape(); d = await detailState(); ids = await layerIds();
    check("ibtracs: Escape clears the storm and closes the player", d.empty && (await J("S.storm")) === null && !ids.includes("sel-track") && (await ev("document.getElementById('timebar').classList.contains('hidden')")) === true, ids);
    await srcReady(); await press("#tracks-list li"); d = await detailState();
    check("ibtracs: list click selects a storm", d.open && d.picked === "storm" && (await layerIds()).includes("sel-track"), d);
    await srcReset(); await ev("document.getElementById('detail-close').click()"); await srcReady();
    // storms with no 34 kt radii: the record's single radius as a dashed circle, flagged as an average
    for (const [name, kind, words] of [["Alicia", "rmw", "radius of maximum wind"], ["Unnamed", "roci", "radius of the outermost closed isobar"]]) {
      const st = await J(`(() => { const s = S.tracks.storms.find((x) => x.name === '${name}' && !x.extent_points.r34 && x.extent_points.${kind}); return { sid: s.sid, label: s.label }; })()`);
      await setValue("tracks-name", st.label.split(" ")[0], "input"); await srcReset(); await press(`#tracks-list li[data-sid="${st.sid}"]`); await srcReady();
      // a fix inside the player's window that carries the radius
      const fixT = "Date.parse(q[5].replace(' ', 'T') + ':00Z')";
      Object.assign(st, await J(`(() => { const s = S.tracks.storms.find((x) => x.sid === '${st.sid}'); const p = s.points.find((q) => q[${kind === "roci" ? 11 : 10}] > 0 && ${fixT} >= S.time.t0 && ${fixT} <= S.time.t1); const q = p; return p ? { t: p[5], nm: p[${kind === "roci" ? 11 : 10}], f: (${fixT} - S.time.t0) / (S.time.t1 - S.time.t0) } : { f: -1 }; })()`));
      const f = st.f;
      if (f >= 0 && f <= 1) { await ev(`document.dispatchEvent(new CustomEvent('crc:time', { detail: ${f} }))`); await sleep(400); }
      await ev("document.getElementById('src-reset').click()"); await sleep(900);
      ids = await layerIds(); lg = await legendText(); const meta = await text("detail-meta"); const av = (await data()).avgRadius;
      check(`ibtracs: ${st.label} has no 34 kt radii and draws the ${kind} circle along the track, with no wind bands`, ids.includes("avg-radius") && !ids.includes("storm-outline") && !ids.some((x) => x.startsWith("swath-")), ids);
      check(`ibtracs: ${st.label} the legend and the detail flag an average radius, not an observed extent`, /average radius, not observed/.test(lg) && lg.includes(words) && /not an observed wind extent/.test(lg) && meta.includes(words) && /single average radius from the agency record, not an observed wind extent/.test(meta) && /nmi \(\d+ km\)/.test(meta), { lg, meta });
      if (f >= 0 && f <= 1) check(`ibtracs: ${st.label} the player draws the circle at a fix that has the radius and gives its value`, ids.includes("storm-avg-radius") && av === `${kind}:${Math.round(st.nm)}` && (await text("storm-avg-now")).includes(`${words} ${Math.round(st.nm)} nmi (${Math.round(st.nm * 1.852)} km)`), { ids, av, now: await text("storm-avg-now") });
      else check(`ibtracs: ${st.label} has a fix with the radius inside the player window`, false, st);
      await sleep(400); await shot(`s-ibtracs-avg-${kind}`);
      await ev("document.getElementById('detail-close').click()"); await srcReady();
    }
    await setValue("tracks-name", "", "input"); await ev("document.getElementById('src-reset').click()"); await sleep(900);
  },
  coops: () => stationClick("coops"),
  ghcnh: () => stationClick("ghcnh"),
  era5: () => cellClick("era5", "cells"),
  jrc_flood: () => cellClick("jrc_flood", "cells"),
  flood_evidence: async () => { const lg = await legendText(); check("flood_evidence: both point layers are in the legend", /stream gauges/.test(lg) && /high-water marks/.test(lg), lg); },
  crc_open: async () => {
    check("crc_open: three horizons and the loaded hazards are offered", (await ev("document.getElementById('horizon').options.length")) === 3 && (await ev("document.querySelectorAll('#hazard optgroup:first-child option').length")) === 8);
    await setValue("horizon", 2080); let lg = await legendText();
    check("crc_open: horizon selector redraws and the legend names the horizon and pathway", /2080/.test(lg) && /ssp585/i.test(lg), lg);
    await setValue("horizon", 2050);
    await cellClick("crc_open", "cells");
    await setValue("hazard", "rflood"); lg = await legendText();
    check("crc_open: another hazard renders with its own unit and caveats", /River flood depth/.test(lg) && /\d/.test(lg) && (await ev("document.querySelectorAll('#caveats li').length")) >= 5 && /CC BY-NC|CC-BY-NC/.test(await text("caveats")), lg);
    await setValue("hazard", "tx_max");
    // overlay: tracks over the cells
    await srcReset(); await ev("(() => { document.getElementById('also').open = true; const cb = document.querySelector('#overlays input[data-layer=\"ibtracs\"]'); cb.checked = true; cb.dispatchEvent(new Event('change')); })()"); await srcReady();
    check("crc_open: an overlay draws beside the cells and is named in the legend", (await layerIds()).includes("tracks") && (await layerIds()).includes("cells") && /Also shown.*Tropical cyclone tracks/.test(await legendText()), await legendText());
    await shot("s-crc_open-overlay");
    await srcReset(); await ev("(() => { const cb = document.querySelector('#overlays input[data-layer=\"ibtracs\"]'); cb.checked = false; cb.dispatchEvent(new Event('change')); document.getElementById('also').open = false; })()"); await srcReady();
  },
};
await walk("evidence", "crc-lab");
await walk("crc", "crc-sdk");
check("sources map has a metric scale bar and a coordinate readout", /km|\bm\b/.test(await ev("document.querySelector('#src-map-wrap .maplibregl-ctrl-scale')?.textContent || ''")) && /° N\s+[\d.]+° W/.test(await text("src-coords")), await text("src-coords"));
check("sources pane never sets the shell's ready flag by itself", (await data()).ready === "1");
// deep link to a source
await openLink(`${HAIL}#tab=evidence&source=hail_compare`); d = await data();
check("deep link opens Hail evidence on the linked source", d.tab === "evidence" && d.source === "hail_compare" && d.origin === "crc-lab" && d.sourcesReady === "1" && (await ev("location.hash")).includes("source=hail_compare") && (await layerIds()).includes("cmp"), d);
await shot("s-deep-link-hail_compare");
await openLink(`${EXPLORE}#tab=crc&source=crc_open`); d = await data();
check("deep link opens the data explorer on the linked source", d.tab === "crc" && d.source === "crc_open" && (await layerIds()).includes("cells"), d);
await open(`${HAIL}#tab=risk&plant=${other.id}&measure=p2in&basis=1`); await sleep(1500); d = await data();
check("deep link restores plant, measure and basis", d.selected === other.id && d.measure === "p2in" && d.basis === "1", d);
await shot("n4-deep-link");
// OpenStreetMap outline (report 15, display only): Hornet Solar has no USPVDB polygon; its outline comes from OSM with the attribution
await open(`${HAIL}#tab=risk&plant=eia-65463`); await sleep(2500);
{ const o = JSON.parse(await ev("JSON.stringify((() => { const l = __risk.overlay._props.layers.find((x) => x.id.startsWith('sel-outline')); return { sel: document.body.dataset.selected, rings: l ? l.props.data.length : 0, src: __risk.detail?.['eia-65463']?.outline_source, panel: document.getElementById('risk-detail').innerText, legend: document.getElementById('risk-legend').innerText }; })())"));
  check("Hornet Solar draws its OpenStreetMap outline with the attribution", o.sel === "eia-65463" && o.rings > 0 && o.src === "OpenStreetMap" && /© OpenStreetMap contributors/.test(o.panel) && /area used for the loss is estimated from capacity/.test(o.panel) && /Array outline \(OpenStreetMap/.test(o.legend), { ...o, panel: o.panel.slice(0, 300) });
  await shot("r-osm-outline"); }
// open item 3 (2026-12-20): the selected plant's outline is drawn above the dots and its own dot is small
{ const o = JSON.parse(await ev("JSON.stringify((() => { const ids = __risk.overlay._props.layers.map((l) => l.id); const pl = __risk.overlay._props.layers.find((l) => l.id === 'plants'); const p = pl.props.data.find((x) => x.id === 'eia-65463'); return { ids, r: pl.props.getRadius(p) }; })())"));
  check("Hornet Solar: outline above the plant dots, small selected dot", o.ids.findIndex((i) => i.startsWith("sel-outline")) > o.ids.indexOf("plants") && o.r <= 3, o); }
// open item 2 (2026-12-20): Delilah's outline lies 20 km from its EIA position, in the county EIA lists; drawn, in view, and said
await open(`${HAIL}#tab=risk&plant=eia-63194`); await sleep(2500);
{ const o = JSON.parse(await ev("JSON.stringify((() => { const d = __risk.detail['eia-63194']; const b = __risk.map.getBounds(); const inView = d.outline.flat().every(([x, y]) => b.contains([x, y])); return { src: d.outline_source, inView, panel: document.getElementById('risk-detail').innerText }; })())"));
  check("Delilah Solar: far OpenStreetMap outline drawn in view, with the EIA position caveat", o.src === "OpenStreetMap" && o.inView && /Red River County, the county EIA lists/.test(o.panel) && /every hail figure use the EIA position/.test(o.panel), { ...o, panel: o.panel.slice(0, 400) });
  await shot("r-osm-far"); }
// a fresh outline layer per plant: an in-place update left a strip of the previous outline (eia-64233 then Sequoia 1, 2026-12-20)
await ev("__app.selectPlant('eia-64233')"); await sleep(800); await ev("document.querySelector('#plants tr[data-id=\"eia-68200\"]')?.click() ?? __app.selectPlant('eia-68200')"); await sleep(2500);
{ const ids = JSON.parse(await ev("JSON.stringify(__risk.overlay._props.layers.map((l) => l.id))"));
  check("outline layer is made anew for each plant (no strip from the previous outline)", ids.filter((i) => i.startsWith("sel-outline")).join() === "sel-outline-eia-68200", ids);
  await shot("r-outline-switch"); }

// ---------- third basis (bias-corrected per region), thin-film flag, EIA wording ----------
await open(HAIL); await sleep(500);
check("plant count names the EIA list", / of \d+ in the EIA list/.test(await ev("document.getElementById('plant-count').textContent")) && /in the EIA list/.test(await ev("document.getElementById('risk-legend').innerText")));
await ev("(() => { const s = document.getElementById('measure'); s.value = 'loss_usd'; s.onchange(); const m = document.getElementById('min-mw'); m.value = '0'; m.onchange(); })()"); await sleep(400);
await ev("document.querySelector('#basis [data-basis=\"2\"]').click()"); await sleep(600);
{ const tt = JSON.parse(await ev("JSON.stringify(__risk.data.totals)")); const dd = await data();
  check("per-region basis: switch, column head, total and legend", dd.basis === "2" && (await ev("document.getElementById('th-corrected').textContent")) === "Per region" && (await ev("document.querySelector('#plants tfoot').innerText")).includes((tt.loss_usd_r / 1e6).toFixed(2)) && /per region/i.test(await ev("document.getElementById('risk-legend').innerText")), [dd.basis, await ev("document.querySelector('#plants tfoot').innerText")]);
  check("the three totals differ and are positive", tt.loss_usd > 0 && tt.loss_usd_c > tt.loss_usd && tt.loss_usd_r > tt.loss_usd && tt.loss_usd_r !== tt.loss_usd_c, tt);
  const thin = await ev("__risk.data.plants.find((p) => p.thin_film && p.mw >= 20).id"); await ev(`__app.selectPlant('${thin}')`); await sleep(2500);
  const dt = await ev("document.getElementById('risk-detail').innerText");
  check("thin-film plant is flagged; detail shows all three bases and the region", /thin-film modules/i.test(dt) && /per cell/.test(dt) && /per region/.test(dt) && /Bias correction per region/i.test(dt) && (await ev(`document.querySelector('#plants tr[data-id="${thin}"]').innerText`)).includes("thin film"), dt.slice(0, 300));
  await shot("r-regional");
  await ev("__app.selectPlant(null)"); await ev("document.querySelector('#basis [data-basis=\"0\"]').click()"); }

// ---------- one project per page, Methods, About, the tour ----------
await open(HAIL); await sleep(500);
{ const g = JSON.parse(await ev("JSON.stringify((() => { const r = (q) => document.querySelector(q).getBoundingClientRect(); const top = r('.top'), nav = r('.tabs'), pane = r('#tab-risk'), tab = r('.tab:not(.hidden)'); return { topB: top.bottom, navT: nav.top, navB: nav.bottom, tabT: tab.top, paneT: pane.top, paneB: pane.bottom, h: innerHeight, inTop: !!document.querySelector('.top .tab') }; })())"));
  check("tabs sit in their own row under the project links, and the pane fills the rest", !g.inTop && Math.abs(g.navT - g.topB) < 1 && g.tabT >= g.topB && Math.abs(g.paneT - g.navB) < 1 && Math.abs(g.paneB - g.h) < 1, g); }
check("opens on the hail project with its three tabs", (await data()).project === "hail" && (await ev("[...document.querySelectorAll('.tab:not(.hidden)')].map((b) => b.dataset.tab).join()")) === "risk,evidence,methods");
check("header links lead to the landing page and to the other projects", (await ev("document.querySelector('.top a.home').getAttribute('href')")) === "../" && (await ev("[...document.querySelectorAll('.top a.proj')].map((a) => a.getAttribute('href')).join()")) === "../solar/,../validation/,../flood/,../citywide/" && (await ev("document.querySelector('.proj[aria-current]').textContent")).includes("Texas hail and wind risk") && (await ev("document.querySelector('.pages a[aria-current]').textContent")) === "Map and evidence");
await open(EXPLORE); await srcReady(); d = await data();
check("the data explorer is its own page with its own tabs", d.project === "crc" && d.tab === "crc" && d.origin === "crc-sdk" && d.ready === "1" && (await ev("[...document.querySelectorAll('button.tab')].map((b) => b.dataset.tab).join()")) === "crc,crc-about" && (await ev("document.querySelector('a.tab').getAttribute('href')")) === "../" && (await ev("document.title")).includes("CRC data") && (await ev("document.querySelector('.proj[aria-current]').textContent")).includes("Source validation"), d);
await shot("p-explore");
// regions (explorer page only): Texas by default; Fremont and the Rhine hold the JRC river flood layers
{
  const sourceRows = () => ev("[...document.querySelectorAll('#sources .src-row')].map((b) => b.dataset.id).join()");
  const hazards = () => ev("[...document.querySelectorAll('#hazard option')].map((o) => o.value).join()");
  const centre = async () => JSON.parse(await ev("JSON.stringify(globalThis.__sources.map.getCenter().toArray())"));
  const pick = async (layer) => { await srcReset(); await ev(`document.dispatchEvent(new CustomEvent('crc:layer', { detail: ${JSON.stringify(layer)} }))`); await sleep(300); await srcReady(); };
  const choose = async (id, value) => { await srcReset(); await ev(`(() => { const s = document.getElementById('${id}'); s.value = ${JSON.stringify(value)}; s.dispatchEvent(new Event('change')); })()`); await sleep(300); await srcReady(); };
  const options = (id) => ev(`[...document.querySelectorAll('#${id} option')].map((o) => o.value).join('|')`);
  const tagOf = (q) => ev(`(document.querySelector('${q} .ptag') || { textContent: '' }).textContent`);
  const inTexas = await sourceRows();
  check("regions: three are offered, Texas is the default and lists the river flood source", (await ev("[...document.querySelectorAll('#src-region option')].map((o) => o.value).join()")) === "texas,fremont,rhine" && d.region === "texas" && inTexas.split(",").includes("jrc_flood") && !(await ev("document.getElementById('src-region-label').classList.contains('hidden')")), [d.region, inTexas]);
  await ev("document.dispatchEvent(new CustomEvent('crc:region', { detail: 'fremont' }))"); await sleep(400); await srcReady(); d = await data();
  let c = await centre();
  check("regions: Fremont lists only river flood, draws its cells and moves the map there", d.region === "fremont" && d.source === "jrc_flood" && (await sourceRows()) === "jrc_flood" && (await layerIds()).includes("cells") && (await layerIds()).includes("region") && !(await layerIds()).includes("texas") && Math.abs(c[0] + 122) < 0.3 && Math.abs(c[1] - 37.52) < 0.2 && (await ev("document.getElementById('src-reset').textContent")) === "Fremont" && (await ev("location.hash")).includes("region=fremont"), [d, c, await layerIds()]);
  check("regions: the legend names a static map, not a year", /Static hazard map/.test(d.legend) && /depth reached 1 year in 100/.test(d.legend), d.legend);
  await shot("p-region-fremont");
  await pick("jrc_review_glofas_fremont_no_curve_share"); d = await data();
  check("regions: a review layer reads its field from the shared file", !d.sourcesError && /without a curve/.test(d.legend) && /%/.test(d.legend), [d.sourcesError, d.legend]);
  await shot("p-region-fremont-review");
  await ev("document.dispatchEvent(new CustomEvent('crc:region', { detail: 'rhine' }))"); await sleep(400); await srcReady(); d = await data(); c = await centre();
  check("regions: the Rhine shows the EFAS layer", d.region === "rhine" && d.source === "jrc_flood" && (await hazards()).startsWith("jrc_efas_rhine") && !(await hazards()).includes("glofas") && Math.abs(c[0] - 7.75) < 0.4 && Math.abs(c[1] - 50.3) < 0.4 && /EFAS 3\.1\.1/.test(d.legend), [d, c]);
  await shot("p-region-rhine");
  await ev("document.dispatchEvent(new CustomEvent('crc:region', { detail: 'texas' }))"); await sleep(400); await srcReady(); d = await data();
  check("regions: back in Texas the source list is as before and river flood stays selected", d.region === "texas" && (await sourceRows()) === inTexas && d.source === "jrc_flood" && (await layerIds()).includes("texas") && !(await ev("location.hash")).includes("region="), [d, await sourceRows()]);
  await shot("p-region-texas-flood");
  await pick("jrc_glofas_houston"); c = await centre();
  check("regions: a close-up layer takes the map to its own box", Math.abs(c[0] + 95.4) < 0.3 && Math.abs(c[1] - 29.75) < 0.3 && (await options("area")).includes("Houston close-up"), c);
  await shot("p-region-houston");
  // Area, Show, Layer; the tag that says where a layer comes from; the finding a layer shows
  check("layers: Area, Show and Layer split the source's layers", (await options("area")) === "Texas box (GloFAS)|Houston close-up (GloFAS)|Austin close-up (GloFAS)" && (await options("what")) === "fitted|published|findings|evidence" && (await options("hazard")) === "jrc_glofas_houston" && (await ev("document.getElementById('hazard-label').firstElementChild.textContent")) === "Layer", [await options("area"), await options("what"), await options("hazard")]);
  check("layers: crc-sdk's own output is tagged as such in the toolbar and the legend", (await tagOf("#src-tag")) === "crc-sdk output" && (await tagOf("#src-legend")) === "crc-sdk output", [await tagOf("#src-tag"), await tagOf("#src-legend")]);
  await choose("what", "findings"); d = await data();
  check("layers: Show: Findings lists the layers by finding and tags them as read from the publisher", (await ev("[...document.querySelectorAll('#hazard optgroup')].map((g) => g.label).join('|')")) === "CRC-014-JRC|CRC-013-FWK|CRC-015-JRC|CRC-019-JRC" && (await tagOf("#src-tag")) === "Publisher's files, read by us" && d.finding === "CRC-014-JRC" && (await ev("document.getElementById('finding-box').innerText")).includes("CRC-014-JRC") && (await ev("location.hash")).includes("layer=jrc_review_glofas_houston_no_curve_share"), [d.finding, await tagOf("#src-tag"), await ev("location.hash")]);
  await shot("p-layers-findings");
  await choose("area", "Austin close-up (GloFAS)");
  check("layers: changing the area keeps the same view", (await ev("__sources.hazard")) === "jrc_review_glofas_austin_no_curve_share", await ev("__sources.hazard"));
  await ev("document.getElementById('layer-next').click()"); await sleep(300); await srcReady();
  check("layers: next steps to the following layer and says where it is in the list", (await ev("__sources.hazard")) === "jrc_review_glofas_austin_no_curve_land" && /^2 of 10$/.test(await ev("document.getElementById('layer-count').textContent")), [await ev("__sources.hazard"), await ev("document.getElementById('layer-count').textContent")]);
  await ev("document.activeElement && document.activeElement.blur(); document.dispatchEvent(new KeyboardEvent('keydown', { key: 'ArrowUp' }))"); await sleep(300); await srcReady();
  check("layers: Arrow up steps back", (await ev("__sources.hazard")) === "jrc_review_glofas_austin_no_curve_share", await ev("__sources.hazard"));
  await choose("what", "evidence");
  check("layers: FEMA layers are tagged as outside evidence and show no finding", (await tagOf("#src-tag")) === "Outside evidence" && (await ev("document.getElementById('finding-box').classList.contains('hidden')")) && !(await data()).finding, await tagOf("#src-tag"));
  await openLink(`${EXPLORE}#tab=crc&layer=jrc_review_glofas_fremont_not_converged`); d = await data();
  check("layers: an address that names a layer opens its source, region and finding", d.region === "fremont" && d.source === "jrc_flood" && (await ev("__sources.hazard")) === "jrc_review_glofas_fremont_not_converged" && d.finding === "CRC-013-FWK", [d.region, d.source, d.finding]);
  await shot("p-layers-deeplink");
  await ev("document.dispatchEvent(new CustomEvent('crc:region', { detail: 'texas' }))"); await sleep(400); await srcReady();
  check("layers: a source links to its assessment", (await ev("(document.getElementById('assessment-link') || { getAttribute: () => '' }).getAttribute('href')")) === "../../validation/#assessment-jrc-flood" && /Assessment: verification assessed \(draft, not reviewed\)/.test(await ev("document.getElementById('caveats').innerText")), await ev("document.getElementById('caveats').innerText.slice(0, 200)"));
  check("layers: sources of one origin carry one mark, river flood carries three", (await ev("document.querySelectorAll('#sources .src-row[data-id=\"era5\"] .pdot').length")) === 1 && (await ev("document.querySelectorAll('#sources .src-row[data-id=\"jrc_flood\"] .pdot').length")) === 3 && (await ev("[...document.querySelectorAll('#sources .src-row[data-id=\"flood_evidence\"] .pdot')].map((i) => i.title).join()")) === "Outside evidence");
  await ev("document.dispatchEvent(new CustomEvent('crc:source', { detail: 'ibtracs' }))"); await sleep(400); await srcReady(); d = await data();
}
await ev("document.querySelector('.tab[data-tab=\"crc-about\"]').click()"); await sleep(1500);
const about = await ev("document.getElementById('tab-crc-about').innerText");
check("CRC About lists the sources shown and the SDK catalogue", (await data()).crcAbout === "1" && /Tropical cyclone tracks/.test(about) && /Samples/.test(about) && /crc-sdk \d+\.\d+\.\d+/.test(about), about.slice(0, 200));
await shot("p-crc-about");
check("About links to the hail and wind project and to the assessments", (await ev("[...document.querySelectorAll('#tab-crc-about a')].map((a) => a.getAttribute('href')).join(' ')")).includes("../../solar/") && (await ev("[...document.querySelectorAll('#tab-crc-about a')].some((a) => a.getAttribute('href') === '../')")) === true);
await open(HAIL); await sleep(500);
check("the hail page opens on Risk", (await data()).project === "hail" && (await data()).tab === "risk", await data());
await ev("document.querySelector('.tab[data-tab=\"methods\"]').click()"); await sleep(2000);
const mText = await ev("document.getElementById('tab-methods').innerText");
// v1 since S-e: the radar flow first, the storm-report flow (v0) kept as the comparison
check("Methods has the v1 and v0 steps, the placeholders and the limits", (await data()).methods === "1" && /Event sets by band/.test(mText) && /Report circle/.test(mText) && /PLACEHOLDER/i.test(mText) && /Known limits/i.test(mText) && !/No loss is computed from radar/i.test(mText) && (await ev("document.querySelectorAll('#tab-methods #m-flow-v1 .box').length")) === 5 && (await ev("document.querySelectorAll('#tab-methods #m-flow-v0 .box').length")) === 5, mText.slice(0, 200));
check("five curve charts drawn (v1, v0, buildings, cars)", (await ev("document.querySelectorAll('#tab-methods svg path[stroke]').length")) >= 10);
// the stow sliders pick among curves shipped as values: at the defaults the curve gives the spec's 0.1248 at 2 inches
const curves = JSON.parse(await ev(`fetch('${URL}data/assets/curves.json').then((r) => r.text())`));
const at2 = (glass, tilt, p) => curves.solar.plant[glass][`${tilt}|${p}`][curves.d_mm.indexOf(50)];
check("solar curve at the defaults matches the shipped values", Math.abs(Number(await ev("document.getElementById('tab-methods').dataset.solarAt2in")) - at2("glass_glass_2.0", 60, 0.8)) < 1e-9 && Math.abs(at2("glass_glass_2.0", 60, 0.8) - 0.1161) < 0.02);
await ev("(() => { const s = document.querySelector('#m-p'); s.value = '0'; s.dispatchEvent(new Event('input')); const t = document.querySelector('#m-tilt'); t.value = String(t.max); t.dispatchEvent(new Event('input')); })()"); await sleep(300);
check("sliders move the curve to the never-stowed values", (await ev("document.getElementById('tab-methods').dataset.solarKey")) === "glass_glass_2.0|75|0" && Math.abs(Number(await ev("document.getElementById('tab-methods').dataset.solarAt2in")) - at2("glass_glass_2.0", 75, 0)) < 1e-9 && at2("glass_glass_2.0", 75, 0) > at2("glass_glass_2.0", 60, 0.8));
// v1: the main case is the Risk tab's plant curve; the controls pick among shipped values
const v1at2 = (glass, dir, i) => curves.v1.plant[glass][dir][i][curves.d_mm.indexOf(50)], iMain = curves.v1.stow_chances.indexOf(curves.v1.main.p_stow);
check("v1 curve opens on the main case with its shipped value", (await ev("document.getElementById('tab-methods').dataset.v1Key")) === `glass_glass_2_0|uniform|${iMain}` && Math.abs(Number(await ev("document.getElementById('tab-methods').dataset.v1At2in")) - v1at2("glass_glass_2_0", "uniform", iMain)) < 1e-12);
await ev("(() => { const s = document.querySelector('#m1-dir'); s.value = 'away'; s.dispatchEvent(new Event('input')); })()"); await sleep(300);
check("v1 face selector moves the curve (away from the wind is lower)", (await ev("document.getElementById('tab-methods').dataset.v1Key")) === `glass_glass_2_0|away|${iMain}` && Number(await ev("document.getElementById('tab-methods').dataset.v1At2in")) < v1at2("glass_glass_2_0", "uniform", iMain));
check("Methods fits the window width", (await ev("document.documentElement.scrollWidth <= innerWidth")) === true);
await shot("p-methods");
if (!process.argv.includes("--no-demo")) {
  await ev("document.getElementById('demo-start').click()"); await sleep(1500);
  check("tour starts with a caption", (await data()).demo === "running" && (await ev("document.getElementById('demo-caption').textContent.length")) > 20);
  const seen = new Set(); const clocks = new Set(); let beryl = false; const began = Date.now(); let st = "running";
  // The last part plays on the explorer's page, so the document changes under us once: read its state defensively.
  const state = async () => { try { return JSON.parse(await ev("document.body ? JSON.stringify(document.body.dataset) : '{}'")); } catch { return {}; } };
  for (let i = 0; i < 140; i++) {
    const s = await state(); st = s.demo || st;
    if (s.demo && s.demo !== "running") break;
    if (s.project) seen.add(`${s.project}/${s.tab}`); if (i === 30) await shot("p-tour-mid");
    if (s.playing === "1") { if (!beryl) { beryl = (await ev("__sources.storm === (__sources.tracks.storms.find((x) => x.name === 'Beryl' && x.season === 2024) || {}).sid")) === true; } clocks.add(await ev("document.getElementById('time-clock').textContent")); if (clocks.size === 6) await shot("p-tour-beryl"); }
    await sleep(500);
  }
  const took = Date.now() - began;
  check("tour plays Beryl 2024 in the storm player", beryl && clocks.size >= 6, { beryl, clocks: [...clocks].slice(0, 12) });
  d = await data();
  check("tour finishes in 30 to 50 seconds without a failed step", d.demo === "done" && took > 30000 && took < 50000 && !d.demoError, { demo: d.demo, took, error: d.demoError });
  check("tour visits the hail tabs and ends in the data explorer", ["hail/risk", "hail/evidence", "hail/methods", "crc/crc"].every((s) => seen.has(s)) && d.tab === "crc" && (await ev("location.pathname")).endsWith("/validation/explore/") && (await ev("location.search")) === "", [...seen]);
}

// ---------- landing page, and addresses from before the split ----------
await open(URL); await sleep(300);
check("landing page lists the projects and does not forward a bare address", (await ev("location.href")).split("#")[0] === URL && (await ev("[...document.querySelectorAll('.card h2 a')].map((a) => a.getAttribute('href')).join()")) === "flood/analyse/,citywide/,solar/,https://shlyakh.github.io/mozambique-floods/outlook/,validation/" && (await ev("/draft/i.test(document.getElementById('card-flood').textContent)")) && (await ev("/draft/i.test(document.getElementById('card-mozambique').textContent)")) && (await ev("!!document.querySelector('.card a[href=\"validation/explore/\"]')")) === true);
check("landing page fits the window width", (await ev("document.documentElement.scrollWidth <= innerWidth")) === true);
await shot("p-landing");
await open(`${URL}#tab=risk&plant=${other.id}&measure=p2in&basis=1`); await sleep(1500); d = await data();
check("old address of a plant forwards to the hail page with its state", (await ev("location.pathname")).endsWith("/hail/") && d.selected === other.id && d.measure === "p2in" && d.basis === "1", [await ev("location.href"), d]);
await openLink(`${URL}#tab=crc&source=crc_open`); d = await data();
check("old address of a CRC source forwards to the data explorer with its state", (await ev("location.pathname")).endsWith("/validation/explore/") && d.tab === "crc" && d.source === "crc_open", [await ev("location.href"), d]);
await openLink(`${HAIL}#tab=crc&source=ibtracs`); d = await data();
check("a data-explorer tab asked of the hail page is sent on", (await ev("location.pathname")).endsWith("/validation/explore/") && d.source === "ibtracs", [await ev("location.href"), d]);
await open(`${URL}next/#tab=methods`); await sleep(2500);
check("old /next/ address forwards with its state", (await ev("location.pathname")).endsWith("/hail/") && (await data()).tab === "methods", await ev("location.href"));
check("no console messages or script errors", messages.length === 0, messages);
writeFileSync(`${S}/smoke-report.json`, JSON.stringify({ url: URL, failures, messages }, null, 1));
ws.close(); chrome.kill();
console.log(failures.length ? `${failures.length} FAILED` : "all checks passed");
process.exit(failures.length ? 1 : 0);
