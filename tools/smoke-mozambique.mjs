// Headless check of the Mozambique river flood Explorer, the map workbench (site/mozambique/; Chrome DevTools protocol,
// no npm dependencies).
//   python3 -m http.server 8000 --bind 127.0.0.1 --directory site   (or just serve, in another shell)
//   node tools/smoke-mozambique.mjs <out dir> [url]          CDP_PORT=<port> to run beside another Chrome
// Exits 1 on a failed check, a console message or a script error; writes screenshots to <out dir>.
// The map library and the background maps come from the network; without them the page must still work.
import { spawn } from "node:child_process";
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";

const CHROME = process.env.CHROME || "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const [S, URL = "http://127.0.0.1:8000/mozambique/"] = process.argv.slice(2);
const port = Number(process.env.CDP_PORT) || 9347; mkdirSync(S, { recursive: true });
const chrome = spawn(CHROME, ["--headless=new", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--no-sandbox", `--remote-debugging-port=${port}`, `--user-data-dir=${S}/cdp-profile-mozambique`, "about:blank"], { stdio: "ignore" });
process.on("exit", () => chrome.kill());
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let targets; for (let i = 0; i < 50 && !targets; i++) { try { targets = await (await fetch(`http://127.0.0.1:${port}/json`)).json(); } catch { await sleep(200); } }
const ws = new WebSocket(targets.find((t) => t.type === "page").webSocketDebuggerUrl); await new Promise((r) => (ws.onopen = r));
let id = 0; const pending = new Map(); const messages = [];
ws.onmessage = (ev) => { const m = JSON.parse(ev.data);
  if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); }
  if (m.method === "Runtime.consoleAPICalled" && !["debug", "warning"].includes(m.params.type)) messages.push(`${m.params.type}: ${m.params.args.map((a) => a.value ?? a.description).join(" ").slice(0, 300)}`);
  if (m.method === "Runtime.exceptionThrown") messages.push((m.params.exceptionDetails.exception?.description || m.params.exceptionDetails.text).slice(0, 300));
  if (m.method === "Log.entryAdded" && m.params.entry.level === "error" && !/favicon|openfreemap|eox\.at|404/.test(m.params.entry.text + m.params.entry.url)) messages.push(`${m.params.entry.source}: ${m.params.entry.text} ${m.params.entry.url || ""}`); };
const send = (method, params = {}) => new Promise((r) => { const i = ++id; pending.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });
const ev = async (e) => { const r = await send("Runtime.evaluate", { expression: e, returnByValue: true, awaitPromise: true }); return r.result?.result?.value ?? r.result?.exceptionDetails?.exception?.description; };
await send("Runtime.enable"); await send("Page.enable"); await send("Log.enable");
const size = (width, height) => send("Emulation.setDeviceMetricsOverride", { width, height, deviceScaleFactor: 1, mobile: width < 600 });
const shot = async (name) => { const s = await send("Page.captureScreenshot", { format: "png" }); writeFileSync(`${S}/${name}.png`, Buffer.from(s.result.data, "base64")); };
const open = async (url = URL) => { await send("Page.navigate", { url }); await sleep(300); for (let i = 0; i < 150; i++) { await sleep(200); if (await ev("document.body.dataset.ready || document.body.dataset.error || ''")) break; } await sleep(2500); };
const failures = []; const check = (name, ok, got) => { console.log(`${ok ? "ok  " : "FAIL"} ${name}${ok ? "" : ` — got ${JSON.stringify(got)}`}`); if (!ok) failures.push(name); };

const read = (f) => JSON.parse(readFileSync(new globalThis.URL(`../site/mozambique/data/${f}`, import.meta.url)));
const META = read("meta.json"), LAYERS = read("layers.json");
const int = (v) => Number(v).toLocaleString("en-GB");
const X = "window.__mozambique";
const fig = (name) => ev(`(document.querySelector('[data-fig="${name}"]') || {}).textContent || ''`);
const visibleIds = async () => JSON.parse(await ev(`JSON.stringify(${X}.visible())`));
const shownOnMap = async (lid) => ev(`(() => { const m = ${X}.map(); if (!m || !m.getLayer('${lid}')) return null; return m.getLayoutProperty('${lid}', 'visibility') === 'visible' && ${X}.opacityOf('${lid}') > 0; })()`);
const per = (rp) => META.computed.periods[String(rp)];
const DEF = LAYERS.default_period, LONG = LAYERS.periods.at(-1), SHORT = LAYERS.periods[0];
const click = (sel) => ev(`(() => { const el = document.querySelector(${JSON.stringify(sel)}); if (!el) return false; el.click(); return true; })()`);
const toggle = async (key) => { await click(`#cat-body input[data-key="${key}"]`); await sleep(400); };

