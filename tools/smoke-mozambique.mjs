// Headless check of the Mozambique river flood Explorer, the map workbench (site/mozambique/explorer/; Chrome DevTools protocol,
// no npm dependencies).
//   python3 -m http.server 8000 --bind 127.0.0.1 --directory site   (or just serve, in another shell)
//   node tools/smoke-mozambique.mjs <out dir> [url]          CDP_PORT=<port> to run beside another Chrome
// [url] is the Explorer's address (…/mozambique/explorer/ since 24 Dec 2026); the folder above it forwards to the Outlook.
// Exits 1 on a failed check, a console message or a script error; writes screenshots to <out dir>.
// The map library and the background maps come from the network; without them the page must still work.
// The sea flood datasets and the Coast tab (20 Dec 2026) are checked against site/mozambique/coastal/coastal.json, and the
// page is opened once more with that file blocked: they must go and the rest must work.
// The design (21 Dec 2026, Sandy Tayts's design brought from the Story): the Classic / Crazy switch and its memory shared
// with the Story, the faces, the blue relief basemap as the default, every drawn colour in the key (both designs), the
// US comparison from story/areas.json by the Story's rule, the credit, and the phone and tablet layouts (drawers, the
// sheet, tap targets, no sideways scroll). The relief tiles (s3.amazonaws.com/elevation-tiles-prod) are background, as in
// tools/smoke-mozambique-story.mjs: their load errors are not the page's.
import { spawn } from "node:child_process";
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";

const CHROME = process.env.CHROME || "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const [S, URL = "http://127.0.0.1:8000/mozambique/explorer/"] = process.argv.slice(2);
const MOZ_ROOT = new globalThis.URL("../", URL).href; // site/mozambique/: forwards to the Outlook, or to the Explorer with a state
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
  // outside hosts only, by address; a 404 from our own site is a missing file and is reported (review of 22 Dec 2026)
  if (m.method === "Log.entryAdded" && m.params.entry.level === "error" && !/favicon|openfreemap\.org|eox\.at|elevation-tiles-prod/.test(m.params.entry.url || m.params.entry.text)) messages.push(`${m.params.entry.source}: ${m.params.entry.text} ${m.params.entry.url || ""}`); };
const send = (method, params = {}) => new Promise((r) => { const i = ++id; pending.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });
// A thrown or rejected expression (review of 22 Dec 2026): ev() keeps the page's error and returns undefined, and the
// next check fails with that error shown, whatever its own condition says; one left at the end fails the run.
const evErrors = [];
const evError = (e, msg) => { evErrors.push(`${String(msg).split("\n")[0]} (in: ${e.replace(/\s+/g, " ").slice(0, 120)})`); return undefined; };
const ev = async (e) => { const r = await send("Runtime.evaluate", { expression: e, returnByValue: true, awaitPromise: true }); const x = r.result?.exceptionDetails;
  return x ? evError(e, x.exception?.description || x.text) : r.error ? evError(e, r.error.message) : r.result?.result?.value; };
await send("Runtime.enable"); await send("Page.enable"); await send("Log.enable");
const size = (width, height) => send("Emulation.setDeviceMetricsOverride", { width, height, deviceScaleFactor: 1, mobile: width < 600 });
const shot = async (name) => { const s = await send("Page.captureScreenshot", { format: "png" }); writeFileSync(`${S}/${name}.png`, Buffer.from(s.result.data, "base64")); };
const open = async (url = URL) => { await send("Page.navigate", { url }); await sleep(300); for (let i = 0; i < 150; i++) { await sleep(200); if (await ev("document.body && (document.body.dataset.ready || document.body.dataset.error) || ''")) break; } await sleep(2500); };
const failures = []; const check = (name, ok, got) => { const errs = evErrors.splice(0), pass = !!ok && !errs.length;
  console.log(`${pass ? "ok  " : "FAIL"} ${name}${pass ? "" : errs.length ? ` — an expression threw or could not be returned: ${errs.join(" | ")}` : ` — got ${JSON.stringify(got)}`}`); if (!pass) failures.push(name); };

