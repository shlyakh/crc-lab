// Headless check of the flood Analyse page (design step 2; Chrome DevTools protocol, no npm dependencies).
//   python3 -m http.server 8772 --bind 127.0.0.1 --directory site   (in another shell)
//   node tools/smoke-analyse.mjs <out dir> [url]
// Exits 1 on a failed check, a console message or a script error; writes screenshots to <out dir>.
import { spawn } from "node:child_process";
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";

const CHROME = process.env.CHROME || "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const [S, URL = "http://127.0.0.1:8772/flood/analyse/"] = process.argv.slice(2);
const port = Number(process.env.CDP_PORT) || 9341; mkdirSync(S, { recursive: true });
const chrome = spawn(CHROME, ["--headless=new", "--disable-gpu", "--no-sandbox", `--remote-debugging-port=${port}`, `--user-data-dir=${S}/cdp-profile-analyse`, "about:blank"], { stdio: "ignore" });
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
const set = (sel, value) => ev(`(() => { const e = document.querySelector(${JSON.stringify(sel)}); e.value = ${JSON.stringify(value)}; e.dispatchEvent(new Event("change")); return true; })()`);
const decision = async () => JSON.parse(await ev("JSON.stringify(window.__analyse.decision())"));

const A = JSON.parse(readFileSync(new globalThis.URL("../site/flood/data/analyse/area.json", import.meta.url)));
const ref = A.reference;

await size(1440, 900); await open();
check("page loaded", (await ev("document.body.dataset.ready")) === "1", await ev("document.body.dataset.error"));
check("the page says Draft", A.draft && (await ev("!document.getElementById('draft-badge').hidden && /Draft/.test(document.getElementById('draft-note').textContent)")));
check("the shared header marks Brooklyn flood and Analyse", (await ev("document.querySelector('.proj[aria-current]').textContent")) === "Brooklyn flood" && (await ev("document.querySelector('.pages a[aria-current]').textContent")) === "Analyse");
check("three area figures", (await ev("document.querySelectorAll('#kpis .kpi').length")) === 3);
check("it opens on the loss page's question: the lead site and its 0.9 m raise", (await ev("window.__analyse.state.sel.id")) === ref.site && (await ev("window.__analyse.state.measure")) === ref.measure);
const d0 = await decision();
check("the break-even is the loss page's, at 7% over 30 years", close(d0.breakEven, ref.break_even_mid, 1e-6) && d0.rate === 7 && d0.life === ref.life_y, [d0, ref.break_even_mid]);
const shown = await ev("document.getElementById('out-breakeven').textContent");
check("the break-even is on screen, rounded", shown === `$${(ref.break_even_mid / 1e3).toFixed(0)}k`, shown);
const value = await ev("window.__analyse.state.sel.value");
await set("#in-value", String(2 * value));
check("a value entered scales the break-even of a modelled measure", close((await decision()).breakEven, 2 * ref.break_even_mid, 1e-6));
await set("#in-measure", "");
await set("#in-share", "50");
await set("#in-rate", "0");
await set("#in-life", "10");
const own = JSON.parse(await ev("JSON.stringify((() => { const a = window.__analyse, s = a.state.sel; return { be: a.decision().breakEven, eal: s.families[a.state.fam].eal * a.values.get(s.id) / s.value }; })())"));
check("your own measure: 50% of the loss at 0% over 10 years is 5 years of loss", close(own.be, 5 * own.eal, 1e-9), own);
await ev("document.querySelector('#rank button[data-id^=B]').click()");
check("a building opens with a plain occupancy and a depth chart", /^B-/.test(await ev("window.__analyse.state.sel.id")) && Object.values(A.occupancy).map((o) => o.toLowerCase()).includes((await ev("document.querySelector('#detail h2').textContent")).toLowerCase()) /* headings are in Title Case (site/shared/place/place.js) */ && (await ev("!!document.querySelector('#detail .depth svg rect')")));
await ev("document.querySelector('#filter button[data-k=SUB]').click()");
const listed = await ev("[...document.querySelectorAll('#rank button')].map((b) => b.dataset.id)");
check("the Substations filter lists the four substations only", listed.length === 4 && listed.every((i) => i.startsWith("S-")), listed);
const hows = await ev("[...document.querySelectorAll('a.how')].map((a) => a.getAttribute('href'))");
check("every 'how computed' link leads into the loss page", hows.length >= 3 && hows.every((h) => h.startsWith("../#")), hows);
check("no lab person named", !(await ev("/Yuri|Shlyakht/.test(document.body.innerText)")));
await shot("analyse-1440");
await size(390, 844); await open();
const overflow = await ev("document.documentElement.scrollWidth - document.documentElement.clientWidth");
check("no sideways scroll of the page at 390 px", overflow <= 0, overflow);
check("at 390 px the map comes first, with height", await ev("(() => { const m = document.querySelector('.mapwrap').getBoundingClientRect(), d = document.getElementById('detail').getBoundingClientRect(); return m.height > 300 && m.top < d.top; })()"));
await shot("analyse-390");
check("no console messages or script errors", messages.length === 0, messages);
ws.close(); chrome.kill();
if (failures.length) { console.error(`${failures.length} check(s) failed`); process.exit(1); }

