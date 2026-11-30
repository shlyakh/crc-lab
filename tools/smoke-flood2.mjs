// Headless check of the Demo 2 flood page (F11b; Chrome DevTools protocol, no npm dependencies).
//   python3 -m http.server 8772 --bind 127.0.0.1 --directory site   (in another shell)
//   node tools/smoke-flood2.mjs <out dir> [url]
// Exits 1 on a failed check, a console message or a script error; writes screenshots to <out dir>.
import { spawn } from "node:child_process";
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";

const CHROME = process.env.CHROME || "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const [S, URL = "http://127.0.0.1:8772/flood/triggers/"] = process.argv.slice(2);
const port = Number(process.env.CDP_PORT) || 9339; mkdirSync(S, { recursive: true });
const chrome = spawn(CHROME, ["--headless=new", "--disable-gpu", "--no-sandbox", `--remote-debugging-port=${port}`, `--user-data-dir=${S}/cdp-profile2`, "about:blank"], { stdio: "ignore" });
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
const size = (width, height) => send("Emulation.setDeviceMetricsOverride", { width, height, deviceScaleFactor: 1, mobile: width < 600 });
const shot = async (name) => { const s = await send("Page.captureScreenshot", { format: "png", captureBeyondViewport: true }); writeFileSync(`${S}/${name}.png`, Buffer.from(s.result.data, "base64")); };
const open = async (url = URL) => { await send("Page.navigate", { url }); for (let i = 0; i < 60; i++) { await sleep(200); if (await ev("document.body.dataset.ready || document.body.dataset.error || ''")) break; } await sleep(600); };
const failures = []; const check = (name, ok, got) => { console.log(`${ok ? "ok  " : "FAIL"} ${name}${ok ? "" : ` — got ${JSON.stringify(got)}`}`); if (!ok) failures.push(name); };
const close = (a, b, tol = 1e-9) => Math.abs(a - b) <= tol * Math.max(1, Math.abs(a), Math.abs(b));

const D = JSON.parse(readFileSync(new globalThis.URL("../site/flood/data/page2.json", import.meta.url)));
const SECTIONS = ["storm", "emulator", "pricing", "storm-day", "labels", "checks"];
// a page whose full height is captured must also have its lazy images loaded
const loadImages = () => ev("Promise.all([...document.images].map((i) => { i.loading = 'eager'; return i.complete ? 1 : new Promise((r) => { i.onload = i.onerror = r; }); }))");

await size(1440, 900); await open(); await loadImages();
check("page loaded", (await ev("document.body.dataset.ready")) === "1", await ev("document.body.dataset.error"));
check("the page says DRAFT", D.draft && (await ev("!document.getElementById('draft-badge').hidden && /draft/i.test(document.getElementById('draft-badge').textContent) && /Draft/.test(document.getElementById('draft-note').textContent)")));
check("the opening: three sentences and the one-line result, as generated", (await ev("document.querySelectorAll('#opening-text p').length")) === 3 && (await ev("document.getElementById('opening-result').textContent")) === D.opening.result);
const order = await ev(`[...document.querySelectorAll('main > section.part')].map((s) => s.id)`);
check("six sections, in order", JSON.stringify(order) === JSON.stringify(SECTIONS), order);
for (const sec of SECTIONS) {
  const r = await ev(`(() => { const s = document.getElementById('${sec}'); const f = s.querySelector('figure.fig'); const cap = f && f.querySelector('figcaption').textContent;
    const drawn = f && (f.querySelector('svg.chart') || f.querySelector('img[src]') || f.querySelector('.cards'));
    return { lede: s.querySelectorAll('.lede2 p').length, fig: !!drawn, cap: cap || '' }; })()`);
  check(`section ${sec}: two sentences, a figure, and a caption that states a limit`, r.lede === 2 && r.fig && /Limit/.test(r.cap), r);
}
const imgs = await ev("[...document.querySelectorAll('figure img')].map((i) => [i.getAttribute('src'), i.naturalWidth])");
check("embedded figures load (gallery copies)", imgs.length === 2 && imgs.every(([, w]) => w > 0), imgs);
// numbers drawn equal page2.json
const marks = await ev("[...document.querySelectorAll('#fig-storm [data-kind=\"mark\"]')].map((c) => [+c.dataset.obs, +c.dataset.model])");
const sensors = await ev("[...document.querySelectorAll('#fig-storm [data-kind=\"sensor\"]')].map((c) => [+c.dataset.obs, +c.dataset.model])");
check("storm chart: every mark and sensor drawn at its value", marks.length === D.storm.marks.length && sensors.length === D.storm.sensors.length
  && D.storm.marks.every((m, i) => close(marks[i][0], m.observed_m) && close(marks[i][1], m.model_m))
  && D.storm.sensors.every((m, i) => close(sensors[i][0], m.observed_m) && close(sensors[i][1], m.model_m)), [marks.length, sensors.length]);