const COAST_LAST = JSON.parse(readFileSync(new globalThis.URL("../site/mozambique/coastal/coastal.json", import.meta.url))).return_periods.at(-1);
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
// every colour a dataset's layers draw is in its key: the layers are switched on with their keys, their drawn colours read
// (the repainted image, or the fill's colours), and the key's swatches compared
const LEGEND = [["depth", ["depth-frame", "depth-chokwe"]], ["water", ["water-frame", "water-chokwe"]], ["extent", ["extent"]], ["population", ["population"]], ["grid-people", ["grid-people"]],
  ["grid-crop", ["grid-crop"]], ["rice", ["rice-screen-country"]], ["satellite", ["satellite"]], ["closeups", ["hotspot-1", "hotspot-chokwe"]], ["sea", ["sea-country", "sea-country-dots"]]];
async function legendCheck(design) {
  const was = await ev(`JSON.stringify([...${X}.state.on])`);
  await ev(`(() => { for (const [k] of ${JSON.stringify(LEGEND)}) ${X}.state.on.add(k); ${X}.update(); return 1; })()`); await sleep(1500);
  const bad = [];
  for (const [key, ids] of LEGEND) {
    const keyC = await ev(`${X}.keyColours('${key}')`);
    for (const id of ids) { const d = await ev(`${X}.drawnColours('${id}')`); if (!Array.isArray(d) || !d.length || !keyC.length || d.some((c) => !keyC.includes(c))) bad.push([key, id, d, keyC]); }
  }
  check(`${design}: every colour each dataset draws is in its key (${LEGEND.map(([k]) => k).join(", ")})`, bad.length === 0, bad);
  await ev(`(() => { ${X}.state.on.clear(); for (const k of ${was}) ${X}.state.on.add(k); ${X}.update(); return 1; })()`); await sleep(600);
}
const tapSmall = (sel) => ev(`JSON.stringify([...document.querySelectorAll(${JSON.stringify(sel)})].filter((e) => { const r = e.getBoundingClientRect(); return r.width > 0 && (r.height < 40 || r.width < 40); }).map((e) => (e.id || e.className || e.tagName) + ' ' + Math.round(e.getBoundingClientRect().width) + 'x' + Math.round(e.getBoundingClientRect().height)))`).then(JSON.parse);
const noSideways = () => ev("document.documentElement.scrollWidth - document.documentElement.clientWidth <= 0 && document.body.scrollWidth <= innerWidth");

await size(1440, 900); await open();
// a fresh browser gets the Crazy map (owner, 24 Dec 2026); the checks below are of the Classic map, chosen by its
// address and then remembered, as a reader's choice is
const FRESH_THEME = await ev("document.body.dataset.theme") + (await ev("document.body.classList.contains('crazy')") ? "" : " without body.crazy")
  + "/" + await ev("document.querySelector('.site-header .themes .theme[aria-current=true]').dataset.theme");
await open(`${URL}?theme=classic`);
check("page loaded", (await ev("document.body.dataset.ready")) === "1", await ev("document.body.dataset.error"));
check("the shared header marks Mozambique Floods and this page", (await ev("document.querySelector('.proj[aria-current]').textContent")) === "Mozambique Floods"
  && (await ev("new URL(document.querySelector('.pages a[aria-current]').href).pathname.endsWith('/mozambique/explorer/')")));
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
// the comparison: a US place from story/areas.json by the Story's own rule (story-text.js, sizeOf, run here on the files)
{
  const AREAS = JSON.parse(readFileSync(new globalThis.URL("../site/mozambique/story/areas.json", import.meta.url)));
  const win = {}; new Function("window", readFileSync(new globalThis.URL("../site/mozambique/story/story-text.js", import.meta.url), "utf8"))(win);
  const refs = AREAS.filter((x) => x.checked === "S" && x.audience === "US"), fit = win.MozStoryText.util.sizeOf(per(DEF).land_km2, refs), ref = refs.find((x) => x.id === fit.id);
  const said = `The land under water is about ${`${fit.how} the size of ${ref.name}`.trim()} (${ref.source} ↗).`;
  check("Summary: the land under water said by comparison with a US place, by the Story's rule, with its source", (await fig("compare")) === said
    && (await ev(`document.querySelector('[data-fig=compare] a').href`)) === ref.url, [await fig("compare"), said]);
  check("... and no Netherlands anywhere on the page", !(await ev("/Netherlands/.test(document.body.innerText)")));
}
// the design: Crazy map on a fresh browser, Classic map once chosen, the switch in the header, the faces
check("the design: Crazy map by default on a fresh browser, marked in the switch in the header", FRESH_THEME === "crazy/crazy", FRESH_THEME);
check("the design: Classic map once chosen, marked in the switch in the header", (await ev("document.body.dataset.theme")) === "classic" && !(await ev("document.body.classList.contains('crazy')"))
  && (await ev("document.querySelector('.site-header .themes .theme[aria-current=true]').dataset.theme")) === "classic");
