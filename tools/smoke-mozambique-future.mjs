// Smoke test of the Explorer's "Future climate" datasets (site/mozambique/explorer/, forward trial), headless Chrome over CDP.
//   node tools/smoke-mozambique-future.mjs <out dir> [explorer url]
// Checks: the datasets are in the catalogue and load only when switched on; cells are drawn; the period slider and the
// colouring change the map; the Here tab names the CRC Open cell under a point with every period; the loss layer and
// the province figure appear when the loss file is there; the address keeps the period. Screenshots go to <out dir>.
import { spawn } from "node:child_process";
import { mkdirSync, rmSync, writeFileSync } from "node:fs";

const [out = "/tmp/smoke-mozambique-future", url = "http://127.0.0.1:8000/mozambique/explorer/"] = process.argv.slice(2);
mkdirSync(out, { recursive: true }); rmSync(`${out}/chrome`, { recursive: true, force: true });
const port = Number(process.env.CDP_PORT) || 9467;
const chrome = spawn(process.env.CHROME || "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", ["--headless=new", "--use-angle=swiftshader",
  "--enable-unsafe-swiftshader", `--remote-debugging-port=${port}`, "--window-size=1440,900", `--user-data-dir=${out}/chrome`, "about:blank"]);
const done = (code) => { chrome.kill(); process.exit(code); };
setTimeout(() => { console.log("FAIL: timed out"); done(2); }, 240000);
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let targets;
for (let i = 0; i < 50 && !targets; i++) { try { targets = await (await fetch(`http://127.0.0.1:${port}/json`)).json(); } catch { await sleep(200); } }
const ws = new WebSocket(targets.find((t) => t.type === "page").webSocketDebuggerUrl);
await new Promise((r) => (ws.onopen = r));
let id = 0; const waiting = new Map(); const errors = []; const requests = new Map();
ws.onmessage = (e) => {
  const m = JSON.parse(e.data);
  if (waiting.has(m.id)) { waiting.get(m.id)(m); waiting.delete(m.id); }
  if (m.method === "Runtime.exceptionThrown") errors.push(m.params.exceptionDetails.exception?.description || m.params.exceptionDetails.text);
  // console errors and failed requests too (review of 22 Dec 2026): a missing data file is a 404 from our own site. Outside
  // hosts are left out by address only (as tools/lib-cdp.mjs OUTSIDE_HOSTS)
  if (m.method === "Runtime.consoleAPICalled" && m.params.type === "error") errors.push(`console: ${m.params.args.map((a) => a.value ?? a.description).join(" ").slice(0, 300)}`);
  if (m.method === "Log.entryAdded" && m.params.entry.level === "error" && !/favicon|openfreemap\.org|eox\.at|elevation-tiles-prod/.test(m.params.entry.url || m.params.entry.text)) errors.push(`${m.params.entry.source}: ${m.params.entry.text} ${m.params.entry.url || ""}`);
  if (m.method === "Network.loadingFailed" && !m.params.canceled && !/favicon|openfreemap\.org|eox\.at|elevation-tiles-prod/.test(requests.get(m.params.requestId) || "")) errors.push(`request failed: ${m.params.errorText} ${requests.get(m.params.requestId) || ""}`);
  if (m.method === "Network.requestWillBeSent") requests.set(m.params.requestId, m.params.request.url);
};
const send = (method, params = {}) => new Promise((r) => { const i = ++id; waiting.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });
// A thrown or rejected expression (review of 22 Dec 2026; a rejection used to come back as {}): ev() keeps the page's error
// and returns undefined, and the next check fails with that error shown; one left at the end fails the run.
const evErrors = [];
const ev = async (e) => { const r = await send("Runtime.evaluate", { expression: e, returnByValue: true, awaitPromise: true }), x = r.result?.exceptionDetails;
  if (x || r.error) { evErrors.push(`${String(x ? x.exception?.description || x.text : r.error.message).split("\n")[0]} (in: ${e.replace(/\s+/g, " ").slice(0, 120)})`); return undefined; }
  return r.result?.result?.value; };
const shot = async (name) => { const s = await send("Page.captureScreenshot", { format: "png" }); writeFileSync(`${out}/${name}.png`, Buffer.from(s.result.data, "base64")); };
let failed = 0;
const check = (name, ok, detail = "") => { const errs = evErrors.splice(0), pass = !!ok && !errs.length;
  console.log(`${pass ? "ok  " : "FAIL"} ${name}${errs.length ? ` — an expression threw or could not be returned: ${errs.join(" | ")}` : detail ? `: ${detail}` : ""}`); if (!pass) failed++; };
