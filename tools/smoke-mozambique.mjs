// Headless check of the Mozambique river flood Explorer (site/mozambique/; Chrome DevTools protocol, no npm dependencies).
//   python3 -m http.server 8000 --bind 127.0.0.1 --directory site   (or just serve, in another shell)
//   node tools/smoke-mozambique.mjs <out dir> [url]          CDP_PORT=<port> to run beside another Chrome
// Exits 1 on a failed check, a console message or a script error; writes screenshots to <out dir>.
// The map library and the background map come from the network; without them the page must still work.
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
  if (m.method === "Log.entryAdded" && m.params.entry.level === "error" && !/favicon|openfreemap|404/.test(m.params.entry.text + m.params.entry.url)) messages.push(`${m.params.entry.source}: ${m.params.entry.text} ${m.params.entry.url || ""}`); };
const send = (method, params = {}) => new Promise((r) => { const i = ++id; pending.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });
const ev = async (e) => { const r = await send("Runtime.evaluate", { expression: e, returnByValue: true, awaitPromise: true }); return r.result?.result?.value ?? r.result?.exceptionDetails?.exception?.description; };
await send("Runtime.enable"); await send("Page.enable"); await send("Log.enable");
const size = (width, height) => send("Emulation.setDeviceMetricsOverride", { width, height, deviceScaleFactor: 1, mobile: width < 600 });
const shot = async (name) => { const s = await send("Page.captureScreenshot", { format: "png" }); writeFileSync(`${S}/${name}.png`, Buffer.from(s.result.data, "base64")); };
const open = async (url = URL) => { await send("Page.navigate", { url }); for (let i = 0; i < 150; i++) { await sleep(200); if (await ev("document.body.dataset.ready || document.body.dataset.error || ''")) break; } await sleep(2500); };
const failures = []; const check = (name, ok, got) => { console.log(`${ok ? "ok  " : "FAIL"} ${name}${ok ? "" : ` — got ${JSON.stringify(got)}`}`); if (!ok) failures.push(name); };

const META = JSON.parse(readFileSync(new globalThis.URL("../site/mozambique/data/meta.json", import.meta.url)));
const LAYERS = JSON.parse(readFileSync(new globalThis.URL("../site/mozambique/data/layers.json", import.meta.url)));
const int = (v) => Number(v).toLocaleString("en-GB");
const X = "window.__mozambique";
const fig = (name) => ev(`(document.querySelector('[data-fig="${name}"]') || {}).textContent || ''`);
const visibleIds = async () => JSON.parse(await ev(`JSON.stringify(${X}.visible())`));
const mapLayersShown = async () => JSON.parse(await ev(`(() => { const m = ${X}.map(); if (!m || !m.getLayer('depth-country')) return 'null';
  return JSON.stringify(m.getStyle().layers.filter((l) => l.layout && l.layout.visibility === 'visible' && (l.paint['raster-opacity'] > 0 || l.paint['fill-opacity'] > 0 || l.paint['line-opacity'] > 0 || l.paint['icon-opacity'] > 0 || l.paint['text-opacity'] > 0) && ${X}.visible().includes(l.id)).map((l) => l.id)); })()`));

await size(1440, 900); await open();
check("page loaded", (await ev("document.body.dataset.ready")) === "1", await ev("document.body.dataset.error"));
check("the shared header marks Mozambique river flood and this page", (await ev("document.querySelector('.proj[aria-current]').textContent")) === "Mozambique river flood"
  && (await ev("new URL(document.querySelector('.pages a[aria-current]').href).pathname.endsWith('/mozambique/')")), await ev("document.querySelector('.pages a[aria-current]')?.outerHTML"));