await size(1440, 900); await open();
check("page loaded", (await ev("document.body.dataset.ready")) === "1", await ev("document.body.dataset.error"));
check("the shared header marks Mozambique river flood and this page", (await ev("document.querySelector('.proj[aria-current]').textContent")) === "Mozambique river flood"
  && (await ev("new URL(document.querySelector('.pages a[aria-current]').href).pathname.endsWith('/mozambique/')")));
check("the page does not link the story's stylesheet", !(await ev("[...document.styleSheets].some((s) => (s.href || '').includes('/story/'))")));
check("one screen: html and body do not scroll", await ev("document.documentElement.scrollHeight <= innerHeight + 1 && getComputedStyle(document.body).overflow === 'hidden'"));
check("the disclaimer is printed", (await ev("document.getElementById('disclaimer').textContent")) === META.disclaimer);
check("toolbar, catalogue, map and inspector are side by side", await ev("(() => { const c = document.getElementById('catalogue').getBoundingClientRect(), m = document.getElementById('map').getBoundingClientRect(), i = document.getElementById('inspector').getBoundingClientRect(); return c.right <= m.left + 1 && m.right <= i.left + 1 && m.width > 500; })()"));
check("it opens at the default period, on the Summary", (await ev(`${X}.state.rp`)) === DEF && (await ev(`${X}.state.tab`)) === "summary");
const ref = await ev(`${X}.countWet('country', ${DEF})`);
check("the default depth image has the reference number of wet 1 km cells", ref === META.reference.value, [ref, META.reference.value]);
check("Summary: land under water equals meta.json", (await fig("land")) === int(per(DEF).land_km2), await fig("land"));
check("Summary: people on flooded land equals meta.json", (await fig("people")) === int(META.story.people.by_period[String(DEF)].total), await fig("people"));
const cropItem = META.exposure.items.find((x) => x.id === "cropland");
if (cropItem) check("Summary: cropland on flooded land equals meta.json", (await fig("crop")) === int(cropItem.values[String(DEF)]), await fig("crop"));
check("Summary: the comparison comes from reference_area", (await fig("compare")).includes(META.reference_area.name));
const mapOk = await ev(`!!${X}.map() && !!${X}.map().getLayer('depth-country')`);
check("the map drew its layers", mapOk);
const v0 = await visibleIds();
check("default layers: flood depth and permanent water, 90 m in the Chókwè box", ["depth-frame", "depth-chokwe", "water-frame", "water-chokwe", "chokwe-box", "provinces"].every((x) => v0.includes(x)) && !v0.includes("population"), v0);
if (mapOk) check("... and the map shows them", (await shownOnMap("depth-chokwe")) && (await shownOnMap("depth-frame")) && !(await shownOnMap("population")));
check("no population circles", !(await ev(`(() => { const m = ${X}.map(); return !!(m && (m.getLayer('people-cells') || m.getSource('people-cells'))); })()`)));
check("the status line names what is on the map", (await ev("document.getElementById('status').textContent")).includes(`Flood depth (${DEF} years)`));
await shot("explorer-default-1440");

// the period
await click(`#rp-seg button[data-rp="${LONG}"]`); await sleep(700);
check("toolbar period: the figure follows", (await fig("land")) === int(per(LONG).land_km2), await fig("land"));
check("... and the depth image", (await ev(`${X}.imageUrl()`)).endsWith(LAYERS.layers.find((l) => l.id === "depth-country").files[String(LONG)]), await ev(`${X}.imageUrl()`));
await click("#rp-down"); await sleep(400);
check("the stepper goes one period shorter", (await ev(`${X}.state.rp`)) === LAYERS.periods.at(-2));
await click(`.mini-bars button[data-rp="${SHORT}"]`); await sleep(500);
check("a bar of a Summary chart sets the period", (await ev(`${X}.state.rp`)) === SHORT && (await fig("land")) === int(per(SHORT).land_km2));
await click(`#rp-seg button[data-rp="${DEF}"]`); await sleep(400);