const ready = async () => { for (let i = 0; i < 120; i++) { await sleep(300); if ((await ev("document.body && document.body.dataset.ready")) === "1") return true; } return false; };
const toggle = (key) => ev(`(() => { const b = document.querySelector('.ds[data-key="${key}"] input[data-act=toggle]'); b.click(); })()`);

await send("Page.enable"); await send("Runtime.enable"); await send("Log.enable"); await send("Network.enable");
await send("Emulation.setDeviceMetricsOverride", { width: 1440, height: 900, deviceScaleFactor: 1, mobile: false });
await send("Page.navigate", { url });
check("page ready", await ready());
await sleep(2500);
check("five future-climate datasets in the catalogue, coastal flood among them", (await ev("document.querySelectorAll('.ds[data-key^=fc-]').length")) === 5 && (await ev("!!document.querySelector('.ds[data-key=fc-cflood]')")));
check("the header names the project Mozambique Floods and the page Risk Explorer, with no separate trial page", (await ev("document.querySelector('.proj[aria-current]').textContent")) === "Mozambique Floods"
  && (await ev("JSON.stringify([...document.querySelectorAll('.pages a')].map((a) => a.textContent))")) === JSON.stringify(["Outlook", "Full Story", "Risk Explorer", "Report"]));
check("nothing loaded before a dataset is switched on", (await ev("__mozambique.forward()")) == null);

await toggle("fc-rflood");
let loaded = false; for (let i = 0; i < 100 && !loaded; i++) { await sleep(300); loaded = await ev("!!(window.__mozambique && __mozambique.forward())"); }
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
// how often today's 1 in 100 returns: the third colouring, on the last period
await ev("__mozambique.setFmode('shift')"); await sleep(1200);
const shiftKey = await ev("document.querySelector('.ds[data-key=fc-rflood] .ds-key').textContent");
check("colour by return period: the legend names the first period's level and the classes", /how often the level of 2025 returns/.test(shiftKey) && /more often than once in 20 years/.test(shiftKey) && /or more rarely/.test(shiftKey), shiftKey.slice(0, 160));
const shiftCols = JSON.parse(await colours("fc-rflood"));
check("colour by return period: the cells take more than one class", Object.keys(shiftCols).length >= 3, JSON.stringify(shiftCols));
check("the address keeps the colouring", /fmode=shift/.test(await ev("location.hash")));
await ev("void __mozambique.map().jumpTo({ center: [35.5, -18.5], zoom: 5.2 })"); await sleep(2500);
await shot("3b-river-return-period");
await ev("__mozambique.setFmode('level')"); await sleep(500);

