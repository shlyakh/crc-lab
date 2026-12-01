// About page checks, run by tools/smoke-flood.mjs with its browser helpers (no npm dependencies).
// The page: site/flood/about/ (data ../data/about.json, python -m flood_lab.page_about).
import { readFileSync, writeFileSync } from "node:fs";

export async function aboutChecks({ ev, send, check, sleep, size, open, shot, URL, S }) {
  const about = JSON.parse(readFileSync(new globalThis.URL("../site/flood/data/about.json", import.meta.url)));
  const base = URL.replace(/\/?$/, "/");
  const page = base + "about/";
  const screen = async (name) => { const s = await send("Page.captureScreenshot", { format: "png" }); writeFileSync(`${S}/${name}.png`, Buffer.from(s.result.data, "base64")); };
  // header links from the two pages
  await size(1440, 900); await open(base);
  check("the main page's header links to About", await ev("!!document.querySelector('header.top nav a[href=\"about/\"]')"));
  await open(base + "triggers/");
  check("the Demo 2 page's header links to About", await ev("!!document.querySelector('header.top nav a[href=\"../about/\"]')"));
  await ev("document.querySelector('header.top nav a[href=\"../about/\"]').click()"); await sleep(1500);
  check("the About link from Demo 2 opens the About page", (await ev("location.pathname")).endsWith("/flood/about/") && (await ev("document.body.dataset.ready")) === "1");
  await open(page);
  check("the About page draws", (await ev("document.body.dataset.ready")) === "1", await ev("document.body.dataset.error"));
  check("the answer is the generated text of both pages", (await ev("document.getElementById('answer-rain').textContent")).includes(about.answer.rain) && (await ev("document.getElementById('answer-coastal').textContent")).includes(about.answer.coastal));
  await ev("(async () => { for (const i of document.querySelectorAll('main img')) { i.scrollIntoView(); await new Promise((r) => setTimeout(r, 120)); } })()"); await sleep(900);
  const diagrams = await ev("['fig-architecture','fig-stages'].map((id) => { const i = document.querySelector('#' + id + ' img'); return !!i && i.complete && i.naturalWidth > 0 && !!i.alt; })");
  check("both diagrams load, with alt text", diagrams.length === 2 && diagrams.every(Boolean), diagrams);
  check("the legend names the four owners", (await ev("document.querySelectorAll('#legend [data-owner]').length")) === 4);
  check("one owner row per diagram box", (await ev("document.querySelectorAll('#owners-table tbody tr').length")) === about.diagrams.boxes.length);
  check("seven walkthrough steps, each with links", (await ev("document.querySelectorAll('#steps li.step').length")) === 7 && (await ev("[...document.querySelectorAll('#steps li.step')].every((l) => l.querySelectorAll('.links a').length > 0)")));
  check("the marks table has four rows", (await ev("document.querySelectorAll('#marks-table tbody tr').length")) === 4);
  const failed = await ev("[...document.querySelectorAll('#why-failed li')].map((l) => l.textContent)");
  check("the failed conditions are shown with their numbers", failed.length === about.sandy.why.failed.length && failed.length > 0 && failed.every((t, i) => t.includes(about.sandy.why.failed[i]) && /measured [^,]*\d/.test(t) && /limit [^:]*\d/.test(t)), failed);
  const sfigs = await ev("[...document.querySelectorAll('#sandy-figs img')].map((i) => i.complete && i.naturalWidth > 0)");
  check("the Sandy figures load", sfigs.length === 2 && sfigs.every(Boolean), sfigs);
  check("one stage row per stage with records", (await ev("document.querySelectorAll('#stage-table tbody tr').length")) === about.stages.rows.length);
  check("the disclaimer is on the page", (await ev("document.getElementById('disclaimer').textContent")) === about.disclaimer);
  check("every image is lazy-loaded with alt text", await ev("[...document.querySelectorAll('main img')].every((i) => i.loading === 'lazy' && i.alt)"));
  await ev("scrollTo(0, 0)"); await sleep(200); await shot("about-1440");
  await ev("document.getElementById('architecture').scrollIntoView()"); await sleep(300); await screen("about-1440-architecture");
  await ev("document.getElementById('sandy').scrollIntoView()"); await sleep(300); await screen("about-1440-sandy");
  await size(390, 844); await open(page);
  const overflow = await ev("document.documentElement.scrollWidth - document.documentElement.clientWidth");
  check("About: no sideways scroll at phone width", overflow <= 0, overflow);
  await ev("(async () => { for (const i of document.querySelectorAll('main img')) { i.scrollIntoView(); await new Promise((r) => setTimeout(r, 120)); } })()"); await sleep(900);
  await shot("about-390");
  for (const id of ["architecture", "marks-table", "stage-table"]) { await ev(`document.getElementById('${id}').scrollIntoView()`); await sleep(300); await screen(`about-390-${id}`); }
  await size(1440, 900);
}