// the catalogue
await toggle("population");
check("catalogue: switching People per km² on draws it", (await visibleIds()).includes("population") && (!mapOk || (await shownOnMap("population"))));
check("... and shows its legend and opacity slider", await ev("!!document.querySelector('.ds[data-key=population] .ds-key') && !!document.querySelector('.ds[data-key=population] input[type=range]')"));
await ev("(() => { const r = document.querySelector('.ds[data-key=population] input[type=range]'); r.value = 40; r.dispatchEvent(new Event('input', { bubbles: true })); })()"); await sleep(500);
if (mapOk) { const o = await ev(`${X}.opacityOf('population')`); check("the opacity slider sets the layer's opacity", Math.abs(o - 0.85 * 0.4) < 1e-6, o); }
await toggle("population");
check("switching it off removes it", !(await visibleIds()).includes("population"));
await click(".ds[data-key=grid-people] [data-act=about]"); await sleep(200);
const about = await ev("(document.querySelector('.ds[data-key=grid-people] .ds-about') || {}).textContent || ''");
check("the about box names the source and the minimum", about.includes(LAYERS.sources.find((s) => s.id === "crc-lab-story").title) && about.includes(int(META.story.people.min_people)), about);
await ev("(() => { const f = document.getElementById('cat-filter'); f.value = 'rice'; f.dispatchEvent(new Event('input')); })()"); await sleep(200);
check("the filter keeps only matching datasets", (await ev("[...document.querySelectorAll('.ds')].every((d) => /rice/i.test(d.textContent))")) && (await ev("document.querySelectorAll('.ds').length")) >= 2);
await ev("(() => { const f = document.getElementById('cat-filter'); f.value = ''; f.dispatchEvent(new Event('input')); })()"); await sleep(200);
await toggle("grid-people");
check("the 20 km grid of people on flooded land can be drawn", (await visibleIds()).includes("grid-people") && (!mapOk || (await shownOnMap("grid-people"))));