// the return period and decade picker: river flood follows the toolbar's return period, from the decade files
{
  const D = JSON.parse(await ev("JSON.stringify((() => { const d = __mozambique.forward().DEC; return d ? { rps: d.return_periods, m: d.footprint_m, rows: d.rows.map((r) => ({ rp: r.return_period, deep: r.cells_deep, km2: r.km2_deep })) } : null; })())"));
  check("the decade files are loaded and their return periods are the toolbar's", !!D && JSON.stringify(D.rps) === (await ev("JSON.stringify(__mozambique.layers.periods)")), D ? D.rps.join() : "no decade files");
  check("the river flood row has its own return period picker and the toolbar's badge", (await ev("document.querySelectorAll('.ds[data-key=fc-rflood] [data-act=frp] option').length")) === D.rps.length && (await ev("!!document.querySelector('.ds[data-key=fc-rflood] .ds-rp:not([data-fy])')")));
  const tok = (t) => ev(`MozDesign.css('${t}')`);
  const last = river.periods.length - 1, rp = D.rps[1], row = D.rows.find((r) => r.rp === rp);
  await ev(`__mozambique.setFy(${river.periods[last]})`); await sleep(800);
  const at100 = await colours("fc-rflood");
  await ev("(() => { const s = document.querySelector('.ds[data-key=fc-rflood] [data-act=frp]'); s.value = '" + rp + "'; s.dispatchEvent(new Event('change', { bubbles: true })); })()"); await sleep(1500);
  const atRp = JSON.parse(await colours("fc-rflood")), c0 = await tok("--c0"), left = await tok("--mute"), nodata = await tok("--nodata");
  const deep = Object.entries(atRp).filter(([c]) => c !== c0 && c !== nodata).reduce((n, [, x]) => n + x, 0);
  check(`picking once in ${rp} years moves the toolbar and recolours the cells; the cells at ${D.m} m or deeper are those of decades.json`, (await ev("__mozambique.state.rp")) === rp && JSON.stringify(atRp) !== at100 && deep === row.deep[last], `${deep} drawn, ${row.deep[last]} in the file`);
  const key = await ev("document.querySelector('.ds[data-key=fc-rflood] .ds-key').textContent");
  check("the legend and the status line name the return period, and the colourings held for one return period are switched off", key.includes(`once in ${rp} years`) && (await ev("document.getElementById('status').textContent")).includes(`(${rp} years)`)
    && (await ev("[...document.querySelectorAll('.ds[data-key=fc-rflood] [data-act=fmode] option')].filter((o) => o.disabled).map((o) => o.value).join()")) === "change,shift", key.slice(0, 80));
  await ev("__mozambique.setFmode('spread')"); await sleep(1500);
  const spread = JSON.parse(await colours("fc-rflood")), key2 = await ev("document.querySelector('.ds[data-key=fc-rflood] .ds-key').textContent");
  const inNow = Object.entries(spread).filter(([c]) => c !== left && c !== nodata).reduce((n, [, x]) => n + x, 0);
  // a cell with no value in the first climate cannot be placed against it: it is drawn as "no value"
  const unplaced = await ev(`(() => { const d = __mozambique.forward().DEC, m = d.periods.length, r = d.return_periods.indexOf(${rp}) * m; return d.classes.filter((c) => c[r] === "-" && c[r + m - 1] !== "-" && Number(c[r + m - 1]) >= 2).length; })()`);
  check("colour by where the depth spreads: the legend says so, the cells take the first climate's colour and the later ones, and add up to the file's count", /spreads/.test(key2) && /first at/.test(key2) && Object.keys(spread).length >= 4 && inNow === row.deep[last] - unplaced, `${inNow} drawn, ${row.deep[last]} in the file, ${unplaced} with no value in the first climate`);
  await ev(`__mozambique.setFy(${river.periods[0]})`); await sleep(1200);
  const first = JSON.parse(await colours("fc-rflood"));
  check("in the first climate only the cells already that deep are drawn", Object.keys(first).filter((c) => c !== nodata).length === 1 && Object.entries(first).filter(([c]) => c !== nodata)[0][1] === row.deep[0], JSON.stringify(first));
  await ev(`__mozambique.setFy(${river.periods[last]})`); await sleep(800);
  check("the address keeps the colouring and the return period", /fmode=spread/.test(await ev("location.hash")) && new RegExp(`rp=${rp}\\b`).test(await ev("location.hash")));
  await ev("void __mozambique.map().jumpTo({ center: [33.0, -24.6], zoom: 7.4 })"); await sleep(2500);
  await shot("3c-river-spread-gaza");
  await ev("__mozambique.inspect(33.01, -24.53)"); await sleep(2500);
  check("Here: the cell's depth class for every return period and climate, with the map's choice boxed", (await ev("document.querySelectorAll('[data-here=fc-grid] tbody tr').length")) === D.rps.length
    && (await ev("document.querySelectorAll('[data-here=fc-grid] tbody td').length")) === D.rps.length * river.periods.length && (await ev("document.querySelectorAll('[data-here=fc-grid] td.at').length")) === 1);
  await ev("document.querySelector('[data-here=fc-grid]').scrollIntoView({ block: 'center' })"); await sleep(300);
  await shot("3d-here-grid");
  await ev("__mozambique.setFmode('level')"); await sleep(1000);
  await ev("void __mozambique.map().jumpTo({ center: [35.5, -18.5], zoom: 5.2 })"); await sleep(2000);
  await shot("3e-river-level-other-return-period");
  await ev("__mozambique.setTab('future')"); await sleep(800);
  const dtext = await ev("document.getElementById('insp-body').textContent"), int = (x) => x.toLocaleString("en-GB");
  check("Future tab: the area by return period and climate is that of decades.json", D.rows.every((r) => dtext.includes(int(r.km2[0])) && dtext.includes(int(r.km2[last]))) && (await ev("!!document.querySelector('[data-fig=future-decades]')")));
  await ev(`document.querySelector('#insp-body [data-act=fshow][data-rp="${D.rps[2]}"]').click()`); await sleep(1200);
  check("Future tab: Show on the map picks the row's return period and the spread colouring", (await ev("__mozambique.state.rp")) === D.rps[2] && (await ev("__mozambique.state.fmode")) === "spread");
  await ev("document.querySelector('[data-fig=future-decades]').scrollIntoView({ block: 'end' })"); await sleep(300);
  await shot("3f-future-decades");
  await ev("__mozambique.setFmode('level')"); await ev("__mozambique.setRp(100)"); await ev("__mozambique.setTab('here')"); await sleep(800);
}

// Here: the cell under Chókwè town
await ev("__mozambique.inspect(33.01, -24.53)"); await sleep(2500);
const here = await ev("(document.getElementById('here-body') || {}).textContent || ''");
check("Here names the CRC Open cell and its resolution", /Cell h3:[0-9a-f]+ · H3 resolution 7/.test(here), here.match(/Cell h3:[0-9a-f]+[^C]{0,40}/)?.[0] || "");
check("Here lists every period of the river flood cell", river.periods.every((y) => here.includes(String(y))));
await shot("4-here");

