// Headless check of the Mozambique river flood story (Chrome DevTools protocol, no npm dependencies; tools/lib-cdp.mjs).
// For the story in the design brought in on 21 Dec 2026 (design/mozambique-story/): a cover on the living map, chapters as
// tabs (a slideshow where they do not fit), one step at a time in a panel on the map, the key as an overlay, one See
// more per step, and two design systems (Classic map, Crazy map).
//   python3 -m http.server 8000 --bind 127.0.0.1 --directory site   (or just serve, in another shell)
//   node tools/smoke-mozambique-story.mjs <out dir> [url]
// Exits 1 on a failed check, a console message or a script error; writes screenshots to <out dir>.
// The map library and the background map come from the network; without them the page must still work.
// The chapter "The coast" (20 Dec 2026) is checked against site/mozambique/coastal/coastal.json, and the page is opened once
// more with that file blocked: the chapter must go and the rest must work.
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { launch, sleep, OUTSIDE_HOSTS } from "./lib-cdp.mjs";

const [S, URL0 = "http://127.0.0.1:8000/mozambique/story/"] = process.argv.slice(2);
if (!S) { console.error("usage: node tools/smoke-mozambique-story.mjs <out dir> [url]"); process.exit(2); }
const URL = URL0.replace(/[?#].*$/, "");
mkdirSync(S, { recursive: true });
const B = await launch({ port: Number(process.env.CDP_PORT) || 9348, profile: `${S}/cdp-profile-mozambique-story`,
  // outside tile hosts (the base map and the relief) may drop a request; the story is checked, not their servers
  // (by address, never by status: a 404 from our own site is a missing file; lib-cdp.mjs OUTSIDE_HOSTS)
  ignore: OUTSIDE_HOSTS });
const { send, messages } = B;
// A thrown or rejected expression (review of 22 Dec 2026): ev() keeps the page's error and returns undefined, and the
// next check fails with that error shown, whatever its own condition says; one left at the end fails the run.
const evErrors = [];
const evError = (e, msg) => { evErrors.push(`${String(msg).split("\n")[0]} (in: ${e.replace(/\s+/g, " ").slice(0, 120)})`); return undefined; };
const ev = async (e) => { try { return await B.ev(e); } catch (err) { return evError(e, err.message); } };
const size = (width, height) => send("Emulation.setDeviceMetricsOverride", { width, height, deviceScaleFactor: 1, mobile: width < 600 });
const shot = async (name) => { const s = await send("Page.captureScreenshot", { format: "png" }); writeFileSync(`${S}/${name}.png`, Buffer.from(s.result.data, "base64")); };
const open = async (url = `${URL}?theme=classic`) => { await B.open(url, "document.body && (document.body.dataset.ready || document.body.dataset.error) || ''"); await sleep(2500); };
const failures = []; const check = (name, ok, got) => { const errs = evErrors.splice(0), pass = !!ok && !errs.length;
  console.log(`${pass ? "ok  " : "FAIL"} ${name}${pass ? "" : errs.length ? ` — an expression threw or could not be returned: ${errs.join(" | ")}` : ` — got ${JSON.stringify(got)}`}`); if (!pass) failures.push(name); };
const J = async (e) => JSON.parse(await ev(`JSON.stringify(${e})`));

const here = (p) => new globalThis.URL(`../${p}`, import.meta.url);
const META = JSON.parse(readFileSync(here("site/mozambique/data/meta.json")));
const LAYERS = JSON.parse(readFileSync(here("site/mozambique/data/layers.json")));
const per = (rp) => META.computed.periods[String(rp)];
const LEDGER = new Map(JSON.parse(readFileSync(here("site/mozambique/story/sources.json"))).map((e) => [e.id, e]));
const TEXT = readFileSync(here("site/mozambique/story/story-text.html"), "utf8");
const landOf = (rp) => per(rp).land_km2 ?? per(rp).area_km2;
const CRC = "https://github.com/RiskThinking/crc-sdk";
const RPS = LAYERS.periods, DEF = LAYERS.default_period, MAX = RPS[RPS.length - 1];
const ST = META.story;
const geo = (f) => JSON.parse(readFileSync(here(`site/mozambique/data/${f}`)));
const sum = (fc, k) => fc.features.reduce((a, f) => a + f.properties[k], 0);
const record = (id) => META.exposure.items.find((x) => x.id === id).values;
// AP Title Case, as the page sets it (short words lower case unless first or last)
const SMALL = new Set("a an the and but or nor for so yet as at by in of off on per to up via vs".split(" "));
const title = (s) => s.split(" ").map((w, i, a) => (SMALL.has(w.toLowerCase()) && i && i < a.length - 1 ? w.toLowerCase() : w.charAt(0).toUpperCase() + w.slice(1))).join(" ");

// 0. the files against meta.json and the M2 record (no browser needed); each square is rounded to a whole person or
// hectare, so drawn + left out may differ from the total by half a unit per square
for (const rp of RPS) {
  const p = ST.people.by_period[String(rp)], fc = geo(p.file);
  check(`circles once in ${rp} years: drawn ${p.shown} + left out ${p.dropped} = ${p.total} = M2 record`,
    Math.abs(sum(fc, "people") - p.shown) <= 1 && Math.abs(p.shown + p.dropped - p.total) <= 0.5 * (p.cells + p.dropped_cells) && p.total === p.record && p.record === record("people")[String(rp)] && fc.features.length === p.cells,
    [sum(fc, "people"), p.shown, p.dropped, p.total, record("people")[String(rp)]]);
}
{ const c = ST.cropland, fc = geo(c.file);
  check(`crop squares: drawn ${c.shown_ha} ha + left out ${c.dropped_ha} = ${c.total_ha} = M2 record`,
    Math.abs(sum(fc, "ha") - c.shown_ha) <= 1 && Math.abs(c.shown_ha + c.dropped_ha - c.total_ha) <= 0.5 * (c.cells + c.dropped_cells) && c.total_ha === record("cropland")[String(c.period)],
    [sum(fc, "ha"), c.shown_ha, c.dropped_ha, c.total_ha]); }
{ const fc = geo(ST.people.by_period[String(ST.hotspots.parameters.period)].file), byId = new Map(fc.features.map((f) => [f.properties.id, f.properties.people]));
  const pl = ST.hotspots.places;
  check(`${pl.length} hot spots, each equal to its circle in the ${ST.hotspots.parameters.period}-year file`,
    pl.length === ST.hotspots.parameters.count && pl.every((p) => byId.get(`r${p.cell.row}c${p.cell.col}`) === p.people), pl.map((p) => [p.name, p.people, byId.get(`r${p.cell.row}c${p.cell.col}`)]));
  check("the first hot spot is the largest circle", fc.features[0].properties.people === pl[0].people); }
{
  const used = [...new Set([...TEXT.matchAll(/data-src="([^"]+)"/g)].flatMap((m) => m[1].split(/\s+/)))];
  const bad = used.filter((i) => LEDGER.get(i)?.checked !== "S");
  check(`story-text.html: all ${used.length} data-src ids are sources.json entries checked "S"`, used.length > 0 && bad.length === 0, bad.map((i) => [i, LEDGER.get(i)?.checked ?? "missing"]));
}
check(`the province table adds up to the national figure (${ST.provinces.variant})`, Math.abs(ST.provinces.ranked.reduce((a, r) => a + r.people, 0) - ST.provinces.province_sum) <= 1);
check("the story is the spurious_masked variant, clipped to the country", ST.variant === "spurious_masked" && META.exposure.variant === "spurious_masked" && !!ST.clipped_to);

await size(1440, 900); await open(URL);
// a fresh browser gets the Crazy map (owner, 24 Dec 2026); the checks below are of the Classic map, by its address
check("a fresh browser opens on the Crazy map, marked in the switch", (await ev("document.body.dataset.theme")) === "crazy" && (await ev("document.body.classList.contains('crazy')"))
  && (await ev("document.querySelector('.site-header .themes .theme[aria-current=true]').dataset.theme")) === "crazy", await ev("document.body.dataset.theme"));
await open();
const story = (js) => ev(`window.__mozambiqueStory.${js}`);
const settle = () => sleep(1900);
const key = async (k) => { await send("Input.dispatchKeyEvent", { type: "keyDown", key: k, code: k }); await send("Input.dispatchKeyEvent", { type: "keyUp", key: k, code: k }); await sleep(350); };
const chapter = () => ev("document.body.dataset.chapter");
// 1. loaded, header
check("story loaded", (await ev("document.body.dataset.ready")) === "1", await ev("document.body.dataset.error"));
check("the shared header marks Mozambique Floods and Full Story, offers every project, the Risk Explorer and the Report",
  (await ev("document.querySelector('.proj[aria-current]').textContent")) === "Mozambique Floods" && (await ev("document.querySelector('.pages a[aria-current]').textContent")) === "Full Story"
  && (await ev("document.querySelectorAll('.site-header .proj').length")) >= 5
  && JSON.stringify(await J("[...document.querySelectorAll('.pages a')].map((a) => a.textContent)")) === JSON.stringify(["Outlook", "Full Story", "Risk Explorer", "Report"]));
check("the header is the deep bar of the design, with the map switch in it", (await ev("getComputedStyle(document.querySelector('.site-header')).backgroundColor")) === "rgb(11, 79, 125)"
  && (await ev("document.querySelector('.site-header .themes .theme[aria-current=true]').dataset.theme")) === "classic");
check("the page does not scroll: one screen", (await ev("document.documentElement.scrollHeight - innerHeight")) <= 0 && (await ev("document.documentElement.scrollWidth - innerWidth")) <= 0);
// 2. figures and the cover
const empty = await ev("[...document.querySelectorAll('[data-n], [data-v]')].filter((e) => !e.textContent.trim()).length");
check("every [data-n] and [data-v] figure is filled", empty === 0 && (await ev("document.querySelectorAll('[data-n]').length")) > 0, empty);
const heroWant = ST.people.by_period[String(DEF)].total.toLocaleString("en-GB");
const heroGot = await ev(`document.querySelector('.hero-figure [data-n="people:${DEF}"]').textContent`);
check("the cover's figure is the people on flooded land at the default period", heroGot === heroWant, [heroGot, heroWant]);
check("the disclaimer is printed, on a thin deep bar at the foot of the screen", (await ev("document.getElementById('disclaimer').textContent")) === META.disclaimer
  && (await ev("(() => { const r = document.getElementById('disclaimer').getBoundingClientRect(); return Math.abs(r.bottom - innerHeight) < 1 && r.height < 48 && r.width === innerWidth; })()")));
check("the story opens on the cover: the large title in Title Case, the figure, See the maps; the viewer waits under it",
  (await chapter()) === "start" && (await ev("document.querySelector('#hero-text h1').textContent")) === "Where the Rivers Reach the Sea"
  && (await ev("parseFloat(getComputedStyle(document.querySelector('#hero-text h1')).fontSize)")) >= 60 && (await ev("document.getElementById('start').textContent")) === "See the maps"
  && (await ev("!!document.getElementById('start').offsetParent && document.getElementById('viewer').inert && getComputedStyle(document.getElementById('chapters')).visibility === 'hidden'")));
const mapOk = await ev("!!window.__mozambiqueStory.map() && !!window.__mozambiqueStory.map().getLayer('extent')");
check("the map drew the story layers", mapOk);
if (mapOk) {
  check("the cover's key is one quiet line on the map, with no plate", await ev("(() => { const l = document.getElementById('legend'), r = l.getBoundingClientRect(); return r.height < 40 && getComputedStyle(l).backgroundColor === 'rgba(0, 0, 0, 0)'; })()"));
  const COVER = await story("cover()");
  check(`the cover shows ${COVER.length} country maps of the story, the coast among them`, COVER.length >= 8 && COVER.includes("sea") && COVER[0] === "depth", COVER);
  await story("cover(2)"); await sleep(1600);
  check("the cover moves to its next map and its key follows", (await ev("document.querySelector('#legend .title').textContent")) === "People on flooded land by province" && JSON.stringify(await story("state.visible")) === JSON.stringify(["provinces-fill"]));
  await story("cover(0)"); await sleep(1600);
}
await shot("story-cover-1440");
// 3. starting, the tabs, the keys, the address
const CH = await J("window.__mozambiqueStory.chapters.map((c) => ({ id: c.dataset.chapter, title: c.dataset.title, items: [...c.querySelectorAll(':scope > .item')].map((i) => ({ id: i.id, ...i.dataset, more: !!i.querySelector(':scope > .more') })) }))");
check("13 screens: the cover and chapters 1 to 12", CH.length === 13 && CH[0].id === "start", CH.map((c) => c.id));
const FUTURE_I = CH.findIndex((c) => c.id === "future");
check("the chapters The future and By decade come after The check and before Limits", FUTURE_I > 0 && CH[FUTURE_I - 1].id === "check" && CH[FUTURE_I + 1].id === "decades" && CH[FUTURE_I + 2].id === "limits" && CH[FUTURE_I].title === "The future" && CH[FUTURE_I + 1].title === "By decade", CH.map((c) => c.id));
const COAST_I = CH.findIndex((c) => c.id === "coast");
check("the chapter The coast comes after The fields and before The check", COAST_I > 0 && CH[COAST_I - 1].id === "fields" && CH[COAST_I + 1].id === "check" && CH[COAST_I].title === "The coast", CH.map((c) => c.id));
await ev("document.getElementById('start').click()"); await settle();
check("See the maps opens chapter 1 and writes its address", (await chapter()) === CH[1].id && (await ev("location.hash")) === `#${CH[1].id}` && (await ev("document.body.classList.contains('started')")));
check("at 1440 px the chapters are tabs, each named in Title Case, with one mark per step", !(await ev("document.getElementById('chapters').classList.contains('fold')"))
  && JSON.stringify(await J("[...document.querySelectorAll('#tabs .name')].map((b) => b.textContent)")) === JSON.stringify(CH.slice(1).map((c) => title(c.title)))
  && JSON.stringify(await J("[...document.querySelectorAll('#tabs button')].map((b) => b.querySelectorAll('i').length)")) === JSON.stringify(CH.slice(1).map((c) => c.items.length))
  && (await ev("document.getElementById('tabs').scrollWidth <= document.getElementById('tabs').clientWidth + 1")));
// six since 22 Dec 2026: The Future opens with the reference of its dataset (owner), beside its five steps
check("no chapter has more than six steps", CH.every((c) => c.items.length <= 6), CH.map((c) => c.items.length));
await key("ArrowRight");
check("the right key steps a chapter on", (await chapter()) === CH[2].id);
await key("PageDown");
check("Page Down steps a chapter on", (await chapter()) === CH[3].id);
await key("PageUp"); await key("ArrowLeft"); await key("ArrowLeft");
check("the left key steps back, to the cover", (await chapter()) === "start" && (await ev("location.hash")) === "");
await ev(`document.querySelector('#tabs button[data-i="4"]').click()`); await settle();
check("a tab opens its chapter and is marked", (await chapter()) === CH[4].id && (await ev("document.querySelector('#tabs [aria-current=step] .name').textContent")) === title(CH[4].title));
await key("ArrowDown");
check("the down key steps to the chapter's next step", (await story("state.item.id")) === CH[4].items[1].id);
await key("ArrowUp");
check("the up key steps back", (await story("state.item.id")) === CH[4].items[0].id);
check("the words lie on the map in one panel at the left, the key at the upper right, neither over the other", await ev(`(() => {
  const r = (id) => document.getElementById(id).getBoundingClientRect(), p = r('panel'), s = r('steps'), m = r('map'), k = r('legend'), bar = r('chapters');
  return s.left >= m.left && s.right < innerWidth / 2 && s.top >= bar.bottom && k.right <= innerWidth && k.right > innerWidth - 40 && k.top >= bar.bottom && k.top < bar.bottom + 40 && k.left > s.right && m.width === innerWidth; })()`));
check("Back, the count and Next sit right under the words", await ev("(() => { const s = document.getElementById('steps').getBoundingClientRect(), g = document.querySelector('.pager').getBoundingClientRect(); return Math.abs(g.top - s.bottom) < 1 && document.getElementById('count').textContent === '1 of ' + window.__mozambiqueStory.state.item.parentElement.querySelectorAll(':scope > .item').length; })()"));
check("the round map arrows sit at the foot of the map, beside the words, not in its middle", await ev("(() => { const t = document.querySelector('.turns').getBoundingClientRect(), s = document.getElementById('panel').getBoundingClientRect(), m = document.getElementById('map').getBoundingClientRect(); return t.left > s.right && t.bottom > m.bottom - 40 && t.width > 60 && t.width < 120; })()"));
check("one step shows at a time",(await ev("[...document.querySelectorAll('#steps .item')].filter((i) => i.offsetParent).length")) === 1);
// 4. every step: its layers, place and period; its key; See more; Next walks the story
check("seven return-period bars of people", (await ev("document.querySelectorAll('#bars button').length")) === RPS.length && RPS.length === 7);
const WANT = { project: ["ring-chokwe", "ring-chokwe-label"], "project-extent": ["extent", "ring-chokwe", "ring-chokwe-label"],
  places: ["population", "extent", "ring-place", "ring-place-label"], observed: ["observed-2026", "coverage-2026"], population: ["population"], depth: ["depth-country", "water-country"], people: ["population", "extent"],
  provinces: ["provinces-fill"], crop: ["extent", "crop-cells"], screen: ["extent", "rice-screen-country"], "screen-chokwe": ["rice-screen-chokwe", "chokwe-box"],
  "screen-observed": ["rice-screen-chokwe", "observed-2026", "coverage-2026"], satellite: ["satellite", "water-chokwe", "chokwe-box"],
  sea: ["sea-country", "sea-country-dots"], "sea-river": ["extent-river", "sea-country", "sea-country-dots"], "sea-beira": ["sea-beira-aqueduct", "beira-box"], "sea-beira-deltares": ["sea-beira-deltares90", "beira-box"],
  "future-rain": ["future-rain"], "future-rain-shift": ["future-rain-shift"], "future-sea": ["future-sea"], "future-flood-last": ["future-flood", "ring-chokwe", "ring-chokwe-label"], "future-loss": ["future-loss-fill"],
  "decade-depth": ["decade-depth"], "decade-joins": ["decade-joins"] };
const SHOTS = { "beat-0": "project", "beat-0b": "hazard", "beat-2": "people", "beat-3": "flood", "beat-4": "exposed", "beat-4b": "provinces", "beat-5-short": "places", "beat-5": "place1",
  "beat-5-chokwe": "chokwe", "beat-6": "fields", "beat-6-screen": "screen", "beat-6-observed": "fields-observed", "beat-7": "check", "beat-8": "limits", "beat-9": "built",
  "coast-1": "coast-1", "coast-2": "coast-2", "coast-3": "coast-3", "coast-4": "coast-4", "coast-5": "coast-5",
  "future-0": "future-0", "future-1": "future-1", "future-1b": "future-1b", "future-sea": "future-sea", "future-3": "future-3", "future-4": "future-4" };
// the key's swatches, as colours, against the colours the map draws (its painted images and its vector layers)
const KEYCOLOURS = `[...document.querySelectorAll('#legend .sw')].filter((e) => !e.matches('.ring, .edge, .box')).map((e) => { const t = (e.getAttribute('style') || '').match(/var\\((--[\\w-]+)\\)/)[1]; const i = document.createElement('i'); i.style.color = 'var(' + t + ')'; document.body.append(i); const c = getComputedStyle(i).color; i.remove(); return [t, c]; })`;
// A single swatch must be drawn; a ramp shows the whole class scheme, so most of its classes must be drawn (a place may
// have no water in the deepest class); and every data colour drawn must be in the key.
const DATA_TOKENS = [...[0, 1, 2, 3, 4].flatMap((i) => [`--c${i}`, `--people-${i}`]), ...[0, 1, 2, 3].map((i) => `--crop-${i}`), ...[1, 2, 3, 4, 5].map((i) => `--sea-${i}`), "--obs", "--crop-mark"];
const keyMatches = async (label) => {
  const keyc = await J(KEYCOLOURS.replace("e.matches('.ring, .edge, .box')).map((e) => {", "e.matches('.ring, .edge, .box')).map((e) => { const ramp = e.closest('.swatches') ? e.closest('li') : null;").replace("return [t, c]; })", "return [t, c, ramp ? [...e.closest('ul').children].indexOf(ramp) : -1]; })"));
  const drawn = new Set(await story("drawnColours()"));
  const dataDrawn = (await J(`${JSON.stringify(DATA_TOKENS)}.map((t) => { const i = document.createElement('i'); i.style.color = 'var(' + t + ')'; document.body.append(i); const c = getComputedStyle(i).color; i.remove(); return c; })`)).filter((c) => drawn.has(c));
  const single = keyc.filter(([, , r]) => r < 0), ramps = Object.values(Object.groupBy(keyc.filter(([, , r]) => r >= 0), ([, , r]) => r));
  const off = single.filter(([, c]) => !drawn.has(c)), thin = ramps.filter((g) => g.filter(([, c]) => drawn.has(c)).length < Math.ceil(g.length / 2));
  const missing = dataDrawn.filter((c) => !keyc.some(([, k]) => k === c));
  check(`${label}: the key's colours are the colours the map draws, and every data colour drawn is in the key`, off.length === 0 && thin.length === 0 && missing.length === 0, { off, thin, missing });
};
await story("go(1, { jump: true })"); await settle();
await ev("__mozambiqueStory.decades ? __mozambiqueStory.decades.ready().then(() => 1) : 1"); // the cells of "By decade" load apart
for (let c = 1; c < CH.length; c++) {
  if (c > 1) { await ev("document.getElementById('next').click()"); await settle(); }
  check(`chapter ${c} (${CH[c].title}): Next arrives on its first step, the tab marked`, (await chapter()) === CH[c].id && (await story("state.item.id")) === CH[c].items[0].id
    && (await ev("document.querySelector('#tabs [aria-current=step]').dataset.i")) === String(c));
  for (const [k, it] of CH[c].items.entries()) {
    if (k) { await ev("document.getElementById('next').click()"); await settle(); }
    const want = it.layer === "hotspot" ? (it.hot === "chokwe" ? ["depth-frame", "water-frame", "hotspot-chokwe", "chokwe-box"] : [`hotspot-${it.hot}-frame`, `hotspot-${it.hot}`]) : WANT[it.layer];
    const st = await J("(({ layer, place, rp, visible, item }) => ({ layer, place, rp, visible, item: item.id }))(window.__mozambiqueStory.state)");
    const rp = { min: RPS[0], default: DEF, max: MAX, sat: META.satellite ? META.satellite.period : DEF, coastcmp: 100 }[it.rp] ?? Number(it.rp);
    check(`${it.id} (${it.layer}, ${it.place}, ${rp} years): the story shows ${want.join(" + ")}`, st.item === it.id && st.layer === it.layer && st.place === it.place && st.rp === rp && JSON.stringify(st.visible) === JSON.stringify(want), st);
    if (mapOk) {
      const vis = await J("(() => { const m = window.__mozambiqueStory.map(); return window.__mozambiqueStory.managed().filter((id) => m.getLayer(id) && m.getLayoutProperty(id, 'visibility') === 'visible'); })()");
      const extra = vis.filter((v) => !want.includes(v) && v !== "province-pick"), missing = want.filter((w) => !vis.includes(w));
      check(`${it.id}: after the fade the map shows exactly those layers`, extra.length === 0 && missing.length === 0, { extra, missing });
      await keyMatches(`${it.id}, Classic map`);
    }
    check(`${it.id}: the key's head names the map`, (await ev("document.querySelector('#stage-chip .title').textContent.length")) > 3);
    const fold = await J(`(() => { const i = document.getElementById('${it.id}'), b = i.querySelector(':scope > .see'), m = i.querySelector(':scope > .more');
      return { btn: b.hidden ? null : b.textContent, more: m ? !m.hidden : null, words: [...i.children].filter((x) => x.offsetParent && !x.matches('h2, .see, .try')).length }; })()`);
    check(`${it.id}: its words are open and one See more is left${fold.btn ? "" : " (nothing folded)"}`, fold.words > 0 && (fold.btn === null || fold.btn === "See more"), fold);
    if (fold.btn) {
      await ev(`document.querySelector('#${it.id} > .see').click()`); await sleep(150);
      const fits = await J(`(() => { const i = document.getElementById('${it.id}'), p = document.getElementById('panel').getBoundingClientRect(), m = i.querySelector(':scope > .more');
        return [i.querySelector(':scope > .see').textContent, !m || !m.hidden, p.bottom <= innerHeight + 0.5, p.right <= innerWidth]; })()`);
      check(`${it.id}: See more opens the rest and becomes See less, in a panel that stays on the screen`, fits[0] === "See less" && fits[1] && fits[2] && fits[3], fits);
      if (SHOTS[it.id]) await shot(`story-${SHOTS[it.id]}-1440`);
      await ev(`document.querySelector('#${it.id} > .see').click()`); await sleep(100);
      check(`${it.id}: See less folds it again`, (await ev(`document.querySelector('#${it.id} > .see').textContent`)) === "See more");
    } else if (SHOTS[it.id]) await shot(`story-${SHOTS[it.id]}-1440`);
    if (it.id === "beat-4b") {
      const names = await J("[...document.querySelectorAll('#province-bars button')].map((b) => b.dataset.name)");
      check("one bar per province, largest first, as in meta.json", JSON.stringify(names) === JSON.stringify(ST.provinces.ranked.map((r) => r.name)), names);
    }
    if (it.id === "beat-5-short") {
      const items = await J("[...document.querySelectorAll('#beat-5-short .place-list li')].map((li) => li.textContent)");
      check("places: the list names each place with its people from meta.json", items.length === ST.hotspots.places.length && ST.hotspots.places.every((p, j) => items[j].includes(p.name) && items[j].includes(p.people.toLocaleString("en-GB"))), items);
    }
    if (it.hot && it.hot !== "chokwe") { const p = ST.hotspots.places[Number(it.hot) - 1], t = await ev(`document.querySelector('#${it.id} .hot-title').textContent`);
      check(`place ${it.hot}: the heading names ${p.name} and its people from meta.json`, t.includes(p.district) && t.includes(p.people.toLocaleString("en-GB")), t); }
    if (it.id === "beat-7" && META.satellite) check("the check states the M3 score from meta.json", (await ev("document.getElementById('sat-text').textContent")).includes(META.satellite.scores.csi.toFixed(2)));
  }
}
check("the last step offers to start again, with no chevron", (await ev("document.getElementById('next').textContent")) === "Start again"
  && (await ev("getComputedStyle(document.getElementById('next'), '::after').content")) === "none");
// the round map arrows came back at the foot of the map on 23 Dec 2026 (Sandy Tayts): two of them, none at the middle of the sides
check("two round map arrows, none at the middle of the sides; Back carries a chevron", (await ev("document.querySelectorAll('.turn').length")) === 2
  && (await ev("[...document.querySelectorAll('.turn')].every((b) => { const r = b.getBoundingClientRect(); return !r.height || r.top > innerHeight * 0.6; })"))
  && (await ev("getComputedStyle(document.getElementById('prev'), '::before').content")) === '""');
// 4b. the chapter "The coast": every figure equals coastal.json; the images load; the key's colours are the tokens
{
  const COASTAL = JSON.parse(readFileSync(here("site/mozambique/coastal/coastal.json")));
  const km = (v) => Math.round(v).toLocaleString("en-GB"), n = (v) => Number(v).toLocaleString("en-GB");
  await story(`go(${COAST_I})`); await settle();
  const text = (id) => ev(`document.getElementById('${id}').textContent.replace(/\\s+/g, ' ')`);
  const RP = COASTAL.return_periods.includes(DEF) ? DEF : COASTAL.beira.return_period, NAT = COASTAL.national.find((r) => r.return_period === RP);
  const t1 = await text("coast-1");
  check(`coast 1: land, people, buildings and cropland once in ${RP} years equal coastal.json`, [km(NAT.area_km2), n(NAT.people), n(NAT.buildings), n(NAT.cropland_ha)].every((v) => t1.includes(v)) && t1.includes(`once in ${RP} years`), t1.slice(0, 400));
  const rows = await J("[...document.querySelectorAll('#coast-periods-table tbody tr')].map((r) => [...r.cells].map((c) => c.textContent))");
  check("coast 1: the table has all nine return periods, equal to coastal.json", JSON.stringify(rows) === JSON.stringify(COASTAL.national.map((r) => [String(r.return_period), km(r.area_km2), n(r.people), n(r.buildings), n(r.cropland_ha)])), rows);
  const lead = [...COASTAL.provinces].sort((a, b) => b.by_period[String(RP)].area_km2 - a.by_period[String(RP)].area_km2).slice(0, 4).map((p) => p.province);
  const prov = await J("[...document.querySelectorAll('#coast-prov-table tbody th')].map((c) => c.textContent)");
  check("coast 1: the four leading provinces by sea-flooded land", JSON.stringify(prov) === JSON.stringify(lead), prov);
  check("coast 1: every how-computed line", (await ev("document.querySelectorAll('#coast-how li').length")) === COASTAL.how_computed.length);
  const SR = COASTAL.sea_vs_river_rp100.national, t2 = await text("coast-2");
  const share = `${Math.round((100 * SR.both.area_km2) / (SR.both.area_km2 + SR.sea_only.area_km2))}%`;
  check(`coast 2: sea only, both and river only at 100 years equal coastal.json, and the share in both (${share}) is computed`, [km(SR.both.area_km2), km(SR.sea_only.area_km2), km(SR.river_only.area_km2), n(SR.both.people), n(SR.sea_only.people), share].every((v) => t2.includes(v)), t2.slice(0, 400));
  check("coast 2: the headline names the sea's land, the lede gives its total, and the old wording is gone", /of the land the sea floods is also flooded by rivers/i.test(t2) && t2.includes(km(SR.both.area_km2 + SR.sea_only.area_km2)) && !/of that land/i.test(t2), t2.slice(0, 300));
  check("every step carries its chapter's name above its headline", await ev("[...document.querySelectorAll('#steps .item')].every((x) => x.dataset.chapterName && getComputedStyle(x, '::before').content.includes(x.dataset.chapterName))") && (await ev("document.getElementById('coast-2').dataset.chapterName")) === "The Coast");
  const Bm = Object.fromEntries(COASTAL.beira.maps.map((m) => [m.id, m])), csi = (a, b) => COASTAL.beira.csi.find((x) => x.pair[0] === a && x.pair[1] === b).csi.toFixed(2);
  const t3 = await text("coast-3"), t4 = await text("coast-4");
  check("coast 3: wet land in the Beira box on Aqueduct's map equals coastal.json", t3.includes(km(Bm.aqueduct_1km.wet_land_km2)) && t3.includes(Bm.aqueduct_1km.depth_m.median.toFixed(2)), t3.slice(0, 300));
  const r = Bm.deltares_90m.wet_land_km2 / Bm.aqueduct_1km.wet_land_km2, words = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"];
  check(`coast 4: both areas, the agreement, the share over 5 m and the ratio (${r.toFixed(2)}, said in words) from coastal.json`,
    [km(Bm.deltares_90m.wet_land_km2), km(Bm.aqueduct_1km.wet_land_km2), csi("aqueduct_1km", "deltares_90m"), `${(100 * Bm.deltares_90m.share_over_5m).toFixed(1)}%`, km(Bm.deltares_1km.wet_land_km2), csi("aqueduct_1km", "deltares_1km"), csi("deltares_1km", "deltares_90m")].every((v) => t4.includes(v))
    && (r < 3 || r > 10.5 || t4.toLowerCase().includes(`about ${words[Math.round(r)]} times as much`)), t4.slice(0, 500));
  const WL = COASTAL.water_level_check;
  check("coast 4: the water-level note, with the two marks stated as levels", t4.includes(WL.note) && t4.includes(`${WL.idai_marks_m_amsl.estuary.toFixed(1)} m`) && t4.includes(`${WL.idai_marks_m_amsl.open_coast.toFixed(1)} m`) && t4.includes("levels"));
  check("coast 5: every limit from coastal.json", JSON.stringify(await J("[...document.querySelectorAll('#coast-limits li')].map((l) => l.textContent)")) === JSON.stringify(COASTAL.limits));
  // since 22 Dec 2026 the map's key is short and carries no [P]; the mark is in the step's words (Sandy Tayts)
  check("coast: the depth classes are marked as placeholders, in the words' keys and in the words, not on the map's key", (await ev("document.querySelectorAll('#coast1-key .p, #coast4-key .p').length")) >= 2
    && (await ev("document.getElementById('coast-1').textContent.includes('[P]')")) && (await ev("document.querySelectorAll('#legend .p').length")) === 0);
  const tokenColours = (theme) => J(`${JSON.stringify(COASTAL.legend.classes.map((c) => c.token))}.map((t) => { const e = document.createElement('i'); e.style.background = 'var(' + t + ')'; document.body.append(e); const c = getComputedStyle(e).backgroundColor; e.remove(); return c; })`);
  const tokens = await tokenColours();
  const sws = await J("[...document.querySelectorAll('#coast4-key .sw')].map((e) => getComputedStyle(e).backgroundColor)");
  check("coast: the Beira key's colours are the five --sea tokens of the story, in order", JSON.stringify(sws.slice(0, tokens.length)) === JSON.stringify(tokens), [sws, tokens]);
  const rootTokens = await J(`${JSON.stringify(COASTAL.legend.classes.map((c) => c.token))}.map((t) => { const e = document.createElement('i'); e.style.background = 'var(' + t + ')'; document.documentElement.append(e); const c = getComputedStyle(e).backgroundColor; e.remove(); return c; })`);
  const imgs = JSON.parse(await ev(`(async () => { const out = []; for (const f of ${JSON.stringify(COASTAL.images.map((i) => i.file))}) { const im = new Image(); im.src = '../coastal/' + f; try { await im.decode(); } catch { out.push([f, 'no load']); continue; }
    const c = document.createElement('canvas'); c.width = im.width; c.height = im.height; const g = c.getContext('2d'); g.drawImage(im, 0, 0); const d = g.getImageData(0, 0, c.width, c.height).data, seen = new Set();
    for (let i = 0; i < d.length; i += 4) if (d[i + 3]) seen.add('rgb(' + d[i] + ', ' + d[i + 1] + ', ' + d[i + 2] + ')'); out.push([f, [...seen]]); } return JSON.stringify(out); })()`));
  const bad = imgs.filter(([, cs]) => !Array.isArray(cs) || !cs.length || cs.some((c) => !rootTokens.includes(c)));
  check(`coast: all ${COASTAL.images.length} images load, and every colour in them is a --sea token of tokens.css (the page repaints them)`, imgs.length === COASTAL.images.length && bad.length === 0, bad);
  if (mapOk) {
    check("coast 1: the country sea map is drawn as dots at the whole-country view", (await ev("window.__mozambiqueStory.map().getZoom()")) < 8 && (await ev("window.__mozambiqueStory.map().querySourceFeatures('sea-country-dots').length")) > 0);
    await story("pick(document.getElementById('coast-3'))"); await settle();
    const keySea = await J("[...document.querySelectorAll('#legend .swatches .sw')].map((e) => getComputedStyle(e).backgroundColor)");
    check("coast 3: the map's key shows the five --sea tokens of the story", JSON.stringify(keySea) === JSON.stringify(tokens), [keySea, tokens]);
    await shot("story-coast-beira-1440");
  }
  await story(`go(${COAST_I - 1})`); await sleep(200); await key("ArrowRight");
  check("the right key steps from The fields to The coast, and writes #coast", (await chapter()) === "coast" && (await ev("location.hash")) === "#coast");
  await key("ArrowRight"); check("the right key steps from The coast to The check", (await chapter()) === "check");
  await key("ArrowLeft"); check("the left key steps back to The coast", (await chapter()) === "coast");
}
// 5. the people bars change the flood drawn
await story(`go(${CH.findIndex((c) => c.id === "exposed")})`); await ev("document.querySelector('#beat-4 > .see').click()"); await sleep(200);
await ev(`document.querySelector('#bars button[data-rp="${MAX}"]').click()`); await sleep(3000);
check(`a bar picks its flood: the story is at once in ${MAX} years, and the map draws that extent`, (await story("state.rp")) === MAX && (!mapOk || String(await story("shownFile('extent')")).includes(`rp${MAX}`)), await story("shownFile('extent')"));
const table = await J("[...document.querySelectorAll('#bars-table tbody tr')].map((r) => [r.cells[0].textContent, r.cells[1].textContent])");
check("Read the chart values: people per return period from meta.json", JSON.stringify(table) === JSON.stringify(RPS.map((rp) => [String(rp), ST.people.by_period[String(rp)].total.toLocaleString("en-GB")])), table);
check("the shown event is one of three, the others named", (await ev("document.querySelectorAll('#event-tabs .chip').length")) === ST.events_summary.count);
const caps = await J("[...document.querySelectorAll('.cap')].map((c) => c.textContent)");
check("the figure notes carry no reference list (no Source: line, no ↗ link)", caps.length >= 8 && caps.every((c) => !c.includes("Source:") && !c.includes("↗")), caps.length);
// 6. limits, the crc-sdk call, credits
check("every limitation is printed", (await ev("document.querySelectorAll('#limits li').length")) === META.limitations.length);
await story(`go(${CH.length - 1})`); await settle();
if (META.crc) check("the last chapter shows the crc-sdk call from meta.json without opening anything", (await ev("document.querySelector('#crc-code code').textContent")) === META.crc.call && (await ev("!!document.getElementById('crc-code').offsetParent")));
check("the credits name every data provider and the story's designer, and the story links to Climate Risk Commons", await ev(`(() => { const c = document.getElementById('credits');
  return !document.querySelector('#sources, #context-sources, #crc-links') && !!document.querySelector('.crc-close a[href="${CRC}"]') && !!c.querySelector('a[href="https://sandy.tayts.com"]')
    && ['JRC', 'Copernicus Emergency Management Service', 'GHSL', 'ESA WorldCover', 'COD-AB', 'OpenStreetMap', 'Mapzen', 'Story design: Sandy Tayts'].every((w) => c.textContent.replace(/\\s+/g, ' ').includes(w)); })()`));
// 7. outside context: only inside <span data-src>, each id a sources.json entry checked "S"
{
  const outside = await ev(`(() => { const c = document.body.cloneNode(true); for (const e of c.querySelectorAll('[data-src], script')) e.remove(); return c.textContent; })()`);
  check("no stand-in, and outside-context words only inside data-src spans", !outside.includes("[Context") && (await ev("document.querySelectorAll('.standin').length")) === 0 && !/cassava|staple|IRRI|INE\b|UNICEF|Massingir|Macia/.test(outside));
  const ids = await J("[...new Set([...document.querySelectorAll('[data-src]')].flatMap((e) => e.dataset.src.split(/\\s+/)))]");
  check(`every data-src id on the page (${ids.length}) is checked "S" in sources.json`, ids.length > 0 && ids.every((i) => LEDGER.get(i)?.checked === "S") && (await ev("document.querySelectorAll('.src-unchecked').length")) === 0, ids);
}
{
  const AREAS = JSON.parse(readFileSync(here("site/mozambique/story/areas.json")));
  check(`areas.json: ${AREAS.length} reference areas, each with a source, a quote and checked "S", all US places`, AREAS.length >= 8 && AREAS.every((x) => x.checked === "S" && x.km2 > 0 && /^https:/.test(x.url) && x.quote && x.source && x.audience === "US"));
  const got = await J("[...document.querySelectorAll('[data-area]')].map((e) => [e.dataset.area, e.textContent])");
  const AREA = { land: landOf(DEF), crop: ST.cropland.total_ha / 100, rice: ST.rice_screen.total_ha / 100 };
  check("every area comparison on the page is filled and names one US place", got.length >= 5 && got.every(([, t]) => /^ \(about .+\)$/.test(t) && AREAS.filter((x) => t.includes(x.name)).length === 1 && !/Wales|Norfolk|London|Scotland|England|Ireland|Wight|Isle of Man/.test(t)), got);
  const bad = [];
  for (const [k, km2] of Object.entries(AREA)) { const t = got.find(([a]) => a.split(":")[0] === k)[1];
    for (const x of AREAS.filter((y) => t.includes(y.name))) { const r = km2 / x.km2; if (r < 0.2 || r > 30) bad.push([k, x.name, r]);
      if (t.includes(`the size of ${x.name}`) && /about the size of/.test(t.split(", or ")[0]) && t.indexOf(x.name) < (t.indexOf(", or ") < 0 ? 1e9 : t.indexOf(", or ")) && (r < 0.85 || r > 1.2)) bad.push([k, x.name, r, "not about the size"]); } }
  check("the places named are of a comparable size, by the figures in meta.json and areas.json", bad.length === 0, bad);
}
check("no lab person named", !(await ev("/Yuri|Shlyakht/.test(document.body.innerText)")));
// 8. the reader's own view: the map zooms and drags; Reset the map returns to the step's view
if (mapOk) {
  check("the map can be zoomed with the wheel and dragged, and does not rotate", await ev("(() => { const m = window.__mozambiqueStory.map(); return m.scrollZoom.isEnabled() && m.dragPan.isEnabled() && !m.dragRotate.isEnabled(); })()"));
  await story("go(4)"); await settle();
  const z0 = await ev("window.__mozambiqueStory.map().getZoom()");
  await send("Input.dispatchMouseEvent", { type: "mouseWheel", x: 1000, y: 450, deltaX: 0, deltaY: -400 }); await sleep(1500);
  const z1 = await ev("window.__mozambiqueStory.map().getZoom()");
  check("the wheel zooms the map, and Reset the map appears", z1 > z0 + 0.2 && !(await ev("document.getElementById('reset').hidden")), [z0, z1]);
  check("the wheel does not step chapters", (await chapter()) === CH[4].id);
  await ev("document.getElementById('reset').click()"); await settle();
  check("Reset the map returns to the step's view", Math.abs((await ev("window.__mozambiqueStory.map().getZoom()")) - z0) < 0.05 && (await ev("document.getElementById('reset').hidden")));
}
// 9. three screens: tabs above 1000 px, the slideshow below; the sheet on a phone; See more, See even more, See less
for (const [w, h] of [[820, 1180], [390, 844], [320, 780]]) {
  await size(w, h); await open();
  check(`no sideways scroll of the page at ${w} px`, (await ev("document.documentElement.scrollWidth - document.documentElement.clientWidth")) <= 0);
  check(`at ${w} px the map switch is on the screen`, await ev("(() => { const r = document.querySelector('.themes').getBoundingClientRect(); return r.right <= innerWidth && r.width > 0; })()"));
  if (w === 820 || w === 390) await shot(`story-cover-${w}`);
  await ev("document.getElementById('start').click()"); await settle();
  check(`at ${w} px the chapters are a slideshow: "1 of 10", the name as plain text, arrows, one mark per chapter; no list of chapters`, (await ev("document.getElementById('chapters').classList.contains('fold')"))
    && (await ev("document.getElementById('menu-count').textContent")) === `1 of ${CH.length - 1}` && (await ev("getComputedStyle(document.getElementById('tabs')).display")) === "none"
    && (await ev("document.getElementById('menu').tagName")) === "DIV" && (await ev("document.querySelectorAll('#menu-marks button').length")) === CH.length - 1);
  await ev("document.querySelector('#menu-marks button[data-i=\"3\"]').click()"); await settle();
  check(`at ${w} px a chapter's mark in the strip opens it`, (await chapter()) === CH[3].id && (await ev("document.getElementById('menu-count').textContent")) === `3 of ${CH.length - 1}`);
  if (w === 820) { await shot("story-flood-820"); await story(`go(${COAST_I})`); await settle(); await shot("story-coast-820"); }
  if (w <= 390) {
    const tall = [];
    for (let c = 1; c < CH.length; c++) { await story(`go(${c})`); await sleep(150); const r = await J("(() => { const p = document.getElementById('panel').getBoundingClientRect(); return [p.height / innerHeight, p.right <= innerWidth + 0.5, p.left >= 0, Math.abs(p.bottom - innerHeight) < 1]; })()"); if (r[0] > 0.6 || !r[1] || !r[2] || !r[3]) tall.push([c, r]); }
    check(`at ${w} px the words are a sheet at the foot of the screen, under the map, in no more than about half the screen`, tall.length === 0, tall);
    await story("go(1)"); await settle();
    const lv = async () => J("(() => { const i = document.getElementById('beat-0'); return [i.querySelector(':scope > .see').textContent, !i.querySelector(':scope > .lede').hidden, !i.querySelector(':scope > .more').hidden]; })()");
    const s0 = await lv(); await ev("document.querySelector('#beat-0 > .see').click()"); await sleep(200);
    const s1 = await lv(); await ev("document.querySelector('#beat-0 > .see').click()"); await sleep(200);
    const s2 = await lv(); await ev("document.querySelector('#beat-0 > .see').click()"); await sleep(200);
    const s3 = await lv();
    check(`at ${w} px a step shows its heading alone; See more opens its words, See even more the rest, See less folds it`,
      JSON.stringify([s0, s1, s2, s3]) === JSON.stringify([["See more", false, false], ["See even more", true, false], ["See less", true, true], ["See more", false, false]]), [s0, s1, s2, s3]);
    check(`at ${w} px the key lies on the map at its upper right, above the sheet`, await ev("(() => { const k = document.getElementById('legend').getBoundingClientRect(), p = document.getElementById('panel').getBoundingClientRect(); return k.right <= innerWidth && k.right > innerWidth - 24 && k.bottom < p.top; })()"));
    if (w === 390) { await shot("story-project-390"); await story(`go(${CH.findIndex((c) => c.id === "exposed")})`); await sleep(2500); await shot("story-exposed-390"); await ev("document.querySelector('#beat-4 > .see').click()"); await sleep(300); await shot("story-exposed-more-390"); }
  }
}
// 10. the two design systems: Crazy map by its address and remembered; its key's colours are drawn; back to Classic
await size(1440, 900); await open(`${URL}?theme=crazy`);
check("?theme=crazy: the Crazy map, marked in the switch", (await ev("document.body.classList.contains('crazy')")) && (await ev("document.querySelector('.themes .theme[aria-current=true]').dataset.theme")) === "crazy"
  && (await ev("getComputedStyle(document.body).getPropertyValue('--land').trim()")) === "#0b0e14");
await shot("story-crazy-cover-1440");
await open(URL);
check("the choice is remembered: the page opens on the Crazy map without ?theme", await ev("document.body.classList.contains('crazy')"));
check("the Crazy map names its own colours in the words", (await ev("document.querySelector('#coast-1 [data-colour=sea]')?.textContent || ''")) === "Gold" && (await ev("document.querySelector('#beat-2 [data-colour=more]').textContent")) === "Brighter");
if (mapOk) {
  await story("go(1, { jump: true })"); await settle();
  for (const it of CH.slice(1).flatMap((c) => c.items)) {
    await story(`go(${CH.findIndex((c) => c.items.some((x) => x.id === it.id))})`); await story(`pick(document.getElementById('${it.id}'))`); await settle();
    await keyMatches(`${it.id}, Crazy map`);
    if (["beat-3", "beat-4", "coast-3"].includes(it.id)) await shot(`story-crazy-${SHOTS[it.id]}-1440`);
  }
}
await story("go(2)"); await settle();
await ev("document.querySelector('.themes .theme[data-theme=classic]').click()"); await sleep(500);
for (let i = 0; i < 60 && (await ev("document.body && document.body.dataset.ready || ''")) !== "1"; i++) await sleep(200);
await sleep(2000);
check("the switch goes back to the Classic map, keeps the chapter, and is remembered", !(await ev("document.body.classList.contains('crazy')")) && (await chapter()) === CH[2].id && (await ev("localStorage.getItem('moz-theme')")) === "classic");
// 11. reduced motion: the camera jumps, layers switch without a fade, the cover holds its first map
await send("Emulation.setEmulatedMedia", { features: [{ name: "prefers-reduced-motion", value: "reduce" }] });
await open();
if (mapOk) {
  await story("go(2)"); await settle();
  check("under reduced motion the layers switch without a fade", (await ev("window.__mozambiqueStory.map().getPaintProperty('population', 'raster-opacity-transition').duration")) === 0);
  await story("go(0)"); await sleep(7500);
  check("under reduced motion the cover holds its first map", (await ev("document.querySelector('#legend .title').textContent")) === "Flood depth");
}
await send("Emulation.setEmulatedMedia", { features: [] });
// 12. a chapter can be opened by its address
await open(`${URL}#places`);
check("the address #places opens the Places chapter, past the cover", (await chapter()) === "places" && (await ev("document.body.classList.contains('started')")));
await open(`${URL}#coast`);
check("the address #coast opens The coast", (await chapter()) === "coast");
check("no console messages or script errors", messages.length === 0, messages);
// 13. without coastal.json: the chapter goes, the rest works
await send("Network.enable"); await send("Network.setCacheDisabled", { cacheDisabled: true }); await send("Network.setBlockedURLs", { urls: ["*coastal.json"] });
await send("Page.navigate", { url: "about:blank" }); await sleep(500);
await open(`${URL}#coast`);
const CH2 = await J("window.__mozambiqueStory.chapters.map((c) => c.dataset.chapter)");
check("coastal.json blocked: the story loads with 12 screens and no chapter The coast; #coast opens the cover", (await ev("document.body.dataset.ready")) === "1" && CH2.length === 12 && !CH2.includes("coast") && (await chapter()) === "start" && (await ev("document.querySelectorAll('#tabs button').length")) === 11, CH2);
check("coastal.json blocked: every figure is filled, no placeholder from the sea", (await ev("[...document.querySelectorAll('[data-n], [data-v]')].filter((e) => !e.textContent.trim()).length")) === 0 && !(await ev("document.body.textContent.includes('Sea flood')")));
if (mapOk) check("coastal.json blocked: the cover does not show the sea", !(await story("cover()")).includes("sea"));
const after = messages.filter((m) => !/coastal\.json|ERR_BLOCKED/.test(m));
check("coastal.json blocked: no console messages or script errors other than the blocked file", after.length === 0, after);
// 14. the chapter "The future": every figure equals story_future.json; without the file the chapter goes
await send("Network.setBlockedURLs", { urls: [] });
await send("Page.navigate", { url: "about:blank" }); await sleep(500);
await open(`${URL}#future`);
{
  const FUT = JSON.parse(readFileSync(here("site/mozambique/forward/data/story_future.json")));
  const text = (id) => ev(`document.getElementById('${id}').textContent`);
  check("the address #future opens The future", (await chapter()) === "future");
  const R = FUT.rain, K = FUT.chokwe, Lo = FUT.loss, p1 = (x) => `${x.toFixed(1)}%`;
  const t0 = await text("future-0"), parts = await J("[...document.querySelectorAll('#future-reference dt')].map((d) => d.textContent)");
  check("future 0: the card says source, scenario, what a figure means, what is measured, when and against what; the full reference is under See more", JSON.stringify(parts) === JSON.stringify(["Source", "Scenario", "What a figure means", "What is measured", "When", "Compared with"])
    && JSON.stringify(await J("[...document.querySelectorAll('#future-reference-full dt')].map((d) => d.textContent)")) === JSON.stringify(["Source and model", "Dataset version", "Scenario", "Member or statistic", "Variable", "Horizon", "Baseline", "How to cite"]), parts);
  check("future 0: release, pathway, variables, periods and crc-sdk version equal story_future.json, and nothing is left unfilled", [FUT.source.title, FUT.source.provider, FUT.source.release, FUT.source.licence, FUT.scenario, FUT.versions["crc-sdk"], FUT.rain.variable, FUT.chokwe.variable, FUT.rain.first, FUT.rain.last, String(FUT.chokwe.first), String(FUT.chokwe.last)].every((v) => t0.includes(v))
    && (await ev("[...document.querySelectorAll('#future-0 [data-v]')].every((e) => e.textContent.trim())")), t0.slice(0, 300));
  const t1 = await text("future-1");
  check("future 1: the median change, the periods and the pathway equal story_future.json", t1.includes(`${Math.round(R.median_change)} mm`) && t1.includes(p1(R.median_change_pct)) && t1.includes(R.first) && t1.includes(R.last) && t1.includes(FUT.scenario) && t1.includes(R.how), t1.slice(0, 300));
  const rows = await J("[...document.querySelectorAll('#future-rain-table tbody tr')].map((r) => r.cells[0].textContent)");
  check("future 1: one row per province, largest rise first", JSON.stringify(rows) === JSON.stringify(R.provinces.map((p) => p.name)), rows);
  const t3 = await text("future-3"), t1b = await text("future-1b"), tsea = await text("future-sea");
  check("future 1b: the median return period and its range equal story_future.json", t1b.includes(`once in ${R.shift.median} years`) && t1b.includes(String(R.shift.p5)) && t1b.includes(String(R.shift.p95)) && t1b.includes(R.shift.how), t1b.slice(0, 200));
  check("future sea: the median depths, the cells deeper and the publisher's description", tsea.includes(`${FUT.sea.median_first.toFixed(1)} m`) && tsea.includes(`${FUT.sea.median_last.toFixed(1)} m`) && tsea.includes(String(FUT.sea.cells_deeper)) && tsea.includes(FUT.sea.publisher_label), tsea.slice(0, 200));
  check("future 3: the card says the cells are not special to Chókwè, with the country's count", t3.includes(K.country_cells.toLocaleString("en-GB")) && /Nothing here is special/.test(t3));
  check("future 3: the town cell's depth in the first and the last year, and the cells deeper", t3.includes(`${K.town_depth_first.toFixed(1)} m`) && t3.includes(K.first) && t3.includes(`${K.town_depth_last.toFixed(1)} m`) && t3.includes(K.last) && t3.includes(String(K.cells_deeper)) && t3.includes(K.publisher_label), t3.slice(0, 300));
  const t4 = await text("future-4");
  check("future 4: the country's and Chókwè's loss, the leading province, and the word placeholder", t4.includes(p1(Lo.country.first)) && t4.includes(p1(Lo.country.last)) && t4.includes(p1(Lo.chokwe.first)) && t4.includes(p1(Lo.chokwe.last)) && t4.includes(Lo.provinces[0].name) && /placeholder/i.test(t4), t4.slice(0, 300));
  check("future 4: every limit from story_future.json", JSON.stringify(await J("[...document.querySelectorAll('#future-limits li')].map((l) => l.textContent)")) === JSON.stringify(FUT.limits));
  const im = JSON.parse(await ev(`(async () => { const i = new Image(); i.src = "../forward/data/${R.image.file}"; await i.decode(); return JSON.stringify([i.naturalWidth, i.naturalHeight]); })()`));
  check("future 1: the rain image loads at the size its grid states", im[0] === R.image.grid.cols && im[1] === [...R.image.grid.row_repeats].reduce((a, b) => a + Number(b), 0), im);
  check("the credits name CRC Open and its licence", (await text("credits")).includes(FUT.source.release) && (await text("credits")).includes(FUT.source.licence));
}
{ // the chapter "By decade": the picker, the two maps and the chart follow decades.json
  const D = JSON.parse(readFileSync(here("site/mozambique/forward/data/decades.json"))), n = D.periods.length - 1, int = (v) => Number(v).toLocaleString("en-GB");
  const row = (rp) => D.by_return_period.find((r) => r.return_period === rp), r100 = row(100), r20 = row(20);
  await ev("void (location.hash = '#decades')"); await settle();
  await ev("__mozambiqueStory.decades.ready().then(() => 1)"); await settle();
  const text = (id) => ev(`document.getElementById('${id}').textContent`);
  const st = () => J("({ rp: __mozambiqueStory.state.frp, k: __mozambiqueStory.state.fk, vis: __mozambiqueStory.state.visible, title: document.querySelector('#legend .sub').textContent })");
  const h1 = await text("decades-1");
  check("By decade: the first step opens on the first climate, with the areas of decades.json in its heading", (await chapter()) === "decades" && h1.includes(int(r100.km2_deep[0])) && h1.includes(int(r100.km2_deep[n])) && (await st()).k === 0 && (await st()).rp === 100, h1.slice(0, 160));
  // the maps are drawings of the source's cells (forward/data/surfaces/, flood_lab.mozambique.story_surfaces): one image
  // for each return period and climate, and one of where the deep water spreads for each return period
  const ZS = JSON.parse(readFileSync(here("site/mozambique/forward/data/surfaces/surfaces.json"))).rflood;
  const shown = (id) => ev(`String(__mozambiqueStory.shownFile('${id}') || '')`);
  const colourOf = (tokens) => J(`${JSON.stringify(tokens)}.map((t) => { const i = document.createElement('i'); i.style.color = 'var(' + t + ')'; document.body.append(i); const c = getComputedStyle(i).color; i.remove(); return c; })`);
  const depthColours = await colourOf(ZS.classes.map((c) => c.token)), drawn1 = await story("drawnColours()");
  check("By decade: the map is the smooth drawing for that return period and climate, in the depth colours, with no cell layer", String((await st()).vis) === "decade-depth"
    && (await shown("decade-depth")).endsWith(`surfaces/${ZS.image.files["100"][0]}`) && drawn1.length > 1 && drawn1.every((c) => depthColours.includes(c))
    && (await ev("__mozambiqueStory.map().getLayer('decade-depth').type")) === "raster" && !(await ev("!!__mozambiqueStory.map().getSource('decade-cells')")), { shown: await shown("decade-depth"), drawn1 });
  await ev("void document.querySelector('#decades-1 [data-frp=\"20\"]').click()"); await sleep(400);
  await ev("(() => { const i = document.querySelector('#decades-1 .fpick input'); i.value = '3'; i.dispatchEvent(new Event('input', { bubbles: true })); return 1; })()"); await sleep(600);
  const s2 = await st(), read = await ev("document.querySelector('#decades-1 [data-fread]').textContent");
  check("By decade: the picked return period and climate change the image shown", (await shown("decade-depth")).endsWith(`surfaces/${ZS.image.files["20"][3]}`), await shown("decade-depth"));
  check("By decade: a return period and a climate picked in the step set the map, its key and the figure read out", s2.rp === 20 && s2.k === 3 && s2.title.includes("once in 20 years") && s2.title.includes(D.periods[3].label) && read.includes(int(r20.km2_deep[3])) && read.includes(int(r20.km2_deep[0])), { s2, read });
  await ev("void document.getElementById('next').click()"); await settle();
  const s3 = await st(), read3 = await ev("document.querySelector('#decades-2 [data-fread]').textContent");
  check("By decade: the second step keeps the return period, opens on the last climate and counts the cells that joined", s3.rp === 20 && s3.k === n && String(s3.vis) === "decade-joins" && read3.includes(int(r20.joined_by_period[n])) && read3.includes(int(r20.cells_deep[0])), { s3, read3 });
  { // where the deep water spreads: blue in the first climate, the change colours for what joins, up to the climate picked
    const first = (await colourOf(["--c1"]))[0], later = await colourOf(["--chg-more-1", "--chg-more-2", "--chg-more-3", "--chg-more-4"]);
    const atLast = await story("drawnColours()");
    await ev("void __mozambiqueStory.decades.set(20, 0)"); await sleep(900);
    const atFirst = await story("drawnColours()");
    await ev(`void __mozambiqueStory.decades.set(20, ${n})`); await sleep(900);
    check("By decade: the spread is the image of that return period: blue and every later colour in the last climate, blue alone in the first",
      (await shown("decade-joins")).endsWith(`surfaces/${ZS.joins.files["20"]}`) && atLast.includes(first) && later.every((c) => atLast.includes(c)) && atLast.every((c) => c === first || later.includes(c))
      && JSON.stringify(atFirst) === JSON.stringify([first]), { atLast, atFirst });
  }
  check("By decade: its heading names the return period that is as large in the last climate", r100.same_size_in_the_last == null || (await text("decades-2")).includes(`once in ${r100.same_size_in_the_last} years`.replace("once", "Once")) || (await ev("document.querySelector('#decades-2 h2').textContent.toLowerCase()")).includes(`once in ${r100.same_size_in_the_last} years`));
  await ev("void __mozambiqueStory.open(__mozambiqueStory.state.item, true)"); await sleep(500);
  const chart = await J("(() => { const c = document.getElementById('decades-chart'); return { lines: c.querySelectorAll('polyline').length, on: c.querySelectorAll('polyline.on').length, dots: c.querySelectorAll('circle').length, end: c.querySelector('.end.on').textContent, rows: document.querySelectorAll('#decades-table tbody tr').length }; })()");
  check("By decade: the chart has a line for each return period, the chosen one strong, and a table of its values", chart.lines === D.return_periods.length && chart.on === 1 && chart.dots === D.periods.length && chart.end === "20" && chart.rows === D.periods.length, chart);
  await shot("story-decades-joins-1440");
}
await send("Network.setBlockedURLs", { urls: ["*decades.json"] });
await send("Page.navigate", { url: "about:blank" }); await sleep(500);
await open(`${URL}#decades`);
{
  const CH4 = await J("window.__mozambiqueStory.chapters.map((c) => c.dataset.chapter)");
  check("decades.json blocked: the story loads with The future and without By decade", (await ev("document.body.dataset.ready")) === "1" && CH4.length === 12 && CH4.includes("future") && !CH4.includes("decades") && (await chapter()) === "start", CH4);
}
await send("Network.setBlockedURLs", { urls: ["*story_future.json"] });
await send("Page.navigate", { url: "about:blank" }); await sleep(500);
await open(`${URL}#future`);
const CH3 = await J("window.__mozambiqueStory.chapters.map((c) => c.dataset.chapter)");
check("story_future.json blocked: the story loads with no chapter The future; #future opens the cover", (await ev("document.body.dataset.ready")) === "1" && CH3.length === 11 && !CH3.includes("future") && !CH3.includes("decades") && (await chapter()) === "start", CH3);
check("story_future.json blocked: every figure is filled", (await ev("[...document.querySelectorAll('[data-n], [data-v]')].filter((e) => !e.textContent.trim()).length")) === 0);
await send("Network.setBlockedURLs", { urls: [] });
B.close();
if (evErrors.length) check("no expression threw after the last check", true);
if (failures.length) { console.error(`${failures.length} check(s) failed`); process.exit(1); }
process.exit(0);