// click to inspect: the square of the first place, compared with the grid files
const place = META.story.hotspots.places[0], cellId = `r${place.cell.row}c${place.cell.col}`;
const want = Object.fromEntries(LAYERS.periods.map((rp) => [rp, (read(META.story.people.by_period[String(rp)].file).features.find((f) => f.properties.id === cellId) || { properties: {} }).properties.people]));
const wantHa = (read(META.story.cropland.file).features.find((f) => f.properties.id === cellId) || { properties: {} }).properties.ha;
const [lng, lat] = [(place.cell.bounds[0] + place.cell.bounds[2]) / 2, (place.cell.bounds[1] + place.cell.bounds[3]) / 2];
if (mapOk) {
  await ev(`${X}.map().jumpTo({ center: [${lng}, ${lat}], zoom: 8 })`); await sleep(1200);
  const pt = JSON.parse(await ev(`(() => { const p = ${X}.map().project([${lng}, ${lat}]), r = document.getElementById('map').getBoundingClientRect(); return JSON.stringify({ x: p.x + r.left, y: p.y + r.top }); })()`));
  await send("Input.dispatchMouseEvent", { type: "mousePressed", x: pt.x, y: pt.y, button: "left", clickCount: 1 });
  await send("Input.dispatchMouseEvent", { type: "mouseReleased", x: pt.x, y: pt.y, button: "left", clickCount: 1 });
} else await ev(`${X}.inspect(${lng}, ${lat})`);
await sleep(2500);
check("a click on the map opens Here", (await ev(`${X}.state.tab`)) === "here");
const got = JSON.parse(await ev(`JSON.stringify(Object.fromEntries([...document.querySelectorAll('[data-here^=p]')].map((e) => [e.dataset.here.slice(1), e.textContent])))`));
check("Here: people on flooded land in the square for every period equal the grid files", LAYERS.periods.every((rp) => got[rp] === (want[rp] != null ? int(want[rp]) : "–")), [got, want]);
check("Here: the square's cropland equals the cropland file", (await ev("(document.querySelector('[data-here=ha]') || {}).textContent || ''")).startsWith(wantHa != null ? int(wantHa) : "under"));
check("Here: the flood depth at the point for every period", (await ev("document.querySelectorAll('#here-body table tbody tr').length")) === LAYERS.periods.length);
if (mapOk) check("the square is outlined on the map", JSON.stringify(await ev(`JSON.stringify(${X}.map().getFilter('grid-pick'))`)).includes(cellId));
await shot("explorer-inspect-1440");
// the province that holds a point, by the same even-odd rule over the outlines file
const PROVS = read("provinces.geojson").features.filter((f) => f.properties.kind === "outline");
const inRing = (x, y, r) => { let k = false; for (let i = 0, j = r.length - 1; i < r.length; j = i++) if ((r[i][1] > y) !== (r[j][1] > y) && x < ((r[j][0] - r[i][0]) * (y - r[i][1])) / (r[j][1] - r[i][1]) + r[i][0]) k = !k; return k; };
const provinceAt = (x, y) => (PROVS.find((f) => (f.geometry.type === "Polygon" ? [f.geometry.coordinates] : f.geometry.coordinates).flat().filter((r) => inRing(x, y, r)).length % 2) || { properties: {} }).properties.name;
const provText = () => ev("(document.querySelector('[data-here=prov]') || {}).textContent || ''");
const p0 = provinceAt(lng, lat);
check("Here: the province, or none where the point is outside every outline", p0 ? (await provText()) === int(META.story.provinces.ranked.find((r) => r.name === p0).people) : (await provText()) === "", [p0, await provText()]);
for (const pl of META.story.hotspots.places) {
  const x = (pl.cell.bounds[0] + pl.cell.bounds[2]) / 2, y = (pl.cell.bounds[1] + pl.cell.bounds[3]) / 2, pn = provinceAt(x, y);
  if (!pn) continue;
  await ev(`${X}.inspect(${x}, ${y})`); await sleep(1500);
  check(`Here: ${pn} and its figure at place ${pl.rank}`, (await provText()) === int(META.story.provinces.ranked.find((r) => r.name === pn).people), await provText());
  break;
}

// provinces
await click("#tab-provinces"); await sleep(300);
const pv0 = META.story.provinces.ranked[0].name;
await click(`[data-act=prov][data-name="${pv0}"]`); await sleep(1800);
check("Provinces: a click outlines the province", (await visibleIds()).includes("province-pick") && (await ev(`${X}.state.province`)) === pv0);
if (mapOk) {
  const g = read("provinces.geojson").features.find((f) => f.properties.kind === "outline" && f.properties.name === pv0);
  const pts = (g.geometry.type === "Polygon" ? [g.geometry.coordinates] : g.geometry.coordinates).flat(2);
  const c = JSON.parse(await ev(`JSON.stringify(${X}.map().getCenter())`));
  check("... and flies there", c.lng > Math.min(...pts.map((p) => p[0])) && c.lng < Math.max(...pts.map((p) => p[0])) && c.lat > Math.min(...pts.map((p) => p[1])) && c.lat < Math.max(...pts.map((p) => p[1])), c);
}
check("Provinces: the national figure equals meta.json", (await fig("national")) === int(META.story.provinces.national));
await click("[data-act=sort][data-key=name]"); await sleep(200);
check("Provinces: sorting by name", (await ev("[...document.querySelectorAll('.prov tbody [data-act=prov]')].map((b) => b.textContent.trim()).join('|')")) === [...META.story.provinces.ranked.map((r) => r.name)].sort((a, b) => a.localeCompare(b)).join("|"));
await shot("explorer-provinces-1440");

