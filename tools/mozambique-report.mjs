// Mozambique river flood: the report, a document generated from the story and the data files (first version, 20 Dec 2026;
// owner: "generating a document from the story and analysis, just to show it can be done, details later").
//   python3 -m http.server 8000 --bind 127.0.0.1 --directory site   (or just serve, in another shell)
//   node tools/mozambique-report.mjs [--url http://127.0.0.1:8000/] [--out site/mozambique/report]
// Opens the story (site/mozambique/story/) in headless Chrome over the DevTools protocol (no npm dependencies), steps
// through every chapter and headline, and for each map view captures the map alone (the .stage element; the
// reset button, the zoom buttons, the key and the attribution hidden, through the story's capture mode; the key's head
// becomes the figure's title and the attribution its credit line). The words are the story's own DOM after the story has filled it, everything opened;
// interactive parts are dropped or replaced by their static table. An analysis annex is built here from
// site/mozambique/data/meta.json and layers.json (the Explorer's table definitions, re-derived). No number is typed:
// every figure comes from the story's filled DOM or the data files. Writes <out>/index.html, report.css, fig/*.jpg and
// mozambique-floods-report.pdf (Page.printToPDF, A4) into a temporary folder, then swaps it in.
// Exits 1 with a message if the story or its map did not load, a figure is blank, or a [P] placeholder or an empty
// figure span remains. Deterministic apart from the basemap tiles (and the PDF's own creation date).
import { mkdirSync, readFileSync, writeFileSync, rmSync, renameSync, existsSync, statSync, mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { launch, sleep, OUTSIDE_HOSTS } from "./lib-cdp.mjs";

const REPO = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const arg = (name, dflt) => { const i = process.argv.indexOf(`--${name}`); return i > 0 ? process.argv[i + 1] : dflt; };
const ROOT = arg("url", "http://127.0.0.1:8000/").replace(/\/?$/, "/");
const OUT = path.resolve(REPO, arg("out", "site/mozambique/report"));
const PORT = Number(process.env.CDP_PORT) || 9401;
const PDF_NAME = "mozambique-floods-report.pdf";
// the capture: a fixed screen, so the figures are reproducible; JPEG keeps the set small
const VIEW = { width: 1440, height: 900, scale: 1.5 }, JPEG_Q = 72;

const die = (msg) => { console.error(`mozambique-report: ${msg}`); process.exit(1); };
const DATA = path.join(REPO, "site/mozambique/data");
const M = JSON.parse(readFileSync(path.join(DATA, "meta.json"), "utf8"));
const L = JSON.parse(readFileSync(path.join(DATA, "layers.json"), "utf8"));

// ---------- formatting (as the pages do it) ----------
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
const int = (v) => Number(v).toLocaleString("en-GB");
const pct = (x) => `${Math.round(100 * x)}%`;
const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const day = (iso) => { const d = new Date(`${String(iso).slice(0, 10)}T00:00:00Z`); return `${d.getUTCDate()} ${MONTHS[d.getUTCMonth()]} ${d.getUTCFullYear()}`; };
const upper = (s) => s.charAt(0).toUpperCase() + s.slice(1);
const words = (k) => upper(String(k).replace(/_/g, " "));
const cell = (v) => (typeof v === "number" ? (Number.isInteger(v) ? int(v) : String(v)) : esc(v ?? ""));
const ext = (href, text) => `<a href="${esc(href)}">${esc(text)}</a>`;

// ---------- the browser: the story, chapter by chapter ----------
const profile = mkdtempSync(path.join(tmpdir(), "moz-report-cdp-"));
// the relief tiles (Mapzen terrain on S3) are an outside host like the base map: a dropped request leaves a tile of
// relief out, not a figure wrong
// (by address, never by status: a 404 from our own site is a missing data file, and the figure would be published empty)
const B = await launch({ port: PORT, profile, ignore: OUTSIDE_HOSTS }).catch((e) => die(e.message));
const fail = (msg) => { B.close(); die(msg); };
await B.send("Emulation.setDeviceMetricsOverride", { width: VIEW.width, height: VIEW.height, deviceScaleFactor: VIEW.scale, mobile: false });
// reduced motion: the story jumps the camera and switches layers without a fade, so each capture is of a settled map
await B.send("Emulation.setEmulatedMedia", { features: [{ name: "prefers-reduced-motion", value: "reduce" }] });
const STORY = `${ROOT}mozambique/story/?theme=classic`; // the figures are of the Classic map
const ready = await B.open(STORY, "document.body.dataset.ready || document.body.dataset.error || ''").catch((e) => fail(`the story did not load: ${e.message}; is the site served at ${ROOT}?`));
if (ready !== "1") fail(`the story did not load at ${STORY} (${ready ? `data-error=${ready}` : "timed out"}); is the site served there?`);
const mapOk = await B.ev("(async () => { for (let i = 0; i < 100; i++) { const m = window.__mozambiqueStory.map(); if (m && m.getLayer('extent') && m.loaded()) return true; await new Promise((r) => setTimeout(r, 200)); } return false; })()");
if (!mapOk) fail(`the story's map did not load (the map library or the background map did not answer: ${await B.ev("document.getElementById('stage-msg').textContent")}); the figures would be blank`);
// the map alone, framed with even margins (the story's capture mode hides the cover, the panel, the key and the controls)
await B.ev("window.__mozambiqueStory.capture(true)");
// the cells of the chapter "By decade" are loaded apart from the story's start: its figures wait for them
await B.ev("window.__mozambiqueStory.decades ? window.__mozambiqueStory.decades.ready().then(() => true) : true");
await B.ev(`(() => { const s = document.createElement('style'); s.textContent = '.stage .reset, .legend, .stage-msg, .maplibregl-control-container { display: none !important; }'; document.head.append(s); })()`);
// the swatches of the keys carry the story's own colours (story.css, on body), which the report's stylesheets do not
// have: they are written into each swatch, so a key in the report shows the colours its figure is drawn in
await B.ev(`(() => { for (const e of document.querySelectorAll('#hero-text .sw, #steps .sw')) { const c = getComputedStyle(e); e.style.background = c.backgroundColor; if (c.boxShadow !== 'none') e.style.boxShadow = c.boxShadow; e.style.opacity = c.opacity; } return true; })()`);
await B.ev("document.fonts.ready.then(() => true)");

// waits until the map has drawn everything it was asked for: idle (no movement, every tile and image loaded)
const settle = () => B.ev(`(async () => {
  const m = window.__mozambiqueStory.map();
  if (window.__mozambiqueStory.decades) await window.__mozambiqueStory.decades.ready(); // the image of "By decade" for the climate shown
  for (let k = 0; k < 3; k++) {
    await new Promise((r) => { const t = setTimeout(r, 20000); m.once('idle', () => { clearTimeout(t); r(); }); m.triggerRepaint(); });
    await new Promise((r) => setTimeout(r, 250));
    if (m.loaded() && m.areTilesLoaded() && !m.isMoving()) return true;
  }
  return false;
})()`);
// a captured image is blank when it is (nearly) one flat colour: measured on a small copy in the page
const flat = (b64) => B.ev(`(async () => {
  const img = new Image(); img.src = 'data:image/jpeg;base64,${b64}'; await img.decode();
  const c = document.createElement('canvas'); c.width = 96; c.height = Math.round(96 * img.height / img.width);
  const g = c.getContext('2d'); g.drawImage(img, 0, 0, c.width, c.height);
  const d = g.getImageData(0, 0, c.width, c.height).data; let n = 0, s = 0, s2 = 0; const seen = new Set();
  for (let i = 0; i < d.length; i += 4) { const v = (d[i] + d[i + 1] + d[i + 2]) / 3; n++; s += v; s2 += v * v; seen.add((d[i] >> 4) * 256 + (d[i + 1] >> 4) * 16 + (d[i + 2] >> 4)); }
  const sd = Math.sqrt(s2 / n - (s / n) ** 2);
  return { sd: Math.round(sd * 10) / 10, colours: seen.size };
})()`);

const TMP = `${OUT}.tmp-${process.pid}`;
rmSync(TMP, { recursive: true, force: true }); mkdirSync(path.join(TMP, "fig"), { recursive: true });
const nChapters = await B.ev("window.__mozambiqueStory.chapters.length");
const figures = new Map(); // view key -> { n, file, title }
const itemFig = {}; // item id -> view key
let n = 0, bytes = 0;
for (let c = 0; c < nChapters; c++) {
  await B.ev(`window.__mozambiqueStory.go(${c}, { jump: true })`);
  const ids = await B.ev(`[...window.__mozambiqueStory.chapters[${c}].querySelectorAll(':scope > .item')].map((i) => i.id)`);
  for (const [k, id] of ids.entries()) {
    if (k) await B.ev(`window.__mozambiqueStory.pick(document.getElementById('${id}'), { jump: true })`);
    const st = await B.ev("(({ place, layer, rp, province }) => ({ place, layer, rp, province }))(window.__mozambiqueStory.state)");
    const key = `${st.place}|${st.layer || "depth"}|${st.rp}|${st.province || ""}`;
    itemFig[id] = key;
    if (figures.has(key)) continue;
    if (!(await settle())) fail(`the map did not settle for ${id} (${key}): tiles or images still loading after 60 s`);
    const r = await B.ev("(() => { const b = document.querySelector('.stage').getBoundingClientRect(); return { x: b.x, y: b.y, width: b.width, height: b.height }; })()");
    const shot = await B.send("Page.captureScreenshot", { format: "jpeg", quality: JPEG_Q, clip: { ...r, scale: 1 } });
    const b64 = shot.result.data, f = await flat(b64);
    if (f.sd < 4 || f.colours < 12) fail(`the figure for ${id} (${key}) is blank: one flat colour (sd ${f.sd}, ${f.colours} colours)`);
    const file = `fig/fig-${String(++n).padStart(2, "0")}-${id}.jpg`;
    const buf = Buffer.from(b64, "base64"); writeFileSync(path.join(TMP, file), buf); bytes += buf.length;
    const title = await B.ev("document.getElementById('stage-chip').textContent");
    figures.set(key, { n, file, title, width: Math.round(r.width * VIEW.scale), height: Math.round(r.height * VIEW.scale) });
    console.log(`figure ${n}: ${id} · ${title} · ${Math.round(buf.length / 1024)} KB`);
  }
}
const credit = (await B.ev("(document.querySelector('.maplibregl-ctrl-attrib-inner') || {}).textContent || ''")).trim();
if (!credit) fail("the map's attribution is empty: the figures would carry no credit line");

// the words: each chapter's filled DOM, everything opened, the interactive parts dropped or made static
const CH = await B.ev(`(() => {
  const unwrap = (e) => e.replaceWith(...e.childNodes);
  return window.__mozambiqueStory.chapters.map((ch) => {
    const c = ch.cloneNode(true);
    c.removeAttribute('hidden');
    for (const e of c.querySelectorAll('[hidden]')) e.removeAttribute('hidden');
    for (const e of c.querySelectorAll('.see, .try, .bars, .hbars, .fpick, .dchart, .dchart-note, #event-tabs, .chips, .btn, script')) e.remove();
    for (const e of c.querySelectorAll('button.head')) unwrap(e);
    for (const d of c.querySelectorAll('details')) { d.querySelector(':scope > summary')?.remove(); const div = document.createElement('div'); div.className = 'values'; div.append(...d.childNodes); d.replaceWith(div); }
    for (const e of c.querySelectorAll('button')) unwrap(e);
    for (const e of c.querySelectorAll('.is-active, .is-open')) e.classList.remove('is-active', 'is-open');
    for (const e of c.querySelectorAll('[aria-controls], [aria-expanded], [role]')) { e.removeAttribute('aria-controls'); e.removeAttribute('aria-expanded'); e.removeAttribute('role'); }
    // headings one level down: the chapter is the report's h2
    for (const tag of ['h3', 'h2']) for (const h of c.querySelectorAll(tag)) { const x = document.createElement(tag === 'h2' ? 'h3' : 'h4'); for (const a of h.attributes) x.setAttribute(a.name, a.value); x.append(...h.childNodes); h.replaceWith(x); }
    const items = [...c.querySelectorAll(':scope > .item')].map((it) => {
      const key = it.querySelector(':scope > ul.key'), caps = [...it.querySelectorAll('.cap')];
      return { id: it.id, head: (it.querySelector(':scope > h3') || {}).textContent || '', lede: !!it.querySelector(':scope > .lede'),
        html: it.outerHTML, keyHtml: key ? key.outerHTML : '', capHtml: caps.map((x) => x.outerHTML).join('') };
    });
    return { id: ch.dataset.chapter, title: ch.dataset.title, items };
  });
})()`);
const cover = await B.ev(`(() => { const c = document.getElementById('cover'); const q = (s) => c.querySelector(s);
  return { eyebrow: q('.eyebrow').textContent, title: q('h1').textContent, lede: q('.lede').textContent, big: q('.hero-figure .big').textContent, what: q('.hero-figure .what').textContent,
    key: q('#cover-key').outerHTML, disclaimer: q('#disclaimer').textContent }; })()`);
const credits = await B.ev("document.getElementById('credits').textContent.replace(/\\s+/g, ' ').trim()");
const storyMessages = [...B.messages];

// links in the words were made absolute by the story (served origin); write them relative to the report again
const siteRel = (href) => {
  if (!href.startsWith(ROOT)) return href;
  const t = href.slice(ROOT.length).split("/").filter(Boolean), here = ["mozambique", "report"];
  let i = 0; while (i < t.length && i < here.length && t[i] === here[i]) i++;
  return "../".repeat(here.length - i) + t.slice(i).join("/") || "./";
};
const relink = (html) => html.replace(/href="([^"]+)"/g, (_, h) => `href="${esc(siteRel(h.replace(/&amp;/g, "&")))}"`);