const tilesText = await ev("document.getElementById('storm-tiles').innerText");
check("storm tiles print the errors of the record", tilesText.includes(D.storm.stats.marks.rmse_m.toFixed(2)) && tilesText.includes(D.storm.stats.sensors.rmse_m.toFixed(2)), tilesText);
const rel = await ev("[...document.querySelectorAll('#fig-reliability circle')].map((c) => [+c.dataset.p, +c.dataset.share])");
check("calibration plot draws every bin of the record", rel.length === D.emulator.reliability.length && D.emulator.reliability.every((b, i) => close(rel[i][0], b.mean_p) && close(rel[i][1], b.solver_wet_share)), rel.length);
const emu = await ev("document.getElementById('emulator-table').innerText");
const fix = (v, d) => Number(Math.round(Number(`${v}e${d}`)) + `e-${d}`).toFixed(d);
const K = Object.keys(D.emulator.rows[0].emulator).filter((k) => k.startsWith("csi_"));
check("emulator scores: held-out storms, block and the copy reference as in page2.json", K.every((k) => emu.includes(fix(D.emulator.rows[0].emulator[k], 3)) && emu.includes(fix(D.emulator.rows[1].emulator[k], 3))) && emu.includes(fix(D.emulator.rows[0].copy[K[0]], 3)), emu.slice(0, 300));
check("hardware and training time shown", (await ev("document.getElementById('emulator-tiles').innerText")).includes(D.emulator.hardware.chip));
check("FE5 statement in the emulator caption", (await ev("document.querySelector('#fig-emulator figcaption').textContent")).includes(D.emulator.fe5));
const sens = await ev("document.getElementById('emulator-sensitivity').textContent");
check("the 6,000-year sensitivity: corrected value with the withdrawal named, or not shown", D.emulator.more_years_fixed ? sens === D.emulator.sensitivity && /withdrawn/.test(sens) && sens.includes(D.emulator.more_years.correction) : /being recomputed/.test(sens), sens);
const M = D.emulator.models;
const md = await ev("[...document.querySelectorAll('#fig-models [data-model]')].map((c) => [c.dataset.model, c.dataset.split, +c.dataset.v])");
const want = { main: (s) => M.main.scores[s]["csi_0.1"], ensemble: (s) => M.ensemble.scores[s]["csi_0.1"], reference: (s) => M.reference[s]["csi_0.1"] };
check("model chart: main, ensemble and reference drawn at their values for held-out storms and block", md.length === 6 && md.every(([m, s, v]) => close(v, want[m](s))), md);
check("model chart: the members' band drawn for both", (await ev("document.querySelectorAll('#fig-models path[data-series^=\"band|\"]').length")) === 2);
const mt = await ev("document.getElementById('models-table').innerText");
check("model table: the single model is main, the ensemble a comparison, the band and the reference beside", /Main: one model/.test(mt) && /not the main model/.test(mt) && mt.includes(fix(M.band.scores.test["csi_0.1"][0], 3)) && mt.includes(fix(M.band.scores.test["csi_0.1"][1], 3)) && mt.includes(fix(M.reference.test["csi_0.1"], 3)), mt.slice(0, 300));
check("payout frequency of the 6,000-year sensitivity drawn when corrected", !D.emulator.more_years_fixed || (await ev("document.querySelectorAll('#fig-pricing circle.freq[data-set=\"more_years\"]').length")) === D.pricing.indices.length);
const freq = await ev("[...document.querySelectorAll('#fig-pricing circle.freq')].map((c) => [c.dataset.index, c.dataset.set, +c.dataset.p])");
const nFreq = D.pricing.indices.length * Object.keys(D.pricing.sets).length;
check("payout frequency: one dot per index and set, at its value", freq.length === nFreq && freq.every(([i, s, p]) => close(p, D.pricing.frequency[s][i].p_pay)), freq.length);
check("payout frequency from the solver runs and from the extended set both drawn", freq.some(([, s]) => s === "solver") && freq.some(([, s]) => s === "extended"));
const day = await ev("[...document.querySelectorAll('#fig-day circle[data-series=\"value\"]')].map((c) => [c.dataset.index, +c.dataset.value])");
check("one real storm: each index drawn at its value", day.length === D.storm_day.rows.length && day.every(([i, v]) => close(v, D.storm_day.rows.find((r) => r.id === i).value)), day);
const paidCells = await ev("[...document.querySelectorAll('#day-table tbody tr td:nth-child(4)')].map((t) => t.textContent)");
check("paid / not paid per index as in page2.json", JSON.stringify(paidCells) === JSON.stringify(D.storm_day.rows.map((r) => (r.paid ? "yes" : "no"))), paidCells);
check("the rain-source finding is stated", (await ev("document.querySelector('#storm-day .lede2').textContent")).includes("MRMS"));
const pilot = await ev("document.getElementById('pilot').innerText");
check("the pilot: as reported, reporters named, nothing claimed about its terms", D.storm_day.pilot.every((p) => pilot.includes(p.who)) && /Not public/.test(pilot));
// placeholders named in words
const ph = await ev("[...document.querySelectorAll('[data-ph]')].map((e) => /placeholder scale/.test(e.textContent))");
check("every element showing a placeholder scale names it in words", ph.length >= D.pricing.placeholders.length + 3 && ph.every(Boolean), ph);
check("every placeholder scale is listed", (await ev("document.querySelectorAll('#placeholders li').length")) === D.pricing.placeholders.length);
check("captions that rest on a placeholder say so in words", await ev("['#fig-day figcaption', '#money-caption', '#covers-caption', '#fig-labels figcaption'].every((s) => /placeholder scale/.test(document.querySelector(s).textContent))"));
check("noisy labels: one row per source, one per scored index, with sample sizes", (await ev("document.querySelectorAll('#sources-table tbody tr').length")) === D.labels.sources.length && (await ev("document.querySelectorAll('#scores-table tbody tr').length")) === D.labels.scores.length && (await ev("[...document.querySelectorAll('#scores-table tbody tr td:nth-child(3)')].every((t) => /\\d+ \\(\\d+\\)/.test(t.textContent))")));
check("FT8 and the search result stated as a search result", (await ev("document.getElementById('ft8').textContent")).includes(D.labels.ft8) && /not proof of absence/.test(await ev("document.getElementById('ft8').textContent")));
check("how it was checked: gallery link and counts", await ev("!!document.querySelector('#checks a[href=\"../tests/\"]')") && (await ev("document.querySelector('#fig-checks h3').textContent")).includes(String(D.checks.records)));
check("the Limits list", (await ev("document.querySelectorAll('#limits li').length")) === D.limits.reduce((n, g) => n + g.items.length, 0));
check("no company named as an audience; no lab person named", !(await ev("/Yuri|Shlyakht/.test(document.body.innerText)")));
await shot("flood2-1440");
await size(390, 844); await open(); await loadImages();
const overflow = await ev("document.documentElement.scrollWidth - document.documentElement.clientWidth");
check("no sideways scroll of the page at 390 px", overflow <= 0, overflow);
await shot("flood2-390");
check("no console messages or script errors", messages.length === 0, messages);
ws.close(); chrome.kill();
if (failures.length) { console.error(`${failures.length} check(s) failed`); process.exit(1); }
