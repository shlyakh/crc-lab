// Headless check of Mozambique Floods as a site of its own, as tools/build-mozambique-site.py assembles it (24 Dec 2026;
// Chrome DevTools protocol, no npm dependencies; tools/lib-cdp.mjs). The pages themselves are checked where they are
// written, in site/mozambique/ (just mozambique-checks); this test checks what the move changes: every page loads from
// the new root with nothing missing, the header is the project's own, every link of the site leads somewhere, and the
// root forwards to the Outlook.
//   python3 tools/build-mozambique-site.py site <dir>/mozambique-floods
//   python3 -m http.server 8010 --bind 127.0.0.1 --directory <dir>      (the site under a path, as GitHub Pages serves it)
//   node tools/smoke-mozambique-site.mjs <out dir> http://127.0.0.1:8010/mozambique-floods/
// Exits 1 on a failed check, a console message, a failed request or a script error.
import { mkdirSync, rmSync, writeFileSync } from "node:fs";
import { launch, sleep, OUTSIDE_HOSTS } from "./lib-cdp.mjs";

const [S, ROOT0] = process.argv.slice(2);
if (!S || !ROOT0) { console.error("usage: node tools/smoke-mozambique-site.mjs <out dir> <url of the site's root>"); process.exit(2); }
const ROOT = ROOT0.replace(/[?#].*$/, "").replace(/\/?$/, "/");
mkdirSync(S, { recursive: true });
const profile = `${S}/cdp-profile-mozambique-site`; rmSync(profile, { recursive: true, force: true });
const B = await launch({ port: Number(process.env.CDP_PORT) || 9353, profile, ignore: OUTSIDE_HOSTS });
const failures = [];
const check = (name, ok, got) => { console.log(`${ok ? "ok  " : "FAIL"} ${name}${ok ? "" : ` — got ${JSON.stringify(got)}`}`); if (!ok) failures.push(name); };
const ev = async (e) => { try { return await B.ev(e); } catch (err) { return `threw: ${String(err.message).split("\n")[0]}`; } };
const J = async (e) => { const s = await ev(`JSON.stringify(${e})`); try { return JSON.parse(s); } catch { return s; } };
const READY = "document.body && (document.body.dataset.ready || document.body.dataset.error) || ''";
const shot = async (name) => { const s = await B.send("Page.captureScreenshot", { format: "png" }); writeFileSync(`${S}/${name}.png`, Buffer.from(s.result.data, "base64")); };
await B.send("Emulation.setDeviceMetricsOverride", { width: 1440, height: 900, deviceScaleFactor: 1, mobile: false });

const PAGES = [["outlook/", "Outlook"], ["story/", "Full Story"], ["explorer/", "Risk Explorer"], ["report/", "Report"]];
const NAMES = PAGES.map(([, name]) => name);
const links = new Set();
for (const [path, name] of PAGES) {
  const ready = await B.open(ROOT + path, path === "report/" ? "document.readyState === 'complete' ? '1' : ''" : READY);
  await sleep(path === "report/" ? 500 : 2500);
  check(`${path} loads at the new root`, ready === "1", ready);
  const h = await J(`(() => { const q = (s) => document.querySelector(s); const head = q(".site-header"); return {
    solo: !!head && head.classList.contains("solo"), home: q(".site-header .home")?.textContent, homeTo: q(".site-header .home")?.href,
    projects: document.querySelectorAll(".site-header .proj").length, pages: [...document.querySelectorAll(".site-header .pages a")].map((a) => a.textContent),
    pageTo: [...document.querySelectorAll(".site-header .pages a")].map((a) => a.href), here: q(".site-header .pages a[aria-current]")?.textContent,
    switch: document.querySelectorAll(".site-header .themes .theme").length, styled: getComputedStyle(head).backgroundColor } })()`);
  check(`${path}: the header is the project's own (its name, its four pages, no other project), and marks ${name}`,
    h.solo && h.home === "Mozambique Floods" && h.homeTo === ROOT + "outlook/" && h.projects === 0 && JSON.stringify(h.pages) === JSON.stringify(NAMES)
    && JSON.stringify(h.pageTo) === JSON.stringify(PAGES.map(([p]) => ROOT + p)) && h.here === name, h);
  check(`${path}: the header is drawn in the design (the deep bar) with the map switch`, h.styled !== "rgba(0, 0, 0, 0)" && (path === "report/" || h.switch === 2), h);
  // every link and every file the page names, on this site
  for (const u of await J(`[...document.querySelectorAll("a[href], link[href], script[src], img[src]")].map((e) => e.href || e.src).filter((u) => u.startsWith(${JSON.stringify(ROOT)})).map((u) => u.split("#")[0])`)) links.add(u);
  const out = await J(`[...document.querySelectorAll("a[href], link[href], script[src], img[src]")].map((e) => e.href || e.src).filter((u) => /^https?:/.test(u) && new URL(u).origin === location.origin && !u.startsWith(${JSON.stringify(ROOT)}))`);
  check(`${path}: nothing points at this server outside the site's root`, out.length === 0, out.slice(0, 5));
  await shot(`site-${path.replace("/", "")}`);
}
// the words' links (the stories fill them from the data files) are collected above once the pages are filled
const bad = [];
for (const u of links) { const st = await ev(`fetch(${JSON.stringify(u)}, { method: "HEAD" }).then((r) => r.status, () => 0)`); if (st !== 200) bad.push([u, st]); }
check(`every one of the ${links.size} addresses the pages name on this site answers`, links.size > 20 && bad.length === 0, bad.slice(0, 8));

// the Explorer's links into crc-lab (the flood lab's test records and gallery) are full addresses
await B.open(ROOT + "explorer/#tab=method", READY); await sleep(1500);
const lab = await J(`[...document.querySelectorAll("a[href*='flood/tests']")].map((a) => a.href)`);
check("the Explorer's links to the test records and gallery lead to crc-lab", Array.isArray(lab) && lab.length > 0 && lab.every((u) => u.startsWith("https://shlyakh.github.io/crc-lab/flood/tests/")), lab);

// the root: the Outlook; an old Explorer address with a state: the Explorer, in that state
await B.open(ROOT, READY); await sleep(1500);
check("the root opens the Outlook", (await ev("location.href")).startsWith(ROOT + "outlook/"), await ev("location.href"));
await B.open("about:blank", "'1'"); await B.open(`${ROOT}#rp=100&tab=future`, READY); await sleep(1500);
check("the root with an Explorer state opens the Explorer in that state", (await ev("location.pathname + location.hash")).includes("/explorer/#") && (await ev("location.hash")).includes("tab=future"), await ev("location.href"));
// the stories' links to the Explorer and to each other stay on the site
await B.open(ROOT + "outlook/", READY); await sleep(1500);
const onward = await J(`[...document.querySelectorAll("#steps a[href], #parked a[href]")].map((a) => a.href).filter((u) => new URL(u).origin === location.origin)`);
check("the Outlook's own links (the Full Story, the Risk Explorer) stay inside the site", Array.isArray(onward) && onward.length > 0 && onward.every((u) => u.startsWith(ROOT)), onward.filter?.((u) => !u.startsWith(ROOT)));

check("no page errors, console errors or failed requests", B.messages.length === 0, B.messages.slice(0, 8));
console.log(failures.length ? `${failures.length} check(s) failed` : "all checks passed");
process.exit(failures.length ? 1 : 0);
