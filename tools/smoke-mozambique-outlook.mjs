// Headless check of the Mozambique Outlook, "Future Climate of Mozambique" (site/mozambique/outlook/, 24 Dec 2026): a deck
// of the Full Story's steps that plays itself (Chrome DevTools protocol, no npm dependencies; tools/lib-cdp.mjs).
//   python3 -m http.server 8000 --bind 127.0.0.1 --directory site   (or just serve, in another shell)
//   node tools/smoke-mozambique-outlook.mjs <out dir> [url]
// Checks the header, the cover, the deck against its <template id="deck">, the first sentence of each slide, the play
// (its clock, Pause / Play, the space bar, the holds, the end, reduced motion), the change colours of the rain slide, a
// phone, an address, and that the Full Story is not a deck. Exits 1 on a failed check, a console message or a script
// error; writes screenshots to <out dir>. No number of the study is typed here: they come from the data files.
import { mkdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { launch, sleep, OUTSIDE_HOSTS } from "./lib-cdp.mjs";

const [S, URL0 = "http://127.0.0.1:8000/mozambique/outlook/"] = process.argv.slice(2);
if (!S) { console.error("usage: node tools/smoke-mozambique-outlook.mjs <out dir> [url]"); process.exit(2); }
const URL = URL0.replace(/[?#].*$/, ""), T0 = Date.now();
mkdirSync(S, { recursive: true });
// a profile of its own, emptied: the first open must be a fresh browser (no remembered map style)
const PROFILE = `${S}/cdp-profile-mozambique-outlook`; rmSync(PROFILE, { recursive: true, force: true });
const B = await launch({ port: Number(process.env.CDP_PORT) || 9352, profile: PROFILE, ignore: OUTSIDE_HOSTS });
const { send, messages } = B;
const evErrors = [];
const evError = (e, msg) => { evErrors.push(`${String(msg).split("\n")[0]} (in: ${e.replace(/\s+/g, " ").slice(0, 120)})`); return undefined; };
const ev = async (e) => { try { return await B.ev(e); } catch (err) { return evError(e, err.message); } };
const size = (width, height) => send("Emulation.setDeviceMetricsOverride", { width, height, deviceScaleFactor: 1, mobile: width < 600 });
const shot = async (name) => { const s = await send("Page.captureScreenshot", { format: "png" }); writeFileSync(`${S}/${name}.png`, Buffer.from(s.result.data, "base64")); };
const open = async (url = `${URL}?theme=classic`, wait = 2500) => { await B.open(url, "document.body && (document.body.dataset.ready || document.body.dataset.error) || ''"); await sleep(wait); };
let count = 0; const failures = []; const check = (name, ok, got) => { const errs = evErrors.splice(0), pass = !!ok && !errs.length; count++;
  console.log(`${pass ? "ok  " : "FAIL"} ${name}${pass ? "" : errs.length ? ` — an expression threw or could not be returned: ${errs.join(" | ")}` : ` — got ${JSON.stringify(got)}`}`); if (!pass) failures.push(name); };
const J = async (e) => JSON.parse(await ev(`JSON.stringify(${e})`));

// the expectations: the deck's template, the Full Story's steps and the projection's figures
const here = (p) => new globalThis.URL(`../${p}`, import.meta.url);
const FUT = JSON.parse(readFileSync(here("site/mozambique/forward/data/story_future.json")));
const PAGE = readFileSync(here("site/mozambique/outlook/index.html"), "utf8");
const TEMPLATE = PAGE.match(/<template id="deck"[^>]*>([\s\S]*?)<\/template>/)[1];
const DECK = [...TEMPLATE.matchAll(/<section class="chapter" data-chapter="([^"]+)"[^>]*>([\s\S]*?)<\/section>/g)].map(([, id, body]) =>
  ({ id, items: [...body.matchAll(/<article\b([^>]*)>/g)].map(([, a]) => (a.match(/\bdata-take="([^"]+)"/) || a.match(/\bid="([^"]+)"/))[1]) }));
// the Full Story's steps, past its own cover (the chapter "start", which the deck replaces with its own)
const STORY_TEXT = readFileSync(here("site/mozambique/story/story-text.html"), "utf8");
const STEPS = [...STORY_TEXT.split(/<section class="chapter" data-chapter="start"[^>]*>[\s\S]*?<\/section>/)[1]
  .matchAll(/<article class="item[^"]*" id="([^"]+)"/g)].map((m) => m[1]);
const SLIDES = DECK.slice(1).flatMap((c) => c.items), FIRST = SLIDES[0], LAST = SLIDES[SLIDES.length - 1];
const story = (js) => ev(`window.__mozambiqueStory.${js}`);
const item = () => story("state.item.id"), playing = () => ev("document.body.classList.contains('playing')");
const settle = () => sleep(1900);
const until = async (js, ms) => { const t = Date.now(); while (Date.now() - t < ms) { if (await ev(js)) return Date.now() - t; await sleep(100); } return -1; };
const key = async (k, code = k) => { for (const type of ["keyDown", "keyUp"]) await send("Input.dispatchKeyEvent", { type, key: k, code, ...(k === " " ? { text: " ", windowsVirtualKeyCode: 32 } : {}) }); await sleep(300); };
const mouse = (x, y, type = "mouseMoved", more = {}) => send("Input.dispatchMouseEvent", { type, x, y, ...more });
const tokenColours = (ts) => J(`${JSON.stringify(ts)}.map((t) => { const e = document.createElement('i'); e.style.color = 'var(' + t + ')'; document.body.append(e); const c = getComputedStyle(e).color; e.remove(); return c; })`);

// 1. a fresh browser: the Crazy map
await size(1440, 900); await open(URL);
check("a fresh browser opens on the Crazy map", (await ev("document.body.dataset.theme")) === "crazy" && (await ev("document.body.classList.contains('crazy')")), await ev("document.body.dataset.theme"));
await story("play.stop()"); await shot("outlook-crazy-cover-1440");
// 2. loaded, header, cover (the real hold; the clock is stopped once the Pause label is read)
await open();
check("the Outlook loaded", (await ev("document.body.dataset.ready")) === "1", await ev("document.body.dataset.error"));
check("the cover has a Pause button beside See the maps", await ev(`(() => { const p = document.querySelector('[data-play=words]'), s = document.getElementById('start'), a = p.getBoundingClientRect(), b = s.getBoundingClientRect();
  return p.textContent === 'Pause' && !!p.offsetParent && !!s.offsetParent && p.parentElement === s.parentElement && a.top < b.bottom && b.top < a.bottom; })()`));
const HOLDV = await ev("getComputedStyle(document.body).getPropertyValue('--deck-hold').trim()"), HOLD = parseFloat(HOLDV) * (/\ds$/.test(HOLDV) ? 1000 : 1);
check(`--deck-hold is a positive time (${HOLDV})`, /^[\d.]+m?s$/.test(HOLDV) && HOLD > 0, HOLDV);
await story("play.stop()");
check("the shared header marks Mozambique Floods and Outlook; pages Outlook, Full Story, Risk Explorer, Report; the project link opens the Outlook",
  (await ev("document.querySelector('.proj[aria-current]').textContent")) === "Mozambique Floods" && (await ev("document.querySelector('.pages a[aria-current]').textContent")) === "Outlook"
  && JSON.stringify(await J("[...document.querySelectorAll('.pages a')].map((a) => a.textContent)")) === JSON.stringify(["Outlook", "Full Story", "Risk Explorer", "Report"])
  && (await ev("new URL(document.querySelector('.proj[aria-current]').getAttribute('href'), location.href).pathname")) === new globalThis.URL(URL).pathname,
  await ev("document.querySelector('.proj[aria-current]').getAttribute('href')"));
check("the cover: the title in Title Case and Built with Climate Risk Commons", (await ev("document.querySelector('#hero-text h1').textContent")) === "Future Climate of Mozambique"
  && (await ev("(() => { const b = document.querySelector('#hero-text .by'); return !!b.offsetParent && b.textContent.trim() === 'Built with Climate Risk Commons'; })()")), await ev("document.querySelector('#hero-text h1').textContent"));
const coverFig = await ev("document.querySelector('.hero-figure [data-v=\"future.rain.change\"]').textContent"), stepFig = await ev("document.querySelector('#future-1 [data-v=\"future.rain.change\"]').textContent");
check("the cover's figure is the rain change of story_future.json, as future-1 shows it", !!coverFig && coverFig === stepFig && Math.abs(parseFloat(coverFig) - FUT.rain.median_change) <= 0.5
  && (await ev("!!document.querySelector('.hero-figure').offsetParent")), [coverFig, stepFig, FUT.rain.median_change]);
// the recent floods are one paragraph of the cover: the Full Story's own sentences with their sources, over the map
// of the land a river flood reaches; one slide of Recent floods follows
const FLOODS = STORY_TEXT.match(/<h3>The floods of 2000, 2013 and 2026<\/h3>\s*<p>([\s\S]*?)<\/p>/)[1];
const floodSrc = [...FLOODS.matchAll(/data-src="([^"]+)"/g)].map((m) => m[1]);
const coverFloods = await J("(() => { const p = document.querySelector('#hero-text .floods'); return p && { shown: !!p.offsetParent, src: [...p.querySelectorAll('[data-src]')].map((s) => s.dataset.src), text: p.textContent.replace(/\\s+/g, ' ').trim(), spans: [...p.querySelectorAll(':scope > span')].filter((s) => s.offsetParent).length }; })()");
check("the cover tells the floods of 2000, 2013 and 2026 in the Full Story's sentences, each with its sources", !!coverFloods && coverFloods.shown && floodSrc.length === 3 && JSON.stringify(coverFloods.src) === JSON.stringify(floodSrc)
  && ["2000", "2013", "2026"].every((y) => coverFloods.text.includes(y)) && coverFloods.spans === 3, coverFloods);
check("the cover's first map is the land a river flood reaches", (await J("__mozambiqueStory.cover()"))[0] === "project-extent" && (await J("__mozambiqueStory.state.visible")).includes("extent"), await J("__mozambiqueStory.state.visible"));
await shot("outlook-cover-1440");
// 3. the deck against the template; the steps not taken are parked, hidden; no id twice
const CH = await J("__mozambiqueStory.chapters.map((c) => ({ id: c.dataset.chapter, items: [...c.querySelectorAll(':scope > .item')].map((i) => i.id) }))");
check("the chapters are start, floods, future, decades, about, their items as the template lists them; Recent floods is one slide, the 2026 flood at Chókwè", JSON.stringify(CH.map((c) => c.id)) === JSON.stringify(["start", "floods", "future", "decades", "about"])
  && JSON.stringify(CH[1].items) === JSON.stringify(["beat-7"])
  && JSON.stringify(CH) === JSON.stringify(DECK) && JSON.stringify(await J("__mozambiqueStory.items.map((i) => i.id)")) === JSON.stringify(SLIDES), { CH, DECK });
const notTaken = STEPS.filter((s) => !SLIDES.includes(s));
const parked = await J(`(() => { const p = document.getElementById('parked');
  return [p && p.hidden, ${JSON.stringify(notTaken)}.filter((id) => { const e = document.getElementById(id); return !e || !p.contains(e) || !!e.offsetParent; })]; })()`);
check(`the ${notTaken.length} steps of the Full Story not taken are in #parked, hidden`, notTaken.length > 0 && parked[0] === true && parked[1].length === 0, parked);
const dup = await J("(() => { const s = new Set(), d = []; for (const e of document.querySelectorAll('[id]')) { if (s.has(e.id)) d.push(e.id); s.add(e.id); } return d; })()");
check("no element id is in the document twice", dup.length === 0, dup);
// 4. each slide: one sentence, the rest under See more; See more stops the play
const SENT = /[.!?][”"’)]?\s+(?=[“"(]?[A-ZÀ-Ý0-9])/;
for (const id of SLIDES) {
  await story(`go(${CH.findIndex((c) => c.items.includes(id))})`); await story(`pick(document.getElementById('${id}'))`); await sleep(250);
  // on the last slide the play is off and Play would start again from the first: it is not turned on there
  if (id !== LAST && !(await story("play.on()"))) await story("play.toggle()");
  // the words shown (innerText: what is not hidden), the rest of the first paragraph and the fold
  const fold = `(() => { const i = document.getElementById('${id}'), r = i.querySelector('p.rest'), m = i.querySelector(':scope > .more'), b = i.querySelector(':scope > .see');
    return { words: [...i.children].filter((x) => x.offsetParent && !x.matches('h2, .see, .try, ul.key, .onward')).map((x) => x.innerText.replace(/\\s+/g, ' ').trim()).filter(Boolean).join(' '),
      rest: r ? !!r.offsetParent : null, more: m && !(r && m.contains(r)) ? !!m.offsetParent : null, btn: b.hidden ? null : b.textContent,
      length: i.innerText.length, playing: document.body.classList.contains('playing') }; })()`;
  const f = await J(fold);
  check(`${id}: one sentence shows, its rest and its fold under See more`, f.words && !SENT.test(f.words) && f.rest !== true && f.more !== true && (f.btn === "See more" || (f.rest === null && f.more === null)), f);
  if (!f.btn) continue;
  await ev(`document.querySelector('#${id} > .see').click()`); await sleep(200);
  const g = await J(fold);
  check(`${id}: See more opens the rest${id === LAST ? "" : " and stops the play"}`, (id === LAST || (f.playing && !g.playing)) && g.rest !== false && (f.more === null || g.more !== false) && g.length > f.length, [f.playing, g]);
  if (id === "future-1") {
    // the change colours: the key's swatches are the --chg-* tokens of rain.classes, and the map draws only those colours
    await story("open(document.getElementById('future-1'), false)"); await settle();
    const want = FUT.rain.classes.map((c) => c.token);
    const keyT = await J("[...document.querySelectorAll('#legend .sw')].filter((e) => !e.matches('.ring, .edge, .box')).map((e) => ((e.getAttribute('style') || '').match(/var\\((--[\\w-]+)\\)/) || [])[1])");
    check("rain slide: the key's swatches are the tokens of rain.classes, all --chg-*", want.every((t) => t.startsWith("--chg-")) && keyT.length === want.length && want.every((t) => keyT.includes(t)), { keyT, want });
    if (await ev("!!__mozambiqueStory.map()")) {
      const tc = await tokenColours(want), drawn = await story("drawnColours()") || [];
      check("rain slide: every colour the map draws is one of those tokens", drawn.length > 0 && drawn.every((c) => tc.includes(c)), { drawn, tc });
    } else check("rain slide: the map is there to compare its colours", false);
    await shot("outlook-rain-1440");
  }
}
// 5. the end: play off, Play again, Start again, a link to the full story; Play again starts from the first slide
await story(`go(${CH.length - 1})`); await story(`pick(__mozambiqueStory.items[__mozambiqueStory.items.length - 1])`); await settle();
const end = await J(`({ id: __mozambiqueStory.state.item.id, playing: document.body.classList.contains('playing'), next: document.getElementById('next').textContent,
  labels: [...document.querySelectorAll('[data-play]')].map((b) => b.getAttribute('aria-label')),
  link: [...document.querySelectorAll('#${LAST} a')].filter((a) => a.textContent.trim() === 'Read the full story' && a.offsetParent).map((a) => a.href) })`);
check("the last slide: play off, the buttons say Play again, Next says Start again, a link opens the Full Story", end.id === LAST && !end.playing && end.labels.length === 2 && end.labels.every((l) => l === "Play again")
  && end.next === "Start again" && end.link.length === 1 && new globalThis.URL(end.link[0]).href === new globalThis.URL("../story/", URL).href, end);
await shot("outlook-last-1440");
await ev("document.querySelector('.turn.play').click()"); await sleep(400);
check("Play again starts from the first slide, playing", (await item()) === FIRST && (await playing()), [await item(), await playing()]);

// 6. the clock, with a short hold so the test is quick (a rule on body, injected before the page reads --deck-hold)
const SHORT = 1500, MARGIN = 2500;
const inj = await send("Page.addScriptToEvaluateOnNewDocument", { source: `{ const add = () => { const s = document.createElement('style'); s.textContent = 'body { --deck-hold: ${SHORT}ms !important; }'; document.documentElement.append(s); };
  if (document.documentElement) add(); else new MutationObserver((_, o) => { if (document.documentElement) { o.disconnect(); add(); } }).observe(document, { childList: true }); }` });
await open(undefined, 0);
const mapAt = await until("document.body.dataset.map === '1'", 30000);
check("the map is drawn (the clock waits for it)", mapAt >= 0);
check("the deck is playing after load", await playing());
const t1 = await until(`__mozambiqueStory.state.item.id === '${FIRST}' && document.body.classList.contains('started')`, SHORT + MARGIN);
check(`the cover moves on to the first slide by itself within a hold (${SHORT} ms here) and a margin`, t1 >= 0, [t1, await item()]);
await shot("outlook-slide-1-1440");
const t2 = await until(`__mozambiqueStory.state.item.id === '${SLIDES[1]}'`, SHORT + MARGIN);
check("then to the second slide after another hold", t2 >= 0, [t2, await item()]);
// Pause / Play, the space bar, Next while playing
await ev("document.querySelector('.turn.play').click()"); let at = await item(); await sleep(2 * SHORT);
check("Pause stops it: no playing class, the button says Play, the slide stays", !(await playing()) && (await ev("document.querySelector('.turn.play').getAttribute('aria-label')")) === "Play" && (await item()) === at);
await ev("document.querySelector('.turn.play').click()");
check("Play resumes, and it moves on", (await playing()) && (await until(`__mozambiqueStory.state.item.id !== '${at}'`, SHORT + MARGIN)) >= 0);
await ev("document.activeElement && document.activeElement.blur()"); await key(" ", "Space"); at = await item(); await sleep(2 * SHORT);
check("the space bar pauses", !(await playing()) && (await item()) === at, [await playing(), at, await item()]);
await key(" ", "Space");
check("the space bar plays again, and it moves on", (await playing()) && (await until(`__mozambiqueStory.state.item.id !== '${at}'`, SHORT + MARGIN)) >= 0);
at = await item(); await ev("document.getElementById('next').click()"); await sleep(300);
check("Next while playing steps on and keeps playing", (await item()) !== at && (await playing()), [at, await item(), await playing()]);
// the pointer on the words holds the slide; off them, it moves on; a wheel on the map stops the play
// (on the words themselves: the panel is as tall as the map and lets the pointer through where it has no words)
const P = await J("(() => { const r = document.getElementById('steps').getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2, document.getElementById('panel').getBoundingClientRect().right]; })()");
await mouse(P[0], P[1]); at = await item(); await sleep(2 * SHORT);
check("the pointer on the words holds the slide, still playing", (await item()) === at && (await playing()), [at, await item()]);
await mouse(Math.max(P[2] + 200, 1000), 450);
check("the pointer off the words lets it move on", (await until(`__mozambiqueStory.state.item.id !== '${at}'`, SHORT + MARGIN)) >= 0);
await mouse(Math.max(P[2] + 200, 1000), 450, "mouseWheel", { deltaX: 0, deltaY: -300 }); await sleep(600);
check("a wheel on the map stops the play", !(await playing()));
// reduced motion: no play
await send("Emulation.setEmulatedMedia", { features: [{ name: "prefers-reduced-motion", value: "reduce" }] });
await open(undefined, 0); await until("document.body.dataset.map === '1'", 30000); await sleep(2 * SHORT + 500);
check("under reduced motion it does not play: on the cover, the buttons say Play", (await story("state.chapter")) === 0 && !(await playing())
  && JSON.stringify(await J("[...document.querySelectorAll('[data-play]')].map((b) => b.getAttribute('aria-label'))")) === JSON.stringify(["Play", "Play"]));
await send("Emulation.setEmulatedMedia", { features: [] });
await send("Page.removeScriptToEvaluateOnNewDocument", { identifier: inj.result.identifier });

// 7. an address; a phone
await open(`${URL}?theme=classic#decades`);
check("#decades opens By decade on its first slide", (await ev("document.body.dataset.chapter")) === "decades" && (await item()) === DECK.find((c) => c.id === "decades").items[0], await item());
const inView = (sel) => `(() => { const r = document.querySelector('${sel}').getBoundingClientRect(); return r.width > 0 && r.height > 0 && r.left >= 0 && r.top >= 0 && r.right <= innerWidth && r.bottom <= innerHeight; })()`;
for (const [w, h] of [[390, 800], [320, 640]]) {
  await size(w, h); await open();
  check(`no sideways scroll at ${w} px`, (await ev("document.documentElement.scrollWidth - document.documentElement.clientWidth")) <= 0);
  if (w !== 390) continue;
  await story("play.stop()");
  check("at 390 px the cover's title and both buttons are on the screen", (await ev(inView("#hero-text h1"))) && (await ev(inView("#start"))) && (await ev(inView("[data-play=words]"))));
  const phoneFloods = await J("(() => { const p = document.querySelector('#hero-text .floods'), k = document.getElementById('map').getBoundingClientRect(), t = document.getElementById('hero-text').getBoundingClientRect(); return { spans: [...p.querySelectorAll(':scope > span')].filter((s) => s.offsetParent).map((s) => s.textContent), colour: getComputedStyle(p).color, ground: getComputedStyle(document.getElementById('hero-text')).backgroundColor, map: Math.round(t.top - k.top) }; })()");
  check("at 390 px the cover keeps the latest flood only, readable on its ground, and at least 150 px of map above the words", phoneFloods.spans.length === 1 && phoneFloods.spans[0].includes("2026") && phoneFloods.colour !== phoneFloods.ground && phoneFloods.map >= 150, phoneFloods);
  await shot("outlook-cover-390");
  await ev("document.getElementById('start').click()"); await settle();
  check("at 390 px, after See the maps, Pause / Play is visible and on the screen", await ev(inView(".turn.play")));
  await shot("outlook-slide-390");
}
// 8. the Full Story is not a deck
await size(1440, 900); await open(new globalThis.URL("../story/?theme=classic", URL).href, 0); const ever = await until("document.body.classList.contains('playing')", 2000);
const full = { ...(await J("({ deck: !!document.getElementById('deck'), play: document.querySelectorAll('[data-play]').length, n: __mozambiqueStory.chapters.length })")), playing: ever >= 0 };
check("the Full Story is not a deck: no template, no play button, not playing, more chapters than the Outlook", !full.deck && full.play === 0 && !full.playing && full.n > CH.length, full);

B.close();
if (evErrors.length) check("no expression threw after the last check", true);
check("no page errors, console errors or failed requests", messages.length === 0, messages);
console.log(failures.length ? `${failures.length} of ${count} check(s) failed` : `all checks passed (${count}) in ${Math.round((Date.now() - T0) / 1000)} s`);
process.exit(failures.length ? 1 : 0);