const face = (sel) => ev(`getComputedStyle(document.querySelector(${JSON.stringify(sel)})).fontFamily`);
check("faces: Archivo for headings, Source Sans 3 for the interface", /Archivo/.test(await face("#insp-body h2")) && /Archivo/.test(await face(".cat-head h2")) && /Source Sans 3/.test(await face("body")) && /Source Sans 3/.test(await face("#tabs button")),
  [await face("#insp-body h2"), await face("body")]);
check("faces: loaded, not only asked for", await ev("(async () => { await document.fonts.ready; return document.fonts.check('600 16px Archivo') && document.fonts.check('16px \"Source Sans 3\"'); })()"));
check("headings in Title Case", (await ev("document.querySelector('#insp-body h2').textContent")) === `Once in ${DEF} Years`);
check("the toolbar and the catalogue's head are deep bars", await ev("(() => { const d = getComputedStyle(document.body).getPropertyValue('--deep').trim(), e = document.createElement('i'); e.style.color = d; document.body.append(e); const c = getComputedStyle(e).color; e.remove(); return getComputedStyle(document.getElementById('toolbar')).backgroundColor === c && getComputedStyle(document.querySelector('.cat-head')).backgroundColor === c; })()"));
check("the blue relief is the default basemap", (await ev(`${X}.state.base`)) === "relief" && (await ev("document.getElementById('basemap').value")) === "relief");
const mapOk = await ev(`!!${X}.map() && !!${X}.map().getLayer('depth-country')`);
check("the map drew its layers", mapOk);
const v0 = await visibleIds();
check("default layers: flood depth and permanent water, 90 m in the Chókwè box", ["depth-frame", "depth-chokwe", "water-frame", "water-chokwe", "chokwe-box", "provinces"].every((x) => v0.includes(x)) && !v0.includes("population"), v0);
if (mapOk) check("... and the map shows them", (await shownOnMap("depth-chokwe")) && (await shownOnMap("depth-frame")) && !(await shownOnMap("population")));
if (mapOk) check("... over the blue relief: the relief and the neighbours' veil drawn, the satellite basemap not", (await ev(`['relief-height', 'relief-shade', 'mask'].every((id) => ${X}.map().getLayoutProperty(id, 'visibility') === 'visible') && ${X}.map().getLayoutProperty('eox', 'visibility') === 'none'`)));
check("no population circles", !(await ev(`(() => { const m = ${X}.map(); return !!(m && (m.getLayer('people-cells') || m.getSource('people-cells'))); })()`)));
check("the status line names what is on the map", (await ev("document.getElementById('status').textContent")).includes(`Flood depth (${DEF} years)`));
await shot("explorer-default-1440");
await legendCheck("Classic map");

// the period
await click(`#rp-seg button[data-rp="${LONG}"]`); await sleep(700);
check("toolbar period: the figure follows", (await fig("land")) === int(per(LONG).land_km2), await fig("land"));
// the images are repainted in the design's colours: the file the map shows (depth outside the 90 m box) is the period's
check("... and the depth image", ((await ev(`${X}.shownFile('depth-frame')`)) || "").endsWith(LAYERS.layers.find((l) => l.id === "depth-country").frame_files[String(LONG)]) && (await ev(`${X}.imageUrl()`)).endsWith(LAYERS.layers.find((l) => l.id === "depth-country").files[String(LONG)]), await ev(`${X}.shownFile('depth-frame')`));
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
  await ev(`void ${X}.map().jumpTo({ center: [${lng}, ${lat}], zoom: 8 })`); await sleep(1200);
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
check("Method: the design credited to Sandy Tayts, with her link", (await fig("credit")) === "Design: Sandy Tayts." && (await ev("(() => { const a = document.querySelector('[data-fig=credit] a'); return a.href === 'https://sandy.tayts.com/' && a.target === '_blank' && a.rel === 'noopener'; })()")));
check("Method: its running prose in Source Serif 4", /Source Serif 4/.test(await face("#insp-body[data-tab=method] ul.srcs > li")));
await shot("explorer-method-1440");

