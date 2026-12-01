// Headless check of the flood page (FP9; Chrome DevTools protocol, no npm dependencies).
//   python3 -m http.server 8770 --bind 127.0.0.1 --directory site   (in another shell)
//   node tools/smoke-flood.mjs <out dir> [url]
// Exits 1 on a failed check, a console message or a script error; writes screenshots to <out dir>.
// F11 first part: there is no storm player yet (FP2), so "plays one storm" is not checked.
import { spawn } from "node:child_process";
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { aboutChecks } from "./smoke-about.mjs";

const CHROME = process.env.CHROME || "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const [S, URL = "http://127.0.0.1:8770/flood/"] = process.argv.slice(2);
const port = Number(process.env.CDP_PORT) || 9338; mkdirSync(S, { recursive: true });
const chrome = spawn(CHROME, ["--headless=new", "--disable-gpu", "--no-sandbox", `--remote-debugging-port=${port}`, `--user-data-dir=${S}/cdp-profile`, "about:blank"], { stdio: "ignore" });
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
const open = async (url = URL) => { await send("Page.navigate", { url }); for (let i = 0; i < 60; i++) { await sleep(200); if (await ev("document.body.dataset.ready || document.body.dataset.error || ''")) break; } await sleep(400); };
const failures = []; const check = (name, ok, got) => { console.log(`${ok ? "ok  " : "FAIL"} ${name}${ok ? "" : ` — got ${JSON.stringify(got)}`}`); if (!ok) failures.push(name); };
const close = (a, b, rel = 1e-6) => Math.abs(a - b) <= rel * Math.max(Math.abs(a), Math.abs(b));

