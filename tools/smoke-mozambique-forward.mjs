// Smoke test of the Chókwè forward-scenario page (site/mozambique/forward/), headless Chrome over CDP.
//   node tools/smoke-mozambique-forward.mjs <out dir> [page url]
// Checks: the page becomes ready; the reference value in data/forward.json is reproduced through the page; every cell
// is drawn; the period, the colouring and the variable can be changed; the JRC view works; no sideways scroll at
// 390 px; no page errors. Writes screenshots to <out dir>.
import { spawn } from "node:child_process";
import { mkdirSync, writeFileSync } from "node:fs";

const [out = "/tmp/smoke-mozambique-forward", url = "http://127.0.0.1:8000/mozambique/forward/"] = process.argv.slice(2);
mkdirSync(out, { recursive: true });
const port = 9463;
const chrome = spawn("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", ["--headless=new", "--use-angle=swiftshader",
  "--enable-unsafe-swiftshader", `--remote-debugging-port=${port}`, "--window-size=1440,900", `--user-data-dir=${out}/chrome`, "about:blank"]);
const done = (code) => { chrome.kill(); process.exit(code); };
setTimeout(() => { console.log("FAIL: timed out"); done(2); }, 120000);
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let targets;
for (let i = 0; i < 50 && !targets; i++) { try { targets = await (await fetch(`http://127.0.0.1:${port}/json`)).json(); } catch { await sleep(200); } }
const ws = new WebSocket(targets.find((t) => t.type === "page").webSocketDebuggerUrl);
await new Promise((r) => (ws.onopen = r));
let id = 0; const waiting = new Map(); const errors = [];
ws.onmessage = (e) => {
  const m = JSON.parse(e.data);
  if (waiting.has(m.id)) { waiting.get(m.id)(m); waiting.delete(m.id); }
  if (m.method === "Runtime.exceptionThrown") errors.push(m.params.exceptionDetails.exception?.description || m.params.exceptionDetails.text);
};
const send = (method, params = {}) => new Promise((r) => { const i = ++id; waiting.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });
const ev = async (e) => (await send("Runtime.evaluate", { expression: e, returnByValue: true, awaitPromise: true })).result?.result?.value;
const shot = async (name) => { const s = await send("Page.captureScreenshot", { format: "png" }); writeFileSync(`${out}/${name}.png`, Buffer.from(s.result.data, "base64")); };
const size = (width, height) => send("Emulation.setDeviceMetricsOverride", { width, height, deviceScaleFactor: 1, mobile: width < 600 });

let failed = 0;
const check = (name, ok, detail = "") => { console.log(`${ok ? "ok  " : "FAIL"} ${name}${detail ? `: ${detail}` : ""}`); if (!ok) failed++; };

await send("Page.enable"); await send("Runtime.enable");
await size(1440, 900);
await send("Page.navigate", { url });
let ready = false;
for (let i = 0; i < 100 && !ready; i++) { await sleep(300); ready = (await ev("document.body.dataset.ready")) === "1"; }
check("page ready", ready, await ev("document.body.dataset.error || ''"));
if (!ready) done(1);
await sleep(2500);

const ref = JSON.parse(await ev("JSON.stringify({want: __forward.data.reference, got: __forward.reference()})"));
check("reference reproduced through the page", ref.got.first === ref.want.first && ref.got.last === ref.want.last && ref.got.change === ref.want.change, JSON.stringify(ref.got));
const river = JSON.parse(await ev("JSON.stringify({n: __forward.data.variables[0].cell_count, stops: __forward.data.variables[0].stops.length, max: +document.getElementById('period').max})"));
check("slider has one stop per 10 years", river.max === river.stops - 1, `${river.stops} stops`);
check("cells drawn", (await ev("__forward.drawn()")) > 0, `${await ev("__forward.drawn()")} map features for ${river.n} cells`);
check("headline names the town cell", /town/.test(await ev("document.getElementById('figure').textContent")));
check("chart drawn", (await ev("document.querySelectorAll('#chart circle').length")) > 3);
await shot("1-first-year");

