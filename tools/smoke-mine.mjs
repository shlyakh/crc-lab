// Headless check of the flood "my building" page (docs/flood/my-building-brief.md). Needs the network: it asks the
// live address search and the city's API, so it is run by hand and never in CI.
//   python3 -m http.server 8772 --bind 127.0.0.1 --directory site   (in another shell)
//   node tools/smoke-mine.mjs <out dir> [url]
// Exits 1 on a failed check, a console message or a script error; writes screenshots to <out dir>.
import { spawn } from "node:child_process";
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";

const CHROME = process.env.CHROME || "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const [S, URL = "http://127.0.0.1:8772/flood/mine/"] = process.argv.slice(2);
const port = Number(process.env.CDP_PORT) || 9343; mkdirSync(S, { recursive: true });
const chrome = spawn(CHROME, ["--headless=new", "--disable-gpu", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--no-sandbox", `--remote-debugging-port=${port}`, `--user-data-dir=${S}/cdp-profile-mine`, "about:blank"], { stdio: "ignore" });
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
const lookup = async (text) => {
  const before = await ev("window.__mine.state.done || 0");
  await ev(`window.__mine.lookUp(${JSON.stringify(text)})`);
  for (let i = 0; i < 480; i++) { await sleep(250); if ((await ev("window.__mine.state.done || 0")) > before) break; }
  await sleep(200);
  return JSON.parse(await ev("JSON.stringify({bin: window.__mine.state.bin, match: window.__mine.state.match, rec: window.__mine.state.rec, label: window.__mine.state.place && window.__mine.state.place.label, tier: document.getElementById('tier').textContent, depths: [...document.querySelectorAll('#depths .cl')].map(e => e.textContent), msg: document.getElementById('record-msg').textContent + document.getElementById('search-msg').textContent})"));
};
const setField = (key, value) => ev(`(() => { const e = document.getElementById("f-${key}"); e.value = ${JSON.stringify(String(value))}; e.dispatchEvent(new Event("input")); return true; })()`);
const loss = async () => JSON.parse(await ev("JSON.stringify(window.__mine.currentLoss())"));

await size(1440, 900); await open();
check("page loaded", (await ev("document.body.dataset.ready")) === "1", await ev("document.body.dataset.error"));
check("the shared header marks My building", (await ev("document.querySelector('.pages a[aria-current]')?.textContent")) === "My building", await ev("document.querySelector('.pages a[aria-current]')?.textContent"));
check("the page says Draft", await ev("/Draft/.test(document.querySelector('.note-draft').textContent)"));

// 1. one address per borough, expected BIN (BINs from the address search, 2026-12-06)
for (const [q, bin] of [["120 Broadway, Manhattan", "1001026"], ["350 Jay Street, Brooklyn", "3000259"], ["37-01 Main Street, Queens", "4112476"], ["851 Grand Concourse, Bronx", "2002869"]]) {
  const r = await lookup(q);
  check(`${q}: BIN ${bin}, matched by BIN`, r.bin === bin && r.match === "bin", r);
}
const si = await lookup("10 Richmond Terrace, Staten Island");
check("10 Richmond Terrace: no row for its BIN, so matched by location or reported", /^location:/.test(si.match) || /No building found/.test(await ev("document.getElementById('match').textContent")), si);

// 2. flooded and dry
const wet = await lookup("149 Baltic Street, Brooklyn");
check("149 Baltic Street reads deep flooding in the most frequent storm", wet.bin === "3003316" && /Deep/.test(wet.depths[0]), wet);
await shot("flooded-1440");
for (let i = 0; i < 60 && /Counting/.test(await ev("document.getElementById('complaints').textContent")); i++) await sleep(500);
check("311 reports line is filled", /311 reports within 200 m since January 2020: \d+ of street flooding, \d+ of sewer backup/.test(await ev("document.getElementById('complaints').textContent")), await ev("document.getElementById('complaints').textContent"));
const dry = await lookup("851 Grand Concourse, Bronx");
check("851 Grand Concourse reads no flooding in every storm", dry.depths.length === 4 && dry.depths.every((d) => /No flooding mapped/.test(d)), dry.depths);

check("851 Grand Concourse has no storm-tide estimate", /no storm-tide estimate/.test(await ev("document.getElementById('coastal').textContent")));

// coastal: storm tide in Red Hook (FEMA zone AE)
const rh = await lookup("147 Van Brunt Street, Brooklyn");
const coastalText = await ev("document.getElementById('coastal').textContent");
check("147 Van Brunt Street: FEMA zone AE with a base flood elevation, and storm-tide depths", rh.bin === "3004841" && /zone AE/.test(coastalText) && /base flood elevation/.test(coastalText) && /1 in 100 years/.test(coastalText), { bin: rh.bin, coastalText: coastalText.slice(0, 300) });
const cRows = JSON.parse(await ev("JSON.stringify([...document.querySelectorAll('#coastal-cost tr')].map(r => r.textContent))"));
check("storm-tide table: three storms and an expected loss a year, with figures", cRows.length === 5 && /Expected loss a year/.test(cRows[4]) && /%/.test(cRows[2]), cRows);
const cl = JSON.parse(await ev("JSON.stringify(window.__mine.currentCoastal())"));
check("storm-tide damage never falls as the storm gets rarer", cl.rows.every((r, i) => i === 0 || r.ratio.central >= cl.rows[i - 1].ratio.central) && cl.eal.high >= cl.eal.central, cl);
for (let i = 0; i < 40 && !(await ev("!!(window.MineMap && window.MineMap.state && window.MineMap.state.loaded && window.MineMap.state.loaded.length > 0)")); i++) await sleep(500);
check("the map loaded flood tiles around the building", await ev("!!(window.MineMap && window.MineMap.state && window.MineMap.state.loaded && window.MineMap.state.loaded.length > 0)"), await ev("JSON.stringify(window.MineMap && window.MineMap.state ? Object.keys(window.MineMap.state) : null)"));
// the map stays flat: a right-drag, a ctrl-drag and a shift-arrow neither turn nor tilt it
{
  const box = JSON.parse(await ev("JSON.stringify(document.querySelector('#map-wrap .mm-map').getBoundingClientRect())"));
  await ev("document.querySelector('#map-wrap .mm-map').scrollIntoView({block: 'center'})"); await sleep(300);
  const b = JSON.parse(await ev("JSON.stringify(document.querySelector('#map-wrap .mm-map').getBoundingClientRect())"));
  const x = b.x + b.width / 2, y = b.y + b.height / 2;
  const drag = async (button, modifiers) => {
    await send("Input.dispatchMouseEvent", { type: "mousePressed", x, y, button, buttons: button === "right" ? 2 : 1, clickCount: 1, modifiers });
    for (let k = 1; k <= 8; k++) { await send("Input.dispatchMouseEvent", { type: "mouseMoved", x: x + k * 15, y: y - k * 12, button, buttons: button === "right" ? 2 : 1, modifiers }); await sleep(30); }
    await send("Input.dispatchMouseEvent", { type: "mouseReleased", x: x + 120, y: y - 96, button, buttons: 0, clickCount: 1, modifiers });
    await sleep(400);
  };
  await drag("right", 0); await drag("left", 2);
  await ev("document.querySelector('#map-wrap .mm-map canvas').focus()");
  for (const key of ["ArrowLeft", "ArrowUp"]) { await send("Input.dispatchKeyEvent", { type: "keyDown", key, code: key, modifiers: 8, windowsVirtualKeyCode: key === "ArrowLeft" ? 37 : 38 }); await send("Input.dispatchKeyEvent", { type: "keyUp", key, code: key, modifiers: 8, windowsVirtualKeyCode: key === "ArrowLeft" ? 37 : 38 }); }
  await sleep(600);
  const v = JSON.parse(await ev("JSON.stringify(window.MineMap.view())"));
  check("the map stays flat: no turn, no tilt", v && v.pitch === 0 && v.bearing === 0 && v.maxPitch === 0, { v, box });
}
await shot("coastal-1440");

// 3. placeholder BIN goes to the location match
const gi = await lookup("Governors Island");
check("Governors Island (BIN 1000000) is never matched by BIN", gi.match !== "bin" && gi.bin !== "1000000", gi);

// 4. detailed tier
const jay = await lookup("350 Jay Street, Brooklyn");
check("350 Jay Street shows the detailed-tier label", /Detailed model available/.test(jay.tier), jay.tier);

// 5. raising the floor never raises damage; open-ended class shows "at least"
await lookup("149 Baltic Street, Brooklyn");
await setField("occupancy", "RES1"); await setField("storeys", 2); await setField("basement", "Y");
let prev = null, monotone = true, anyNumber = false;
for (const ft of [-2, 0, 0.5, 1, 2, 3, 5, 8]) {
  await setField("ffh_ft", ft);
  const rows = await loss();
  const v = rows[0].low; if (v != null) anyNumber = true;
  if (prev != null && v != null && v > prev + 1e-12) monotone = false;
  prev = v ?? prev;
}
check("damage never rises as the floor is raised", monotone && anyNumber);
check("deep flooding is shown as 'at least'", /at least/.test(await ev("document.querySelector('#cost tr[data-id] td.big').textContent")));
await setField("value_usd", 900000);
check("a value shows dollars", /\$/.test(await ev("document.querySelector('#cost tr[data-id] td:last-child').textContent")));
const csvText = await ev("window.__mine.csv()");
const lines = csvText.trim().split(/\r\n/);
check("the correction has a header and one row per changed field", lines.length === 1 + (await ev("window.__mine.changes().length")) && lines.length > 1, lines);

// 6. 380 px
await size(380, 800); await open(URL + "?q=" + encodeURIComponent("149 Baltic Street, Brooklyn"));
for (let i = 0; i < 40; i++) { await sleep(250); if (await ev("!document.getElementById('result').hidden")) break; }
check("no sideways scroll at 380 px", (await ev("document.documentElement.scrollWidth")) <= 380, await ev("document.documentElement.scrollWidth"));
await shot("flooded-380");
await size(1440, 900);

// 7. one service blocked at a time
await send("Network.setBlockedURLs", { urls: ["*geosearch.planninglabs.nyc*"] }); await open();
await ev("window.__mine.lookUp('149 Baltic Street, Brooklyn')"); await sleep(4000);
check("address search blocked: a plain message", /did not answer/.test(await ev("document.getElementById('search-msg').textContent")), await ev("document.getElementById('search-msg').textContent"));
await send("Network.setBlockedURLs", { urls: ["*data.cityofnewyork.us*"] }); await open();
// while the city's table does not answer, the page says what it is doing and that it is trying again
const seen = new Set(); const doneBefore = await ev("window.__mine.state.done || 0");
await ev("window.__mine.lookUp('149 Baltic Street, Brooklyn'); true");
for (let i = 0; i < 480 && (await ev("window.__mine.state.done || 0")) <= doneBefore; i++) {
  seen.add(await ev("document.getElementById('progress').hidden ? '' : document.getElementById('progress-text').textContent + (document.getElementById('go').disabled ? ' [button off]' : '')"));
  await sleep(100);
}
const seenText = [...seen].filter(Boolean);
check("while loading, the page names the step and says when it is trying again, with the button off",
  seenText.some((t) => /Finding the address.*button off/.test(t)) && seenText.some((t) => /slow to answer; trying again \(\d of \d\)/.test(t)), seenText);
check("after loading, the progress line is gone and Look up works again", await ev("document.getElementById('progress').hidden && !document.getElementById('go').disabled"));
await sleep(3000);
const cut = { note: "the lookup above" };
const cutDepth = JSON.parse(await ev("JSON.stringify([...document.querySelectorAll('#depths .cl')].map(e => e.textContent))"));
check("city API blocked: a plain message and the flood classes still show", /did not answer/.test(await ev("document.getElementById('record-msg').textContent")) && /Deep/.test(cutDepth[0] || ""), { cut, cutDepth });
await send("Network.setBlockedURLs", { urls: [] });
// expected while blocking: the browser logs the blocked requests
const real = messages.filter((m) => !/ERR_BLOCKED_BY_CLIENT|Failed to load resource|net::/.test(m));
check("no script errors", real.length === 0, real);
console.log(failures.length ? `${failures.length} check(s) failed` : "all checks passed");
process.exit(failures.length ? 1 : 0);
