// Headless check of the Mozambique river flood story (Chrome DevTools protocol, no npm dependencies). The same harness
// as tools/smoke-mozambique.mjs; checks of docs/flood/work-items/mozambique-story-maps-design.md §7 (story v2).
//   python3 -m http.server 8000 --bind 127.0.0.1 --directory site   (or just serve, in another shell)
//   node tools/smoke-mozambique-story.mjs <out dir> [url]
// Exits 1 on a failed check, a console message or a script error; writes screenshots to <out dir>.
// The map library and the background map come from the network; without them the page must still work.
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

// scroll step i to the middle of the screen and wait for the story to follow
const toStep = async (i) => { await ev(`(() => { const el = document.querySelectorAll('.scrolly-step')[${i}]; const r = el.getBoundingClientRect(); scrollTo(0, scrollY + r.top + r.height / 2 - innerHeight / 2); })()`);
  for (let k = 0; k < 25; k++) { await sleep(120); if ((await ev("document.body.dataset.step")) === String(i)) break; } await sleep(1600); };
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
  const e26 = META.story.events.find((e) => e.id === "2026");
  check("the 2026 image date is the one the context sentences of beat 1 assume (18 Jan 2026, C3 and C4)", e26 && e26.date === "2026-01-18" && /18 Jan 2026 14:55 UTC/.test(LEDGER.get("C4").notes), e26 && e26.date);
}
check(`the province table adds up to the national figure (${ST.provinces.variant})`, Math.abs(ST.provinces.ranked.reduce((a, r) => a + r.people, 0) - ST.provinces.province_sum) <= 1);
check("the story is the spurious_masked variant, clipped to the country", ST.variant === "spurious_masked" && META.exposure.variant === "spurious_masked" && !!ST.clipped_to);

await size(1440, 900); await open();
// 1. loaded, header
check("story loaded", (await ev("document.body.dataset.ready")) === "1", await ev("document.body.dataset.error"));
check("the shared header marks Mozambique river flood and Interactive story", (await ev("document.querySelector('.proj[aria-current]').textContent")) === "Mozambique river flood" && (await ev("document.querySelector('.pages a[aria-current]').textContent")) === "Interactive story");
// 2. figures
const empty = await ev("[...document.querySelectorAll('[data-n]')].filter((e) => !e.textContent.trim()).length");
check("every [data-n] figure is filled", empty === 0 && (await ev("document.querySelectorAll('[data-n]').length")) > 0, empty);
const heroWant = ST.people.by_period[String(DEF)].total.toLocaleString("en-GB");
const heroGot = await ev(`document.querySelector('.hero-figure [data-n="people:${DEF}"]').textContent`);
check("the hero figure is the people on flooded land at the default period", heroGot === heroWant, [heroGot, heroWant]);
check("the disclaimer is printed", (await ev("document.getElementById('disclaimer').textContent")) === META.disclaimer);
const HEROES = Object.values(META.story_hero_files || {});
const heroSrc = () => ev("document.getElementById('hero-img').getAttribute('src')");
check("the title card shows a dark-palette hero image", HEROES.includes((await heroSrc()).split("/").pop()) && (await ev("document.getElementById('hero-img').naturalWidth")) > 0, await heroSrc());
await shot("story-hero-1440");
{
  const ms = await ev("window.__mozambiqueStory.heroFrameMs"), seen = new Set();
  for (let k = 0; k < 4; k++) { seen.add((await heroSrc()).split("/").pop()); await sleep(ms); }
  check("the title card plays through the return periods on its own", (await ev("window.__mozambiqueStory.hero.playing")) && seen.size >= 3, [...seen]);
  await send("Input.dispatchKeyEvent", { type: "keyDown", key: "Shift", code: "ShiftLeft" }); await send("Input.dispatchKeyEvent", { type: "keyUp", key: "Shift", code: "ShiftLeft" });
  await sleep(400); const after = await heroSrc(); await sleep(ms * 1.5);
  check("the first key press stops it for good, on the default period", !(await ev("window.__mozambiqueStory.hero.playing")) && after.endsWith(META.story_hero_files[String(DEF)]) && (await heroSrc()) === after, [after, await heroSrc()]);
}
// 3. beats: each step's layers (state and map after the fade), its place, its period
const STEPS = await ev("document.querySelectorAll('.scrolly-step').length");
check("18 scroll steps in chapters 1 to 9 (three in The project, two in Places)", STEPS === 18, STEPS);
// steps by id, so the checks below follow the order of story-text.html
const IDS = JSON.parse(await ev("JSON.stringify([...document.querySelectorAll('.scrolly-step')].map((s) => s.id))"));
const AT = (id) => IDS.indexOf(id);
check("seven return-period bars of people", (await ev("document.querySelectorAll('#bars button').length")) === RPS.length && RPS.length === 7);
const WANT = { project: ["ring-chokwe", "ring-chokwe-label"], "project-extent": ["extent", "ring-chokwe", "ring-chokwe-label"],
  places: ["extent", "people-cells", "ring-place", "ring-place-label"], observed: ["observed-2026", "coverage-2026"], population: ["population"], depth: ["depth-country", "water-country"], people: ["extent", "people-cells"],
  provinces: ["provinces-fill"], crop: ["extent", "crop-cells"], screen: ["extent", "rice-screen-country"], "screen-chokwe": ["rice-screen-chokwe", "chokwe-box"],
  "screen-observed": ["rice-screen-chokwe", "observed-2026", "coverage-2026"], satellite: ["satellite", "water-chokwe", "chokwe-box"] };