// tables and CSV
await click("#tab-tables"); await sleep(300);
const csvOf = (tid) => ev(`decodeURIComponent(document.querySelector('a[data-csv="${tid}"]').href.split(',').slice(1).join(','))`);
const periodsCsv = (await csvOf("periods")).trim().split("\n");
check("CSV of the return periods: one row per period, land equals meta.json", periodsCsv.length === LAYERS.periods.length + 1 && periodsCsv[1].split(",")[1] === String(per(SHORT).land_km2), periodsCsv.slice(0, 2));
check("... and equals the page's own CSV", periodsCsv.join("\n") + "\n" === (await ev(`${X}.csv('periods')`)));
await ev("(() => { const s = document.querySelector('[data-act=table]'); s.value = 'grid'; s.dispatchEvent(new Event('change', { bubbles: true })); })()"); await sleep(400);
const gridCsv = (await csvOf("grid")).trim().split("\n");
const row = gridCsv.find((l) => l.startsWith(`${cellId},`))?.split(",");
check("CSV of the 20 km grid: the square's people for every period equal the files", row && LAYERS.periods.every((rp, i) => row[3 + i] === (want[rp] != null ? String(want[rp]) : "")), row);
check("the grid table is on the page", (await ev("document.querySelectorAll('table[data-table=grid] tbody tr').length")) === gridCsv.length - 1);
await shot("explorer-tables-1440");

// check, method
await click("#tab-check"); await sleep(300);
check("Check: agreement equals meta.json", (await fig("csi")) === META.satellite.scores.csi.toFixed(2));
await click("[data-act=show-check]"); await sleep(2000);
check("Show the check on the map: satellite layer and its period", (await visibleIds()).includes("satellite") && (await ev(`${X}.state.rp`)) === META.satellite.period);
await ev("(() => { const s = document.getElementById('basemap'); s.value = 'satellite'; s.dispatchEvent(new Event('change')); })()"); await sleep(3500);
if (mapOk) check("the satellite basemap can be switched on", (await ev(`${X}.map().getLayoutProperty('eox', 'visibility')`)) === "visible");
await shot("explorer-check-satellite-1440");
await click("#tab-method"); await sleep(300);
check("Method: the crc-sdk call", (await ev("document.querySelector('pre.code').textContent")) === META.crc.call);
check("Method: every limitation", (await ev("document.querySelectorAll('[data-fig=limits] li').length")) === META.limitations.length);
check("Method: the How computed link", await ev(`[...document.querySelectorAll('a')].some((a) => a.href === ${JSON.stringify(META.how_computed)})`));
await shot("explorer-method-1440");

// the address keeps the view
await sleep(500);
const before = JSON.parse(await ev(`JSON.stringify({ rp: ${X}.state.rp, on: [...${X}.state.on].sort(), tab: ${X}.state.tab, base: ${X}.state.base, prov: ${X}.state.province, at: ${X}.state.at, z: ${X}.map() ? Math.round(${X}.map().getZoom() * 10) : null })`));
const href = await ev("location.href");
await open("about:blank"); await open(href);
const after = JSON.parse(await ev(`JSON.stringify({ rp: ${X}.state.rp, on: [...${X}.state.on].sort(), tab: ${X}.state.tab, base: ${X}.state.base, prov: ${X}.state.province, at: ${X}.state.at, z: ${X}.map() ? Math.round(${X}.map().getZoom() * 10) : null })`));
check("reloading the address restores period, layers, tab, basemap, province, point and zoom", JSON.stringify(before) === JSON.stringify(after), [before, after]);
check("no lab person named", !(await ev("/Yuri|Shlyakht/.test(document.body.innerText)")));

// phone
await size(390, 800); await open(URL);
check("no sideways scroll at 390 px", (await ev("document.documentElement.scrollWidth - document.documentElement.clientWidth")) <= 0);
check("at 390 px the map has room", await ev("document.getElementById('map').getBoundingClientRect().height > 400"));
await shot("explorer-390");
await click("#toggle-cat"); await sleep(400);
check("at 390 px Datasets opens as a drawer inside the screen", await ev("(() => { const r = document.getElementById('catalogue').getBoundingClientRect(); return r.width > 300 && r.left >= 0 && r.right <= innerWidth; })()"));
await shot("explorer-datasets-390");
await click("#toggle-insp"); await sleep(400);
check("at 390 px Analysis opens and closes Datasets", await ev("document.body.classList.contains('insp-open') && !document.body.classList.contains('cat-open')"));
check("no sideways scroll at 390 px with Analysis open", (await ev("document.documentElement.scrollWidth - document.documentElement.clientWidth")) <= 0);
await shot("explorer-analysis-390");
check("no console messages or script errors", messages.length === 0, messages);
ws.close(); chrome.kill();
if (failures.length) { console.error(`${failures.length} check(s) failed`); process.exit(1); }