check("the page fills one screen: html and body do not scroll", (await ev("document.documentElement.scrollHeight <= innerHeight + 1 && getComputedStyle(document.body).overflow === 'hidden'")));
check("the disclaimer is printed in the panel", (await ev("document.getElementById('disclaimer').textContent")) === META.disclaimer);
check("the title says Explorer", (await ev("document.querySelector('.ex-title').textContent")) === "Explore the flood map" && (await ev("document.getElementById('kicker').textContent")).startsWith("Explorer"));
check("six sections in the strip, the first open", (await ev("document.querySelectorAll('#strip button').length")) === 6 && (await ev(`${X}.state.section`)) === 0);
check("no population circles are drawn", !(await ev(`(() => { const m = ${X}.map(); return !!(m && (m.getLayer('people-cells') || m.getSource('people-cells'))); })()`)));
check("it opens on the whole country at the default period", (await ev(`JSON.stringify([${X}.state.place, ${X}.state.rp])`)) === JSON.stringify(["country", LAYERS.default_period]));
const ref = await ev(`${X}.countWet('country', ${LAYERS.default_period})`);
check("the default image has the reference number of wet 1 km cells", ref === META.reference.value, [ref, META.reference.value]);
const per = (rp) => META.computed.periods[String(rp)];
check("Flood: the land figure equals meta.json", (await fig("land")) === int(per(LAYERS.default_period).land_km2), await fig("land"));
check("Flood: the comparison is printed from reference_area", (await fig("compare")).includes(META.reference_area.name) && (await fig("compare")).includes(String(per(LAYERS.default_period).reference_ratio)));
check("Flood: one bar per return period, the default pressed", (await ev("document.querySelectorAll('.ex-bars button').length")) === LAYERS.periods.length && (await ev("document.querySelector('.ex-bars button[aria-pressed=true]').dataset.rp")) === String(LAYERS.default_period));
const tbl = JSON.parse(await ev("JSON.stringify([...document.querySelectorAll('[data-k=flood-table] tbody tr')].map((r) => [r.cells[0].textContent, r.cells[1].textContent, r.className]))"));
check("Flood: the table has every period from meta.json, the chosen one marked", JSON.stringify(tbl) === JSON.stringify(LAYERS.periods.map((rp) => [String(rp), int(per(rp).land_km2), rp === LAYERS.default_period ? "on" : ""])), tbl);
check("Flood: the key has the depth classes", (await ev("document.querySelectorAll('.ex-sec .key li').length")) >= 3);
const mapOk = await ev(`!!${X}.map() && !!${X}.map().getLayer('depth-country')`);
check("the map drew the country depth layer", mapOk);
check("Flood: depth and permanent water are shown", JSON.stringify(await visibleIds()) === JSON.stringify(["depth-country", "water-country"]), await visibleIds());
if (mapOk) check("the map shows exactly those layers", JSON.stringify((await mapLayersShown()).sort()) === JSON.stringify(["depth-country", "water-country"]), await mapLayersShown());
await shot("explorer-flood-1440");

// the return-period picker: the figure and the depth image change
const longRp = LAYERS.periods.at(-1);
await ev(`document.querySelector('.ex-bars button[data-rp="${longRp}"]').click()`); await sleep(800);
check("picking the longest period changes the figure", (await fig("land")) === int(per(longRp).land_km2), await fig("land"));
check("... and the depth image", (await ev(`${X}.imageUrl()`)).endsWith(LAYERS.layers.find((l) => l.id === "depth-country").files[String(longRp)]), await ev(`${X}.imageUrl()`));
check("... and the layer control's period", (await ev("document.querySelector('#rp-seg button[aria-pressed=true]').dataset.rp")) === String(longRp));
await ev(`document.querySelector('#rp-seg button[data-rp="${LAYERS.default_period}"]').click()`); await sleep(400);
check("the layer control's period picker sets the period back", (await ev(`${X}.state.rp`)) === LAYERS.default_period && (await fig("land")) === int(per(LAYERS.default_period).land_km2));

// Look closer: the 90 m view at Chókwè and back
if (mapOk) {
  await ev("document.querySelector('[data-act=closer]').click()"); await sleep(2600);
  const c = JSON.parse(await ev(`JSON.stringify(${X}.map().getCenter())`));
  const b = LAYERS.views.chokwe.bounds;
  check("Look closer flies to Chókwè and Guijá", c.lng > b[0] && c.lng < b[2] && c.lat > b[1] && c.lat < b[3], c);
  check("... and shows the 90 m depth with the country around it", (await visibleIds()).includes("depth-chokwe") && (await visibleIds()).includes("depth-frame") && !(await visibleIds()).includes("depth-country"), await visibleIds());
  await shot("explorer-flood-chokwe-1440");
  check("... and the button leads back", (await ev("document.querySelector('[data-act=closer]').textContent")).startsWith("Back"));
  await ev("document.querySelector('[data-act=closer]').click()"); await sleep(2600);
  check("Back to the whole country shows the country layers", (await visibleIds()).includes("depth-country"), await visibleIds());
}