const mapOk = await ev("!!window.__mozambiqueStory.map() && !!window.__mozambiqueStory.map().getLayer('people-cells')");
check("the map drew the story layers", mapOk);
const order = []; const shots = Object.fromEntries([["beat-0", "ch1-project"], ["beat-0b", "ch1-hazard"], ["beat-0c", "ch1-sea"], ["beat-1", "ch2"], ["beat-2", "ch3"], ["beat-3", "ch4"], ["beat-4", "ch5"],
  ["beat-4-bars", "ch5-bars"], ["beat-4b", "ch5-provinces"], ["beat-5-short", "ch6-places"], ["beat-5-chokwe", "ch6-chokwe"], ["beat-6", "ch7"], ["beat-6-screen", "ch7-screen"],
  ["beat-6-observed", "ch7-observed"], ["beat-7", "ch8"], ["beat-7-scores", "ch8-scores"]].map(([id, n]) => [AT(id), n]));
for (let i = 0; i < STEPS; i++) {
  await toStep(i);
  order.push(await ev("document.body.dataset.step"));
  const [layer, place, rpKey, hot] = JSON.parse(await ev(`JSON.stringify((({ layer, place, rp, hot }) => [layer, place, rp, hot])(document.querySelectorAll('.scrolly-step')[${i}].dataset))`));
  const want = layer === "hotspot" ? (hot === "chokwe" ? ["depth-frame", "water-frame", "hotspot-chokwe", "chokwe-box"] : [`hotspot-${hot}-frame`, `hotspot-${hot}`]) : WANT[layer];
  const st = JSON.parse(await ev("JSON.stringify(window.__mozambiqueStory.state)"));
  const rp = { min: RPS[0], default: DEF, max: MAX, sat: META.satellite ? META.satellite.period : DEF }[rpKey] ?? Number(rpKey);
  check(`step ${i} (${layer}, ${place}, ${rp} years): the story shows ${want.join(" + ")}`, st.layer === layer && st.place === place && st.rp === rp && JSON.stringify(st.visible) === JSON.stringify(want), st);
  if (mapOk) {
    const vis = JSON.parse(await ev(`JSON.stringify((() => { const m = window.__mozambiqueStory.map(); return window.__mozambiqueStory.managed().filter((id) => m.getLayer(id) && m.getLayoutProperty(id, 'visibility') === 'visible'); })())`));
    const extra = vis.filter((v) => !want.includes(v) && v !== "province-pick"), missing = want.filter((w) => !vis.includes(w));
    check(`step ${i}: after the fade the map shows exactly those layers`, extra.length === 0 && missing.length === 0, { extra, missing });
  }
  if (shots[i]) await shot(`story-${shots[i]}-1440`);
  if (i === AT("beat-4b")) {
    const names = JSON.parse(await ev("JSON.stringify([...document.querySelectorAll('#province-bars button')].map((b) => b.dataset.name))"));
    check("one bar per province, largest first, as in meta.json", JSON.stringify(names) === JSON.stringify(ST.provinces.ranked.map((r) => r.name)), names);
  }
  if (i === AT("beat-5-short")) {
    check("places: the step comes right before Chókwè", IDS[i + 1] === "beat-5-chokwe", IDS[i + 1]);
    const items = JSON.parse(await ev("JSON.stringify([...document.querySelectorAll('#beat-5-short .place-list li')].map((li) => li.textContent))"));
    check("places: the list names each place with its people from meta.json", items.length === ST.hotspots.places.length && ST.hotspots.places.every((p, k) => items[k].includes(p.name) && items[k].includes(p.people.toLocaleString("en-GB"))), items);
  }
  if (i === AT("beat-7") && META.satellite) check("beat 7 states the M3 score from meta.json", (await ev("document.getElementById('sat-text').textContent")).includes(META.satellite.scores.csi.toFixed(2)));
}
check(`the active step follows 0..${STEPS - 1} in order`, order.join() === [...Array(STEPS).keys()].join(), order);
// 4. the people bars, captions, Try this
const table = JSON.parse(await ev("JSON.stringify([...document.querySelectorAll('#bars-table tbody tr')].map((r) => [r.cells[0].textContent, r.cells[1].textContent]))"));
check("Read the chart values: people per return period from meta.json", JSON.stringify(table) === JSON.stringify(RPS.map((rp) => [String(rp), ST.people.by_period[String(rp)].total.toLocaleString("en-GB")])), table);
const caps = JSON.parse(await ev("JSON.stringify([...document.querySelectorAll('details.caption .cap')].map((c) => c.textContent))"));
check("every figure has its About this figure note, with no reference list in it (no Source: line, no ↗ link)", caps.length >= 10 && caps.every((c) => !c.includes("Source:") && !c.includes("↗")), caps.filter((c) => c.includes("Source:") || c.includes("↗")).map((c) => c.slice(0, 60)));
const kick = (sel) => `JSON.stringify([...new Set([...document.querySelectorAll('${sel}')].map((t) => (t.closest('.scrolly-card, section') .querySelector('.kicker') || {}).textContent?.split(' · ')[0]))])`;
const tries = JSON.parse(await ev(kick(".try"))), chapters = [1, 2, 3, 4, 5, 6, 7, 8, 9].map((n) => `Chapter ${n}`);
check("every chapter 1 to 9 has a Try this line", chapters.every((c) => tries.includes(c)), tries);
check("the shown event is one of three, the others named", (await ev("document.querySelectorAll('#event-chips .chip').length")) === ST.events_summary.count && (await ev("document.querySelectorAll('#event-tabs .chip').length")) === ST.events_summary.count);
// 5. beat 8: limits; the end: no reference lists, one credits line, then the link to Climate Risk Commons last
check("every limitation is printed", (await ev("document.querySelectorAll('#limits li').length")) === META.limitations.length);
const endOk = () => ev(`(() => { const e = document.getElementById('end'), last = e.lastElementChild, c = document.getElementById('credits');
  return !document.querySelector('#sources, #context-sources, #crc-links') && !!c && c.nextElementSibling === last && last.matches('.crc-close') && !!last.querySelector('a[href="${CRC}"]')
    && ['JRC', 'Copernicus Emergency Management Service', 'GHSL', 'ESA WorldCover', 'COD-AB', 'OpenStreetMap'].every((w) => c.textContent.includes(w)); })()`);