await toggle("fc-rflood"); await toggle("fc-rx1day"); await sleep(2500);
check("rain cells are on the map and coarser", (await ev("__mozambique.visible().includes('fc-rx1day')")) && (await ev("__mozambique.forward().vars.get('crc:rx1day').resolution")) < river.res);
await shot("5-rain");
await ev("__mozambique.setFmode('shift')"); await sleep(1500);
await shot("5b-rain-return-period");
await ev("__mozambique.setFmode('level')"); await toggle("fc-rx1day");
await toggle("fc-cflood"); await sleep(2500);
check("coastal flood cells are on the map", (await ev("__mozambique.visible().includes('fc-cflood')")) && (await ev("__mozambique.map().getSource('fc-cflood').serialize().data.features.length")) > 100);
await ev("void __mozambique.map().jumpTo({ center: [34.9, -19.8], zoom: 8.3 })"); await sleep(2500);
await shot("5c-coastal-beira");
await toggle("fc-cflood");

// the Future tab: the figures of the files
await ev("__mozambique.setTab('future')"); await sleep(800);
const fut = JSON.parse(await ev("JSON.stringify((() => { const F = __mozambique.forward(), r = F.vars.get('crc:rx1day').shift_summary, f = F.vars.get('crc:rflood').shift_summary; return { rain: r.median, river: f.median, loss: F.LOSS ? [F.LOSS.country[0].loss_cost_pct, F.LOSS.country.at(-1).loss_cost_pct] : null, limits: F.STORY ? F.STORY.limits.length : 0, provinces: F.LOSS ? F.LOSS.provinces.length : 0 }; })())"));
const futText = await ev("document.getElementById('insp-body').textContent");
check("Future tab: the median return periods of rain and river flood are those of country.json", (await ev("document.querySelector('[data-fig=future-rain-shift]').textContent")) === `1 in ${fut.rain}` && (await ev("document.querySelector('[data-fig=future-river-shift]').textContent")) === `1 in ${fut.river}`, [fut.rain, fut.river]);
if (fut.loss) check("Future tab: the country's loss, every province, the Chókwè figures and the limits", futText.includes(`${fut.loss[0].toFixed(1)}% → ${fut.loss[1].toFixed(1)}%`) && futText.includes("[P]") && !!(await ev("!!document.querySelector('[data-fig=future-chokwe]')"))
  && (await ev("document.querySelectorAll('[data-fig=future-limits] li').length")) === fut.limits && fut.limits > 0, futText.slice(0, 200));
await ev("document.querySelector('#insp-body [data-act=fshow][data-mode=shift]').click()"); await sleep(1500);
{ // the graphs of how often today's level returns: one per quantity, ending on the file's median
  const g = JSON.parse(await ev("JSON.stringify([...document.querySelectorAll('[data-fig=future-shift-charts] .fchart')].map((f) => [f.dataset.chart, f.querySelector('.end').textContent, f.querySelectorAll('.dot').length, !!f.querySelector('.band')]))"));
  const want = JSON.parse(await ev("JSON.stringify([...__mozambique.forward().vars.values()].filter((v) => v.shift_by_period).map((v) => [v.shift_by_period[v.shift_by_period.length - 1].median, v.shift_low, v.periods.length]))"));
  check("Future tab: a graph for each quantity, a point for each period, ending on the median of country.json", g.length === want.length && g.length >= 3 && g.every((x, i) => x[1] === `1 in ${want[i][0] <= want[i][1] ? `${want[i][1]} or less` : want[i][0]}` && x[2] === want[i][2] && x[3]), { g, want });
}
check("Future tab: Show on the map switches the dataset on, coloured by return period, at the last period", (await ev("__mozambique.state.fmode")) === "shift" && (await ev("__mozambique.visible().some((k) => k.startsWith('fc-'))")));
await shot("5d-future-tab");
await ev("__mozambique.setFmode('level')");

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
// the old address of the trial's page forwards here
await send("Page.navigate", { url: new URL("../forward/", url).href }); await sleep(4000);
check("the old address mozambique/forward/ forwards to the Risk Explorer, on the Future tab", (await ev("location.pathname.endsWith('/mozambique/explorer/')")) && /tab=future/.test(await ev("location.hash")), await ev("location.href"));
if (evErrors.length) check("no expression threw after the last check", true);
check("no page errors, console errors or failed requests", errors.length === 0, errors.join(" | "));
console.log(failed ? `${failed} check(s) failed` : "all checks passed");
done(failed ? 1 : 0);
