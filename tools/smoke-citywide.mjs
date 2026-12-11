// Headless check of the NYC citywide flood map page (Chrome DevTools protocol, no npm dependencies).
//   python3 -m http.server 8772 --bind 127.0.0.1 --directory site   (in another shell)
//   node tools/smoke-citywide.mjs <out dir> [url]
// Exits 1 on a failed check, a console message or a script error; writes screenshots to <out dir>.
// The map library and the background map come from the network; without them the page must still work.
import { spawn } from "node:child_process";
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";

const CHROME = process.env.CHROME || "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const [S, URL = "http://127.0.0.1:8772/citywide/"] = process.argv.slice(2);
const port = Number(process.env.CDP_PORT) || 9343; mkdirSync(S, { recursive: true });
const chrome = spawn(CHROME, ["--headless=new", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--no-sandbox", `--remote-debugging-port=${port}`, `--user-data-dir=${S}/cdp-profile-citywide`, "about:blank"], { stdio: "ignore" });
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
const open = async (url = URL) => { await send("Page.navigate", { url }); for (let i = 0; i < 150; i++) { await sleep(200); if (await ev("document.body.dataset.ready || document.body.dataset.error || ''")) break; } await sleep(1500); };
const failures = []; const check = (name, ok, got) => { console.log(`${ok ? "ok  " : "FAIL"} ${name}${ok ? "" : ` — got ${JSON.stringify(got)}`}`); if (!ok) failures.push(name); };
const idle = async () => { for (let i = 0; i < 100; i++) { await sleep(200); if (!(await ev("document.getElementById('map-msg').textContent"))) break; } };

const M = JSON.parse(readFileSync(new globalThis.URL("../site/citywide/data/meta.json", import.meta.url)));

await size(1440, 900); await open();
check("page loaded", (await ev("document.body.dataset.ready")) === "1", await ev("document.body.dataset.error"));
check("the shared header marks NYC citywide flood and City map", (await ev("document.querySelector('.proj[aria-current]').textContent")) === "NYC citywide flood" && (await ev("document.querySelector('.pages a[aria-current]').textContent")) === "City map");
check("three city figures", (await ev("document.querySelectorAll('#kpis .kpi').length")) === 3);
const total = await ev("window.__citywide.sum('rain_low')");
const city = M.totals_usd.rain_eal_low_usd;
check("neighbourhood rain losses add up to the city total, less buildings outside any neighbourhood (within 0.5%)", total <= city + 1 && total > 0.995 * city, [total, city]);
const fillHomes = await ev("window.__citywide.sum('fill_n')");
check("basement-fill homes over the neighbourhoods are the city count, less those outside any neighbourhood", fillHomes <= M.counts.fill_homes && fillHomes > 0.995 * M.counts.fill_homes, [fillHomes, M.counts.fill_homes]);
const first = await ev("window.__citywide.state.sel");
const top = await ev("document.querySelector('#rank button').dataset.nta");
check("it opens on the neighbourhood with the highest rain loss, first in the list", first && first === top, [first, top]);
check("the neighbourhood panel names it", (await ev("document.querySelector('#detail h2').textContent")) === M.ntas[first].name);
const mapOk = await ev("!!window.__citywide.map() && !!window.__citywide.map().getLayer('nta-fill')");
check("the map drew its neighbourhood layer", mapOk);
await ev("document.querySelector('#metric button[data-id=fema]').click()");
check("the FEMA layer re-ranks the list by buildings in the 1% area", (await ev("document.getElementById('rank-title').textContent")).includes("fema") && !(await ev("document.getElementById('rain-opts').hidden === false")));
await ev("document.querySelector('#metric button[data-id=rain]').click()");
await shot("citywide-1440");
if (mapOk) {
  await ev("document.querySelectorAll('#rank button')[0].click()");
  await sleep(1500);
  await ev("window.__citywide.map().jumpTo({ zoom: 15.5 })");
  await sleep(800); await idle(); await sleep(1500);
  const loaded = await ev("JSON.stringify(window.__citywide.state.loaded || {})");
  const L = JSON.parse(loaded);
  check("at street zoom the buildings and the City's flood map load", L.buildings > 0 && L.rain > 0, L);
  check("the legend explains the building dots", /Buildings/.test(await ev("document.getElementById('legend').textContent")));
  await shot("citywide-street");
}
check("no lab person named", !(await ev("/Yuri|Shlyakht/.test(document.body.innerText)")));
await size(390, 844); await open();
const overflow = await ev("document.documentElement.scrollWidth - document.documentElement.clientWidth");
check("no sideways scroll of the page at 390 px", overflow <= 0, overflow);
check("at 390 px the map comes first, with height", await ev("(() => { const m = document.querySelector('.mapwrap').getBoundingClientRect(), d = document.getElementById('detail').getBoundingClientRect(); return m.height > 300 && m.top < d.top; })()"));
await shot("citywide-390");
check("no console messages or script errors", messages.length === 0, messages);
ws.close(); chrome.kill();
if (failures.length) { console.error(`${failures.length} check(s) failed`); process.exit(1); }