const data = JSON.parse(readFileSync(new globalThis.URL("../site/flood/data/page.json", import.meta.url)));
const card = JSON.parse(readFileSync(new globalThis.URL("../site/flood/data/f11/rerun.json", import.meta.url)));
const lead = data.sites[data.lead];
await size(1440, 900); await open();
check("page loaded", (await ev("document.body.dataset.ready")) === "1", await ev("document.body.dataset.error"));
check("the page says it is a draft", data.draft && (await ev("!document.getElementById('draft-badge').hidden && /Draft/.test(document.getElementById('draft-note').textContent)")));
check("the question names the lead asset", (await ev("document.getElementById('question').textContent")).includes(lead.name));
check("the answer is the generated caption, with its limit", (await ev("document.getElementById('answer-text').textContent")) === data.captions.answer && (await ev("document.getElementById('answer-limit').textContent")).includes(data.captions.answer_limit));
check("the lead asset is selected first, with the demo's measure", (await ev("document.body.dataset.site")) === data.lead && (await ev("document.body.dataset.measure")) === data.question);
const charts = await ev("['fig-depth','fig-curves','fig-exceed','fig-breakeven'].map((id) => document.querySelectorAll('#' + id + ' svg.chart path[data-series]').length)");
check("the four card and break-even charts draw their lines", charts.every((n) => n > 0), charts);
check("the curve envelope draws the four families and the measure", (await ev("document.querySelectorAll('#fig-curves svg.chart path[data-series]').length")) === data.families.length + 1);
check("the depth chart uses the one depth scale (FP7)", await ev(`(() => { const fills = [...document.querySelectorAll('#fig-depth svg.chart rect')].map((r) => r.getAttribute('fill')); return ${JSON.stringify(data.depth_scale.colours)}.every((c) => fills.includes(c)); })()`));
const rows = await ev("document.querySelectorAll('#family-table tbody tr').length");
check("one table row per curve family", rows === data.families.length, rows);
// "3.1%" as a discount rate must carry its label; "1 in 33 years (3.1%)" is an annual probability, not a rate
const RATE_31 = "[...document.body.innerText.matchAll(/3\\.1%[^\\n]{0,40}/g)].filter((m) => !/\\b(1|year) in [\\d,]+( years)? \\($/.test(document.body.innerText.slice(Math.max(0, m.index - 24), m.index))).map((m) => m[0])";
check("3.1% is labelled 'not a FEMA rate' wherever it appears as a rate", await ev(`(() => { const hits = ${RATE_31}; return hits.length > 0 && hits.every((h) => /not a FEMA rate/i.test(h)); })()`), await ev(`${RATE_31}.filter((h) => !/not a FEMA rate/i.test(h))`));
check("every figure has a caption that states a limit", await ev("[...document.querySelectorAll('figure.fig')].every((f) => /Limit|limit|\\[P\\]/.test(f.querySelector('figcaption').textContent))"));
check("dollar figures on a placeholder are marked [P]", await ev("[...document.querySelectorAll('#tiles .tile')].filter((t) => /\\$/.test(t.querySelector('.v').textContent)).every((t) => /\\[P\\]/.test(t.textContent))"));
// break-even: the marks the page draws equal the points computed in Python (benefit_cost)
const ref = data.breakeven.reference[`${data.families[0].id}|${data.question}|0.07`];
const v7 = await ev("+document.querySelector('#fig-breakeven circle.be-dot[data-rate=\"0.07\"]')?.getAttribute('data-value')");
check("break-even value at BCR = 1 (7%) equals the one computed in Python", ref.value_at_bcr_1 && close(v7, ref.value_at_bcr_1), [v7, ref.value_at_bcr_1]);
const ref31 = data.breakeven.reference[`${data.families[0].id}|${data.question}|0.031`];
const v31 = await ev("+document.querySelector('#fig-breakeven circle.be-dot[data-rate=\"0.031\"]')?.getAttribute('data-value')");
check("break-even value at BCR = 1 (3.1%) equals the one computed in Python", ref31.value_at_bcr_1 && close(v31, ref31.value_at_bcr_1), [v31, ref31.value_at_bcr_1]);
check("the placeholder value range is shaded on the break-even view", await ev("[...document.querySelectorAll('#fig-breakeven svg.chart rect')].some((r) => r.getAttribute('fill') === 'var(--fd4)')"));
await shot("flood-1440");
// Demo 1 opening: two asset classes, both schematics loaded, numbers equal to page.json
const A = data.assets;
check("the asset-classes section comes before the lead-asset card, with a nav link", await ev("(() => { const a = document.getElementById('assets'), c = document.getElementById('card'); return !!a && !!(a.compareDocumentPosition(c) & Node.DOCUMENT_POSITION_FOLLOWING) && !!document.querySelector('nav.jump a[href=\"#assets\"]'); })()"));
// the schematics load lazily; since the answer-first opening (design step 3) they sit below the first screen
await ev("document.getElementById('assets').scrollIntoView()"); await sleep(1500);
const imgs = await ev("[...document.querySelectorAll('#assets figure.schematic img')].map((i) => [i.getAttribute('src'), i.complete && i.naturalWidth > 0])");
check("both schematics are on the page and load", imgs.length === 2 && imgs.every(([, ok]) => ok) && imgs[0][0] === A.schematics.files.substation.svg && imgs[1][0] === A.schematics.files.building.svg, imgs);
await ev("window.scrollTo(0, 0)"); await sleep(300);
check("each schematic caption is the generated one, marked not to scale", await ev(`['fig-sub-schematic','fig-bld-schematic'].every((id, i) => { const t = document.querySelector('#' + id + ' figcaption').textContent; return t.includes(${JSON.stringify(A.schematics.captions.substation.slice(0, 60))}) || t.includes(${JSON.stringify(A.schematics.captions.building.slice(0, 60))}); }) && [...document.querySelectorAll('#assets figure.schematic figcaption')].every((f) => /not to scale/.test(f.textContent))`));
check("class counts equal page.json", (await ev("+document.querySelector('#class-substations .count').dataset.n")) === A.substations.in_sums && (await ev("+document.querySelector('#class-buildings .count').dataset.n")) === A.buildings.in_sums);
check("one row per building route, counts as in page.json", (await ev("[...document.querySelectorAll('#route-table tbody tr td:nth-child(2)')].map((t) => t.textContent).join('|')")) === A.buildings.routes.map((r) => r.count.toLocaleString("en-US")).join("|"));
check("how the buildings' loss arises: one row per mechanism, shares summing to 1", await ev(`(() => { const li = [...document.querySelectorAll('#mechanisms li')]; const sum = li.reduce((a, l) => a + +l.dataset.share, 0); return li.length === ${Object.keys(A.buildings.mechanisms.mechanisms).length} && Math.abs(sum - 1) < 1e-6; })()`));
check("the left-out buildings are listed by reason", (await ev("document.querySelectorAll('#left-out li').length")) === Object.keys(A.buildings.left_out_by_reason).length);
const ex = await ev("Object.fromEntries([...document.querySelectorAll('#example-table td[data-v]')].map((t, i) => [i, +t.dataset.v]))");
check("the worked example is the one the rule chose, with its candidate count", (await ev("document.getElementById('example').textContent")).includes(A.example.id) && (await ev("document.getElementById('example-table').textContent")).includes(`${A.example.selection.candidates} candidates`));
check("the worked example shows its value, first floor, EAL and 1-in-100 loss from F6", close(ex[0], A.example.value_mid_usd_2026) && close(ex[1], A.example.ffh_m) && close(ex[2], A.example.eal_usd) && close(ex[3], A.example.loss_100y_usd), ex);
const shares = await ev("[...document.querySelectorAll('#component-table tbody tr')].filter((r) => r.dataset.target !== 'site').map((r) => [r.dataset.target, +r.querySelector('td[data-share]').dataset.share])");
check("a one-component raise is its value share of the whole-site raise", shares.length === 3 && shares.every(([t, v]) => close(v, A.components.components.find((c) => c.name === t).share)), shares);
check("the component caption says 'by construction'", /by construction/.test(await ev("document.getElementById('cap-components').textContent")));
const T = A.comparison;
if (T) {
  await ev("document.getElementById('comparison').scrollIntoView({ behavior: 'instant' })"); await sleep(200);
  check("the comparison table has one row per framework", !(await ev("document.getElementById('comparison').hidden")) && (await ev("document.querySelectorAll('#comparison-table tbody tr').length")) === T.rows.length && T.rows.length === 14, await ev("document.querySelectorAll('#comparison-table tbody tr').length"));
  check("the comparison legend names every tag", (await ev("[...document.querySelectorAll('#comparison-legend [data-tag]')].map((s) => s.dataset.tag).join('|')")) === T.tags.join("|"));
  const tested = T.rows.flatMap((r) => r.cells).filter((c) => c.tag === T.tested_tag).length;
  check("the 'tested here' cells are present and marked apart", tested > 0 && (await ev("document.querySelectorAll('#comparison-table td.tested .cmp-mark.tested').length")) === tested && (await ev("(() => { const t = document.querySelector('#comparison-table td.tested'), r = document.querySelector('#comparison-table td:not(.tested)'); return getComputedStyle(t).backgroundColor !== getComputedStyle(r).backgroundColor; })()")), tested);
  check("the comparison caption states its limit and links the note", /^Limit: cells not tested here/.test(await ev("document.getElementById('cap-comparison').textContent")) && await ev(`!!document.querySelector('#cap-comparison a[href$="${T.source}"]')`));
  { await ev("document.getElementById('comparison').scrollIntoView({ behavior: 'instant' })"); await sleep(200); const s = await send("Page.captureScreenshot", { format: "png", captureBeyondViewport: false }); writeFileSync(`${S}/flood-comparison.png`, Buffer.from(s.result.data, "base64")); }
} else {
  check("the comparison hook renders nothing without its data", await ev("document.getElementById('comparison').hidden && document.getElementById('comparison').innerHTML === ''"));
}
check("no person is named on the page", !(await ev("/Yuri/.test(document.body.innerText)")));
await ev("document.getElementById('assets').scrollIntoView({ behavior: 'instant' })"); await sleep(300); await shot("flood-assets");