// every section opens from the strip and sets its layers
const EXPECT = {
  people: { on: ["population", "extent"], rp: null, fig: ["people", int(META.story.people.by_period[String(LAYERS.default_period)].total)] },
  crop: { on: ["extent", "crop-cells"], rp: META.story.cropland.period, fig: ["crop", int(META.story.cropland.total_ha)] },
  places: { on: ["population", "extent", "ring-place"], rp: META.story.hotspots.parameters.period, fig: ["hot-1", int(META.story.hotspots.places[0].people)] },
  check: { on: ["satellite", "chokwe-box"], rp: META.satellite.period, fig: ["csi", META.satellite.scores.csi.toFixed(2)] },
  method: { on: ["depth-country"], rp: null, fig: ["built", null] },
};
const names = JSON.parse(await ev(`JSON.stringify(${X}.sections.map((s) => s.id))`));
for (const [sec, e] of Object.entries(EXPECT)) {
  await ev(`document.querySelector('#strip button[data-i="${names.indexOf(sec)}"]').click()`); await sleep(1800);
  check(`${sec}: opens from the strip and sets the address`, (await ev("document.body.dataset.section")) === sec && (await ev("location.hash")) === `#${sec}`);
  const v = await visibleIds();
  check(`${sec}: sets its layers`, e.on.every((x) => v.includes(x)), v);
  if (e.rp != null) check(`${sec}: sets the period`, (await ev(`${X}.state.rp`)) === e.rp, await ev(`${X}.state.rp`));
  if (e.fig[1] != null) check(`${sec}: the figure equals meta.json`, (await fig(e.fig[0])) === e.fig[1], await fig(e.fig[0]));
  check(`${sec}: the key is shown`, (await ev("document.querySelectorAll('.ex-sec .key li').length")) >= 1);
  await shot(`explorer-${sec}-1440`);
  // the end of the section, every detail open: nothing clipped or overlapping
  await ev("(() => { for (const d of document.querySelectorAll('.ex-sec details')) d.open = true; document.getElementById('panel').scrollTop = 1e6; })()"); await sleep(300);
  check(`${sec}: the panel does not scroll sideways`, (await ev("(() => { const p = document.getElementById('panel'); return p.scrollWidth - p.clientWidth; })()")) <= 0);
  await shot(`explorer-${sec}-end-1440`);
  await ev("(() => { for (const d of document.querySelectorAll('.ex-sec details')) d.open = false; document.getElementById('panel').scrollTop = 0; })()");
  if (sec === "people") {
    await ev(`document.querySelector('[data-act=province][data-name="${META.story.provinces.ranked[0].name}"]').click()`); await sleep(500);
    check("people: a province bar outlines the province", (await visibleIds()).includes("province-pick") && (await ev("document.querySelector('[data-act=province][aria-pressed=true]').dataset.name")) === META.story.provinces.ranked[0].name);
    const items = META.exposure.items.filter((x) => x.values);
    const tilesText = await ev("document.querySelector('.ex-sec .tiles').textContent");
    check("people: the exposure items for the period are printed", items.every((x) => tilesText.includes(int(x.values[String(LAYERS.default_period)]))), tilesText);
    check("people: the province table sums to the national figure line", (await ev("document.querySelector('[data-k=people-provinces]').textContent")).includes(int(META.story.provinces.national)));
  }
  if (sec === "crop" && META.story.rice_screen.check) check("crop: the FAO rice check is printed", (await fig("fao")) === int(META.story.rice_screen.check.fao_rice_ha), await fig("fao"));
  if (sec === "crop") {
    await ev("document.querySelector('[data-act=view][data-view=rice]').click()"); await sleep(500);
    check("crop: the Rice screen view switches the layers", (await visibleIds()).includes("rice-screen-country") && !(await visibleIds()).includes("crop-cells"), await visibleIds());
  }
  if (sec === "places") {
    await ev("document.querySelector('[data-act=hot][data-hot=\"2\"]').click()"); await sleep(1800);
    const v2 = await visibleIds();
    check("places: picking a place shows its 90 m close-up", v2.includes("hotspot-2") && v2.includes("hotspot-2-frame"), v2);
    if (mapOk) { const c = JSON.parse(await ev(`JSON.stringify(${X}.map().getCenter())`)), w = META.story.hotspots.places[1].window; check("places: the map flies there", c.lng > w[0] && c.lng < w[2] && c.lat > w[1] && c.lat < w[3], c); }
    await shot("explorer-places-picked-1440");
  }
  if (sec === "check") {
    const t = await ev("document.querySelector('.ex-sec .tiles').textContent");
    const iv = META.satellite.intervals.csi;
    check("check: the agreement range is printed", t.includes(`${iv.low.toFixed(2)}–${iv.high.toFixed(2)}`), t);
  }
  if (sec === "method") {
    check("method: the crc-sdk call is printed", (await ev("document.querySelector('pre.code').textContent")) === META.crc.call);
    check("method: every limitation is printed", (await ev("document.querySelectorAll('[data-fig=limits] li').length")) === META.limitations.length);
    check("method: every source is listed with its licence", (await ev("document.querySelectorAll('.ex-sources > li').length")) === LAYERS.sources.length && (await ev("document.querySelector('.ex-sources').textContent")).includes(LAYERS.sources[0].licence));
    check("method: a How computed link leads to the M1 report", await ev(`[...document.querySelectorAll('a')].some((a) => a.href === ${JSON.stringify(META.how_computed)})`));
  }
}