await ev("__forward.setIndex(__forward.data.variables[0].periods.length - 1)"); await sleep(800);
check("last period shown", (await ev("document.getElementById('period-now').textContent")) === (await ev("__forward.data.variables[0].periods.at(-1).label")));
const colours = await ev("new Set(__forward.data.variables[0].cells.map((c) => __forward.colourOf(c.id))).size");
check("several depth classes on the map", colours >= 4, `${colours} colours`);
await shot("2-last-year");

await ev("__forward.setMode('change')"); await sleep(800);
check("legend shows change", /Change since/.test(await ev("document.getElementById('legend').textContent")));
await shot("3-change");

await ev("__forward.setShow('crc:rx1day')"); await sleep(1200);
check("rain cells are coarser", (await ev("__forward.state.show")) === "crc:rx1day" && /km²/.test(await ev("document.getElementById('chip').textContent")), await ev("document.getElementById('chip').textContent"));
check("rain cell chosen at the town", !!(await ev("__forward.state.cell['crc:rx1day']")));
await shot("4-rain");

await ev("__forward.setShow('jrc')"); await sleep(1200);
check("JRC view: period control off", await ev("document.getElementById('period-sec').classList.contains('off')"));
await shot("5-jrc");

await ev("__forward.setShow('crc:rflood'); __forward.setMode('level'); document.getElementById('jrc-image').click()"); await sleep(2500);
await shot("6-jrc-image-underneath");
await ev("document.getElementById('jrc-image').click()");

// the paired loss run: the section, its reference figures and its map layer
const loss = JSON.parse(await ev("JSON.stringify(__forward.loss ? {ref: __forward.loss.reference, first: __forward.loss.years[0].loss_cost_pct, last: __forward.loss.years.at(-1).loss_cost_pct} : null)"));
check("loss data loaded", !!loss);
if (loss) {
  const tiles = await ev("document.getElementById('loss-tiles').textContent");
  check("loss tiles show the first and last year's figures", tiles.includes(`${loss.ref.book_first_pct.toFixed(1)}%`) && tiles.includes(`${loss.ref.book_last_pct.toFixed(1)}%`), tiles.slice(0, 80));
  check("loss chart drawn", (await ev("document.querySelectorAll('#loss-chart circle').length")) >= 6);
  check("placeholder marked", (await ev("document.querySelectorAll('#loss .p').length")) > 0);
  await ev("__forward.setShow('loss')"); await sleep(1200);
  const got = JSON.parse(await ev("JSON.stringify({first: __forward.valueOf(__forward.loss.reference.cell, 0, 'loss'), last: __forward.valueOf(__forward.loss.reference.cell, __forward.loss.years.length - 1, 'loss')})"));
  check("loss reference reproduced through the page", got.first === loss.ref.first && got.last === loss.ref.last, JSON.stringify(got));
  await shot("6b-loss-layer");
  await ev("document.getElementById('loss').scrollIntoView()"); await sleep(600); await shot("6c-loss-section");
  await ev("window.scrollTo(0, 0); __forward.setShow('crc:rflood')"); await sleep(600);
}
check("header lists this page", (await ev("document.querySelector('.pages a[aria-current]')?.textContent || ''")).includes("Future climate"));

await size(390, 844); await send("Page.reload"); ready = false;
for (let i = 0; i < 100 && !ready; i++) { await sleep(300); ready = (await ev("document.body.dataset.ready")) === "1"; }
await sleep(2000);
check("no sideways scroll at 390 px", await ev("document.documentElement.scrollWidth <= window.innerWidth"), `${await ev("document.documentElement.scrollWidth")} px`);
await shot("7-phone");
await ev("document.querySelector('.pane').scrollIntoView()"); await sleep(500); await shot("8-phone-panel");

check("no page errors", errors.length === 0, errors.join(" | "));
console.log(failed ? `${failed} check(s) failed` : "all checks passed");
done(failed ? 1 : 0);
