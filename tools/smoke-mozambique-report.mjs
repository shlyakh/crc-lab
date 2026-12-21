// Headless check of the Mozambique river flood report (site/mozambique/report/, written by tools/mozambique-report.mjs),
// against the live story and the data files. Chrome DevTools protocol, no npm dependencies (tools/lib-cdp.mjs).
//   node tools/smoke-mozambique-report.mjs <out dir> [site root url]
// Exits 1 on a failed check, a console message or a script error; writes screenshots to <out dir>.
import { mkdirSync, readFileSync, writeFileSync, existsSync, statSync } from "node:fs";
import { launch, sleep } from "./lib-cdp.mjs";

const [OUTDIR, ROOT_ARG = "http://127.0.0.1:8000/"] = process.argv.slice(2);
if (!OUTDIR) { console.error("usage: node tools/smoke-mozambique-report.mjs <out dir> [site root url]"); process.exit(2); }
const ROOT = ROOT_ARG.replace(/\/?$/, "/");
mkdirSync(OUTDIR, { recursive: true });
const PORT = Number(process.env.CDP_PORT) || 9401;
const here = (p) => new URL(`../${p}`, import.meta.url);
const META = JSON.parse(readFileSync(here("site/mozambique/data/meta.json")));
const LAYERS = JSON.parse(readFileSync(here("site/mozambique/data/layers.json")));
const PDF = here("site/mozambique/report/mozambique-river-flood-report.pdf");
const int = (v) => Number(v).toLocaleString("en-GB");
const norm = (s) => String(s).replace(/\s+/g, " ").trim();
const failures = [];
const check = (name, ok, got) => { console.log(`${ok ? "ok  " : "FAIL"} ${name}${ok ? "" : ` — got ${JSON.stringify(got)}`}`); if (!ok) failures.push(name); };

const B = await launch({ port: PORT, profile: `${OUTDIR}/cdp-profile-mozambique-report` });
const size = (width, height) => B.send("Emulation.setDeviceMetricsOverride", { width, height, deviceScaleFactor: 1, mobile: width < 600 });
const shot = async (name) => { const s = await B.send("Page.captureScreenshot", { format: "png" }); writeFileSync(`${OUTDIR}/${name}.png`, Buffer.from(s.result.data, "base64")); };

// 1. the live story's chapters and headlines
await size(1440, 900);
const sReady = await B.open(`${ROOT}mozambique/story/`, "document.body.dataset.ready || document.body.dataset.error || ''");
check("the live story loaded", sReady === "1", sReady);
const LIVE = sReady === "1" ? await B.ev("window.__mozambiqueStory.chapters.slice(1).map((c) => ({ id: c.dataset.chapter, title: c.dataset.title, heads: [...c.querySelectorAll(':scope > .item > h2')].map((h) => h.textContent) }))") : [];
B.messages.length = 0;

// 2. the report on screen
const REPORT = `${ROOT}mozambique/report/`;
const rReady = await B.open(REPORT, "document.readyState === 'complete' ? '1' : ''");
check("the report loaded", rReady === "1");
await B.ev("(async () => { await document.fonts.ready; await Promise.all([...document.images].map((i) => i.decode().catch(() => null))); return true; })()");
await sleep(300);
await shot("report-top-1440");
check("the shared header marks Mozambique river flood and Report", (await B.ev("document.querySelector('.proj[aria-current]')?.textContent")) === "Mozambique river flood"
  && (await B.ev("document.querySelector('.pages a[aria-current]')?.textContent")) === "Report"
  && JSON.stringify(await B.ev("[...document.querySelectorAll('.pages a')].map((a) => a.textContent)")) === JSON.stringify(["Story", "Explorer", "Report", "Future climate (trial)"]));