// the sea (screening): catalogue group, period rule, Beira maps, Coast tab, click to inspect, CSV
{
  const COASTAL = JSON.parse(readFileSync(new globalThis.URL("../site/mozambique/coastal/coastal.json", import.meta.url)));
  const km = (v) => Math.round(v).toLocaleString("en-GB");
  // the file the sea layer shows (the page draws it repainted in the design's colours)
  const seaUrl = () => ev(`${X}.shownFile('sea-country') || ''`);
  check("catalogue: a group Sea flood (screening) with four datasets", (await ev("[...document.querySelectorAll('.cat-group h3')].some((h) => h.textContent.toLowerCase() === 'sea flood (screening)')"))
    && (await ev("['sea', 'sea-beira-aq', 'sea-beira-d1', 'sea-beira-d90'].every((k) => !!document.querySelector(`.ds[data-key=${k}]`))")));
  const both = LAYERS.periods.find((t) => COASTAL.return_periods.includes(t)), riverOnly = LAYERS.periods.find((t) => !COASTAL.return_periods.includes(t));
  await click("#reset-view"); await click(`#rp-seg button[data-rp="${both}"]`); await sleep(1500);
  await toggle("sea"); await sleep(1500);
  check(`sea follows the toolbar at ${both} years, a period both sets have`, (await visibleIds()).includes("sea-country") && (await visibleIds()).includes("sea-country-dots") && (!mapOk || (await seaUrl()).endsWith(`coastal_country_rp${both}.png`)), [await visibleIds(), await seaUrl()]);
  if (mapOk) check("... and the map shows it (dots at the whole-country view)", (await shownOnMap("sea-country-dots")) && (await ev(`${X}.map().querySourceFeatures('sea-country-dots').length`)) > 0);
  const sws = JSON.parse(await ev("JSON.stringify([...document.querySelectorAll('.ds[data-key=sea] .ds-key .sw')].map((e) => getComputedStyle(e).backgroundColor))"));
  const tokenColours = (at) => ev(`JSON.stringify(${JSON.stringify(COASTAL.legend.classes.map((c) => c.token))}.map((t) => { const e = document.createElement('i'); e.style.background = 'var(' + t + ')'; ${at}.append(e); const c = getComputedStyle(e).backgroundColor; e.remove(); return c; }))`).then(JSON.parse);
  // the key and the map in the design's colours (on body); the files in those of tokens.css (on :root), repainted by the page
  const tokens = await tokenColours("document.body"), fileTokens = await tokenColours("document.head");
  check("the sea legend's colours are the --sea tokens, with the four placeholder classes", JSON.stringify(sws) === JSON.stringify(tokens.slice(0, COASTAL.depth_classes.labels.length)) && (await ev("document.querySelectorAll('.ds[data-key=sea] .ds-key .p').length")) === COASTAL.depth_classes.labels.length, [sws, tokens]);
  await click(`#rp-seg button[data-rp="${riverOnly}"]`); await sleep(800);
  check(`at ${riverOnly} years (no sea map) the sea row says so and nothing is drawn`, !(await visibleIds()).includes("sea-country") && (await fig("sea-none")).includes(`${riverOnly} years`) && (await ev("document.getElementById('status').textContent")).includes(`no map for ${riverOnly} years`));
  if (mapOk) check("... and the map shows no sea", !(await shownOnMap("sea-country-dots")) && !(await shownOnMap("sea-country")));
  const last = COASTAL.return_periods.at(-1);
  await ev(`(() => { const s = document.querySelector('[data-act=sea-rp]'); s.value = '${last}'; s.dispatchEvent(new Event('change', { bubbles: true })); })()`); await sleep(1200);
  check(`the sea's own period list: ${last} years drawn while the toolbar stays at ${riverOnly}`, (await visibleIds()).includes("sea-country") && (await ev(`${X}.state.rp`)) === riverOnly && (!mapOk || (await seaUrl()).endsWith(`coastal_country_rp${last}.png`)));
  // the Coast tab
  await click("#tab-coast"); await sleep(400);
  const land = JSON.parse(await ev(`JSON.stringify(${JSON.stringify(COASTAL.return_periods)}.map((t) => (document.querySelector('[data-fig="coast-land-' + t + '"]') || {}).textContent))`));
  check("Coast: land by return period equals coastal.json", JSON.stringify(land) === JSON.stringify(COASTAL.national.map((r) => km(r.area_km2))), land);
  const lead = [...COASTAL.provinces].sort((a, b) => b.by_period[String(last)].area_km2 - a.by_period[String(last)].area_km2)[0];
  check(`Coast: provinces at the sea's period (${last} years), ${lead.province} first`, (await fig(`coast-prov-${lead.province}`)) === km(lead.by_period[String(last)].area_km2) && (await ev("document.querySelector('[data-fig^=coast-prov-]').dataset.fig")) === `coast-prov-${lead.province}`);
  const SR = COASTAL.sea_vs_river_rp100.national;
  check("Coast: sea against river at 100 years equals coastal.json, and the share in both is computed",
    (await fig("coast-sr-sea_only")) === km(SR.sea_only.area_km2) && (await fig("coast-sr-both")) === km(SR.both.area_km2) && (await fig("coast-sr-river_only")) === km(SR.river_only.area_km2)
    && (await fig("coast-both-share")) === `${Math.round((100 * SR.both.area_km2) / (SR.both.area_km2 + SR.sea_only.area_km2))}%`);
  const B = Object.fromEntries(COASTAL.beira.maps.map((m) => [m.id, m])), csi = COASTAL.beira.csi.find((x) => x.pair[0] === "aqueduct_1km" && x.pair[1] === "deltares_90m").csi;
  check("Coast: the Beira comparison (both areas, their ratio, the agreement) from coastal.json", (await fig("coast-beira-d90")) === `${km(B.deltares_90m.wet_land_km2)} km²` && (await fig("coast-beira-aq")) === `${km(B.aqueduct_1km.wet_land_km2)} km²`
    && (await fig("coast-beira-ratio")) === (B.deltares_90m.wet_land_km2 / B.aqueduct_1km.wet_land_km2).toFixed(1) && (await fig("coast-csi")) === csi.toFixed(2));
  check("Coast: every limit from coastal.json", (await ev("document.querySelectorAll('[data-fig=coast-limits] li').length")) === COASTAL.limits.length);
  const cp = (await ev(`${X}.csv('coast-periods')`)).trim().split("\n");
  check("Coast: the CSV of return periods has the nine periods from coastal.json", cp.length === COASTAL.return_periods.length + 1 && cp[1].split(",")[1] === String(COASTAL.national[0].area_km2), cp.slice(0, 2));
  check("Coast: CSV links for every coast table", (await ev("['coast-periods', 'coast-provinces', 'coast-sea-river', 'coast-beira', 'coast-csi'].every((t) => !!document.querySelector(`a[data-csv=\"${t}\"]`))")));
  // the images load, and their colours are the tokens
  const imgs = JSON.parse(await ev(`(async () => { const out = []; for (const f of ${JSON.stringify(COASTAL.images.map((i) => i.file))}) { const im = new Image(); im.src = '../coastal/' + f; try { await im.decode(); } catch { out.push([f, 'no load']); continue; }
    const c = document.createElement('canvas'); c.width = im.width; c.height = im.height; const g = c.getContext('2d'); g.drawImage(im, 0, 0); const d = g.getImageData(0, 0, c.width, c.height).data, seen = new Set();
    for (let i = 0; i < d.length; i += 4) if (d[i + 3]) seen.add('rgb(' + d[i] + ', ' + d[i + 1] + ', ' + d[i + 2] + ')'); out.push([f, [...seen]]); } return JSON.stringify(out); })()`));
  const bad = imgs.filter(([, cs]) => !Array.isArray(cs) || !cs.length || cs.some((c) => !fileTokens.includes(c)));
  check(`all ${COASTAL.images.length} coastal images load, and every colour in them is a --sea token of tokens.css`, imgs.length === COASTAL.images.length && bad.length === 0, bad);
  // the Beira maps: Show from the Coast tab switches the dataset on and flies to the box
  await click(`[data-act=show-beira][data-key=sea-beira-d90]`); await sleep(2200);
  check("Coast: Show switches the Deltares 90 m map on, with the Beira box", (await visibleIds()).includes("sea-beira-d90") && (await visibleIds()).includes("beira-box"));
  if (mapOk) { const c = JSON.parse(await ev(`JSON.stringify(${X}.map().getCenter())`)), bb = COASTAL.beira.box;
    check("... and flies to Beira", c.lng > bb[0] && c.lng < bb[2] && c.lat > bb[1] && c.lat < bb[3], c); }
  await shot("explorer-coast-beira-1440");
  // click to inspect: a wet cell of the Deltares 90 m map, found in its own image
  const wet = JSON.parse(await ev(`(async () => { const img = ${X}.coast.images.find((i) => i.map === 'deltares_90m'); const im = new Image(); im.src = '../coastal/' + img.file; await im.decode();
    const c = document.createElement('canvas'); c.width = im.width; c.height = im.height; const g = c.getContext('2d'); g.drawImage(im, 0, 0); const d = g.getImageData(0, 0, c.width, c.height).data;
    let y = 0; for (let r = 0; r < img.grid.rows; y += Number(img.grid.row_repeats[r]), r++) for (let x = 0; x < c.width; x++) if (d[(y * c.width + x) * 4 + 3] && r > 600)
      return JSON.stringify([img.bounds[0] + (x + 0.5) * img.grid.col_deg, img.bounds[3] - (r + 0.5) * img.grid.row_deg]); return 'null'; })()`));
  await ev(`${X}.inspect(${wet[0]}, ${wet[1]})`); await sleep(2500);
  const here = await ev("(document.getElementById('here-body') || {}).textContent || ''");
  check("Here: the sea's class at the clicked point, and each Beira map's, with the Deltares 90 m map wet there", (await ev("!!document.querySelector('[data-here=sea]')")) && /Deltares, 90 m, 100 years: (under|0\.5|1 to|2 to|over)/.test(here), here.slice(0, 600));
  await click("#tab-coast"); await sleep(300);
}
// the address keeps the view
await sleep(500);
const STATE = `JSON.stringify({ rp: ${X}.state.rp, sea: ${X}.state.seaRp, on: [...${X}.state.on].sort(), tab: ${X}.state.tab, base: ${X}.state.base, prov: ${X}.state.province, at: ${X}.state.at, z: ${X}.map() ? Math.round(${X}.map().getZoom() * 10) : null })`;
const before = JSON.parse(await ev(STATE));
const href = await ev("location.href");
await open("about:blank"); await open(href);
const after = JSON.parse(await ev(STATE));
check("the address carries the sea datasets, the sea's period and the Coast tab", before.on.includes("sea") && before.on.includes("sea-beira-d90") && before.sea === COAST_LAST && before.tab === "coast", before);
check("reloading the address restores period, sea period, layers, tab, basemap, province, point and zoom", JSON.stringify(before) === JSON.stringify(after), [before, after]);
check("no lab person named", !(await ev("/Yuri|Shlyakht/.test(document.body.innerText)")));

