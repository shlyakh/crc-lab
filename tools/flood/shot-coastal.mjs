// Screenshot of the flood page's coastal section, opening and headline table (stage C7 record figure).
//   node tools/flood/shot-coastal.mjs <out.png> [url]   (url: the flood page, served from site/)
// Chrome DevTools protocol, no npm dependencies, the route of tools/smoke-flood.mjs. Exits 1 when the
// section does not draw or the page logs an error.
import { spawn } from "node:child_process";
import { mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

const CHROME = process.env.CHROME || "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const [OUT, URL = "http://127.0.0.1:8770/flood/"] = process.argv.slice(2);
const port = Number(process.env.CDP_PORT) || 9348;
const profile = mkdtempSync(join(tmpdir(), "shot-coastal-"));
const chrome = spawn(CHROME, ["--headless=new", "--disable-gpu", "--no-sandbox", `--remote-debugging-port=${port}`, `--user-data-dir=${profile}`, "about:blank"], { stdio: "ignore" });
const done = (code) => { try { chrome.kill(); } catch {} try { rmSync(profile, { recursive: true, force: true }); } catch {} process.exit(code); };
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let targets; for (let i = 0; i < 50 && !targets; i++) { try { targets = await (await fetch(`http://127.0.0.1:${port}/json`)).json(); } catch { await sleep(200); } }
if (!targets) { console.error("Chrome did not start"); done(1); }
const ws = new WebSocket(targets.find((t) => t.type === "page").webSocketDebuggerUrl); await new Promise((r) => (ws.onopen = r));
let id = 0; const pending = new Map(); const errors = [];
ws.onmessage = (ev) => { const m = JSON.parse(ev.data);
  if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); }
  if (m.method === "Runtime.exceptionThrown") errors.push(m.params.exceptionDetails.text);
  if (m.method === "Runtime.consoleAPICalled" && m.params.type === "error") errors.push(m.params.args.map((a) => a.value ?? a.description).join(" ")); };
const send = (method, params = {}) => new Promise((r) => { const i = ++id; pending.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });
const ev = async (e) => (await send("Runtime.evaluate", { expression: e, returnByValue: true, awaitPromise: true })).result?.result?.value;
await send("Runtime.enable"); await send("Page.enable"); await send("Network.setCacheDisabled", { cacheDisabled: true });
await send("Emulation.setDeviceMetricsOverride", { width: 1280, height: 900, deviceScaleFactor: 1, mobile: false });
await send("Page.navigate", { url: URL });
for (let i = 0; i < 75; i++) { await sleep(200); if (await ev("document.body.dataset.coastal || ''")) break; }
await sleep(500);
if ((await ev("document.body.dataset.coastal")) !== "1") { console.error("coastal section did not draw", errors); done(1); }
const box = await ev("(() => { const a = document.getElementById('coastal').getBoundingClientRect(), b = document.getElementById('coastal-benchmarks').getBoundingClientRect(); return { x: a.left + scrollX, y: a.top + scrollY, w: a.width, h: b.bottom - a.top + 8 }; })()");
const s = await send("Page.captureScreenshot", { format: "png", captureBeyondViewport: true, clip: { x: Math.max(0, box.x - 8), y: box.y - 8, width: box.w + 16, height: box.h + 8, scale: 1 } });
writeFileSync(OUT, Buffer.from(s.result.data, "base64"));
if (errors.length) { console.error(errors); done(1); }
ws.close(); done(0);