check("the page ends with one credits line (JRC, Copernicus EMS, GHSL, WorldCover, COD-AB, OpenStreetMap) and the CRC link", await endOk());
if (META.crc) check("beat 8 shows the crc-sdk call from meta.json", (await ev("document.querySelector('#crc-code-body code').textContent")) === META.crc.call);
await ev("document.getElementById('beat-8').scrollIntoView()"); await sleep(600); await shot("story-beat8-1440");
// 6. outside context: only inside <span data-src>, each id a sources.json entry checked "S" (the ids stay in the markup;
// the page lists no sources)
{
  const outside = await ev(`(() => { const c = document.body.cloneNode(true); for (const e of c.querySelectorAll('[data-src], script')) e.remove(); return c.textContent; })()`);
  check("no stand-in, and outside-context words only inside data-src spans", !outside.includes("[Context") && (await ev("document.querySelectorAll('.standin').length")) === 0 && !/cassava|staple|IRRI|INE\b|UNICEF|Massingir|Macia/.test(outside), (outside.match(/.{30}(?:cassava|staple|IRRI|INE\b|UNICEF|Massingir|Macia).{30}/) || [])[0]);
  const ids = JSON.parse(await ev("JSON.stringify([...new Set([...document.querySelectorAll('[data-src]')].flatMap((e) => e.dataset.src.split(/\\s+/)))])"));
  check(`every data-src id on the page (${ids.length}) is checked "S" in sources.json`, ids.length > 0 && ids.every((i) => LEDGER.get(i)?.checked === "S") && (await ev("document.querySelectorAll('.src-unchecked').length")) === 0, ids.map((i) => [i, LEDGER.get(i)?.checked]));
}
check("no lab person named", !(await ev("/Yuri|Shlyakht/.test(document.body.innerText)")));
// 7. phones: no sideways scroll, the active card below half the screen and no taller than 75%
for (const [w, h] of [[390, 844], [320, 780]]) {
  await size(w, h); await open();
  const overflow = await ev("document.documentElement.scrollWidth - document.documentElement.clientWidth");
  check(`no sideways scroll of the page at ${w} px`, overflow <= 0, overflow);
  const tall = [];
  for (let i = 0; i < STEPS; i++) { await toStep(i); const r = JSON.parse(await ev("JSON.stringify((() => { const c = document.querySelector('.scrolly-step.is-active .scrolly-card'); return c ? c.getBoundingClientRect().height / innerHeight : null; })())")); if (r == null || r > 0.75) tall.push([i, r]); if (i === AT("beat-7")) await shot(`story-ch8-${w}`); if (i === AT("beat-3")) await shot(`story-ch4-${w}`); if (i === AT("beat-0")) await shot(`story-ch1-${w}`); }
  check(`at ${w} px no card is over 75% of the screen`, tall.length === 0, tall);
}
// 8. reduced motion: the camera jumps and layers switch without a fade
await send("Emulation.setEmulatedMedia", { features: [{ name: "prefers-reduced-motion", value: "reduce" }] });
await size(1440, 900); await open();
check("under reduced motion the title card still plays, with a visible Pause button", (await ev("window.__mozambiqueStory.hero.playing")) && !(await ev("document.getElementById('hero-pause').hidden")));
await ev("document.getElementById('hero-pause').click()"); await sleep(300);
const held = await heroSrc(); await sleep((await ev("window.__mozambiqueStory.heroFrameMs")) * 1.5);
check("Pause holds the image", !(await ev("window.__mozambiqueStory.hero.playing")) && (await heroSrc()) === held && (await ev("document.getElementById('hero-pause').textContent")) === "Play");
if (mapOk) {
  await toStep(AT("beat-2"));
  check("under reduced motion the layers switch without a fade", (await ev("window.__mozambiqueStory.map().getPaintProperty('population', 'raster-opacity-transition').duration")) === 0);
}
await send("Emulation.setEmulatedMedia", { features: [] });
// 9. the illustrated article: the same words, at most one calm picture per chapter, links both ways
{
  const ILL = new globalThis.URL("illustrated/", URL).href;
  const MEDIA = JSON.parse(readFileSync(new globalThis.URL("../site/mozambique/story/illustrated/media/media.json", import.meta.url)));
  await size(1440, 900); await open(ILL);
  check("illustrated: loaded", (await ev("document.body.dataset.ready")) === "1", await ev("document.body.dataset.error"));
  const n = await ev("document.querySelectorAll('section.beat').length");
  check(`illustrated: one section per story step (${STEPS})`, n === STEPS, n);
  {
    const perChapter = JSON.parse(await ev(`JSON.stringify((() => { const k = {}; let ch = ""; for (const s of document.querySelectorAll('section.beat')) { const kk = s.querySelector('.kicker'); if (kk) ch = kk.textContent.split(' · ')[0]; k[ch] = (k[ch] || 0) + s.querySelectorAll('figure.still').length; } return k; })())`));
    const pics = Object.values(perChapter).reduce((a, b) => a + b, 0);
    check(`illustrated: at most one picture per chapter, 6 to 8 in all (${pics})`, Object.values(perChapter).every((v) => v <= 1) && pics >= 6 && pics <= 8, perChapter);
  }
  check(`illustrated: media.json has ${MEDIA.steps.length} stills and at most one clip`, MEDIA.steps.length >= 6 && MEDIA.steps.length <= 8 && MEDIA.clips.length <= 1 && MEDIA.clips.every((c) => c.file.endsWith(".mp4") && c.poster));
  await ev("Promise.all([...document.querySelectorAll('figure.still img')].map((i) => { i.loading = 'eager'; return i.complete ? 1 : new Promise((r) => { i.onload = i.onerror = r; }); }))");
  check("illustrated: every still loaded", (await ev("[...document.querySelectorAll('figure.still img')].every((i) => i.naturalWidth > 0)")));
  check("illustrated: clips are muted, looping, inline, with a poster and a pause button", await ev("[...document.querySelectorAll('video')].every((v) => v.muted && v.loop && v.playsInline && v.poster && v.parentElement.querySelector('.clip-toggle'))"));
  check("illustrated: every [data-n] and data-v figure is filled", (await ev("[...document.querySelectorAll('[data-n], [data-v]')].filter((e) => !e.textContent.trim()).length")) === 0);
  const words = JSON.parse(await ev("JSON.stringify([...document.querySelectorAll('section.beat h2')].map((h) => h.textContent))"));
  await open();
  const storyWords = JSON.parse(await ev("JSON.stringify([...document.querySelectorAll('.scrolly-card h2')].map((h) => h.textContent))"));
  check("illustrated: the same headings as the interactive story", JSON.stringify(words) === JSON.stringify(storyWords), [words.length, storyWords.length]);
  await open(ILL);
  const ids = JSON.parse(await ev("JSON.stringify([...new Set([...document.querySelectorAll('[data-src]')].flatMap((e) => e.dataset.src.split(/\\s+/)))])"));
  check(`illustrated: every data-src id (${ids.length}) is checked "S"`, ids.length > 0 && ids.every((i) => LEDGER.get(i)?.checked === "S") && (await ev("document.querySelectorAll('.src-unchecked').length")) === 0);
  check("illustrated: ends with the credits line and the CRC link, no reference lists", await endOk());
  check("illustrated: no map chip, place buttons or Try this lines", (await ev("document.querySelectorAll('.stage-chip, .places, .try').length")) === 0);
  check("the two versions link to each other (title card and footer both ways)", (await ev("!!document.querySelector('a.alt-link[href=\"../\"]') && !!document.querySelector('#end a[href=\"../\"]')")) && (await (async () => { await open(); return ev("!!document.querySelector('a.alt-link[href=\"illustrated/\"]') && !!document.querySelector('#end a[href=\"illustrated/\"]')"); })()));
  await size(390, 844); await open(ILL);
  check("illustrated: no sideways scroll at 390 px", (await ev("document.documentElement.scrollWidth - document.documentElement.clientWidth")) <= 0);
  await shot("illustrated-390");
}
// 10. ?places=long (the first version): one step per place, then Chókwè
{
  const LONG = `${URL}${URL.includes("?") ? "&" : "?"}places=long`;
  await size(1440, 900); await open(LONG);
  const n = await ev("document.querySelectorAll('.scrolly-step').length");
  check("?places=long: 20 scroll steps (four in Places)", n === 20, n);
  const ids = JSON.parse(await ev("JSON.stringify([...document.querySelectorAll('.scrolly-step')].map((s) => s.id))"));
  const first = ids.indexOf("beat-5");
  check("?places=long: three place steps, then Chókwè", first > 0 && ids[first + 3] === "beat-5-chokwe", ids);
  for (let k = 0; k < 3; k++) {
    const i = first + k, p = ST.hotspots.places[k];
    await toStep(i);
    const st = JSON.parse(await ev("JSON.stringify(window.__mozambiqueStory.state)"));
    check(`?places=long: place ${p.rank} shows hotspot ${p.rank}`, st.place === `hotspot-${p.rank}` && JSON.stringify(st.visible) === JSON.stringify([`hotspot-${p.rank}-frame`, `hotspot-${p.rank}`]), st);
    check(`?places=long: place ${p.rank}: the heading names ${p.name} and its people from meta.json`, (await ev(`document.querySelectorAll('.scrolly-step')[${i}].querySelector('.hot-title').textContent`)).includes(p.district) && (await ev(`document.querySelectorAll('.scrolly-step')[${i}].textContent`)).includes(p.people.toLocaleString("en-GB")));
    if (k === 0) await shot("story-long-place1-1440");
  }
  check("?places=long: place buttons", (await ev("document.querySelectorAll('.places').length")) > 0);
  await open(new globalThis.URL(`illustrated/?places=long`, URL).href);
  check("?places=long: the illustrated article follows the flag (20 sections, no list of the places)", (await ev("document.querySelectorAll('section.beat').length")) === 20 && (await ev("document.querySelectorAll('.place-list li').length")) === 0);
  check("illustrated: the shared header marks Illustrated story", (await ev("document.querySelector('.pages a[aria-current]')?.textContent")) === "Illustrated story");
}
check("no console messages or script errors", messages.length === 0, messages);
ws.close(); chrome.kill();
if (failures.length) { console.error(`${failures.length} check(s) failed`); process.exit(1); }