// the second design: ?theme=crazy beside the address's view, remembered, shared with the Story
{
  const hash = await ev("location.hash");
  await open(`${URL}?theme=crazy${hash}`);
  check("?theme=crazy: the Crazy map, marked in the switch, the view of the address kept", (await ev("document.body.classList.contains('crazy') && document.body.dataset.theme === 'crazy'"))
    && (await ev("document.querySelector('.themes .theme[aria-current=true]').dataset.theme")) === "crazy" && (await ev(`${X}.state.tab`)) === "coast");
  check("Crazy map: headings in its own face (Jost)", /Jost/.test(await face("#insp-body h2")));
  await shot("explorer-crazy-1440");
  await ev(`${X}.setRp(${LONG})`); await sleep(800);
  check("the page's own address changes keep ?theme=, and the switch points at the view", (await ev("location.search")) === "?theme=crazy" && (await ev("location.hash")).includes(`rp=${LONG}`)
    && (await ev("new URL(document.querySelector('.themes .theme[data-theme=classic]').href).hash")).includes(`rp=${LONG}`));
  await legendCheck("Crazy map");
  await open(URL);
  check("the choice is remembered: the Explorer opens on the Crazy map without ?theme", await ev("document.body.classList.contains('crazy')"));
  await open(new globalThis.URL("../story/", URL).href);
  check("... and the Story opens on it too (one choice for both pages)", await ev("document.body.classList.contains('crazy')"));
  // the folder's own address (site/mozambique/, the Explorer's until 24 Dec 2026): bare, it opens the Outlook; with the
  // Explorer's state in the hash (an old link), the Explorer with that state
  await open(MOZ_ROOT);
  check("mozambique/ without a hash opens the Outlook", (await ev("location.pathname")).endsWith("/mozambique/outlook/"), await ev("location.href"));
  await open(`${MOZ_ROOT}${hash}`);
  check("mozambique/#rp=… (an old link to the Explorer) opens the Explorer with that state", (await ev("location.pathname")).endsWith("/mozambique/explorer/")
    && (await ev("document.body.dataset.ready")) === "1" && (await ev(`${X}.state.tab`)) === "coast" && (await ev(`${X}.state.on.has('sea-beira-d90')`)), [await ev("location.href"), hash]);
  await open(`${URL}${hash}`);
  await ev("document.querySelector('.themes .theme[data-theme=classic]').click()"); await sleep(300); await open(await ev("location.href"));
  check("the switch goes back to the Classic map, keeps the view, and is remembered", !(await ev("document.body.classList.contains('crazy')")) && (await ev("localStorage.getItem('moz-theme')")) === "classic" && (await ev(`${X}.state.tab`)) === "coast");
}