const GOT = await B.ev("[...document.querySelectorAll('section.chapter')].map((s) => ({ id: s.dataset.chapter, title: s.querySelector('h2').textContent, heads: [...s.querySelectorAll(':scope > .item > h3')].map((h) => h.textContent) }))");
check(`one section per story chapter (${LIVE.length}), in the story's order`, LIVE.length > 0 && JSON.stringify(GOT.map((g) => g.id)) === JSON.stringify(LIVE.map((c) => c.id)), GOT.map((g) => g.id));
for (const c of LIVE) {
  const g = GOT.find((x) => x.id === c.id) || { heads: [], title: "" };
  check(`chapter ${c.id}: the title and the ${c.heads.length} headlines are the live story's`, norm(g.title).endsWith(norm(c.title)) && JSON.stringify(g.heads.map(norm)) === JSON.stringify(c.heads.map(norm)), { want: c.heads, got: g.heads });
}
const imgs = await B.ev("[...document.images].map((i) => [i.getAttribute('src'), i.naturalWidth])");
check(`every figure image loads (${imgs.length})`, imgs.length >= 8 && imgs.every(([, w]) => w > 0), imgs.filter(([, w]) => !w));
check("every chapter figure has a number, a title and a credit line", await B.ev("[...document.querySelectorAll('section.chapter figure.map')].every((f) => /^Figure \\d+\\./.test(f.querySelector('.ftitle').textContent) && f.querySelector('.credit').textContent.length > 40)"));
const DEF = LAYERS.default_period, heroWant = int(META.story.people.by_period[String(DEF)].total);
check("the headline figure is the people on flooded land at the default period (meta.json)", (await B.ev("document.querySelector('.hero .big').textContent")) === heroWant, heroWant);
const per = await B.ev("[...document.querySelectorAll('table[data-table=periods] tbody tr')].map((r) => [r.cells[0].textContent, r.cells[1].textContent])");
check("the by-return-period table: people on flooded land per period equal meta.json", JSON.stringify(per) === JSON.stringify(LAYERS.periods.map((rp) => [String(rp), int(META.story.people.by_period[String(rp)].total)])), per);
const prov = await B.ev("[...document.querySelectorAll('table[data-table=provinces] tbody tr')].map((r) => [r.cells[0].textContent, r.cells[1].textContent])");
check("the province table equals meta.json", JSON.stringify(prov) === JSON.stringify([...META.story.provinces.ranked.map((r) => [r.name, int(r.people)]), ["Mozambique", int(META.story.provinces.national)]]), prov);
check("the crc-sdk call is printed as in meta.json", (await B.ev("[...document.querySelectorAll('pre.code code')].map((c) => c.textContent)")).every((t) => t === META.crc.call));
check("every limitation is printed in the annex", (await B.ev("document.querySelectorAll('#annex ul.limits li').length")) >= META.limitations.length);
const body = await B.ev("document.body.innerText");
check("no [P] placeholder for a missing number and no empty figure span", (await B.ev("[...document.querySelectorAll('span.p')].filter((e) => !/this study's choice/.test(e.title)).length")) === 0 && (await B.ev("[...document.querySelectorAll('[data-n], [data-v]')].filter((e) => !e.textContent.trim()).length")) === 0);
check("the title page says draft, generated from the story and the data files, with the build date, and the disclaimer", /draft screening study/i.test(body) && /generated from the story and the data files/.test(body)
  && body.includes(new Date(META.built_at).toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" }).replace("Sept", "Sep")) && body.includes(META.disclaimer));
check("no interactive parts left (buttons, Try this)", (await B.ev("document.querySelectorAll('main button, main .try, main .dots').length")) === 0);
const pdfHref = await B.ev("document.querySelector('a.pdf')?.href");
const head = pdfHref ? await fetch(pdfHref, { method: "HEAD" }).then((r) => r.status).catch((e) => e.message) : "no link";
check("a Download PDF link that answers", head === 200, [pdfHref, head]);
const pdfSize = existsSync(PDF) ? statSync(PDF).size : 0;
const pages = pdfSize ? (readFileSync(PDF).toString("latin1").match(/\/Type\s*\/Page[^s]/g) || []).length : 0;
check(`the PDF exists and is not a stub (${Math.round(pdfSize / 1024)} KB, ${pages} pages)`, pdfSize > 500_000 && pages >= LIVE.length + 2, [pdfSize, pages]);

// 3. print media: the site header and screen links are hidden
await B.send("Emulation.setEmulatedMedia", { media: "print" });
check("in print the site header and the screen links are hidden", await B.ev("getComputedStyle(document.querySelector('header.top')).display === 'none' && getComputedStyle(document.querySelector('.screen-only')).display === 'none'"));
await B.send("Emulation.setEmulatedMedia", { media: "" });

// 4. a phone: no sideways scroll
await size(390, 844); await B.open(REPORT, "document.readyState === 'complete' ? '1' : ''"); await sleep(500);
check("no sideways scroll of the page at 390 px", (await B.ev("document.documentElement.scrollWidth - document.documentElement.clientWidth")) <= 0);
await shot("report-top-390");
check("no console messages or script errors", B.messages.length === 0, B.messages);
B.close();
if (failures.length) { console.error(`${failures.length} check(s) failed`); process.exit(1); }
