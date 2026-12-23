// Headless check of the story of Texas hail and wind risk (site/solar/story/; Chrome DevTools protocol, no npm
// dependencies). The same harness as tools/smoke-solar.mjs.
//   python3 -m http.server 8773 --bind 127.0.0.1 --directory site   (in another shell)
//   node tools/smoke-solar-story.mjs <out dir> [url]
// Checks: every data-n filled from story.json, steps activate in order, the stage matches each step (map view or
// chart), the chapter links land on the right tab, the Results page and the landing card link the story, no console
// messages, no sideways scroll at 390 px. The map library and the background map come from the network; without them
// the page must still work, and the map checks are reported as not run.
// Exits 1 on a failed check; writes screenshots to <out dir> and removes the browser profile it made there.
import { spawn } from "node:child_process";
import { mkdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";

const CHROME = process.env.CHROME || "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const [S, URL = "http://127.0.0.1:8773/solar/story/"] = process.argv.slice(2);
const port = Number(process.env.CDP_PORT) || 9344; mkdirSync(S, { recursive: true });
const profile = S + "/cdp-profile-solar-story";
const chrome = spawn(CHROME, ["--headless=new", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--no-sandbox", "--remote-debugging-port=" + port, "--user-data-dir=" + profile, "about:blank"], { stdio: "ignore" });
const cleanup = () => { chrome.kill(); try { rmSync(profile, { recursive: true, force: true }); } catch {} };
process.on("exit", cleanup);
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let targets; for (let i = 0; i < 50 && !targets; i++) { try { targets = await (await fetch("http://127.0.0.1:" + port + "/json")).json(); } catch { await sleep(200); } }
const ws = new WebSocket(targets.find((t) => t.type === "page").webSocketDebuggerUrl); await new Promise((r) => (ws.onopen = r));
let id = 0; const pending = new Map(); const messages = []; const imageryErrors = [];
ws.onmessage = (ev) => { const m = JSON.parse(ev.data);
  if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); }
  if (m.method === "Runtime.consoleAPICalled" && !["debug", "warning"].includes(m.params.type)) messages.push(m.params.type + ": " + m.params.args.map((a) => a.value ?? a.description).join(" ").slice(0, 300));
  if (m.method === "Runtime.exceptionThrown") messages.push((m.params.exceptionDetails.exception?.description || m.params.exceptionDetails.text).slice(0, 300));
  if (m.method === "Log.entryAdded" && m.params.entry.level === "error" && !/favicon|openfreemap/.test(m.params.entry.text + m.params.entry.url)) (/imagery\.nationalmap\.gov/.test(m.params.entry.text + m.params.entry.url) ? imageryErrors : messages).push(m.params.entry.source + ": " + m.params.entry.text + " " + (m.params.entry.url || "")); };
const send = (method, params = {}) => new Promise((r) => { const i = ++id; pending.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });
const ev = async (e) => { const r = await send("Runtime.evaluate", { expression: e, returnByValue: true, awaitPromise: true }); return r.result?.result?.value ?? r.result?.exceptionDetails?.exception?.description; };
await send("Runtime.enable"); await send("Page.enable"); await send("Log.enable"); await send("Network.enable"); await send("Network.setCacheDisabled", { cacheDisabled: true });
const size = (width, height) => send("Emulation.setDeviceMetricsOverride", { width, height, deviceScaleFactor: 1, mobile: width < 600 });
const shot = async (name) => { const s = await send("Page.captureScreenshot", { format: "png" }); writeFileSync(S + "/" + name + ".png", Buffer.from(s.result.data, "base64")); };
const open = async (url = URL) => { await send("Page.navigate", { url }); for (let i = 0; i < 150; i++) { await sleep(200); if (await ev("document.body.dataset.ready || document.body.dataset.error || ''")) break; } await sleep(800); };
const failures = []; const check = (name, ok, got) => { console.log((ok ? "ok   " : "FAIL ") + name + (ok ? "" : " — got " + JSON.stringify(got))); if (!ok) failures.push(name); };

const D = JSON.parse(readFileSync(new globalThis.URL("../site/solar/data/story.json", import.meta.url)));
const LEDGER = new Map(JSON.parse(readFileSync(new globalThis.URL("../site/solar/story/sources.json", import.meta.url))).map((e) => [e.id, e]));
const TEXT = readFileSync(new globalThis.URL("../site/solar/story/story-text.html", import.meta.url), "utf8");
// the headline written the way the reports write it, independently of the page's own formatter
const headline = "$" + (D.headline.value / 1e6).toLocaleString("en-US", { minimumFractionDigits: 1, maximumFractionDigits: 1 }) + " M";

await size(1440, 1000); await open();
check("page loaded", (await ev("document.body.dataset.ready")) === "1", await ev("document.body.dataset.error"));
const mapOk = (await ev("document.body.dataset.map")) === "ok";
console.log("info map: " + (mapOk ? "loaded" : "did not load (network); map checks not run"));
check("the shared header marks the project and Story", (await ev("document.querySelector('.proj[aria-current]').textContent")) === D.title && (await ev("document.querySelector('.pages a[aria-current]')?.textContent")) === "Story");
check("the header lists Results, Story, Map and evidence, Methods", (await ev("[...document.querySelectorAll('.pages a')].map((a) => a.textContent).join()")) === "Results,Story,Map and evidence,Methods");
// the page sets headings in Title Case (site/shared/place/place.js), so the words are compared, not their case
check("the question heads the title card", (await ev("document.querySelector('h1').textContent")).toLowerCase() === D.question.toLowerCase());
check("the headline figure is story.json's: " + headline, (await ev("document.querySelector('.hero-figure .big').textContent")).replace(/\s/g, " ") === headline, await ev("document.querySelector('.hero-figure .big').textContent"));
check("one dot per plant on the title card", (await ev("document.querySelectorAll('#hero-dots circle').length")) === D.plants.rows.length);
const nFilled = await ev("[...document.querySelectorAll('[data-n]')].filter((e) => e.textContent.trim() && !e.querySelector('.p')).length");
const nAll = await ev("document.querySelectorAll('[data-n]').length");
check("every data-n is filled from story.json (" + nFilled + " of " + nAll + ")", nAll > 30 && nFilled === nAll, { nFilled, nAll });
check("no data-tag or data-href left unfilled", (await ev("document.querySelectorAll('[data-tag]').length")) === 0 && (await ev("[...document.querySelectorAll('a[data-href]')].every((a) => a.getAttribute('href'))")));
check("the [P] markers in the prose are the asset cards' and the tags'", await ev("[...document.querySelectorAll('.scrolly-card .p, .scrolly-card .tag.p')].every((e) => e.closest('#ch8b, #ch8c') || /placeholder/i.test(e.title))"));
// outside context (chapter 8 only): every data-src id resolves to a sources.json entry checked "S"; no other card carries
// outside context, and the card lists each source it used
{
  const used = [...new Set([...TEXT.matchAll(/data-src="([^"]+)"/g)].flatMap((m) => m[1].split(/\s+/)))];
  const bad = used.filter((i) => LEDGER.get(i)?.checked !== "S");
  check(`story-text.html: all ${used.length} data-src ids resolve to sources.json entries checked "S"`, used.length > 0 && bad.length === 0, bad.map((i) => [i, LEDGER.get(i)?.checked ?? "missing"]));
  const ids = JSON.parse(await ev("JSON.stringify([...new Set([...document.querySelectorAll('[data-src]')].flatMap((e) => e.dataset.src.split(/\\s+/)))])"));
  check(`every data-src id on the page (${ids.length}) is checked "S" and marked so; all sit in chapter 8's four cards`, ids.length === used.length && ids.every((i) => LEDGER.get(i)?.checked === "S") && (await ev("document.querySelectorAll('.src-unchecked').length")) === 0 && (await ev("[...document.querySelectorAll('[data-src]')].every((e) => e.closest('#ch8, #ch8a, #ch8b, #ch8c'))")), ids);
  const urls = [...new Set(used.map((i) => LEDGER.get(i)?.url))];
  const listed = JSON.parse(await ev("JSON.stringify([...document.querySelectorAll('.ledger-list')].map((l) => [...l.querySelectorAll('a')].map((a) => a.getAttribute('href'))))"));
  const flat = [...new Set(listed.flat())];
  check(`the cards list the ${urls.length} sources their facts use`, listed.length === 4 && listed.every((l) => l.length > 0) && flat.length === urls.length && urls.every((u) => flat.includes(u)), listed);
}
check("chapter 8: past storms (two cards) is reported context, not modelled and without [P]; other asset types (two cards) marked [P], not modelled yet", await ev("['#ch8', '#ch8a'].every((id) => { const k = document.querySelector(id + ' .kicker'); return k.textContent.includes('Past storms') && !/\\[P\\]/.test(k.textContent) && /not modelled by this project/.test(k.querySelector('.tag').title) && /not part of this study's model results|None is a result of this study's model/.test(document.querySelector(id).textContent); }) && /not part of this study's model results/.test(document.querySelector('#ch8a').textContent) && ['#ch8b', '#ch8c'].every((id) => /\\[P\\]/.test(document.querySelector(id + ' .kicker').textContent) && /not modelled yet/.test(document.querySelector(id + ' .kicker span').title)) && document.querySelector('#ch8b .kicker').textContent.includes('Other asset types')"));
const links = await ev("Object.fromEntries([...document.querySelectorAll('.scrolly-step')].map((s) => [s.id, [...s.querySelectorAll('a[href]')].map((a) => a.getAttribute('href'))]))");
check("chapter 3 opens the plant on the Risk tab", links.ch3.some((h) => h.endsWith("hail/#tab=risk&plant=" + D.pick.id)), links.ch3);
check("the close-ups open their plants on the Risk tab", links.ch3b.some((h) => h.endsWith("#tab=risk&plant=" + D.closeups.high.id)) && links.ch3c.some((h) => h.endsWith("#tab=risk&plant=" + D.closeups.south.id)), [links.ch3b, links.ch3c]);
check("the imagery source is NAIP via USGS The National Map, credited", ((await ev("(() => { const m = window.__solarStory.map(); const s = m && m.getStyle().sources.imagery; return s ? s.tiles[0] : 'no map'; })()")).startsWith("https://imagery.nationalmap.gov/arcgis/rest/services/USGSNAIPPlus/ImageServer/exportImage?") && (await ev("document.querySelector('.maplibregl-ctrl-attrib') ? document.querySelector('.maplibregl-ctrl-attrib').textContent.includes('NAIP') : false"))) || !mapOk);
check("chapter 4 goes to the Hail evidence tab", links.ch4b.some((h) => h.endsWith("hail/#tab=evidence")), links.ch4b);
check("chapter 5 goes to the Methods tab", links.ch5c.some((h) => h.endsWith("hail/#tab=methods")), links.ch5c);
check("chapters 2, 6, 7 and 9 go to Results", links.ch2.includes("../") && links.ch6.includes("../#where") && links.ch7.includes("../#measures") && links.ch9.includes("../#stand"), links);

// steps in order: the stage reads each step's attributes
const steps = await ev("[...document.querySelectorAll('.scrolly-step')].map((s) => ({ id: s.id, stage: s.dataset.stage, view: s.dataset.view, curve: s.dataset.curve || null, life: s.dataset.life || null }))");
let order = true;
for (let i = 0; i < steps.length; i++) {
  const s = steps[i];
  await ev("(() => { const el = document.querySelectorAll('.scrolly-step')[" + i + "]; const r = el.getBoundingClientRect(); window.scrollTo(0, scrollY + r.top + r.height / 2 - innerHeight / 2); })()");
  for (let k = 0; k < 20 && (await ev("document.body.dataset.step")) !== String(i); k++) await sleep(150);
  await sleep(500);
  const got = await ev("({ step: document.body.dataset.step, stage: document.getElementById('stage').dataset.stage, view: document.getElementById('stage').dataset.view, box: document.getElementById('chart-box').dataset.view, detail: document.getElementById('chart-box').dataset.detail, mapView: window.__solarStory.state.mapView })");
  if (got.step !== String(i)) order = false;
  let ok = got.stage === s.stage && got.view === s.view;
  if (s.stage === "chart") ok = ok && got.box === s.view && (s.curve ? got.detail.startsWith(s.curve + ":") : true) && (s.life ? got.detail === s.life : true);
  else if (mapOk) {
    ok = ok && got.mapView === s.view;
    const vis = await ev("(() => { const m = window.__solarStory.map(); const v = (id) => m.getLayoutProperty(id, 'visibility') !== 'none'; return { ring: v('pick-ring'), bands: v('band-lines'), border: v('border-line'), imagery: v('imagery'), outline: v('outline-line'), plants: v('plants'), outlineFilter: JSON.stringify(m.getFilter('outline-line') || null), filter: JSON.stringify(m.getFilter('plants') || null) }; })()");
    const close = { "close-high": D.closeups.high, "close-south": D.closeups.south }[s.view];
    if (close) {
      // exportImage renders each tile on request, a few seconds each: wait up to 60 s
      for (let k = 0; k < 240 && !(await ev("window.__solarStory.map().areTilesLoaded()")); k++) await sleep(250);
      const tiles = await ev("window.__solarStory.map().areTilesLoaded()");
      check("step " + i + " (" + s.id + ") shows " + close.name + "'s outline over the imagery, plants hidden, tiles loaded", vis.imagery && vis.outline && !vis.plants && vis.outlineFilter.includes(close.id) && tiles, { vis, tiles });
      await shot("story-1440-" + s.id);
    }
    if (close) ok = ok && !vis.ring && !vis.bands;
    else if (s.view === "plant") ok = ok && vis.ring && !vis.bands;
    else if (s.view === "bands") ok = ok && vis.bands && vis.border && !vis.ring;
    else ok = ok && !vis.ring && !vis.bands && !vis.border && !vis.imagery && !vis.outline && vis.plants;
    ok = ok && (s.view.startsWith("north") ? vis.filter.includes("radar") : vis.filter === "null");
  }
  check("step " + i + " (" + s.id + ") sets the stage: " + s.stage + " " + s.view + (s.curve ? " " + s.curve : ""), ok, got);
  if (s.id === "ch5b") {
    await ev("document.querySelector('#pick-stow button[data-k=\"0\"]').click()"); await sleep(200);
    check("picking stow chance 0 redraws the curve", (await ev("document.getElementById('chart-box').dataset.detail")) === "stow:0");
  }
  if (s.id === "ch7") {
    await ev("document.querySelector('#pick-life button[data-k=\"30\"]').click()"); await sleep(200);
    check("picking 30 years redraws the break-even", (await ev("document.getElementById('chart-box').dataset.detail")) === "30" && (await ev("document.querySelector('#chart-box .ch-title').textContent.includes('30 years')")));
  }
  if (["ch2", "ch5", "ch6", "ch7"].includes(s.id)) await shot("story-1440-" + s.id);
}
check("steps activate in order", order);
check("every chart step has a 'Read the chart values' table", await ev("[...document.querySelectorAll('.scrolly-step[data-stage=chart]')].filter((s) => !['past', 'assets', 'standing', 'next'].includes(s.dataset.view)).every((s) => s.querySelector('details.values table'))"));
check("no lab person named", !(await ev("/Yuri|Shlyakht/.test(document.body.innerText)")));

await size(390, 844); await open();
const heroOverflow = await ev("document.documentElement.scrollWidth - document.documentElement.clientWidth");
check("the title card fits 390 px", heroOverflow <= 0 && (await ev("document.querySelector('h1').getBoundingClientRect().right <= innerWidth")), heroOverflow);
await shot("story-390-hero");
await ev("window.scrollTo(0, document.getElementById('ch6').offsetTop)"); await sleep(800);
const overflow = await ev("document.documentElement.scrollWidth - document.documentElement.clientWidth");
check("no sideways scroll at 390 px", overflow <= 0, overflow);
await shot("story-390-ch6");
if (mapOk) for (const id of ["ch3b", "ch3c"]) {
  await ev("(() => { const el = document.getElementById('" + id + "'); const r = el.getBoundingClientRect(); window.scrollTo(0, scrollY + r.top + r.height / 2 - innerHeight / 2); })()");
  for (let k = 0; k < 20 && (await ev("document.getElementById('stage').dataset.view")) !== (id === "ch3b" ? "close-high" : "close-south"); k++) await sleep(150);
  await sleep(1800);
  for (let k = 0; k < 240 && !(await ev("window.__solarStory.map().areTilesLoaded()")); k++) await sleep(250);
  const f = (id === "ch3b" ? D.closeups.high : D.closeups.south).focus;
  const y = await ev("window.__solarStory.map().project([" + (f[0][0] + f[1][0]) / 2 + ", " + (f[0][1] + f[1][1]) / 2 + "]).y");
  check("at 390 px " + id + "'s plant sits in the top half (centre at " + Math.round(y) + " px)", y > 0 && y < 844 / 2, y);
  await shot("story-390-" + id);
}

// the story is linked from Results and from the landing card
const base = URL.replace(/solar\/story\/?$/, "");
await size(1440, 900); await open(base + "solar/");
check("Results links the story near the top", await ev("!!document.querySelector('#answer a[href=\"story/\"]')"));
await open(base);
check("the landing card links the story", await ev("!!document.querySelector('#card-solar a[href=\"solar/story/\"]')"));

check("no console messages or script errors", messages.length === 0, messages);
// a NAIP tile that the service fails to render comes back without CORS headers: counted, not failed
console.log("info imagery tile errors (USGS exportImage): " + imageryErrors.length);
ws.close(); cleanup();
if (failures.length) { console.error(failures.length + " check(s) failed"); process.exit(1); }
console.log("smoke-solar-story: all checks passed");