// phone
await size(390, 800); await open(URL);
check("no sideways scroll at 390 px", (await ev("document.documentElement.scrollWidth - document.documentElement.clientWidth")) <= 0);
check("at 390 px the map has room", await ev("document.getElementById('map').getBoundingClientRect().height > 400"));
await shot("explorer-390");
check("at 390 px the toolbar is one row that scrolls inside itself, with Datasets and Analysis on the screen", await ev("(() => { const t = document.getElementById('toolbar'), a = document.getElementById('toggle-cat').getBoundingClientRect(), b = document.getElementById('toggle-insp').getBoundingClientRect(); return t.scrollWidth > t.clientWidth && getComputedStyle(t).overflowX === 'auto' && a.left >= 0 && b.right <= innerWidth && Math.abs(a.top - b.top) < 2; })()"));
check("at 390 px the toolbar's controls are at least 40 px", (await tapSmall("#toolbar button, #toolbar select")).length === 0, await tapSmall("#toolbar button, #toolbar select"));
await click("#toggle-cat"); await sleep(400);
check("at 390 px Datasets opens as a drawer inside the screen", await ev("(() => { const r = document.getElementById('catalogue').getBoundingClientRect(); return r.width > 300 && r.left >= 0 && r.right <= innerWidth; })()"));
check("... and leaves a strip of the map to see", await ev("innerWidth - document.getElementById('catalogue').getBoundingClientRect().right >= 40"));
check("... with rows, (i) buttons and Close at least 40 px", (await tapSmall(".cat .ds-row label, .cat .ds-info, .cat .drawer-close, #cat-filter")).length === 0, await tapSmall(".cat .ds-row label, .cat .ds-info, .cat .drawer-close, #cat-filter"));
check("... and keys at 12 px or more", await ev("[...document.querySelectorAll('.ds-key')].every((k) => parseFloat(getComputedStyle(k).fontSize) >= 12)"));
await shot("explorer-datasets-390");
await click(".cat .drawer-close"); await sleep(300);
check("Close closes the Datasets drawer", !(await ev("document.body.classList.contains('cat-open')")) && (await ev("document.getElementById('toggle-cat').getAttribute('aria-expanded')")) === "false");
await click("#toggle-cat"); await sleep(300);
await click("#toggle-insp"); await sleep(400);
check("at 390 px Analysis opens and closes Datasets", await ev("document.body.classList.contains('insp-open') && !document.body.classList.contains('cat-open')"));
check("at 390 px Analysis is a sheet at the foot, the map in view above it", await ev("(() => { const r = document.getElementById('inspector').getBoundingClientRect(), m = document.getElementById('map').getBoundingClientRect(); return r.left === 0 && Math.round(r.right) === innerWidth && Math.round(r.bottom) === innerHeight && r.top - m.top > 150; })()"));
check("... its tabs and Close at least 40 px", (await tapSmall("#tabs button, .insp .drawer-close")).length === 0, await tapSmall("#tabs button, .insp .drawer-close"));
check("no sideways scroll at 390 px with Analysis open", (await ev("document.documentElement.scrollWidth - document.documentElement.clientWidth")) <= 0);
await shot("explorer-analysis-390");
await click("#tab-tables"); await sleep(400);
check("at 390 px a wide table scrolls inside its own box, not the page", (await ev("(() => { const b = document.querySelector('.tscroll.tall'); return b.scrollWidth > b.clientWidth && b.getBoundingClientRect().right <= innerWidth; })()")) && (await noSideways()));
await send("Input.dispatchKeyEvent", { type: "keyDown", key: "Escape", code: "Escape", windowsVirtualKeyCode: 27 }); await sleep(300);
check("Escape closes the sheet", !(await ev("document.body.classList.contains('insp-open')")));
// a tablet, upright
await size(768, 1024); await open(URL);
check("at 768 px no sideways scroll, both sides closed, the toolbar in one row", (await noSideways()) && !(await ev("document.body.classList.contains('cat-open') || document.body.classList.contains('insp-open')"))
  && (await ev("document.getElementById('toolbar').getBoundingClientRect().height < 60")));
