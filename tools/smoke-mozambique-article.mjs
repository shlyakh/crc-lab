// Headless check of the Mozambique illustrated article, site/mozambique/story/article/ (Chrome DevTools protocol, no npm dependencies). The same harness
// as tools/smoke-mozambique.mjs; for the story as chapters stepped through sideways over one full-screen map (20 Dec 2026).
//   python3 -m http.server 8000 --bind 127.0.0.1 --directory site   (or just serve, in another shell)
//   node tools/smoke-mozambique-article.mjs <out dir> [url]
// Exits 1 on a failed check, a console message or a script error; writes screenshots to <out dir>.
// The map library and the background map come from the network; without them the page must still work.
import { spawn } from "node:child_process";
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";

const CHROME = process.env.CHROME || "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const [S, URL = "http://127.0.0.1:8000/mozambique/story/article/"] = process.argv.slice(2);
const port = Number(process.env.CDP_PORT) || 9352; mkdirSync(S, { recursive: true });
const chrome = spawn(CHROME, ["--headless=new", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--no-sandbox", `--remote-debugging-port=${port}`, `--user-data-dir=${S}/cdp-profile-mozambique-article`, "about:blank"], { stdio: "ignore" });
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
const open = async (url = URL) => { await send("Page.navigate", { url }); for (let i = 0; i < 150; i++) { await sleep(200); if (await ev("document.body.dataset.ready || document.body.dataset.error || ''")) break; } await sleep(2500); };
const failures = []; const check = (name, ok, got) => { console.log(`${ok ? "ok  " : "FAIL"} ${name}${ok ? "" : ` — got ${JSON.stringify(got)}`}`); if (!ok) failures.push(name); };

const META = JSON.parse(readFileSync(new globalThis.URL("../site/mozambique/data/meta.json", import.meta.url)));
const LAYERS = JSON.parse(readFileSync(new globalThis.URL("../site/mozambique/data/layers.json", import.meta.url)));
const TEXT = readFileSync(new globalThis.URL("../site/mozambique/story/article/article-text.html", import.meta.url), "utf8");
const RPS = LAYERS.periods, DEF = LAYERS.default_period, MAX = RPS[RPS.length - 1], ST = META.story;
const per = (rp) => META.computed.periods[String(rp)];
const strip = (h) => h.replace(/<!--[\s\S]*?-->/g, "");

// 0. the text file: the article's words and the study's notes are kept apart; no number is typed in a note
{
  const notes = [...strip(TEXT).matchAll(/<div class="on-map">([\s\S]*?)<\/div>/g)].map((m) => m[1].replace(/<[^>]+>/g, " "));
  const typed = notes.filter((n) => /\d/.test(n.replace(/\b90 m\b|\b1 km\b|\b2026\b|scale where 1 is perfect/g, "")));
  check(`the ${notes.length} "On the map" notes type no number (figures come from meta.json)`, notes.length >= 15 && typed.length === 0, typed.map((n) => n.trim().slice(0, 80)));
  check("the author's name is not on the page for now (owner, 20 Dec 2026)", !/Dembo|Dembe|Algorithmics/.test(strip(TEXT)));
  const paras = [...strip(TEXT).matchAll(/<article class="item para"[^>]*>([\s\S]*?)<\/article>/g)].map((m) => m[1]);
  check("every paragraph card has the article's words or the credits, and a view of the map", paras.length >= 17 && paras.every((p) => /class="art[" ]/.test(p)) && [...strip(TEXT).matchAll(/<article class="item para"([^>]*)>/g)].every((m) => /data-place=/.test(m[1]) && /data-layer=/.test(m[1]) && /data-rp=/.test(m[1])), paras.length);
}

await size(1440, 900); await open();
const story = (js) => ev(`window.__mozambiqueStory.${js}`);
check("article loaded", (await ev("document.body.dataset.ready")) === "1", await ev("document.body.dataset.error"));
check("the shared header marks Illustrated article, between Story and Explorer", (await ev("document.querySelector('.pages a[aria-current]').textContent")) === "Illustrated article"
  && JSON.stringify(JSON.parse(await ev("JSON.stringify([...document.querySelectorAll('.pages a')].map((a) => a.textContent))"))) === JSON.stringify(["Story", "Illustrated article", "Explorer"]));
check("one screen: the page does not scroll, and the cards sit beside the map", (await ev("document.documentElement.scrollHeight - innerHeight")) <= 0 && await ev("(() => { const p = document.getElementById('panel').getBoundingClientRect(), m = document.getElementById('map').getBoundingClientRect(); return p.right <= m.left + 1; })()"));
const empty = JSON.parse(await ev("JSON.stringify([...document.querySelectorAll('[data-n], [data-v]')].filter((e) => !e.textContent.trim()).map((e) => e.dataset.n || e.dataset.v))"));
check("every figure in the notes is filled", empty.length === 0 && (await ev("document.querySelectorAll('.on-map [data-n], .on-map [data-v]').length")) > 10, empty);
check("every named key is filled", (await ev("[...document.querySelectorAll('ul.key[data-key]')].every((k) => k.children.length > 0)")) && (await ev("document.querySelectorAll('ul.key[data-key]').length")) >= 12);
check("the title has no author's name, and the page says whose statements are whose", !(await ev("/Dembo|Dembe|Dr\\./.test(document.body.innerText)")) && (await ev("document.querySelector('.cover .fine').textContent")).includes("The article's statements are its author's") && (await ev("document.getElementById('disclaimer').textContent")) === META.disclaimer);
await shot("article-cover-1440");
const CH = JSON.parse(await ev("JSON.stringify(window.__mozambiqueStory.chapters.map((c) => ({ id: c.dataset.chapter, title: c.dataset.title, sec: (c.querySelector('.sec') || {}).textContent, items: [...c.querySelectorAll(':scope > .item')].map((i) => ({ id: i.id, ...i.dataset, para: i.classList.contains('para') })) })))"));
check("the cover and the five parts of the article, each with its heading", CH.length === 6 && CH.slice(2).every((c) => c.sec), CH.map((c) => [c.id, c.sec]));
const WANT = { project: ["ring-chokwe", "ring-chokwe-label"], "project-extent": ["extent", "ring-chokwe", "ring-chokwe-label"], places: ["population", "extent", "ring-place", "ring-place-label"], observed: ["observed-2026", "coverage-2026"],
  population: ["population"], depth: ["depth-country", "water-country"], "depth-chokwe": ["depth-frame", "water-frame", "depth-chokwe", "water-chokwe", "chokwe-box"], people: ["population", "extent"], provinces: ["provinces-fill"],
  hotspot: ["depth-frame", "water-frame", "hotspot-chokwe", "chokwe-box"], screen: ["extent", "rice-screen-country"], "screen-chokwe": ["rice-screen-chokwe", "chokwe-box"], "screen-observed": ["rice-screen-chokwe", "observed-2026", "coverage-2026"], satellite: ["satellite", "water-chokwe", "chokwe-box"] };
const mapOk = await ev("!!window.__mozambiqueStory.map() && !!window.__mozambiqueStory.map().getLayer('extent')");
check("the map drew its layers", mapOk);
for (let c = 1; c < CH.length; c++) {
  await story(`go(${c})`); await sleep(200);
  check(`part ${c} (${CH[c].title}): every paragraph shows its words; only the picked one shows its note`, await ev(`[...window.__mozambiqueStory.chapters[${c}].querySelectorAll(':scope > .item.para')].every((i, k) => !!i.querySelector('.art, .credits').offsetParent && (!i.querySelector('.on-map') || !!i.querySelector('.on-map').offsetParent === (k === 0)))`));
  for (const [k, it] of CH[c].items.entries()) {
    if (k) await ev(`document.getElementById('${it.id}').click()`);
    await sleep(1700);
    const st = JSON.parse(await ev("JSON.stringify((({ layer, place, rp, visible }) => ({ layer, place, rp, visible }))(window.__mozambiqueStory.state))"));
    const rp = { min: RPS[0], default: DEF, max: MAX, sat: META.satellite.period }[it.rp];
    check(`${it.id} (${it.layer}, ${it.place}, ${rp} years): the map shows ${WANT[it.layer].join(" + ")}`, st.layer === it.layer && st.place === it.place && st.rp === rp && JSON.stringify(st.visible) === JSON.stringify(WANT[it.layer]) && (await ev(`document.getElementById('${it.id}').classList.contains('is-active')`)), st);
    if (mapOk) {
      const vis = JSON.parse(await ev(`JSON.stringify((() => { const m = window.__mozambiqueStory.map(); return window.__mozambiqueStory.managed().filter((id) => m.getLayer(id) && m.getLayoutProperty(id, 'visibility') === 'visible'); })())`));
      check(`${it.id}: after the fade the map shows exactly those layers`, vis.every((v) => WANT[it.layer].includes(v)) && WANT[it.layer].every((w) => vis.includes(w)), vis);
    }
    if (["a-1", "a-3", "a-7", "a-9", "a-12", "a-14", "a-17"].includes(it.id)) await shot(`article-${it.id}-1440`);
  }
}
// figures of the notes against meta.json
const txt = (id) => ev(`document.querySelector('#${id} .on-map').textContent`);
const n = (v) => Number(v).toLocaleString("en-GB");
check("a-2: people on flooded land at the default period", (await txt("a-2")).includes(n(ST.people.by_period[String(DEF)].total)));
check("a-7: land under water at the rarest and the most frequent flood", (await txt("a-7")).includes(n(per(MAX).land_km2)) && (await txt("a-7")).includes(n(per(RPS[0]).land_km2)));
check("a-9: the crc-sdk call from meta.json", (await ev("document.querySelector('#crc-code code').textContent")) === META.crc.call);
check("a-11, a-12: land under water in the Chókwè box at the two ends", (await txt("a-11")).includes(n(per(RPS[0]).chokwe_land_km2)) && (await txt("a-12")).includes(n(per(MAX).chokwe_land_km2)));
check("a-14: the satellite check's score", (await txt("a-14")).includes(META.satellite.scores.csi.toFixed(2)));
// keys
const key = async (k) => { await send("Input.dispatchKeyEvent", { type: "keyDown", key: k, code: k }); await send("Input.dispatchKeyEvent", { type: "keyUp", key: k, code: k }); await sleep(300); };
await story("go(1)"); await sleep(200); await key("ArrowDown");
check("the down key picks the next paragraph", (await ev("window.__mozambiqueStory.state.item.id")) === CH[1].items[1].id);
await key("ArrowRight");
check("the right key steps to the next part", (await ev("document.body.dataset.chapter")) === CH[2].id);
for (const [w, h] of [[390, 844], [320, 780]]) {
  await size(w, h); await open();
  check(`no sideways scroll at ${w} px`, (await ev("document.documentElement.scrollWidth - document.documentElement.clientWidth")) <= 0);
  if (w === 390) { await story("go(1)"); await sleep(2500); await shot("article-part1-390"); }
}
check("no console messages or script errors", messages.length === 0, messages);
ws.close(); chrome.kill();
if (failures.length) { console.error(`${failures.length} check(s) failed`); process.exit(1); }
