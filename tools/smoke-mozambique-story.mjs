// Headless check of the Mozambique river flood story (Chrome DevTools protocol, no npm dependencies). The same harness
// as tools/smoke-mozambique.mjs; for the story as chapters stepped through sideways over one full-screen map (20 Dec 2026).
//   python3 -m http.server 8000 --bind 127.0.0.1 --directory site   (or just serve, in another shell)
//   node tools/smoke-mozambique-story.mjs <out dir> [url]
// Exits 1 on a failed check, a console message or a script error; writes screenshots to <out dir>.
// The map library and the background map come from the network; without them the page must still work.
// The chapter "The coast" (20 Dec 2026) is checked against site/mozambique/coastal/coastal.json, and the page is opened once
// more with that file blocked: the chapter must go and the rest must work.
import { spawn } from "node:child_process";
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";

const CHROME = process.env.CHROME || "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const [S, URL = "http://127.0.0.1:8000/mozambique/story/"] = process.argv.slice(2);
const port = Number(process.env.CDP_PORT) || 9348; mkdirSync(S, { recursive: true });
const chrome = spawn(CHROME, ["--headless=new", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--no-sandbox", `--remote-debugging-port=${port}`, `--user-data-dir=${S}/cdp-profile-mozambique-story`, "about:blank"], { stdio: "ignore" });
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
const per = (rp) => META.computed.periods[String(rp)];
const LEDGER = new Map(JSON.parse(readFileSync(new globalThis.URL("../site/mozambique/story/sources.json", import.meta.url))).map((e) => [e.id, e]));
const TEXT = readFileSync(new globalThis.URL("../site/mozambique/story/story-text.html", import.meta.url), "utf8");
const landOf = (rp) => per(rp).land_km2 ?? per(rp).area_km2;
const CRC = "https://github.com/RiskThinking/crc-sdk";
const RPS = LAYERS.periods, DEF = LAYERS.default_period, MAX = RPS[RPS.length - 1];

const ST = META.story;
const geo = (f) => JSON.parse(readFileSync(new globalThis.URL(`../site/mozambique/data/${f}`, import.meta.url)));
const sum = (fc, k) => fc.features.reduce((a, f) => a + f.properties[k], 0);
const record = (id) => META.exposure.items.find((x) => x.id === id).values;

// 0. the files against meta.json and the M2 record (no browser needed); each square is rounded to a whole person or
// hectare, so drawn + left out may differ from the total by half a unit per square
for (const rp of RPS) {
  const p = ST.people.by_period[String(rp)], fc = geo(p.file);
  check(`circles once in ${rp} years: drawn ${p.shown} + left out ${p.dropped} = ${p.total} = M2 record`,
    Math.abs(sum(fc, "people") - p.shown) <= 1 && Math.abs(p.shown + p.dropped - p.total) <= 0.5 * (p.cells + p.dropped_cells) && p.total === p.record && p.record === record("people")[String(rp)] && fc.features.length === p.cells,
    [sum(fc, "people"), p.shown, p.dropped, p.total, record("people")[String(rp)]]);
}
{ const c = ST.cropland, fc = geo(c.file);
  check(`crop squares: drawn ${c.shown_ha} ha + left out ${c.dropped_ha} = ${c.total_ha} = M2 record`,
    Math.abs(sum(fc, "ha") - c.shown_ha) <= 1 && Math.abs(c.shown_ha + c.dropped_ha - c.total_ha) <= 0.5 * (c.cells + c.dropped_cells) && c.total_ha === record("cropland")[String(c.period)],
    [sum(fc, "ha"), c.shown_ha, c.dropped_ha, c.total_ha]); }
{ const fc = geo(ST.people.by_period[String(ST.hotspots.parameters.period)].file), byId = new Map(fc.features.map((f) => [f.properties.id, f.properties.people]));
  const pl = ST.hotspots.places;
  check(`${pl.length} hot spots, each equal to its circle in the ${ST.hotspots.parameters.period}-year file`,
    pl.length === ST.hotspots.parameters.count && pl.every((p) => byId.get(`r${p.cell.row}c${p.cell.col}`) === p.people), pl.map((p) => [p.name, p.people, byId.get(`r${p.cell.row}c${p.cell.col}`)]));
  check("the first hot spot is the largest circle", fc.features[0].properties.people === pl[0].people); }
// the words (story-text.html): every data-src id is an entry checked "S"; no entry used is a lead or contradicted
{
  const used = [...new Set([...TEXT.matchAll(/data-src="([^"]+)"/g)].flatMap((m) => m[1].split(/\s+/)))];
  const bad = used.filter((i) => LEDGER.get(i)?.checked !== "S");
  check(`story-text.html: all ${used.length} data-src ids are sources.json entries checked "S"`, used.length > 0 && bad.length === 0, bad.map((i) => [i, LEDGER.get(i)?.checked ?? "missing"]));
}
check(`the province table adds up to the national figure (${ST.provinces.variant})`, Math.abs(ST.provinces.ranked.reduce((a, r) => a + r.people, 0) - ST.provinces.province_sum) <= 1);
check("the story is the spurious_masked variant, clipped to the country", ST.variant === "spurious_masked" && META.exposure.variant === "spurious_masked" && !!ST.clipped_to);

await size(1440, 900); await open();
const story = (js) => ev(`window.__mozambiqueStory.${js}`);
const settle = () => sleep(1700);
// 1. loaded, header
check("story loaded", (await ev("document.body.dataset.ready")) === "1", await ev("document.body.dataset.error"));
check("the shared header marks Mozambique river flood and Story, and offers the Explorer and the Report", (await ev("document.querySelector('.proj[aria-current]').textContent")) === "Mozambique river flood" && (await ev("document.querySelector('.pages a[aria-current]').textContent")) === "Story"
  && JSON.stringify(JSON.parse(await ev("JSON.stringify([...document.querySelectorAll('.pages a')].map((a) => a.textContent))"))) === JSON.stringify(["Story", "Explorer", "Report", "Future climate (trial)"]));
check("the page does not scroll: one screen", (await ev("document.documentElement.scrollHeight - innerHeight")) <= 0 && (await ev("document.documentElement.scrollWidth - innerWidth")) <= 0);
// 2. figures and the cover
const empty = await ev("[...document.querySelectorAll('[data-n], [data-v]')].filter((e) => !e.textContent.trim()).length");
check("every [data-n] and [data-v] figure is filled", empty === 0 && (await ev("document.querySelectorAll('[data-n]').length")) > 0, empty);
const heroWant = ST.people.by_period[String(DEF)].total.toLocaleString("en-GB");
const heroGot = await ev(`document.querySelector('.hero-figure [data-n="people:${DEF}"]').textContent`);
check("the cover's figure is the people on flooded land at the default period", heroGot === heroWant, [heroGot, heroWant]);
check("the disclaimer is printed", (await ev("document.getElementById('disclaimer').textContent")) === META.disclaimer);
check("the story opens on the cover, with no way back and a way forward", (await ev("document.body.dataset.chapter")) === "start" && (await ev("document.getElementById('prev').disabled")) && !(await ev("document.getElementById('next').disabled")));
await shot("story-cover-1440");
// 3. chapters: the strip, the arrows, the keys, the address
const CH = JSON.parse(await ev("JSON.stringify(window.__mozambiqueStory.chapters.map((c) => ({ id: c.dataset.chapter, title: c.dataset.title, items: [...c.querySelectorAll(':scope > .item')].map((i) => ({ id: i.id, ...i.dataset, head: !!i.querySelector('.head'), more: !!i.querySelector(':scope > .more') })) })))"));
check("11 screens: the cover and chapters 1 to 10, with no chapter on the observed floods (the check chapter shows them)", CH.length === 11 && CH[0].id === "start" && !CH.some((c) => c.id === "observed"), CH.map((c) => c.id));
const COAST_I = CH.findIndex((c) => c.id === "coast");
check("the chapter The coast comes after The fields and before The check", COAST_I > 0 && CH[COAST_I - 1].id === "fields" && CH[COAST_I + 1].id === "check" && CH[COAST_I].title === "The coast", CH.map((c) => c.id));
check("the chapter strip names every chapter", JSON.stringify(JSON.parse(await ev("JSON.stringify([...document.querySelectorAll('#strip .name')].map((b) => b.textContent))"))) === JSON.stringify(CH.map((c) => c.title)));
check("no chapter shows more than five headlines", CH.every((c) => c.items.length <= 5), CH.map((c) => c.items.length));
await ev("document.getElementById('next').click()"); await sleep(300);
check("the next arrow steps to chapter 1 and writes its address", (await ev("document.body.dataset.chapter")) === CH[1].id && (await ev("location.hash")) === `#${CH[1].id}`);
const key = async (k) => { await send("Input.dispatchKeyEvent", { type: "keyDown", key: k, code: k }); await send("Input.dispatchKeyEvent", { type: "keyUp", key: k, code: k }); await sleep(300); };
await key("ArrowRight");
check("the right key steps a chapter on", (await ev("document.body.dataset.chapter")) === CH[2].id);
await key("ArrowLeft"); await key("ArrowLeft");
check("the left key steps back, to the cover", (await ev("document.body.dataset.chapter")) === "start");
await ev(`document.querySelector('#strip button[data-i="4"]').click()`); await sleep(300);
check("the strip jumps to a chapter and marks it", (await ev("document.body.dataset.chapter")) === CH[4].id && (await ev("document.querySelector('#strip [aria-current=step] .name').textContent")) === CH[4].title);
check("the cards sit beside the map, not over it", await ev("(() => { const p = document.getElementById('panel').getBoundingClientRect(), m = document.getElementById('map').getBoundingClientRect(); return p.right <= m.left + 1 && m.width > innerWidth * 0.55; })()"));
check("only one chapter is shown at a time", (await ev("window.__mozambiqueStory.chapters.filter((c) => !c.hidden).length")) === 1);
// 4. every headline: only headlines show until one is picked; its layers, place and period; "…" opens its text
check("seven return-period bars of people", (await ev("document.querySelectorAll('#bars button').length")) === RPS.length && RPS.length === 7);
const WANT = { project: ["ring-chokwe", "ring-chokwe-label"], "project-extent": ["extent", "ring-chokwe", "ring-chokwe-label"],
  places: ["population", "extent", "ring-place", "ring-place-label"], observed: ["observed-2026", "coverage-2026"], population: ["population"], depth: ["depth-country", "water-country"], people: ["population", "extent"],
  provinces: ["provinces-fill"], crop: ["extent", "crop-cells"], screen: ["extent", "rice-screen-country"], "screen-chokwe": ["rice-screen-chokwe", "chokwe-box"],
  "screen-observed": ["rice-screen-chokwe", "observed-2026", "coverage-2026"], satellite: ["satellite", "water-chokwe", "chokwe-box"],
  sea: ["sea-country", "sea-country-dots"], "sea-river": ["extent", "sea-country", "sea-country-dots"], "sea-beira": ["sea-beira-aqueduct", "beira-box"], "sea-beira-deltares": ["sea-beira-deltares90", "beira-box"] };
const mapOk = await ev("!!window.__mozambiqueStory.map() && !!window.__mozambiqueStory.map().getLayer('extent')");
check("the map drew the story layers", mapOk);
if (mapOk) check("the circles of people are gone from the map", !(await ev("!!window.__mozambiqueStory.map().getLayer('people-cells')")) && !(await ev("!!document.querySelector('.sw.circle')")));
if (mapOk) check("the map can be zoomed with the wheel and dragged, and does not rotate", await ev("(() => { const m = window.__mozambiqueStory.map(); return m.scrollZoom.isEnabled() && m.dragPan.isEnabled() && !m.dragRotate.isEnabled(); })()"));
const SHOTS = { "beat-0": "project", "beat-0b": "hazard", "beat-2": "people", "beat-3": "flood", "beat-4": "exposed", "beat-4b": "provinces", "beat-5-short": "places", "beat-5": "place1",
  "beat-5-chokwe": "chokwe", "beat-6": "fields", "beat-6-screen": "screen", "beat-6-observed": "fields-observed", "beat-7": "check", "beat-8": "limits", "beat-9": "built",
  "coast-1": "coast-1", "coast-2": "coast-2", "coast-3": "coast-3", "coast-4": "coast-4", "coast-5": "coast-5" };
for (let c = 1; c < CH.length; c++) {
  await story(`go(${c})`); await sleep(200);
  const shown = JSON.parse(await ev(`JSON.stringify([...window.__mozambiqueStory.chapters[${c}].querySelectorAll(':scope > .item')].map((i) => [...i.children].filter((x) => x.offsetParent && !x.matches('h2')).length))`));
  check(`chapter ${c} (${CH[c].title}): the first headline is picked, the others show their headline only, nothing is open`, shown.slice(1).every((n) => n === 0) && (await ev(`window.__mozambiqueStory.chapters[${c}].querySelectorAll('.is-open').length`)) === 0
    && (await ev(`window.__mozambiqueStory.chapters[${c}].querySelector('.item').classList.contains('is-active')`)), shown);
  for (const [k, it] of CH[c].items.entries()) {
    if (k) { await ev(`document.querySelector('#${it.id} .head').click()`); }
    await settle();
    const want = it.layer === "hotspot" ? (it.hot === "chokwe" ? ["depth-frame", "water-frame", "hotspot-chokwe", "chokwe-box"] : [`hotspot-${it.hot}-frame`, `hotspot-${it.hot}`]) : WANT[it.layer];
    const st = JSON.parse(await ev("JSON.stringify((({ layer, place, rp, visible }) => ({ layer, place, rp, visible }))(window.__mozambiqueStory.state))"));
    const rp = { min: RPS[0], default: DEF, max: MAX, sat: META.satellite ? META.satellite.period : DEF, coastcmp: 100 }[it.rp] ?? Number(it.rp);
    check(`${it.id} (${it.layer}, ${it.place}, ${rp} years): the story shows ${want.join(" + ")}`, st.layer === it.layer && st.place === it.place && st.rp === rp && JSON.stringify(st.visible) === JSON.stringify(want), st);
    if (mapOk) {
      const vis = JSON.parse(await ev(`JSON.stringify((() => { const m = window.__mozambiqueStory.map(); return window.__mozambiqueStory.managed().filter((id) => m.getLayer(id) && m.getLayoutProperty(id, 'visibility') === 'visible'); })())`));
      const extra = vis.filter((v) => !want.includes(v) && v !== "province-pick"), missing = want.filter((w) => !vis.includes(w));
      check(`${it.id}: after the fade the map shows exactly those layers`, extra.length === 0 && missing.length === 0, { extra, missing });
    }
    if (it.more) {
      // a headline picked by a click opens; the first of a chapter opens with its "…" button
      if (!k) await ev(`document.querySelector('#${it.id} .dots').click()`);
      await sleep(150);
      const fits = JSON.parse(await ev(`JSON.stringify((() => { const i = document.getElementById('${it.id}'), p = document.getElementById('panel').getBoundingClientRect(); return [i.classList.contains('is-open'), !i.querySelector(':scope > .more').hidden, i.querySelector('.dots').getAttribute('aria-expanded'), p.bottom <= innerHeight, p.right <= innerWidth]; })())`));
      check(`${it.id}: its text opens, inside a panel that stays on the screen`, fits[0] && fits[1] && fits[2] === "true" && fits[3] && fits[4], fits);
      if (SHOTS[it.id]) await shot(`story-${SHOTS[it.id]}-1440`);
    }
    if (it.id === "beat-4b") {
      const names = JSON.parse(await ev("JSON.stringify([...document.querySelectorAll('#province-bars button')].map((b) => b.dataset.name))"));
      check("one bar per province, largest first, as in meta.json", JSON.stringify(names) === JSON.stringify(ST.provinces.ranked.map((r) => r.name)), names);
    }
    if (it.id === "beat-5-short") {
      const items = JSON.parse(await ev("JSON.stringify([...document.querySelectorAll('#beat-5-short .place-list li')].map((li) => li.textContent))"));
      check("places: the list names each place with its people from meta.json", items.length === ST.hotspots.places.length && ST.hotspots.places.every((p, k) => items[k].includes(p.name) && items[k].includes(p.people.toLocaleString("en-GB"))), items);
    }
    if (it.hot && it.hot !== "chokwe") { const p = ST.hotspots.places[Number(it.hot) - 1];
      check(`place ${it.hot}: the headline names ${p.name} and its people from meta.json`, (await ev(`document.querySelector('#${it.id} .hot-title').textContent`)).includes(p.district) && (await ev(`document.querySelector('#${it.id} .hot-title').textContent`)).includes(p.people.toLocaleString("en-GB"))); }
    if (it.id === "beat-7" && META.satellite) check("the check states the M3 score from meta.json", (await ev("document.getElementById('sat-text').textContent")).includes(META.satellite.scores.csi.toFixed(2)));
  }
  const one = await ev(`window.__mozambiqueStory.chapters[${c}].querySelectorAll('.is-open').length`);
  check(`chapter ${c}: at most one headline is open at a time`, one <= 1, one);
}
// 4b. the chapter "The coast": every figure equals coastal.json; the images load; the legend colours are the tokens
{
  const COASTAL = JSON.parse(readFileSync(new globalThis.URL("../site/mozambique/coastal/coastal.json", import.meta.url)));
  const km = (v) => Math.round(v).toLocaleString("en-GB"), n = (v) => Number(v).toLocaleString("en-GB");
  await story(`go(${COAST_I})`); await sleep(300);
  for (const id of ["coast-2", "coast-3", "coast-4", "coast-5", "coast-1"]) { await ev(`document.querySelector('#${id} .head') ? document.querySelector('#${id} .head').click() : 0`); }
  for (const id of ["coast-1", "coast-2", "coast-3", "coast-4", "coast-5"]) await ev(`(() => { const m = document.querySelector('#${id} > .more'); if (m) m.hidden = false; })()`);
  const text = (id) => ev(`document.getElementById('${id}').textContent.replace(/\\s+/g, ' ')`);
  const RP = COASTAL.return_periods.includes(DEF) ? DEF : COASTAL.beira.return_period, NAT = COASTAL.national.find((r) => r.return_period === RP);
  const t1 = await text("coast-1");
  check(`coast 1: land, people, buildings and cropland once in ${RP} years equal coastal.json`, [km(NAT.area_km2), n(NAT.people), n(NAT.buildings), n(NAT.cropland_ha)].every((v) => t1.includes(v)) && t1.includes(`once in ${RP} years`), t1.slice(0, 400));
  const rows = JSON.parse(await ev("JSON.stringify([...document.querySelectorAll('#coast-periods-table tbody tr')].map((r) => [...r.cells].map((c) => c.textContent)))"));
  check("coast 1: the table has all nine return periods, equal to coastal.json", JSON.stringify(rows) === JSON.stringify(COASTAL.national.map((r) => [String(r.return_period), km(r.area_km2), n(r.people), n(r.buildings), n(r.cropland_ha)])), rows);
  const lead = [...COASTAL.provinces].sort((a, b) => b.by_period[String(RP)].area_km2 - a.by_period[String(RP)].area_km2).slice(0, 4).map((p) => p.province);
  const prov = JSON.parse(await ev("JSON.stringify([...document.querySelectorAll('#coast-prov-table tbody th')].map((c) => c.textContent))"));
  check("coast 1: the four leading provinces by sea-flooded land", JSON.stringify(prov) === JSON.stringify(lead), prov);
  check("coast 1: every how-computed line", (await ev("document.querySelectorAll('#coast-how li').length")) === COASTAL.how_computed.length);
  const SR = COASTAL.sea_vs_river_rp100.national, t2 = await text("coast-2");
  const share = `${Math.round((100 * SR.both.area_km2) / (SR.both.area_km2 + SR.sea_only.area_km2))}%`;
  check(`coast 2: sea only, both and river only at 100 years equal coastal.json, and the share in both (${share}) is computed`, [km(SR.both.area_km2), km(SR.sea_only.area_km2), km(SR.river_only.area_km2), n(SR.both.people), n(SR.sea_only.people), share].every((v) => t2.includes(v)), t2.slice(0, 400));
  const B = Object.fromEntries(COASTAL.beira.maps.map((m) => [m.id, m])), csi = (a, b) => COASTAL.beira.csi.find((x) => x.pair[0] === a && x.pair[1] === b).csi.toFixed(2);
  const t3 = await text("coast-3"), t4 = await text("coast-4");
  check("coast 3: wet land in the Beira box on Aqueduct's map equals coastal.json", t3.includes(km(B.aqueduct_1km.wet_land_km2)) && t3.includes(B.aqueduct_1km.depth_m.median.toFixed(2)), t3.slice(0, 300));
  const r = B.deltares_90m.wet_land_km2 / B.aqueduct_1km.wet_land_km2, words = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"];
  check(`coast 4: both areas, the agreement, the share over 5 m and the ratio (${r.toFixed(2)}, said in words) from coastal.json`,
    [km(B.deltares_90m.wet_land_km2), km(B.aqueduct_1km.wet_land_km2), csi("aqueduct_1km", "deltares_90m"), `${(100 * B.deltares_90m.share_over_5m).toFixed(1)}%`, km(B.deltares_1km.wet_land_km2), csi("aqueduct_1km", "deltares_1km"), csi("deltares_1km", "deltares_90m")].every((v) => t4.includes(v))
    && (r < 3 || r > 10.5 || t4.includes(`about ${words[Math.round(r)]} times as much`)), t4.slice(0, 500));
  const WL = COASTAL.water_level_check;
  check("coast 4: the water-level note, with the two marks stated as levels", t4.includes(WL.note) && t4.includes(`${WL.idai_marks_m_amsl.estuary.toFixed(1)} m`) && t4.includes(`${WL.idai_marks_m_amsl.open_coast.toFixed(1)} m`) && t4.includes("levels"));
  check("coast 5: every limit from coastal.json", JSON.stringify(JSON.parse(await ev("JSON.stringify([...document.querySelectorAll('#coast-limits li')].map((l) => l.textContent))"))) === JSON.stringify(COASTAL.limits));
  check("coast: the depth classes are marked as placeholders", (await ev("document.querySelectorAll('#coast1-key .p, #coast4-key .p').length")) >= 2);
  const sws = JSON.parse(await ev("JSON.stringify([...document.querySelectorAll('#coast4-key .sw')].map((e) => getComputedStyle(e).backgroundColor))"));
  const tokens = JSON.parse(await ev(`JSON.stringify(${JSON.stringify(COASTAL.legend.classes.map((c) => c.token))}.map((t) => { const e = document.createElement('i'); e.style.background = 'var(' + t + ')'; document.body.append(e); const c = getComputedStyle(e).backgroundColor; e.remove(); return c; }))`));
  check("coast: the Beira key's colours are the five --sea tokens, in order", JSON.stringify(sws.slice(0, tokens.length)) === JSON.stringify(tokens), [sws, tokens]);
  const imgs = JSON.parse(await ev(`(async () => { const out = []; for (const f of ${JSON.stringify(COASTAL.images.map((i) => i.file))}) { const im = new Image(); im.src = '../coastal/' + f; try { await im.decode(); } catch { out.push([f, 'no load']); continue; }
    const c = document.createElement('canvas'); c.width = im.width; c.height = im.height; const g = c.getContext('2d'); g.drawImage(im, 0, 0); const d = g.getImageData(0, 0, c.width, c.height).data, seen = new Set();
    for (let i = 0; i < d.length; i += 4) if (d[i + 3]) seen.add('rgb(' + d[i] + ', ' + d[i + 1] + ', ' + d[i + 2] + ')'); out.push([f, [...seen]]); } return JSON.stringify(out); })()`));
  const bad = imgs.filter(([, cs]) => !Array.isArray(cs) || !cs.length || cs.some((c) => !tokens.includes(c)));
  check(`coast: all ${COASTAL.images.length} images load, and every colour in them is a --sea token`, imgs.length === COASTAL.images.length && bad.length === 0, bad);
  if (mapOk) {
    await ev("document.querySelector('#coast-1 .head').click()"); await settle();
    check("coast 1: the country sea map is drawn as dots at the whole-country view", (await ev("window.__mozambiqueStory.map().getZoom()")) < 8 && (await ev("window.__mozambiqueStory.map().querySourceFeatures('sea-country-dots').length")) > 0);
  }
  // the arrows reach it: from The fields the next arrow, and back with the left key
  await story(`go(${COAST_I - 1})`); await sleep(200); await ev("document.getElementById('next').click()"); await sleep(300);
  check("the next arrow steps from The fields to The coast, and writes #coast", (await ev("document.body.dataset.chapter")) === "coast" && (await ev("location.hash")) === "#coast");
  await key("ArrowRight"); check("the right key steps from The coast to The check", (await ev("document.body.dataset.chapter")) === "check");
  await key("ArrowLeft"); check("the left key steps back to The coast", (await ev("document.body.dataset.chapter")) === "coast");
}
// 5. the people bars change the flood drawn; the map can be reset after the reader moves it
await story(`go(${CH.findIndex((c) => c.id === "exposed")})`); await ev("document.querySelector('#beat-4 .dots').click()"); await sleep(200);
await ev(`document.querySelector('#bars button[data-rp="${MAX}"]').click()`); await settle();
check(`a bar picks its flood: the story is at once in ${MAX} years, and the map draws that extent`, (await story("state.rp")) === MAX && (!mapOk || (await ev("window.__mozambiqueStory.map().getSource('extent').url || window.__mozambiqueStory.map().getStyle().sources.extent.url")).includes(`rp${MAX}`)));
const table = JSON.parse(await ev("JSON.stringify([...document.querySelectorAll('#bars-table tbody tr')].map((r) => [r.cells[0].textContent, r.cells[1].textContent]))"));
check("Read the chart values: people per return period from meta.json", JSON.stringify(table) === JSON.stringify(RPS.map((rp) => [String(rp), ST.people.by_period[String(rp)].total.toLocaleString("en-GB")])), table);
check("the shown event is one of three, the others named", (await ev("document.querySelectorAll('#event-tabs .chip').length")) === ST.events_summary.count);
const caps = JSON.parse(await ev("JSON.stringify([...document.querySelectorAll('.cap')].map((c) => c.textContent))"));
check("the figure notes carry no reference list (no Source: line, no ↗ link)", caps.length >= 8 && caps.every((c) => !c.includes("Source:") && !c.includes("↗")), caps.length);
// 6. limits, the crc-sdk call, credits
check("every limitation is printed", (await ev("document.querySelectorAll('#limits li').length")) === META.limitations.length);
await story(`go(${CH.length - 1})`); await settle();
if (META.crc) check("the last chapter shows the crc-sdk call from meta.json without opening anything", (await ev("document.querySelector('#crc-code code').textContent")) === META.crc.call && (await ev("!!document.getElementById('crc-code').offsetParent")));
check("the credits name every data provider, and the story links to Climate Risk Commons", await ev(`(() => { const c = document.getElementById('credits');
  return !document.querySelector('#sources, #context-sources, #crc-links') && !!document.querySelector('.crc-close a[href="${CRC}"]')
    && ['JRC', 'Copernicus Emergency Management Service', 'GHSL', 'ESA WorldCover', 'COD-AB', 'OpenStreetMap'].every((w) => c.textContent.includes(w)); })()`));
check("the last chapter has no way forward", await ev("document.getElementById('next').disabled"));
// 7. outside context: only inside <span data-src>, each id a sources.json entry checked "S"
{
  const outside = await ev(`(() => { const c = document.body.cloneNode(true); for (const e of c.querySelectorAll('[data-src], script')) e.remove(); return c.textContent; })()`);
  check("no stand-in, and outside-context words only inside data-src spans", !outside.includes("[Context") && (await ev("document.querySelectorAll('.standin').length")) === 0 && !/cassava|staple|IRRI|INE\b|UNICEF|Massingir|Macia/.test(outside));
  const ids = JSON.parse(await ev("JSON.stringify([...new Set([...document.querySelectorAll('[data-src]')].flatMap((e) => e.dataset.src.split(/\\s+/)))])"));
  check(`every data-src id on the page (${ids.length}) is checked "S" in sources.json`, ids.length > 0 && ids.every((i) => LEDGER.get(i)?.checked === "S") && (await ev("document.querySelectorAll('.src-unchecked').length")) === 0, ids);
}
// areas said by comparison: a US place from areas.json (no UK places: owner, 20 Dec 2026) (each checked "S"), the ratio computed here again
{
  const AREAS = JSON.parse(readFileSync(new globalThis.URL("../site/mozambique/story/areas.json", import.meta.url)));
  check(`areas.json: ${AREAS.length} reference areas, each with a source, a quote and checked "S", all US places`, AREAS.length >= 8 && AREAS.every((x) => x.checked === "S" && x.km2 > 0 && /^https:/.test(x.url) && x.quote && x.source && x.audience === "US"));
  const got = JSON.parse(await ev("JSON.stringify([...document.querySelectorAll('[data-area]')].map((e) => [e.dataset.area, e.textContent]))"));
  const AREA = { land: landOf(DEF), crop: ST.cropland.total_ha / 100, rice: ST.rice_screen.total_ha / 100 };
  check("every area comparison on the page is filled and names one US place", got.length >= 5 && got.every(([, t]) => /^ \(about .+\)$/.test(t) && AREAS.filter((x) => t.includes(x.name)).length === 1 && !/Wales|Norfolk|London|Scotland|England|Ireland|Wight/.test(t)), got);
  const bad = [];
  for (const [k, km2] of Object.entries(AREA)) { const t = got.find(([a]) => a.split(":")[0] === k)[1];
    for (const x of AREAS.filter((y) => t.includes(y.name))) { const r = km2 / x.km2; if (r < 0.2 || r > 30) bad.push([k, x.name, r]);
      if (t.includes(`the size of ${x.name}`) && /about the size of/.test(t.split(", or ")[0]) && t.indexOf(x.name) < (t.indexOf(", or ") < 0 ? 1e9 : t.indexOf(", or ")) && (r < 0.85 || r > 1.2)) bad.push([k, x.name, r, "not about the size"]); } }
  check("the places named are of a comparable size, by the figures in meta.json and areas.json", bad.length === 0, bad);
}
check("no lab person named", !(await ev("/Yuri|Shlyakht/.test(document.body.innerText)")));
// 8. the reader's own view: reset appears after a drag and returns to the item's view
if (mapOk) {
  await story("go(4)"); await settle();
  const z0 = await ev("window.__mozambiqueStory.map().getZoom()");
  await send("Input.dispatchMouseEvent", { type: "mouseWheel", x: 1000, y: 450, deltaX: 0, deltaY: -400 }); await sleep(1500);
  const z1 = await ev("window.__mozambiqueStory.map().getZoom()");
  check("the wheel zooms the map, and Reset the map appears", z1 > z0 + 0.2 && !(await ev("document.getElementById('reset').hidden")), [z0, z1]);
  check("the wheel does not step chapters", (await ev("document.body.dataset.chapter")) === CH[4].id);
  await ev("document.getElementById('reset').click()"); await settle();
  check("Reset the map returns to the chapter's view", Math.abs((await ev("window.__mozambiqueStory.map().getZoom()")) - z0) < 0.05 && (await ev("document.getElementById('reset').hidden")));
}
// 9. phones: no sideways scroll, the panel in the lower part of the screen and the map above it
for (const [w, h] of [[390, 844], [320, 780]]) {
  await size(w, h); await open();
  check(`no sideways scroll of the page at ${w} px`, (await ev("document.documentElement.scrollWidth - document.documentElement.clientWidth")) <= 0);
  const tall = [];
  for (let c = 0; c < CH.length; c++) { await story(`go(${c})`); await sleep(120); const r = JSON.parse(await ev("JSON.stringify((() => { const p = document.getElementById('panel').getBoundingClientRect(); return [p.height / innerHeight, p.right <= innerWidth + 0.5, p.left >= 0]; })())")); if (r[0] > 0.6 || !r[1] || !r[2]) tall.push([c, r]); }
  check(`at ${w} px the cards stay under the map, in no more than about half the screen`, tall.length === 0, tall);
  if (w === 390) { await story(`go(${CH.findIndex((c) => c.id === "exposed")})`); await sleep(2500); await shot("story-ch5-390"); }
}
// 10. reduced motion: the camera jumps and layers switch without a fade
await send("Emulation.setEmulatedMedia", { features: [{ name: "prefers-reduced-motion", value: "reduce" }] });
await size(1440, 900); await open();
if (mapOk) check("under reduced motion the layers switch without a fade", (await ev("window.__mozambiqueStory.map().getPaintProperty('population', 'raster-opacity-transition').duration")) === 0);
await send("Emulation.setEmulatedMedia", { features: [] });
// 11. a chapter can be opened by its address
await open(`${URL}#places`);
check("the address #places opens the Places chapter", (await ev("document.body.dataset.chapter")) === "places");
await open(`${URL}#coast`);
check("the address #coast opens The coast", (await ev("document.body.dataset.chapter")) === "coast");
check("no console messages or script errors", messages.length === 0, messages);
// 12. without coastal.json: the chapter goes, the rest works
await send("Network.enable"); await send("Network.setCacheDisabled", { cacheDisabled: true }); await send("Network.setBlockedURLs", { urls: ["*coastal.json"] });
await send("Page.navigate", { url: "about:blank" }); await sleep(500);
await open(`${URL}#coast`);
const CH2 = JSON.parse(await ev("JSON.stringify(window.__mozambiqueStory.chapters.map((c) => c.dataset.chapter))"));
check("coastal.json blocked: the story loads with 10 screens and no chapter The coast; #coast opens the cover", (await ev("document.body.dataset.ready")) === "1" && CH2.length === 10 && !CH2.includes("coast") && (await ev("document.body.dataset.chapter")) === "start", CH2);
check("coastal.json blocked: every figure is filled, no placeholder from the sea", (await ev("[...document.querySelectorAll('[data-n], [data-v]')].filter((e) => !e.textContent.trim()).length")) === 0 && !(await ev("document.body.textContent.includes('Sea flood')")));
const after = messages.filter((m) => !/coastal\.json|ERR_BLOCKED/.test(m));
check("coastal.json blocked: no console messages or script errors other than the blocked file", after.length === 0, after);
await send("Network.setBlockedURLs", { urls: [] });
ws.close(); chrome.kill();
if (failures.length) { console.error(`${failures.length} check(s) failed`); process.exit(1); }
