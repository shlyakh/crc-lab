// Smoke test of the Explorer's "Future climate" datasets (site/mozambique/, forward trial), headless Chrome over CDP.
//   node tools/smoke-mozambique-future.mjs <out dir> [explorer url]
// Checks: the datasets are in the catalogue and load only when switched on; cells are drawn; the period slider and the
// colouring change the map; the Here tab names the CRC Open cell under a point with every period; the loss layer and
// the province figure appear when the loss file is there; the address keeps the period. Screenshots go to <out dir>.
import { spawn } from "node:child_process";
import { mkdirSync, rmSync, writeFileSync } from "node:fs";

const [out = "/tmp/smoke-mozambique-future", url = "http://127.0.0.1:8000/mozambique/"] = process.argv.slice(2);
mkdirSync(out, { recursive: true }); rmSync(`${out}/chrome`, { recursive: true, force: true });
const port = Number(process.env.CDP_PORT) || 9467;
const chrome = spawn(process.env.CHROME || "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", ["--headless=new", "--use-angle=swiftshader",
  "--enable-unsafe-swiftshader", `--remote-debugging-port=${port}`, "--window-size=1440,900", `--user-data-dir=${out}/chrome`, "about:blank"]);
const done = (code) => { chrome.kill(); process.exit(code); };
setTimeout(() => { console.log("FAIL: timed out"); done(2); }, 150000);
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
let failed = 0;
const check = (name, ok, detail = "") => { console.log(`${ok ? "ok  " : "FAIL"} ${name}${detail ? `: ${detail}` : ""}`); if (!ok) failed++; };
const ready = async () => { for (let i = 0; i < 120; i++) { await sleep(300); if ((await ev("document.body.dataset.ready")) === "1") return true; } return false; };
const toggle = (key) => ev(`(() => { const b = document.querySelector('.ds[data-key="${key}"] input[data-act=toggle]'); b.click(); })()`);

await send("Page.enable"); await send("Runtime.enable");
await send("Emulation.setDeviceMetricsOverride", { width: 1440, height: 900, deviceScaleFactor: 1, mobile: false });
await send("Page.navigate", { url });
check("page ready", await ready());
await sleep(2500);
check("four future-climate datasets in the catalogue", (await ev("document.querySelectorAll('.ds[data-key^=fc-]').length")) === 4);
check("nothing loaded before a dataset is switched on", (await ev("__mozambique.forward()")) == null);

await toggle("fc-rflood");
let loaded = false; for (let i = 0; i < 100 && !loaded; i++) { await sleep(300); loaded = await ev("!!__mozambique.forward()"); }
check("the cells load when a dataset is switched on", loaded);
await sleep(2500);
const river = JSON.parse(await ev("JSON.stringify((() => { const v = __mozambique.forward().vars.get('crc:rflood'); return { cells: v.cell_count, res: v.resolution, periods: v.periods.map((p) => p.start) }; })())"));
check("river flood cells are on the map", (await ev("__mozambique.visible().includes('fc-rflood')")) && (await ev("__mozambique.map().querySourceFeatures('fc-rflood').length")) > 0, `${river.cells} cells, H3 resolution ${river.res}`);
check("the row shows the period, a legend and the two controls", await ev("!!document.querySelector('.ds[data-key=fc-rflood] [data-fy]') && !!document.querySelector('.ds[data-key=fc-rflood] .ds-key') && !!document.querySelector('.ds[data-key=fc-rflood] [data-act=fy]') && !!document.querySelector('.ds[data-key=fc-rflood] [data-act=fmode]')"));
await toggle("depth"); await sleep(1200);  // the JRC depth image off, so the screenshots show the cells alone
await shot("1-river-first-year");

const colours = (k) => ev(`JSON.stringify((() => { const m = {}; for (const f of __mozambique.map().getSource('${k}').serialize().data.features) m[f.properties.colour] = (m[f.properties.colour] || 0) + 1; return m; })())`);
const before = await colours("fc-rflood");
await ev(`__mozambique.setFy(${river.periods.at(-1)})`); await sleep(1500);
const after = await colours("fc-rflood");
check("moving to the last period recolours the cells", before !== after);
check("the badge and the status line show the last period", (await ev("document.querySelector('[data-fy=fc-rflood]').textContent")) === String(river.periods.at(-1)) && (await ev("document.getElementById('status').textContent")).includes(`(${river.periods.at(-1)})`));
await shot("2-river-last-year");
await ev("void __mozambique.map().jumpTo({ center: [33.0, -24.6], zoom: 8.2 })"); await sleep(2500);
await shot("2b-river-last-year-gaza");
await ev("__mozambique.setFmode('change')"); await sleep(1200);
check("colour by change: the legend says so", /change since/.test(await ev("document.querySelector('.ds[data-key=fc-rflood] .ds-key').textContent")));
await shot("3-river-change");
await ev("__mozambique.setFmode('level')"); await sleep(500);

// Here: the cell under Chókwè town
await ev("__mozambique.inspect(33.01, -24.53)"); await sleep(2500);
const here = await ev("(document.getElementById('here-body') || {}).textContent || ''");
check("Here names the CRC Open cell and its resolution", /Cell h3:[0-9a-f]+ · H3 resolution 7/.test(here), here.match(/Cell h3:[0-9a-f]+[^C]{0,40}/)?.[0] || "");
check("Here lists every period of the river flood cell", river.periods.every((y) => here.includes(String(y))));
await shot("4-here");

await toggle("fc-rflood"); await toggle("fc-rx1day"); await sleep(2500);
check("rain cells are on the map and coarser", (await ev("__mozambique.visible().includes('fc-rx1day')")) && (await ev("__mozambique.forward().vars.get('crc:rx1day').resolution")) < river.res);
await shot("5-rain");
await toggle("fc-rx1day");

if (await ev("!!__mozambique.forward().LOSS")) {
  await toggle("fc-loss"); await sleep(2500);
  check("loss cells are on the map", (await ev("__mozambique.visible().includes('fc-loss')")) && (await ev("__mozambique.map().querySourceFeatures('fc-loss').length")) > 0);
  await ev("document.querySelector('.ds[data-key=fc-loss] [data-act=about]').click()"); await sleep(300);
  const about = await ev("document.querySelector('.ds[data-key=fc-loss] .ds-about').textContent");
  const want = JSON.parse(await ev("JSON.stringify(__mozambique.forward().LOSS.country.map((r) => r.loss_cost_pct))"));
  check("the loss dataset states the country's first and last figures and the placeholder", about.includes(`${want[0].toFixed(1)}%`) && about.includes(`${want.at(-1).toFixed(1)}%`) && about.includes("[P]"));
  await ev("__mozambique.inspect(33.01, -24.53)"); await sleep(2000);
  check("Here gives the province's loss figures", await ev("!!document.querySelector('[data-here=fc-prov]')"));
  await shot("6-loss");
} else console.log("note: no country_loss.json, the loss checks are skipped");

check("the address keeps the period", /fy=\d{4}/.test(await ev("location.hash")), await ev("location.hash.slice(0, 120)"));
check("no page errors", errors.length === 0, errors.join(" | "));
console.log(failed ? `${failed} check(s) failed` : "all checks passed");
done(failed ? 1 : 0);
