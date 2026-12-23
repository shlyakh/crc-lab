// Headless check of the results page of the Texas hail and wind study (site/solar/; Chrome DevTools protocol, no npm
// dependencies). Modelled on tools/smoke-analyse.mjs.
//   python3 -m http.server 8773 --bind 127.0.0.1 --directory site   (in another shell)
//   node tools/smoke-solar.mjs <out dir> [url]
// Exits 1 on a failed check, a console message or a script error; writes screenshots to <out dir> and removes the
// browser profile it made there.
import { spawn } from "node:child_process";
import { mkdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";

const CHROME = process.env.CHROME || "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const [S, URL = "http://127.0.0.1:8773/solar/"] = process.argv.slice(2);
const port = Number(process.env.CDP_PORT) || 9343; mkdirSync(S, { recursive: true });
const profile = `${S}/cdp-profile-solar`;
const chrome = spawn(CHROME, ["--headless=new", "--disable-gpu", "--no-sandbox", `--remote-debugging-port=${port}`, `--user-data-dir=${profile}`, "about:blank"], { stdio: "ignore" });
const cleanup = () => { chrome.kill(); try { rmSync(profile, { recursive: true, force: true }); } catch {} };
process.on("exit", cleanup);
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let targets; for (let i = 0; i < 50 && !targets; i++) { try { targets = await (await fetch(`http://127.0.0.1:${port}/json`)).json(); } catch { await sleep(200); } }
const ws = new WebSocket(targets.find((t) => t.type === "page").webSocketDebuggerUrl); await new Promise((r) => (ws.onopen = r));
let id = 0; const pending = new Map(); const messages = [];
ws.onmessage = (ev) => { const m = JSON.parse(ev.data);
  if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); }
  if (m.method === "Runtime.consoleAPICalled" && m.params.type !== "debug") messages.push(`${m.params.type}: ${m.params.args.map((a) => a.value ?? a.description).join(" ").slice(0, 300)}`);
  if (m.method === "Runtime.exceptionThrown") messages.push((m.params.exceptionDetails.exception?.description || m.params.exceptionDetails.text).slice(0, 300));
  if (m.method === "Log.entryAdded" && m.params.entry.level === "error" && !/favicon|fonts\.g/.test(m.params.entry.text + m.params.entry.url)) messages.push(`${m.params.entry.source}: ${m.params.entry.text} ${m.params.entry.url || ""}`); };
const send = (method, params = {}) => new Promise((r) => { const i = ++id; pending.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });
const ev = async (e) => { const r = await send("Runtime.evaluate", { expression: e, returnByValue: true, awaitPromise: true }); return r.result?.result?.value ?? r.result?.exceptionDetails?.exception?.description; };
await send("Runtime.enable"); await send("Page.enable"); await send("Log.enable"); await send("Network.enable"); await send("Network.setCacheDisabled", { cacheDisabled: true });
const size = (width, height) => send("Emulation.setDeviceMetricsOverride", { width, height, deviceScaleFactor: 1, mobile: width < 600 });
const shot = async (name) => { const s = await send("Page.captureScreenshot", { format: "png", captureBeyondViewport: true }); writeFileSync(`${S}/${name}.png`, Buffer.from(s.result.data, "base64")); };
const open = async (url = URL) => { await send("Page.navigate", { url }); for (let i = 0; i < 60; i++) { await sleep(200); if (await ev("document.body.dataset.ready || document.body.dataset.error || ''")) break; } await sleep(600); };
const failures = []; const check = (name, ok, got) => { console.log(`${ok ? "ok  " : "FAIL"} ${name}${ok ? "" : ` — got ${JSON.stringify(got)}`}`); if (!ok) failures.push(name); };

const D = JSON.parse(readFileSync(new globalThis.URL("../site/solar/data/results.json", import.meta.url)));
const ref = D.reference;
// the reference written the way the reports write it, independently of the page's own formatter
const refText = `$${(ref.value / 1e6).toLocaleString("en-US", { minimumFractionDigits: 1, maximumFractionDigits: 1 })} M`;

await size(1440, 900); await open();
check("page loaded", (await ev("document.body.dataset.ready")) === "1", await ev("document.body.dataset.error"));
check("the page says Draft", D.draft && (await ev("!document.getElementById('draft-badge').hidden && /Draft/.test(document.getElementById('draft-note').textContent)")));
check("the shared header marks the project and Results", (await ev("document.querySelector('.proj[aria-current]').textContent")) === D.title && (await ev("document.querySelector('.pages a[aria-current]').textContent")) === "Results");
check("the header's Methods link keeps its fragment", /hail\/#tab=methods$/.test(await ev("[...document.querySelectorAll('.pages a')].find((a) => a.textContent === 'Methods').getAttribute('href')")));
check("the header lists Results, Story, Map and evidence, Methods", (await ev("[...document.querySelectorAll('.pages a')].map((a) => a.textContent).join()")) === "Results,Story,Map and evidence,Methods");
check("a link to the story near the top", (await ev("document.getElementById('cta-story').getAttribute('href')")) === "story/");
// the page sets headings in Title Case (site/shared/place/place.js), so the words are compared, not their case
check("the question heads the page", (await ev("document.querySelector('h1').textContent")).toLowerCase() === D.question.toLowerCase());
check("three lead figures", (await ev("document.querySelectorAll('#figs .fig-tile').length")) === 3);
check(`the reference figure is shown: ${ref.what} ${refText}`, (await ev("window.__solar.shown()")) === refText && (await ev("window.__solar.reference.value")) === ref.value, await ev("window.__solar.shown()"));
check("each lead figure has its range and a 'How computed' link", await ev("[...document.querySelectorAll('#figs .fig-tile')].every((t) => t.querySelectorAll('.rng li').length >= 2 && t.querySelector('a.how'))"));
check("a bar for every band", (await ev("document.querySelectorAll('#bands .band').length")) === D.bands.length);
check("the measures table holds the main measures", (await ev("document.querySelectorAll('#measures-table tbody tr').length")) === D.measures.rows.filter((m) => m.main).length);
check("a stage row for every stage", (await ev("document.querySelectorAll('#timeline li').length")) === D.timeline.length);
check("placeholder tags explain themselves", await ev("[...document.querySelectorAll('.tag')].filter((t) => t.textContent === '[P]').every((t) => /placeholder/.test(t.title))"));
check("the page says regional screening", await ev("/regional screening/i.test(document.body.innerText)"));
check("no lab person named", !(await ev("/Yuri|Shlyakht/.test(document.body.innerText)")));
await shot("solar-1440");
await size(390, 844); await open();
const overflow = await ev("document.documentElement.scrollWidth - document.documentElement.clientWidth");
check("no sideways scroll of the page at 390 px", overflow <= 0, overflow);
check("at 390 px the question comes before the figures", await ev("document.querySelector('h1').getBoundingClientRect().top < document.getElementById('figs').getBoundingClientRect().top"));
await shot("solar-390");
check("no console messages or script errors", messages.length === 0, messages);
ws.close(); cleanup();
if (failures.length) { console.error(`${failures.length} check(s) failed`); process.exit(1); }