// layers combine freely from the layer control
await ev(`document.querySelector('#strip button[data-i="0"]').click()`); await sleep(1200);
await ev("document.querySelector('#lb-list input[data-key=population]').click()"); await sleep(300);
check("the layer control adds a layer to the section's", (await visibleIds()).includes("population") && (await visibleIds()).includes("depth-country"), await visibleIds());
await ev("document.querySelector('#lb-list input[data-key=depth]').click()"); await sleep(300);
check("... and removes one", !(await visibleIds()).includes("depth-country"), await visibleIds());
check("the right key goes to the next section", (await ev("(() => { dispatchEvent(new KeyboardEvent('keydown', { key: 'ArrowRight' })); return document.body.dataset.section; })()")) === names[1]);

check("no lab person named", !(await ev("/Yuri|Shlyakht/.test(document.body.innerText)")));

await size(390, 800); await open();
const overflow = await ev("document.documentElement.scrollWidth - document.documentElement.clientWidth");
check("no sideways scroll of the page at 390 px", overflow <= 0, overflow);
check("at 390 px the headline is on screen", await ev("(() => { const r = document.querySelector('.ex-sec h2').getBoundingClientRect(); return r.top >= 0 && r.top < innerHeight; })()"));
await shot("explorer-flood-390");
await ev("document.getElementById('layerbox').open = true"); await sleep(300);
check("at 390 px the layer control opens inside the screen", await ev("(() => { const r = document.getElementById('layerbox').getBoundingClientRect(); return r.left >= 0 && r.right <= innerWidth; })()"));
await shot("explorer-layers-390");
await ev("document.getElementById('layerbox').open = false");
await open(`${URL}#people`);
check("at 390 px a section opens from the address", (await ev("document.body.dataset.section")) === "people");
check("no sideways scroll at 390 px on People", (await ev("document.documentElement.scrollWidth - document.documentElement.clientWidth")) <= 0);
await shot("explorer-people-390");
await open(`${URL}#method`);
await shot("explorer-method-390");
check("no console messages or script errors", messages.length === 0, messages);
ws.close(); chrome.kill();
if (failures.length) { console.error(`${failures.length} check(s) failed`); process.exit(1); }