// ---------- the report: title page, contents, chapters, annex ----------
// figures are numbered in the order they appear in the chapters; the title page's map carries no number
const fig = (f, num, { cls = "", key = "", cap = "" } = {}) => `<figure class="map ${cls}"${num ? ` id="fig-${num}"` : ""}>
  <img src="${f.file}" width="${f.width}" height="${f.height}" alt="Map: ${esc(f.title)}">
  <figcaption><p class="ftitle">${num ? `<b>Figure ${num}.</b> ` : ""}${esc(f.title)}</p>${key}${cap}<p class="credit">${esc(credit)}</p></figcaption>
</figure>`;
// a map view is drawn at its first use in the chapters; a later item with the same view points to it, unless the item
// before it in the same chapter already showed that view
const shown = new Map(); // view key -> figure number in the report
function itemHtml(it, k, items) {
  const key = itemFig[it.id], f = figures.get(key);
  let html = relink(it.html);
  if (!f || (k > 0 && itemFig[items[k - 1].id] === key && shown.has(key))) return html;
  if (!shown.has(key)) {
    shown.set(key, shown.size + 1);
    // the item's key and map notes go under its figure
    if (it.keyHtml) html = html.replace(relink(it.keyHtml), "");
    if (it.capHtml) html = html.replace(relink(it.capHtml), "");
    const figure = fig(f, shown.get(key), { cls: key.split("|")[1] === "hotspot" ? "close" : "", key: relink(it.keyHtml), cap: relink(it.capHtml) });
    const after = it.lede ? /(<p class="lede"[^>]*>[\s\S]*?<\/p>)/ : /(<\/h3>)/;
    return after.test(html) ? html.replace(after, `$1${figure}`) : html.replace(/(<article[^>]*>)/, `$1${figure}`);
  }
  const num = shown.get(key);
  return html.replace(/(<\/h3>)/, `$1<p class="figref">Map: as <a href="#fig-${num}">Figure ${num}</a>.</p>`);
}
const coverFig = figures.get(itemFig.cover);
const chapters = CH.slice(1);