check("at 768 px the toolbar's controls are at least 40 px", (await tapSmall("#toolbar button, #toolbar select")).length === 0, await tapSmall("#toolbar button, #toolbar select"));
await click("#toggle-insp"); await sleep(400);
check("at 768 px Analysis is a drawer at the right, the map in view beside it", await ev("(() => { const r = document.getElementById('inspector').getBoundingClientRect(); return Math.round(r.right) === innerWidth && r.left > 200 && r.top > 0; })()") && (await noSideways()));
await shot("explorer-analysis-768");
await click(".insp .drawer-close"); await sleep(300);
check("at 768 px Close closes it", !(await ev("document.body.classList.contains('insp-open')")));
check("no console messages or script errors", messages.length === 0, messages);
// without coastal.json: no sea group, no Coast tab; an address that names them still opens
await size(1440, 900);
await send("Network.enable"); await send("Network.setCacheDisabled", { cacheDisabled: true }); await send("Network.setBlockedURLs", { urls: ["*coastal.json"] });
await send("Page.navigate", { url: "about:blank" }); await sleep(500);
const n0 = messages.length;
await open(`${URL}#rp=${DEF}&on=depth,sea,sea-beira-d90&tab=coast&sea=${COAST_LAST}`);
check("coastal.json blocked: the page loads with no sea group and no Coast tab, on the Summary", (await ev("document.body.dataset.ready")) === "1" && !(await ev("!!document.getElementById('tab-coast')"))
  && !(await ev("document.getElementById('cat-body').textContent.includes('Sea flood')")) && (await ev(`${X}.state.tab`)) === "summary" && !(await ev(`${X}.state.on.has('sea')`)));
check("coastal.json blocked: flood depth still drawn and the Summary filled", (await visibleIds()).length > 0 && (await fig("land")) === int(per(DEF).land_km2));
const after2 = messages.slice(n0).filter((m) => !/coastal\.json|ERR_BLOCKED/.test(m));
check("coastal.json blocked: no console messages or script errors other than the blocked file", after2.length === 0, after2);
await send("Network.setBlockedURLs", { urls: [] });
ws.close(); chrome.kill();
if (evErrors.length) check("no expression threw after the last check", true);
if (failures.length) { console.error(`${failures.length} check(s) failed`); process.exit(1); }