// click one asset: the second site
await ev(`document.querySelector('#site-pick button[data-site="${data.second}"]').click()`); await sleep(300);
check("clicking the second asset shows it", (await ev("document.body.dataset.site")) === data.second && (await ev("document.getElementById('site-line').textContent")).includes(data.sites[data.second].name));
const eal2 = await ev("document.querySelector('#family-table tbody tr td:nth-child(2)').textContent");
check("the table follows the asset", eal2.length > 0 && eal2 !== "–", eal2);
await ev(`document.querySelector('#measure-pick button[data-measure="${data.measures[0].id}"]').click()`); await sleep(300);
check("a measure toggle redraws the card", (await ev("document.body.dataset.measure")) === data.measures[0].id && (await ev("document.querySelector('#fig-exceed .key').textContent")).includes(data.measures[0].label));
await ev("(() => { const s = document.getElementById('family-pick'); s.value = 'high'; s.dispatchEvent(new Event('change')); })()"); await sleep(200);
check("the family selector moves the highlighted row", (await ev("document.querySelector('#family-table tr.sel').dataset.family")) === "high");
check("the address keeps the selection", /site=S-339711332/.test(await ev("location.hash")) || (await ev("location.hash")).includes(`site=${data.second}`));
await shot("flood-asset");
await ev(`document.querySelector('#site-pick button[data-site="${data.lead}"]').click()`); await sleep(200);
// the cost slider moves the break-even mark
const before = await ev("+document.querySelector('#fig-breakeven circle.be-dot[data-rate=\"0.07\"]')?.getAttribute('data-value')");
await ev("(() => { const s = document.getElementById('cost'); s.value = 800; s.dispatchEvent(new Event('input')); })()"); await sleep(200);
const after = await ev("+document.querySelector('#fig-breakeven circle.be-dot[data-rate=\"0.07\"]')?.getAttribute('data-value')");
check("the cost slider moves the break-even value", after > before, [before, after]);
// flow diagram
const nodes = await ev("document.querySelectorAll('#flow-diagram .node').length");
check("the flow diagram has every node of requirements §3", nodes === Object.keys(data.flow.nodes).length, nodes);
check("the flow diagram draws its edges and marks CRC's steps", (await ev("document.querySelectorAll('#flow-edges path').length")) === data.flow.edges.length && (await ev("document.querySelectorAll('#flow-diagram [data-group=\"CRC\"] .node').length")) > 0);
// re-run card
check("the re-run card shows the latest FP10 run and its record", (await ev("document.getElementById('rerun-title').textContent")).includes(`${card.height_m} m`) && (await ev("document.querySelectorAll('#rerun-checks li').length")) >= 5 && (await ev("document.querySelectorAll('#rerun-table tbody tr').length")) === Object.keys(card.families).length);
// checks section
check("one row per source, and the gallery link", (await ev("document.querySelectorAll('#sources-table tbody tr').length")) === data.gallery.sources.length && (await ev("!!document.querySelector('#checks a[href=\"tests/\"]')")));
const fin = data.finding;
const finText = await ev("document.getElementById('finding').innerText");
check("the one finding is on the page with its numbers from the record", /One finding: the publisher's clock/.test(finText) && finText.includes(fin.changed.toLocaleString("en-US")) && finText.includes(fin.events.toLocaleString("en-US")) && finText.includes(fin.ida.first_gmt) && finText.includes(fin.ida.last_gmt) && /Limit/.test(finText), finText);
check("the finding links the F2 report and the gallery card", await ev(`!!document.querySelector('#finding a[href$="${fin.report}"]') && !!document.querySelector('#finding a[href="tests/#record-${fin.record}"]')`));
check("only the F3 stage card is linked", (await ev("[...document.querySelectorAll('#stage-cards a')].map((a) => a.getAttribute('href')).join()")) === "tests/#record-f3-model");
check("the limits of requirements §10 are listed", (await ev("document.querySelectorAll('#foot li').length")) === data.limits.length);
// the coastal section (C7): drawn by coastal.js from data/coastal/section.json
const coastal = JSON.parse(readFileSync(new globalThis.URL("../site/flood/data/coastal/section.json", import.meta.url)));
check("the coastal section draws", (await ev("document.body.dataset.coastal")) === "1");
check("the coastal table has one group per site and case, five rows each", (await ev("document.querySelectorAll('#coastal-table tr.site-row').length")) === coastal.table.groups.length && (await ev("document.querySelectorAll('#coastal-table tr[data-key]').length")) === coastal.table.groups.length * 5);
check("the coastal answer is the generated one", (await ev("document.getElementById('coastal-answer').textContent")) === coastal.answer.text);
await ev("(async () => { for (const i of document.querySelectorAll('#coastal figure.coastal-fig img')) { i.scrollIntoView(); await new Promise((r) => setTimeout(r, 150)); } })()"); await sleep(800);
const cfigs = await ev("[...document.querySelectorAll('#coastal figure.coastal-fig img')].map((i) => i.complete && i.naturalWidth > 0)");
check("every coastal figure loads, with source, verdict and a gallery link", cfigs.length === coastal.figures.length && cfigs.every(Boolean) && (await ev("[...document.querySelectorAll('#coastal figure.coastal-fig figcaption')].every((f) => /Sources: /.test(f.textContent) && /Verdict, stage/.test(f.textContent) && f.querySelector('a[href^=\"tests/#record-\"]'))")), cfigs);
// conditions behind a verdict: C2's failed ground check, with both numbers, in the checks table
const c2Ground = /Ground at KIN-504[^:]*: measured 2\.41 m NAVD88, limit 2\.10 ± 0\.30 m NAVD88: fail/;
check("the coastal checks table shows C2's failed condition with both numbers", c2Ground.test(await ev("document.querySelector('#coastal-checks tr[data-stage=\"C2\"]').textContent")));
check("one row per coastal stage with its verdict", (await ev("[...document.querySelectorAll('#coastal-checks tbody tr')].map((r) => r.dataset.stage + ':' + r.dataset.verdict).join()")) === coastal.checks.map((c) => `${c.stage}:${c.verdict}`).join());
check("the coastal limitations and the disclaimer are on the page", (await ev("document.querySelectorAll('#coastal-limits li').length")) === coastal.limitations.length && (await ev("document.getElementById('coastal-disclaimer').textContent")) === coastal.disclaimer);
await ev("document.getElementById('coastal').scrollIntoView()"); await sleep(300); { const s = await send("Page.captureScreenshot", { format: "png" }); writeFileSync(`${S}/flood-coastal.png`, Buffer.from(s.result.data, "base64")); }
await ev("document.getElementById('coastal-checks').scrollIntoView()"); await sleep(300); { const s = await send("Page.captureScreenshot", { format: "png" }); writeFileSync(`${S}/flood-coastal-checks.png`, Buffer.from(s.result.data, "base64")); }
await ev("document.getElementById('flow').scrollIntoView()"); await sleep(200); await shot("flood-flow");
await ev("document.getElementById('checks').scrollIntoView()"); await sleep(200); await shot("flood-checks");
await ev("scrollTo(0, 0)");
await send("Page.navigate", { url: URL + "?demo=1" }); await sleep(2500);
check("the tour opens on the comparison and then the two asset classes", /other open frameworks/.test(await ev("document.getElementById('tour-text').textContent")) || !data.assets.comparison);
await sleep(11500);
check("the tour's second step shows the two asset classes", /Two asset classes/.test(await ev("document.getElementById('tour-text').textContent")));
await size(390, 844); await open();
const overflow = await ev("document.documentElement.scrollWidth - document.documentElement.clientWidth");
check("no sideways scroll of the page at phone width", overflow <= 0, overflow);
await shot("flood-390");
check("the asset-classes section and its schematics fit at phone width", await ev("[...document.querySelectorAll('#assets, #assets img, #assets .class-card')].every((n) => n.getBoundingClientRect().right <= document.documentElement.clientWidth + 0.5)"));
await ev("document.getElementById('assets').scrollIntoView({ behavior: 'instant' })"); await sleep(300);
{ const s = await send("Page.captureScreenshot", { format: "png" }); writeFileSync(`${S}/flood-390-assets.png`, Buffer.from(s.result.data, "base64")); }
check("the coastal section fits at phone width", await ev("[...document.querySelectorAll('#coastal, #coastal img, #coastal .sandy-item, #coastal-table')].every((n) => n.getBoundingClientRect().right <= document.documentElement.clientWidth + 0.5)"));
for (const [id, name] of [["coastal", "flood-390-coastal"], ["coastal-table", "flood-390-coastal-table"], ["coastal-sandy-items", "flood-390-coastal-sandy"]]) { await ev(`document.getElementById('${id}').scrollIntoView({ behavior: 'instant' })`); await sleep(300); const s = await send("Page.captureScreenshot", { format: "png" }); writeFileSync(`${S}/${name}.png`, Buffer.from(s.result.data, "base64")); }
if (A.comparison) { await ev("document.getElementById('comparison').scrollIntoView({ behavior: 'instant' })"); await sleep(300); const s = await send("Page.captureScreenshot", { format: "png" }); writeFileSync(`${S}/flood-390-comparison.png`, Buffer.from(s.result.data, "base64")); }
await aboutChecks({ ev, send, check, sleep, size, open, shot, URL, S });
const gallery = URL.replace(/\/?$/, "/") + "tests/";
await send("Page.navigate", { url: gallery }); await sleep(1200);
check("the test gallery opens and shows the FP10 record", await ev("!!document.getElementById('record-f11-rerun')"));
check("the gallery's C2 card lists its failed condition first, with both numbers", c2Ground.test(await ev("document.querySelector('#record-c2 .conditions li').textContent")));
await ev("document.getElementById('record-c2').scrollIntoView()"); await sleep(300); { const s = await send("Page.captureScreenshot", { format: "png" }); writeFileSync(`${S}/gallery-c2.png`, Buffer.from(s.result.data, "base64")); }
await ev("document.getElementById('record-f3-model').scrollIntoView()"); await sleep(300); { const s = await send("Page.captureScreenshot", { format: "png" }); writeFileSync(`${S}/gallery-f3-model.png`, Buffer.from(s.result.data, "base64")); }
// a link to a section that is drawn after load must still land on it
for (const id of ["coastal", "checks"]) { await send("Page.navigate", { url: "about:blank" }); await sleep(200); await send("Page.navigate", { url: URL + "#" + id }); await sleep(3500); const top = await ev(`document.getElementById('${id}').getBoundingClientRect().top`); check(`the address #${id} opens on that section`, top > -40 && top < 160, top); }
check("no console messages or script errors", messages.length === 0, messages);
ws.close(); chrome.kill();
if (failures.length) { console.error(`${failures.length} check(s) failed`); process.exit(1); }