// the annex: the Explorer's tables (site/mozambique/explorer/mozambique.js, tables()), same columns and meanings
const S = M.story, PV = S.provinces, CROP = S.cropland, R = S.rice_screen, RC = R.check, H = S.hotspots, SAT = M.satellite;
const HOT = H.places, PERIODS = L.periods, CHOKWE = L.views.chokwe.title, per = (rp) => M.computed.periods[String(rp)];
const ex = M.exposure.items.filter((x) => x.values);
const table = (id, title, head, rows, note = "") => `<div class="tbl" id="t-${id}"><h4>${esc(title)}</h4><div class="tscroll"><table data-table="${id}"><thead><tr>${head.map((h) => `<th scope="col">${esc(h)}</th>`).join("")}</tr></thead><tbody>
${rows.map((r) => `<tr><th scope="row">${cell(r[0])}</th>${r.slice(1).map((c) => `<td>${cell(c)}</td>`).join("")}</tr>`).join("\n")}</tbody></table></div>${note ? `<p class="note">${esc(note)}</p>` : ""}</div>`;
const sources = new Map(L.sources.map((s) => [s.id, s])), JRC = sources.get("jrc-flood-maps");
const s = SAT.scores, iv = SAT.intervals;
const annex = `
<section class="annex" id="annex">
<h2>Analysis annex</h2>
<p>The tables below are read from the data files of the story and the Risk Explorer (<code>site/mozambique/data/meta.json</code>, <code>layers.json</code>), written by <code>python -m flood_lab.page_mozambique</code>. They are the Risk Explorer's tables, with the same columns.</p>
<h3 id="a-periods">By return period</h3>
${table("periods-land", "Return periods: land and water", ["Once in … years", "Land under water, km²", "With permanent water, km²", "Permanent water given a depth, km²", "Squares of about 1 km with water", "Wet 90 m pixels", `Land under water in the ${CHOKWE} box, km²`],
  PERIODS.map((rp) => [rp, per(rp).land_km2, per(rp).area_km2, per(rp).area_in_permanent_water_km2, per(rp).wet_cells_1km, per(rp).wet_pixels, per(rp).chokwe_land_km2]))}
${table("periods", "Return periods: people, buildings and cropland on flooded land", ["Once in … years", ...ex.map((x) => `${x.label} on flooded land`)],
  PERIODS.map((rp) => [rp, ...ex.map((x) => x.values[String(rp)])]), M.exposure.items.filter((x) => !x.values).map((x) => `${x.label}: ${x.note || x.status}`).join(" "))}
<h3 id="a-provinces">By province</h3>
${table("provinces", `Provinces: people on flooded land, once in ${PV.period} years`, ["Province", "People on flooded land"], [...PV.ranked.map((r) => [r.name, r.people]), ["Mozambique", PV.national]], PV.note)}
<h3 id="a-places">Places</h3>
${table("places", `Places: people and cropland on flooded land, once in ${H.parameters.period} years`, ["Place", "Rank", "District", "Province", "People on flooded land", "Cropland, ha", "West", "South", "East", "North"],
  [...HOT.map((p) => [p.name, p.rank, p.district, p.province, p.people, p.cropland_ha, ...p.cell.bounds]), [H.chokwe.name, "", "", "", H.chokwe.people, H.chokwe.cropland_ha, ...H.chokwe.bounds]], H.rule)}
<h3 id="a-check">Satellite check scores</h3>
${table("check", `Satellite check: map once in ${SAT.period} years against ${day(SAT.acquired)}`, ["Score", "Value", "95% low", "95% high"],
  [...Object.keys(s).map((k) => [k, s[k], iv[k]?.low ?? "", iv[k]?.high ?? ""]), ["csi of the terrain-only guess", SAT.terrain_fill.csi, SAT.terrain_fill.interval.low, SAT.terrain_fill.interval.high],
    ["csi difference, map less terrain-only guess", SAT.paired_csi_difference.value, SAT.paired_csi_difference.interval.low, SAT.paired_csi_difference.interval.high]],
  `${SAT.service}, product ${SAT.product}; ${SAT.sensors.join(", ")}. csi: critical success index, the share of pixels flooded on both among those flooded on either. Bias above 1: the map draws more water than the satellite saw.`)}
${table("events", `Floods at ${CHOKWE}`, ["Flood", "State", "Date", "Observed water, km²", "Share of the box imaged", "Source"],
  S.events.map((e) => [`${e.month} ${e.year}`, e.note || e.state, e.date || "", e.observed_km2 ?? "", e.share_of_box ?? "", e.source || ""]))}
${RC ? table("rice", `Rice screen checked against FAO's rice map at ${CHOKWE}`, ["Figure", "Value"], Object.entries(RC).filter(([, v]) => typeof v === "number").map(([k, v]) => [words(k), v]), RC.how) : ""}
<h3 id="a-method">Method</h3>
<p>The river flood depths of today come from the ${esc(JRC.short)} (${esc(JRC.provider)}). crc-sdk ${esc(M.crc.sdk_version)} reads them with this call (<code>${esc(M.crc.file)}</code>, <code>${esc(M.crc.function)}</code>, lines ${esc(M.crc.lines.join("–"))}):</p>
<pre class="code"><code>${esc(M.crc.call)}</code></pre>
<p>Checked on ${esc(day(M.crc.checked_on))}: the ${int(M.crc.matched_pixels)} pixels it returned in the test box (${esc(M.crc.box.join(", "))}) were compared with ${esc(M.crc.compared_with)}. Reading the whole country through the call is slow, so the maps and counts are drawn from the same published files by that reader.</p>
<p>People, buildings and cropland on flooded land are from stage ${esc(M.exposure.stage)} (variant <code>${esc(M.exposure.variant)}</code>; publisher's spurious-depth areas: ${esc(M.exposure.spurious_depth_mask)}; permanent water ${esc(M.exposure.permanent_water)}). ${ext(M.exposure.report, "How the counts were made")} · ${ext(M.how_computed, "How the flood maps were read")} · ${ext(M.generator, "The page generator")}</p>
${table("how", "How each figure was computed", ["Figure", "How"], Object.entries(M.computed.how))}
${table("versions", "Versions", ["What", "Version"], Object.entries(M.versions))}
<h3 id="a-limits">Limitations</h3>
<ul class="limits">${M.limitations.map((l) => `<li>${esc(l)}</li>`).join("")}${(M.exposure.caveats || []).map((l) => `<li>${esc(l)}</li>`).join("")}</ul>
<h3 id="a-sources">Sources and licences</h3>
<ul class="srcs">${L.sources.map((x) => `<li><b>${esc(x.title)}</b>, ${esc(x.provider)}. Licence: ${esc(x.licence)}. Data added ${esc(day(x.added))}${x.updated && x.updated !== x.added ? `, updated ${esc(day(x.updated))}` : ""}.${(x.caveats || []).length ? `<ul>${x.caveats.map((c) => `<li>${esc(c)}</li>`).join("")}</ul>` : ""}</li>`).join("")}
<li><b>Background map</b>: ${esc(credit)}</li></ul>
<h3 id="a-credits">Credits</h3>
<p class="credits">${esc(credits)}</p>
</section>`;

const built = day(M.built_at);
const toc = [...chapters.map((ch, i) => `<li><a href="#ch-${esc(ch.id)}">Chapter ${i + 1} · ${esc(ch.title)}</a></li>`), `<li><a href="#annex">Analysis annex</a></li>`].join("");
const shared = path.relative(OUT, path.join(REPO, "site/shared")).split(path.sep).join("/");
const html = `<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>${esc(cover.title)}: Mozambique Floods (draft report)</title>
<meta name="description" content="Draft. A report generated from the Mozambique Floods story and its data files: river and sea floods, people and cropland on flooded land, and a trial of a future climate.">
<meta name="generator" content="tools/mozambique-report.mjs">
<link rel="icon" href="data:,">
<link rel="stylesheet" href="${shared}/tokens.css">
<link rel="stylesheet" href="report.css">
<link rel="stylesheet" href="${shared}/site-header.css">
<style>@page { @top-left { content: "${esc(cover.title)} · draft report"; } }</style>
</head>
<body>
<!-- Generated by tools/mozambique-report.mjs from the story (mozambique/story/) and site/mozambique/data/meta.json and
     layers.json; do not edit by hand. Re-run: just mozambique-report. -->
<header class="top" data-project="mozambique">
  <div class="top-right"><span class="draft-badge">Draft</span></div>
</header>
<script src="${shared}/site-header.js"></script>
<main class="report">
<section class="title-page">
  <p class="eyebrow">${esc(cover.eyebrow)} · <span class="draft">Draft</span></p>
  <h1>${esc(cover.title)}</h1>
  <p class="standfirst">${esc(cover.lede)}</p>
  <p class="screen-only"><a class="pdf" href="${PDF_NAME}" download>Download PDF</a> <a href="../story/">Read the story</a> · <a href="../explorer/">Open the Risk Explorer</a></p>
  <div class="hero"><span class="big">${esc(cover.big)}</span><span class="what">${esc(cover.what)}</span></div>
  ${fig(coverFig, 0, { cls: "cover", key: cover.key })}
  <p class="about">A draft screening study. This report is generated from the story and the data files: its words and figures are the story's, and its annex is read from the data files built on ${esc(built)}.</p>
  <p class="disclaimer">${esc(cover.disclaimer)}</p>
</section>
<nav class="toc" aria-label="Contents"><h2>Contents</h2><ol>${toc}</ol></nav>
${chapters.map((ch, i) => `<section class="chapter" id="ch-${esc(ch.id)}" data-chapter="${esc(ch.id)}">
<h2><span class="num">Chapter ${i + 1}</span> ${esc(ch.title)}</h2>
${ch.items.map(itemHtml).join("\n")}
</section>`).join("\n")}
${annex}
</main>
</body>
</html>
`;

// ---------- checks on the words, then write ----------
const text = html.replace(/<[^>]+>/g, " ");
// A [P] the story shows on purpose (a class or value that is this study's choice) stays; one that stands for a
// number the generator has not written stops the run.
const chosen = /<span class="p" title="Placeholder: [^"]*this study's choice[^"]*">\[P\]<\/span>/g;
// (The data files' own sentences may also say "[P]" in plain words; only the story's marker spans are tested.)
if (/class="p"/.test(html.replace(chosen, ""))) fail("a [P] placeholder for a missing number is left in the report's text");
const emptySpan = html.match(/<span data-[nv]="[^"]*"[^>]*>\s*<\/span>|<code data-v="[^"]*"[^>]*>\s*<\/code>/);
if (emptySpan) fail(`an empty figure span is left in the report: ${emptySpan[0]}`);
if (storyMessages.length) fail(`the story wrote console messages or script errors: ${storyMessages.join(" | ")}`);

const CSS = readFileSync(path.join(REPO, "tools/mozambique-report.css"), "utf8");
writeFileSync(path.join(TMP, "report.css"), CSS);
writeFileSync(path.join(TMP, "index.html"), html);

// the PDF: the report printed from the temporary folder (file address; the shared stylesheets are found relative to it)
await B.send("Emulation.clearDeviceMetricsOverride");
await B.send("Emulation.setEmulatedMedia", { media: "print" });
const tmpUrl = pathToFileURL(path.join(TMP, "index.html")).href;
await B.open(tmpUrl);
const imgs = await B.ev("(async () => { await document.fonts.ready; const im = [...document.images]; await Promise.all(im.map((i) => i.decode().catch(() => null))); return im.filter((i) => !i.naturalWidth).map((i) => i.src); })()");
if (imgs.length) fail(`figures did not load in the report: ${imgs.join(", ")}`);
const pdf = await B.send("Page.printToPDF", { preferCSSPageSize: true, printBackground: true, displayHeaderFooter: false, generateDocumentOutline: true, generateTaggedPDF: true });
if (!pdf.result?.data) fail(`printing the PDF failed: ${JSON.stringify(pdf.error || pdf)}`);
const pdfBuf = Buffer.from(pdf.result.data, "base64");
writeFileSync(path.join(TMP, PDF_NAME), pdfBuf);
B.close();

// swap the new report in: the old one is kept until the new one is in place
const OLD = `${OUT}.old-${process.pid}`;
if (existsSync(OUT)) renameSync(OUT, OLD);
renameSync(TMP, OUT);
rmSync(OLD, { recursive: true, force: true });
await sleep(500);
try { rmSync(profile, { recursive: true, force: true, maxRetries: 5, retryDelay: 300 }); } catch { /* Chrome may still be closing its profile: a temporary folder, left to the system */ }

const pages = (pdfBuf.toString("latin1").match(/\/Type\s*\/Page[^s]/g) || []).length;
const kb = (b) => `${Math.round(b / 1024)} KB`;
console.log(`mozambique-report: ${path.relative(REPO, OUT)}/index.html (${kb(statSync(path.join(OUT, "index.html")).size)}), ${figures.size} figures (${kb(bytes)}), ${PDF_NAME} (${kb(pdfBuf.length)}, ${pages} pages A4)`);
