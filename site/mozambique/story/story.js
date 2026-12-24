// Mozambique river flood, the story: "a story told with maps". Design: Sandy Tayts (https://sandy.tayts.com,
// commit 0f653be), brought in on 21 Dec 2026; the design system is design/mozambique-story/, and a change goes there first.
// Reads ../data/layers.json and ../data/meta.json (written by python -m flood_lab.page_mozambique) and types no number.
// The words come from story-text.html, filled by story-text.js; this file lays them out, then runs the cover, the map,
// its key and the charts in the panel. The page computes only date text, bar lengths and the order of the cover's maps.
//
// story-text.html has one <section class="chapter"> per chapter. The first ("start") is the cover: it lies over the map
// until the reader starts, and the map under it shows the country maps of the story in turn. Each later chapter is a
// tab, and each of its items (<article class="item">) is one step: one item at a time lies on the map in the panel, with
// Back, "n of m" and Next under it. An item sets the map through data-place (country | chokwe | places | hotspot-<n> |
// beira | coast-centre), data-layer (what the map shows) and data-rp ("min" | "default" | "max" | "sat" | "coastcmp").
// The camera flies when the place changes; layers fade over --fade (instant under reduced motion). The reader can zoom
// and drag the map at any time; "Reset the map" returns to the step's view.
// A step's words are open on a wider screen and its <div class="more"> opens with one See more; on a phone a step shows
// its heading alone, then See more (the words), See even more (the rest), See less.
// Address: #<chapter>, so a chapter can be linked; no address is the cover. Keys: ← → and Page Up / Page Down move a
// chapter, ↑ ↓ a step. ?theme=classic | crazy picks the design system (remembered); the map reads its colours once, so
// the switch in the header loads the page again.
// The chapter "The coast" also reads ../coastal/coastal.json (stage M15a, through story-text.js): its sea flood images
// (place "beira" is that file's Beira box). Without the file the chapter is not shown and the rest works as before.
// The chapter "The future" reads ../forward/data/story_future.json (the forward trial, through story-text.js): a rain
// surface for the country, the source's H3 cells round Chókwè (place "future-chokwe") and the provinces shaded by the
// rise of a placeholder loss. Without the file the chapter is not shown.
//
// A deck (the Outlook, ../outlook/): a page with <template id="deck" data-text="../story/"> shows a shorter story made of
// this one's steps. The template holds the deck's own cover and chapters; <article data-take="<id>"> stands for the
// step of that id in story-text.html (its own children are added to the step's words), and <p data-take="<selector>">
// for a paragraph of it. The steps not taken stay in the page, hidden, so every figure is still filled once. A deck
// shows each step's headline and first sentence (the rest under See more) and moves on by itself: each slide stays
// --deck-hold, with a line that fills and a Pause / Play button ([data-play]); see "the deck plays itself" below.
"use strict";
(async () => {
  const LIB = "https://cdn.jsdelivr.net/npm/maplibre-gl@6.16.0/dist/maplibre-gl.mjs";
  const LIB_CSS = "https://cdn.jsdelivr.net/npm/maplibre-gl@6.16.0/dist/maplibre-gl.css";
  const STYLE = "https://tiles.openfreemap.org/styles/positron";
  const DATA = "../data/", COASTAL = "../coastal/", FUTURE = "../forward/data/";

  const $ = (id) => document.getElementById(id);
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
  const int = (v) => Number(v).toLocaleString("en-GB");
  // the story's tokens are on body (story.css); the images carry those of tokens.css, on :root
  const css = (name) => getComputedStyle(document.body).getPropertyValue(name).trim();
  const rootCss = (name) => getComputedStyle(document.documentElement).getPropertyValue(name).trim();
  // a size or a time of the design system as a number; Chrome may shorten 400ms to .4s
  const num = (name) => { const v = css(name); return parseFloat(v) * (/\ds$/.test(v) ? 1000 : 1); };
  const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  const day = (iso) => { const d = new Date(`${String(iso).slice(0, 10)}T00:00:00Z`); return `${d.getUTCDate()} ${MONTHS[d.getUTCMonth()]} ${d.getUTCFullYear()}`; };
  const NARROW = matchMedia("(max-width: 760px)"), narrow = () => NARROW.matches;
  const low = () => innerHeight < 500;
  const reduced = matchMedia("(prefers-reduced-motion: reduce)");

  // ---------- two design systems on one page: ?theme= picks one, the choice is remembered (../design.js) ----------
  const THEME = MozDesign.theme, themeLinks = MozDesign.themeLinks;
  // the words that name a colour of the map (data-colour in story-text.html) are written for the Classic map; the Crazy
  // map's own words (design-system-crazy/tokens.json, "words")
  const WORDS = { crazy: { "faint-blue": "faint cyan", depth: "blue to violet", "more-depth": "more violet", more: "brighter", extent: "cyan",
    people: "orange to pink", sea: "gold", "sea-most": "the brightest gold" } };

  const DECK = document.getElementById("deck"); // a deck: a shorter story made of this one's steps (the Outlook)
  let L, M, T;
  try {
    T = await MozStoryText.load(DECK ? DECK.dataset.text : "./");
    ({ L, M } = T);
  } catch (e) {
    document.body.dataset.error = "data";
    $("hero-text").insertAdjacentHTML("afterbegin", `<p>The story's data did not load (${esc(e.message)}). Run python -m flood_lab.page_mozambique.</p>`);
    return;
  }
  // the words: the first section is the cover, the others the chapters
  let CHAPTERS = T.chapters();
  if (DECK) {
    // the deck's own chapters, with the steps it takes from the story; the story's cover goes, and what is not taken
    // stays in the page, hidden, so that every figure and every part an id names is still there
    const park = document.createElement("div"); park.hidden = true; park.id = "parked";
    park.append(...CHAPTERS.slice(1)); document.body.append(park);
    const deck = document.importNode(DECK.content, true);
    for (const a of deck.querySelectorAll("a[href]")) a.href = new URL(a.getAttribute("href"), location.href).href;
    for (const el of deck.querySelectorAll("[data-take]")) {
      const from = el.matches("article") ? park.querySelector(`#${CSS.escape(el.dataset.take)}`) : park.querySelector(el.dataset.take);
      if (!from) { el.remove(); continue; } // a step whose data is not there (the coast, the future) is not in the story either
      if (el.matches("article")) { const at = from.querySelector(":scope > .more, :scope > ul.key"); for (const x of [...el.children]) from.insertBefore(x, at); }
      el.replaceWith(from);
    }
    CHAPTERS = [...deck.querySelectorAll("section.chapter")].filter((ch, k) => k === 0 || ch.querySelector(":scope > .item"));
  }
  $("hero-text").prepend(CHAPTERS[0]);
  $("steps").append(...CHAPTERS.slice(1));
  T.fill(document);
  if (WORDS[THEME]) for (const el of document.querySelectorAll("[data-colour]")) {
    const w = WORDS[THEME][el.dataset.colour]; if (!w) continue;
    el.textContent = /^[A-Z]/.test(el.textContent) ? w.charAt(0).toUpperCase() + w.slice(1) : w;
  }
  // permanent water is drawn in the colour of the sea (the files carry it in --mute): its swatches follow
  for (const e of document.querySelectorAll('.sw[style*="--mute"]')) e.style.setProperty("--sw", "var(--sea)");
  // Title Case for the title and every heading (../design.js)
  const titleCase = MozDesign.titleCase;
  for (const h of document.querySelectorAll("#hero-text h1, #steps .item > h2")) titleCase(h);

  // restOf(p): cuts the paragraph after its first sentence and returns the rest as a paragraph of its own, placed after
  // it (null when it is one sentence). A sentence ends at ". " before a capital, outside a number or an abbreviation
  function restOf(p) {
    if (!p) return null;
    const w = document.createTreeWalker(p, NodeFilter.SHOW_TEXT); let text = ""; const nodes = [];
    while (w.nextNode()) { nodes.push([w.currentNode, text.length]); text += w.currentNode.textContent; }
    const end = /[.!?][”"’)]?\s+(?=[“"(]?[A-ZÀ-Ý0-9])/.exec(text);
    if (!end) return null;
    const cut = end.index + end[0].length, [node, start] = nodes.filter(([, at]) => at <= cut).pop();
    const r = document.createRange(); r.setStart(node, cut - start); r.setEnd(p, p.childNodes.length);
    const rest = document.createElement("p"); rest.className = "rest"; rest.append(r.extractContents());
    if (!rest.textContent.trim()) return null;
    p.after(rest);
    return rest;
  }

  // ---------- steps: one item at a time, its words open, the rest under one See more ----------
  const itemsOf = (ch) => [...ch.querySelectorAll(":scope > .item")];
  const ITEMS = CHAPTERS.slice(1).flatMap(itemsOf);
  const LEVELS = new Map();
  let uid = 0;
  for (const item of ITEMS) {
    const h = item.querySelector(":scope > h2");
    let more = item.querySelector(":scope > .more");
    // Try this goes to the top of the step; it shows with the part it came from
    const tip = item.querySelector(".try");
    const words = [...item.children].filter((el) => el !== h && el !== more && el !== tip && !el.matches("ul.key"));
    // a step with no words of its own shows the first part of its fold, and the rest under See more, as every other step
    // does (Sandy Tayts, 22 Dec 2026); a fold of one part opens at once
    const parts = { 1: words, 2: more ? [more] : [] };
    if (!words.length && more) {
      const kids = [...more.children].filter((el) => el !== more.querySelector(".try"));
      if (kids.length > 1) { parts[1] = [kids[0]]; parts[2] = kids.slice(1); } else { parts[1] = [more]; parts[2] = []; }
    }
    // a deck moves on by itself: a step shows its headline and the first sentence of its words, the rest under See more
    if (DECK && parts[1].length) {
      const rest = restOf(parts[1].find((el) => el.matches("p")));
      parts[2] = [...(rest ? [rest] : []), ...parts[1].filter((el) => !el.matches("p") && !el.querySelector("a")), ...parts[2]];
      parts[1] = parts[1].filter((el) => !parts[2].includes(el));
    }
    const tipLevel = tip ? (parts[2].some((x) => x.contains(tip)) ? 2 : 1) : 0;
    if (tip) item.prepend(tip);
    const btn = document.createElement("button");
    btn.type = "button"; btn.className = "see"; btn.id = `see-${++uid}`;
    item.append(btn);
    const lv = { item, parts, tip, tipLevel, btn, at: 1 };
    lv.states = () => [...(narrow() ? [0] : []), ...(narrow() && !parts[1].length ? [] : [1]), ...(parts[2].length ? [2] : [])];
    lv.show = () => {
      const st = lv.states();
      if (!st.includes(lv.at)) lv.at = st[0];
      for (const el of parts[1]) el.hidden = lv.at < 1;
      for (const el of parts[2]) el.hidden = lv.at < 2;
      if (tip) tip.hidden = lv.at < tipLevel;
      const i = st.indexOf(lv.at);
      btn.hidden = st.length < 2;
      btn.textContent = i === st.length - 1 ? "See less" : lv.at === 1 && narrow() ? "See even more" : "See more";
      btn.setAttribute("aria-expanded", String(i > 0));
      item.classList.toggle("is-open", i > 0);
    };
    btn.onclick = () => { const st = lv.states(), i = st.indexOf(lv.at); lv.at = st[(i + 1) % st.length]; lv.show(); fitSheet(); if (narrow()) moveTo(state.place, true); };
    LEVELS.set(item, lv);
  }
  // open(item, true) opens everything of a step, open(item, false) folds it to its first level
  function open(item, on) { const lv = LEVELS.get(item); if (!lv) return; const st = lv.states(); lv.at = on ? st[st.length - 1] : st[0]; lv.show(); fitSheet(); }
  const unfold = () => { for (const lv of LEVELS.values()) { lv.at = lv.states()[0]; lv.show(); } };
  unfold(); NARROW.addEventListener("change", () => { unfold(); fitSheet(); });

  const S = M.story, SAT = M.satellite;
  const C = T.C, K = T.coast;
  const F = T.F, FV = T.future;
  const D = T.D, DV = T.decades; // the chapter "By decade"
  const RP = { min: L.periods[0], default: L.default_period, max: L.periods[L.periods.length - 1], sat: SAT.period, coastcmp: K ? Number(K.sr.rp) : L.default_period };
  const rpOf = (which) => RP[which] ?? Number(which);
  const layer = (id) => L.layers.find((l) => l.id === id);
  const layerOf = (group, view) => L.layers.find((l) => l.group === group && (l.view == null || l.view === view));
  const peopleAt = (rp) => S.people.by_period[String(rp)];
  const HOT = S.hotspots.places;
  const SHOWN = S.events.filter((e) => e.state === "shown"), E26 = SHOWN[SHOWN.length - 1];
  const PV = S.provinces, CROP = S.cropland;
  const state = { rp: RP.default, place: "country", layer: null, province: null, chapter: -1, item: null, visible: [],
    frp: D && FV ? Number(FV.rp) : null, fk: 0 }; // "By decade": the return period and the index of the climate, for its two steps

  // ---------- people per return period ----------
  function bars() {
    const max = Math.max(...L.periods.map((rp) => peopleAt(rp).total));
    $("bars").innerHTML = L.periods.map((rp) => {
      const v = peopleAt(rp).total, h = (v / max).toFixed(3);
      return `<button type="button" data-rp="${rp}" aria-pressed="${state.rp === rp}" aria-label="Once in ${rp} years: ${int(v)} people">`
        + `<span class="v">${int(v)}</span><span class="bar" style="--h:${h}"></span><span class="t">${rp}</span></button>`;
    }).join("");
  }
  $("bars").onclick = (e) => { const b = e.target.closest("button"); if (!b) return; state.rp = Number(b.dataset.rp); bars(); paint(); $("bars").querySelector(`[data-rp="${state.rp}"]`).focus(); };

  // ---------- the future by decade: one return period and one climate, picked in either step of "By decade" ----------
  // the cells that join the footprint take a colour by when: two climates to a colour, lighter the earlier
  const JOIN = MozStoryText.DECADE_JOIN_TOKENS, joinToken = (k) => JOIN[Math.min(JOIN.length - 1, Math.floor((k - 1) / 2))];
  const decadeRow = () => D.by_return_period.find((r) => r.return_period === state.frp);
  function decadePick() {
    const n = D.periods.length - 1;
    for (const el of document.querySelectorAll("[data-fpick]")) el.innerHTML = `<p class="pick-name" id="${el.dataset.fpick}-rps">A flood that comes once in … years</p>
      <div class="rps" role="group" aria-labelledby="${el.dataset.fpick}-rps">${D.return_periods.map((rp) => `<button type="button" data-frp="${rp}" aria-pressed="false">${rp}</button>`).join("")}</div>
      <label class="yr"><span>In the climate of <b data-fy></b></span><input type="range" min="0" max="${n}" step="1" value="0" aria-label="Climate: ${esc(D.periods[0].label)} to ${esc(D.periods[n].label)}, ${D.periods.length} stops"></label>
      <div class="yr-ends" aria-hidden="true"><span>${esc(D.periods[0].label)}</span><span>${esc(D.periods[n].label)}</span></div>
      <p class="read" aria-live="polite" data-fread></p>`;
  }
  function decadeShow() {
    if (!D) return;
    const r = decadeRow(), k = state.fk, p = D.periods, m = D.footprint_m;
    const read = { depth: `Once in ${r.return_period} years, climate of ${p[k].label}: <b>${int(r.km2_deep[k])} km²</b> of cells at ${m} m or deeper${k ? `; ${int(r.km2_deep[0])} km² in ${esc(p[0].label)}` : ""}.`,
      joins: `Once in ${r.return_period} years: ${int(r.cells_deep[0])} cells at ${m} m or deeper in ${esc(p[0].label)}. ${k ? `<b>${int(r.joined_by_period[k])}</b> more have joined by ${esc(p[k].label)}.` : "Move the year to see where it spreads."}` };
    for (const el of document.querySelectorAll("[data-fpick]")) {
      for (const b of el.querySelectorAll("[data-frp]")) b.setAttribute("aria-pressed", String(Number(b.dataset.frp) === state.frp));
      const input = el.querySelector("input"); if (Number(input.value) !== k) input.value = String(k);
      input.setAttribute("aria-valuetext", p[k].label);
      el.querySelector("[data-fy]").textContent = p[k].label;
      el.querySelector("[data-fread]").innerHTML = read[el.dataset.fpick] || "";
    }
    decadeChart(); decadePaint();
  }
  // the chart of "By decade": the area of the cells at the footprint's depth, by climate, a line for each return period;
  // the chosen one is drawn strong, with its first value as a dashed line across
  function decadeChart() {
    const el = $("decades-chart"); if (!el) return;
    const W = 312, H = 200, Lm = 30, Rm = 34, Tm = 10, Bm = 22, n = D.periods.length, rows = D.by_return_period, sel = decadeRow();
    const top = Math.ceil(Math.max(...rows.map((r) => Math.max(...r.km2_deep))) / 20000) * 20000;
    const x = (j) => Lm + ((W - Lm - Rm) * j) / (n - 1), y = (v) => Tm + (H - Tm - Bm) * (1 - v / top), f = (z) => z.toFixed(1);
    const ticks = []; for (let t = 0; t <= top; t += 20000) ticks.push(t);
    // the names at the line ends keep clear of each other
    const ends = rows.map((r) => ({ rp: r.return_period, y: y(r.km2_deep[n - 1]) })).sort((a, b) => a.y - b.y);
    for (let i = 1; i < ends.length; i++) ends[i].y = Math.max(ends[i].y, ends[i - 1].y + 10);
    const line = (r) => `<polyline class="${r === sel ? "on" : ""}" points="${r.km2_deep.map((v, j) => `${f(x(j))},${f(y(v))}`).join(" ")}"/>`;
    el.innerHTML = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Area of the cells at ${D.footprint_m} m or deeper by climate, for each return period; once in ${sel.return_period} years: ${int(sel.km2_deep[0])} km² in ${esc(D.periods[0].label)}, ${int(sel.km2_deep[n - 1])} km² in ${esc(D.periods[n - 1].label)}">
      ${ticks.map((t) => `<line class="grid" x1="${Lm}" x2="${W - Rm}" y1="${f(y(t))}" y2="${f(y(t))}"/><text class="tick" x="${Lm - 5}" y="${f(y(t) + 3.5)}" text-anchor="end">${t / 1000}</text>`).join("")}
      <line class="at" x1="${f(x(state.fk))}" x2="${f(x(state.fk))}" y1="${Tm}" y2="${H - Bm}"/>
      ${rows.filter((r) => r !== sel).map(line).join("")}
      <line class="ref" x1="${Lm}" x2="${W - Rm}" y1="${f(y(sel.km2_deep[0]))}" y2="${f(y(sel.km2_deep[0]))}"/>
      ${line(sel)}${sel.km2_deep.map((v, j) => `<circle cx="${f(x(j))}" cy="${f(y(v))}" r="${j === state.fk ? 4 : 2.5}"><title>Once in ${sel.return_period} years, ${esc(D.periods[j].label)}: ${int(v)} km²</title></circle>`).join("")}
      ${ends.map((e) => `<text class="end${e.rp === sel.return_period ? " on" : ""}" x="${W - Rm + 6}" y="${f(e.y + 3.5)}">${e.rp}</text>`).join("")}
      <text class="tick" x="${Lm}" y="${H - 6}">${esc(D.periods[0].label)}</text><text class="tick" x="${W - Rm}" y="${H - 6}" text-anchor="end">${esc(D.periods[n - 1].label)}</text>
    </svg>`;
  }
  // the two layers of "By decade" read one character of each cell's text: its depth class for the return period and the
  // climate, and how it stands to the footprint for the return period (forward_country.decades)
  let decadeReady = Promise.resolve();
  function decadePaint() {
    if (!map || !map.getLayer("decade-depth")) return;
    const m = D.periods.length, r = D.return_periods.indexOf(state.frp), i = r * m + state.fk, none = "rgba(0,0,0,0)";
    map.setPaintProperty("decade-depth", "fill-color", ["match", ["slice", ["get", "c"], i, i + 1], ...F.chokwe.classes.flatMap((c) => [String(c.index), css(c.token)]), none]);
    const joins = []; for (let k = 1; k < m; k++) joins.push(String(k), k <= state.fk ? css(joinToken(k)) : none);
    map.setPaintProperty("decade-joins", "fill-color", ["match", ["slice", ["get", "j"], r, r + 1], ["a", "x"], css("--c1"), ...joins, none]);
  }
  if (D) {
    decadePick();
    $("steps").addEventListener("click", (e) => { const b = e.target.closest("[data-frp]"); if (!b) return; state.frp = Number(b.dataset.frp); decadeShow(); paint(); });
    $("steps").addEventListener("input", (e) => { if (!e.target.closest("[data-fpick]")) return; state.fk = Number(e.target.value); decadeShow(); paint(); });
  }

  // ---------- provinces ----------
  function provinceBars() {
    const max = PV.ranked[0].people;
    $("province-bars").innerHTML = PV.ranked.map((r) => `<button type="button" data-name="${esc(r.name)}" aria-pressed="${state.province === r.name}">`
      + `<span class="n">${esc(r.name)}</span><span class="track"><span class="bar" style="width:${Math.max(1, Math.round((100 * r.people) / max))}%;--sw:var(${esc(PV.tokens[r.class])})"></span></span>`
      + `<span class="v">${int(r.people)}</span></button>`).join("");
  }
  $("province-bars").onclick = (e) => {
    const b = e.target.closest("button"); if (!b) return;
    const name = b.dataset.name; state.province = state.province === name ? null : name; provinceBars(); paint();
    [...$("province-bars").children].find((x) => x.dataset.name === name).focus();
  };

  // ---------- the map's places ----------
  let map = null, fitZoom = 6, hideTip = () => {}, userMoved = false;
  function started() { return document.body.classList.contains("started"); }
  // the map runs under the tabs, the panel and the cover's words; what a step is about keeps clear of them, with air round
  // it. The key is an overlay at the upper right on every step and screen: it takes no room, and the map never moves for it
  const pad = () => {
    const tabs = $("chapters").offsetHeight;
    if (document.body.classList.contains("capture")) return { top: tabs + 40, bottom: 40, left: 60, right: 60 };
    if (!started()) return narrow() ? { top: 14, left: 12, right: 12, bottom: $("hero-text").offsetHeight + 14 }
      : innerHeight > innerWidth ? { top: 18, bottom: $("hero-text").offsetHeight + 100, left: 24, right: 24 } : { top: 18, bottom: 48, left: $("hero-text").offsetWidth + 30, right: 24 };
    if (narrow()) return { top: tabs + 12, left: 12, right: 12, bottom: $("panel").offsetHeight + 12 };
    return { top: tabs + (low() ? 12 : 40), bottom: low() ? 12 : 40, left: $("panel").offsetWidth + (low() ? 24 : 50), right: low() ? 24 : 50 };
  };
  const box = (b) => [[b[0], b[1]], [b[2], b[3]]];
  const PLACES = { country: box(L.views.country.bounds), chokwe: box(L.views.chokwe.bounds) };
  if (T.F) PLACES["future-chokwe"] = box(T.F.chokwe.box);
  if (T.F && T.F.sea) PLACES["future-beira"] = box(T.F.sea.box);
  if (C) PLACES.beira = box(C.beira.box);
  for (const p of HOT) PLACES[`hotspot-${p.rank}`] = box(p.cell.bounds.map((v, i) => v + [-1, -1, 1, 1][i] * 0.6 * (p.cell.bounds[2] - p.cell.bounds[0])));
  // the three places together: their windows, with three more windows of margin
  {
    const w = HOT.map((p) => p.window), m = 3 * (w[0][2] - w[0][0]);
    PLACES.places = box([Math.min(...w.map((x) => x[0])) - m, Math.min(...w.map((x) => x[1])) - m, Math.max(...w.map((x) => x[2])) + m, Math.max(...w.map((x) => x[3])) + m]);
  }
  // rings: Chókwè (round the box of the detailed model) and the three places (round each place's window); a ring is
  // drawn on the ground, its radius half the diagonal of the box or of the square
  const ring = (props, b) => {
    const cx = (b[0] + b[2]) / 2, cy = (b[1] + b[3]) / 2, k = Math.cos((cy * Math.PI) / 180);
    const r = Math.hypot((b[2] - b[0]) * k, b[3] - b[1]) / 2;
    const line = [...Array(65).keys()].map((i) => { const a = (2 * Math.PI * i) / 64; return [cx + (r * Math.cos(a)) / k, cy + r * Math.sin(a)]; });
    return [{ type: "Feature", properties: props, geometry: { type: "LineString", coordinates: line } },
      { type: "Feature", properties: { ...props, label: true }, geometry: { type: "Point", coordinates: [cx, cy + r] } }];
  };
  const RINGS = { type: "FeatureCollection", features: [
    ...ring({ kind: "chokwe", name: "Chókwè" }, L.views.chokwe.bounds),
    ...HOT.flatMap((p) => ring({ kind: "place", name: `${p.rank} · ${p.district}` }, p.window)),
  ] };
  const point = (x, y, properties) => ({ type: "Feature", properties, geometry: { type: "Point", coordinates: [x, y] } });
  const lineBox = (b) => ({ type: "Feature", properties: {}, geometry: { type: "LineString", coordinates: [[b[0], b[1]], [b[2], b[1]], [b[2], b[3]], [b[0], b[3]], [b[0], b[1]]] } });
  const imageUrl = (view, group) => { const l = layerOf(group, view); return DATA + (l.files ? l.files[String(state.rp)] : l.file); };
  const frameUrl = (group) => { const l = layerOf(group, "country"); return DATA + (l.frame_files ? l.frame_files[String(state.rp)] : l.frame_file); };
  // the coastal images: the whole country at the chapter's period, and the Beira maps
  const seaImage = (view, mapId, rp) => C && C.images.find((x) => x.view === view && x.map === mapId && x.return_period === rp);
  const SEA = C ? { country: seaImage("country", "aqueduct_1km", Number(K.rp)), "beira-aqueduct": seaImage("beira", "aqueduct_1km", C.beira.return_period),
    "beira-deltares90": seaImage("beira", "deltares_90m", C.beira.return_period) } : {};
  const SEA_DOTS_UNTIL = 8;

  // ---------- the images, in the story's colours ----------
  // the images carry the colours of tokens.css (on :root), made for a white page; this page repaints them in its own
  // (story.css, on body): river depth, people, cropland, the sea's depth, what the satellite saw, and permanent water,
  // grey in the files, in the colour of the sea
  // (../design.js: the colours each file colour becomes, PAINT and PALE, and the repainting itself)
  const { PAINT, PALE, repaint, picture, rgb } = MozDesign.painter();
  // RIVER: the river flood extent in a full blue (--c2), for the one map that sets it against the sea's flood: the
  // usual faint blue (--c0 at 75%) is close to the colour of the sea itself
  const RIVER = new Map([...PAINT, [rgb(rootCss("--c0")).join(), rgb(css("--c2"))]]);
  // The images load in turn, not all at once: the cover's first map before the map shows, then the next map of the cover,
  // and so on; a step that needs an image not yet there moves it to the front. Until then a layer holds an empty picture.
  const BLANK = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR4nGNgYGBgAAAABQABpfZFQAAAAABJRU5ErkJggg==";
  const FILES = {}, loaded = new Set(), queue = [], shownFile = {};
  let loading = false;
  // the file of a raster layer for the flood shown now: [file, colours]
  const fileOf = (id) => ({ "depth-country": [imageUrl("country", "depth"), PAINT], "depth-chokwe": [imageUrl("chokwe", "depth"), PAINT], "depth-frame": [frameUrl("depth"), PALE],
    extent: [DATA + layer("extent").files[String(state.rp)], PAINT], "extent-river": [DATA + layer("extent").files[String(state.rp)], RIVER] }[id] || FILES[id]);
  const rastersOf = (ids) => ids.filter((id) => fileOf(id) && !loaded.has(id));
  const setImage = async (id, file, colours) => { const url = await repaint(file, colours); const src = map.getSource(id); if (src) { src.updateImage({ url }); shownFile[id] = file; } };
  function want(ids, first = true) {
    const ids2 = rastersOf(ids).filter((id) => !queue.includes(id) || first);
    for (const id of ids2) { const at = queue.indexOf(id); if (at >= 0) queue.splice(at, 1); }
    if (first) queue.unshift(...ids2); else queue.push(...ids2);
    pump();
  }
  async function pump() {
    if (loading || !map) return;
    loading = true;
    while (queue.length) {
      const id = queue.shift();
      if (loaded.has(id)) continue;
      const file = fileOf(id);
      await setImage(id, ...file).catch(() => {});
      if (fileOf(id)[0] !== file[0]) { queue.unshift(id); continue; } // the flood changed meanwhile
      loaded.add(id);
    }
    loading = false;
  }
  // every coloured cell of a coastal image as a point with its class: the colour in the file is a token of tokens.css
  async function seaDots(img) {
    const el = await picture(`${COASTAL}${img.file}`);
    const c = document.createElement("canvas"); c.width = el.width; c.height = el.height;
    const g = c.getContext("2d", { willReadFrequently: true }); g.drawImage(el, 0, 0);
    const px = g.getImageData(0, 0, c.width, c.height).data, G = img.grid, [w, , , n] = img.bounds;
    const tok = C.legend.classes.map((k) => [k.index, rgb(rootCss(k.token))]);
    const features = [];
    let y = 0;
    for (let r = 0; r < G.rows; y += Number(G.row_repeats[r]), r++) for (let x = 0; x < c.width; x++) {
      const at = (y * c.width + x) * 4; if (px[at + 3] === 0) continue;
      const k = tok.reduce((b, t) => { const d = (px[at] - t[1][0]) ** 2 + (px[at + 1] - t[1][1]) ** 2 + (px[at + 2] - t[1][2]) ** 2; return d < b[1] ? [t[0], d] : b; }, [0, Infinity])[0];
      features.push({ type: "Feature", properties: { k }, geometry: { type: "Point", coordinates: [w + (x + 0.5) * G.col_deg, n - (r + 0.5) * G.row_deg] } });
    }
    return { type: "FeatureCollection", features };
  }

  // ---------- the basemap as an atlas plate ----------
  // the country in relief, its neighbours without light, a clean sea. Names of the story's own on the country view (towns
  // set on the land side or in the sea, rivers on their course); the basemap's own towns once the map is close.
  // Positions of names are cartography, not data.
  const TOWN_NAMES = [["Maputo", 32.58, -25.97, "left"], ["Inhambane", 35.38, -23.87, "left"], ["Beira", 34.84, -19.84, "left"],
    ["Quelimane", 36.89, -17.88, "left"], ["Nampula", 39.27, -15.12, "right"], ["Pemba", 40.52, -12.97, "left"],
    ["Lichinga", 35.24, -13.31, "left"], ["Tete", 33.59, -16.16, "right"]];
  const WATER_NAMES = [["Zambezi", 34.3, -17.05, 0], ["Limpopo", 31.95, -22.75, 0], ["Save", 33.6, -21.2, 0], ["Rovuma", 38.4, -11.6, 0], ["Indian Ocean", 38.4, -21.6, 2]];
  const NEIGHBOURS = [["Tanzania", 36.4, -10.4], ["Malawi", 33.75, -13.2], ["Zambia", 30.6, -13.4], ["Zimbabwe", 30.4, -18.9], ["South Africa", 30.2, -24.4], ["Eswatini", 31.5, -26.6], ["Madagascar", 45.6, -19.4]];
  const SOURCE = "https://fonts.gstatic.com/s/sourcesans3/v20/";
  const FACES = { "Source Sans 3": `${SOURCE}nwpBtKy2OAdR1K-IwhWudF-R9QMylBJAV3Bo8Ky461EN.ttf`, "Source Sans 3 Italic": `${SOURCE}nwpDtKy2OAdR1K-IwhWudF-R3woAa8opPOrG97lwqLlO9C4.ttf` };
  // nothing on the story's map is bold
  const FONT = { regular: ["Source Sans 3"], italic: ["Source Sans 3 Italic"] };
  // on phones the coast is at the edge of the screen (and the key in the corner), so two names move to the land side
  const towns = () => ({ type: "FeatureCollection", features: TOWN_NAMES.map(([name, x, y, s]) => {
    const side = narrow() && ["Pemba", "Inhambane"].includes(name) ? "right" : s;
    return point(x, y, { name, side, off: side === "left" ? [0.55, 0] : [-0.55, 0], sea: name !== "Lichinga" && side === "left" ? 1 : 0 }); }) });
  const OWN_LABELS = ["province-names", "water-names", "town-dots", "town-names"];
  const BASE_LABELS = ["label_city", "label_city_capital", "label_town", "label_village", "label_other"];
  // the country's outline from its provinces (../design.js)
  const countryRings = MozDesign.countryRings;
  function restyleBasemap(geo, before) {
    const set = (id, p, v) => { if (map.getLayer(id)) map.setPaintProperty(id, p, v); };
    const lay = (id, p, v) => { if (map.getLayer(id)) map.setLayoutProperty(id, p, v); };
    const close = fitZoom + 1.6;
    const SEA_C = css("--sea"), NAME = css("--name"), HALO = css("--halo");
    set("background", "background-color", css("--land"));
    set("water", "fill-color", SEA_C);
    for (const l of map.getStyle().layers) {
      if (["park", "landuse_residential", "landcover_wood", "landcover_ice_shelf", "landcover_glacier", "building", "aeroway-area"].includes(l.id)) lay(l.id, "visibility", "none");
      if (l.type === "line" && ["transportation", "aeroway"].includes(l["source-layer"])) lay(l.id, "visibility", "none");
      if (l.type === "symbol" && !l.id.startsWith("label_")) lay(l.id, "visibility", "none");
      if (l.type === "symbol") { set(l.id, "text-halo-color", HALO); set(l.id, "text-halo-width", 1.5); set(l.id, "text-halo-blur", 1); set(l.id, "text-color", NAME); lay(l.id, "text-font", FONT.regular); }
    }
    // close up, the story names towns only, without the basemap's dots
    for (const id of ["label_village", "label_other", "label_country_1", "label_country_2", "label_country_3"]) lay(id, "visibility", "none");
    for (const id of ["label_city", "label_city_capital", "label_town"]) { lay(id, "text-size", num("--map-name")); set(id, "text-halo-width", num("--map-halo-close")); set(id, "text-halo-blur", 0); lay(id, "icon-image", ""); lay(id, "text-field", ["get", "name"]); lay(id, "text-padding", 12); }
    for (const id of BASE_LABELS) if (map.getLayer(id)) map.setLayerZoomRange(id, close, 24);
    lay("label_state", "visibility", "none");
    set("waterway", "line-color", css("--river"));
    set("waterway", "line-width", ["interpolate", ["linear"], ["zoom"], 5, 0.4, 8, 0.9, 11, 1.8]);
    for (const id of ["boundary_3", "boundary_disputed"]) lay(id, "visibility", "none");
    set("boundary_2", "line-color", css("--border"));
    const holes = countryRings(geo);
    // close up, the story names the country's own towns only
    for (const id of ["label_city", "label_city_capital", "label_town"]) if (map.getLayer(id)) map.setFilter(id, ["all", map.getFilter(id) || true, ["within", { type: "MultiPolygon", coordinates: holes.map((r) => [r]) }]]);
    map.addSource("mask", { type: "geojson", data: { type: "Feature", properties: {}, geometry: { type: "Polygon",
      coordinates: [[[-180, -85], [180, -85], [180, 85], [-180, 85], [-180, -85]], holes[0]] } } });
    // one hole, the mainland: many small ones beside it leave slivers. The islands are filled again on top
    map.addSource("islands", { type: "geojson", data: { type: "Feature", properties: {}, geometry: { type: "MultiPolygon", coordinates: holes.slice(1).map((r) => [r]) } } });
    // under the water, so the sea stays one clean colour
    const under = map.getLayer("water") ? "water" : before;
    map.addLayer({ id: "mask", type: "fill", source: "mask", paint: { "fill-color": css("--neighbour"), "fill-antialias": false } }, under);
    map.addLayer({ id: "islands", type: "fill", source: "islands", paint: { "fill-color": css("--land"), "fill-antialias": false } }, under);
    // the land's own relief, so the flood plains show as what they are: the low ground (../design.js, Mapzen Terrain Tiles)
    MozDesign.addRelief(map, "mask", css);
    const halo = { "text-halo-color": HALO, "text-halo-width": num("--map-halo"), "text-halo-blur": 1 };
    map.addSource("neighbour-names", { type: "geojson", data: { type: "FeatureCollection", features: NEIGHBOURS.filter(([name]) => (narrow() ? ["Tanzania", "Malawi"].includes(name) : !["Eswatini", "Madagascar"].includes(name) || !low())).map(([name, x, y]) => point(x, y, { name })) } });
    map.addLayer({ id: "neighbour-names", type: "symbol", source: "neighbour-names", maxzoom: close, layout: { "text-field": ["get", "name"], "text-font": FONT.regular, "text-size": num("--map-name"), "text-allow-overlap": true },
      paint: { "text-color": css("--name-country") } });
    map.addSource("province-labels", { type: "geojson", data: { type: "FeatureCollection", features: geo.features.filter((f) => f.properties.kind === "label" && f.properties.name !== "Cidade de Maputo") } });
    map.addLayer({ id: "province-names", type: "symbol", source: "province-labels", maxzoom: close,
      layout: { "text-field": ["get", "name"], "text-font": FONT.regular, "text-size": 12.5, "text-letter-spacing": 0.04, "text-max-width": 6 },
      paint: { "text-color": css("--name-province"), ...halo } });
    map.addSource("water-names", { type: "geojson", data: { type: "FeatureCollection", features: WATER_NAMES.map(([name, x, y, sea]) => point(x, y, { name, sea })) } });
    map.addLayer({ id: "water-names", type: "symbol", source: "water-names", maxzoom: close,
      layout: { "text-field": ["get", "name"], "text-font": FONT.italic, "text-size": ["match", ["get", "sea"], 2, num("--map-ocean"), num("--map-name")], "text-allow-overlap": true },
      paint: { "text-color": ["match", ["get", "sea"], 0, css("--name-river"), css("--name-water")], "text-halo-color": ["match", ["get", "sea"], 0, HALO, SEA_C], "text-halo-width": ["match", ["get", "sea"], 0, num("--map-halo"), 0], "text-halo-blur": 1 } });
    map.addSource("town-names", { type: "geojson", data: towns() });
    map.addLayer({ id: "town-dots", type: "circle", source: "town-names", maxzoom: close, paint: { "circle-radius": num("--map-dot"), "circle-color": NAME, "circle-stroke-width": 0 } });
    map.addLayer({ id: "town-names", type: "symbol", source: "town-names", maxzoom: close,
      layout: { "text-field": ["get", "name"], "text-font": FONT.regular, "text-size": num("--map-name"), "text-anchor": ["get", "side"], "text-offset": ["get", "off"], "text-allow-overlap": true },
      paint: { "text-color": ["match", ["get", "sea"], 1, css("--name-sea"), NAME], "text-halo-color": ["match", ["get", "sea"], 1, SEA_C, HALO], "text-halo-width": num("--map-halo"), "text-halo-blur": 1 } });
  }

  // ---------- the map ----------
  const OPACITY = {}, KIND = {};
  const addImage = (id, url, coordinates, opacity, before) => {
    map.addSource(id, { type: "image", url, coordinates });
    map.addLayer({ id, type: "raster", source: id, layout: { visibility: "none" },
      paint: { "raster-resampling": "nearest", "raster-fade-duration": 0, "raster-opacity": 0 } }, before);
    OPACITY[id] = opacity; KIND[id] = "raster";
  };
  // a layer of the story: hidden until a step shows it
  const add = (def, kind, opacity, under) => {
    map.addLayer({ ...def, layout: { ...(def.layout || {}), visibility: "none" } }, under);
    OPACITY[def.id] = opacity; KIND[def.id] = kind;
  };
  async function makeMap() {
    // what the first map needs is asked for at once, side by side, not one after the other
    const geoP = fetch(DATA + layerOf("provinces").file).then((r) => r.json());
    for (const group of ["depth", "water"]) repaint(imageUrl("country", group));
    const styleP = fetch(STYLE).then((r) => r.json()).catch(() => null);
    const link = document.createElement("link"); link.rel = "stylesheet"; link.href = LIB_CSS;
    const cssReady = new Promise((res) => { link.onload = res; link.onerror = res; setTimeout(res, 5000); });
    document.head.appendChild(link);
    let lib;
    try { lib = await import(LIB); } catch (e) { return false; }
    await cssReady;
    const maplibregl = lib.default || lib;
    let style = await styleP;
    if (!style) return false;
    style = { ...style, "font-faces": FACES };
    map = new maplibregl.Map({ container: "map", style, bounds: PLACES.country, fitBoundsOptions: { padding: pad() },
      dragRotate: false, pitchWithRotate: false, touchPitch: false, keyboard: false, fadeDuration: 300,
      attributionControl: { compact: true, customAttribution: `Flood depth: JRC / Copernicus EMS global river flood maps ${M.versions.jrc_maps} · Population: GHSL · Cropland: ESA WorldCover · Boundaries: OCHA COD-AB · Satellite outline: Copernicus EMS (© European Union)${C ? ` · Sea flood: ${C.sources.filter((x) => x.provider && /aqueduct|deltares/.test(x.id)).map((x) => esc(x.provider)).join(", ")}` : ""}` } });
    map.touchZoomRotate.disableRotation();
    map.addControl(new maplibregl.NavigationControl({ showCompass: false }), "bottom-right");
    // Reset the map is the third button of the map's own controls, under + and − (Sandy Tayts, 22 Dec 2026)
    document.querySelector(".maplibregl-ctrl-bottom-right .maplibregl-ctrl-group")?.append($("reset"));
    const ok = await new Promise((res) => { map.on("load", () => res(true)); map.on("error", () => {}); setTimeout(() => res(map.loaded()), 15000); });
    if (!ok) return false;
    document.querySelector(".maplibregl-ctrl-attrib.maplibregl-compact-show")?.classList.remove("maplibregl-compact-show");
    document.querySelector(".maplibregl-ctrl-attrib")?.removeAttribute("open");
    fitZoom = map.cameraForBounds(PLACES.country, { padding: pad() }).zoom;
    const before = (map.getStyle().layers.find((l) => l.type === "symbol") || {}).id;
    const geo = await geoP;
    restyleBasemap(geo, before);
    // the raster layers and their files; the cover's first map is painted now, the others hold an empty picture until
    // their turn
    const URLS = { "water-country": imageUrl("country", "water"), "water-frame": frameUrl("water"), "water-chokwe": imageUrl("chokwe", "water"), population: DATA + layer("population").file,
      "observed-2026": DATA + layer("observed-2026").file, satellite: DATA + SAT.image.file };
    for (const id of ["rice-screen-country", "rice-screen-chokwe", "hotspot-chokwe", ...HOT.map((p) => `hotspot-${p.rank}`)]) URLS[id] = DATA + layer(id).file;
    for (const p of HOT) URLS[`hotspot-${p.rank}-frame`] = DATA + layer(`hotspot-${p.rank}`).frame_file;
    for (const [k, img] of Object.entries(SEA)) if (img) URLS[`sea-${k}`] = COASTAL + img.file;
    if (F) { URLS["future-rain"] = FUTURE + F.rain.image.file; URLS["future-rain-shift"] = FUTURE + F.rain.shift.image.file; }
    for (const id of Object.keys(URLS)) FILES[id] = [URLS[id], /^hotspot.*frame$/.test(id) ? PALE : PAINT];
    const now = SHOW[COVER[0]]();
    const first = async (id) => { if (!now.includes(id) || !fileOf(id)) return BLANK; const [f, c] = fileOf(id); loaded.add(id); shownFile[id] = f; return repaint(f, c); };
    const add2 = async (id, coordinates, opacity) => addImage(id, await first(id), coordinates, opacity, before);
    // model depth and permanent water: country, the country less the Chókwè box (frame), Chókwè at 90 m
    for (const view of ["country", "frame", "chokwe"]) {
      await add2(`depth-${view}`, layerOf("depth", view === "frame" ? "country" : view).coordinates, 1);
    }
    await add2("population", layer("population").coordinates, 1);
    await add2("extent", layer("extent").coordinates, 0.75);
    await add2("extent-river", layer("extent").coordinates, 0.9);
    for (const view of ["country", "frame", "chokwe"]) await add2(`water-${view}`, layerOf("water", view === "frame" ? "country" : view).coordinates, 1);
    for (const id of ["rice-screen-country", "rice-screen-chokwe", "hotspot-chokwe", "observed-2026"]) await add2(id, layer(id).coordinates, id === "observed-2026" ? 1 : 0.95);
    for (const p of HOT) {
      await add2(`hotspot-${p.rank}-frame`, layerOf("depth", "country").coordinates, 1);
      await add2(`hotspot-${p.rank}`, layer(`hotspot-${p.rank}`).coordinates, 0.95);
    }
    await add2("satellite", SAT.image.coordinates, 0.95);
    // the sea, over the river extent (added after it, so drawn above it)
    for (const [k, img] of Object.entries(SEA)) if (img) await add2(`sea-${k}`, img.coordinates, 1);
    if (C && SEA.country) {
      // at about 1 km the sea's squares are thinner than a screen pixel at the whole-country view, and the image drops
      // most of them; below zoom SEA_DOTS_UNTIL each wet square is drawn as a dot instead (its centre and class read from
      // the same image), above it the image itself
      map.setLayerZoomRange("sea-country", SEA_DOTS_UNTIL, 24);
      SEA.dots = await seaDots(SEA.country).catch(() => ({ type: "FeatureCollection", features: [] }));
      map.addSource("sea-country-dots", { type: "geojson", data: SEA.dots });
      add({ id: "sea-country-dots", type: "circle", source: "sea-country-dots", maxzoom: SEA_DOTS_UNTIL,
        paint: { "circle-color": ["match", ["get", "k"], ...C.legend.classes.flatMap((c) => [c.index, css(c.token)]), css(C.legend.classes[0].token)],
          "circle-radius": ["interpolate", ["linear"], ["zoom"], 4, 1.8, SEA_DOTS_UNTIL, 2.6], "circle-opacity": 0, "circle-stroke-width": 0 } }, "circle", 1, before);
      // the central coast (place "coast-centre"): the sea's wet squares in the two provinces with the most sea-flooded land
      if (SEA.dots.features.length) {
        const two = [...C.provinces].sort((a, b) => b.by_period[K.rp].area_km2 - a.by_period[K.rp].area_km2).slice(0, 2).map((p) => p.province);
        const boxes = geo.features.filter((f) => f.properties.kind === "outline" && two.includes(f.properties.name)).map((f) => {
          const pts = (f.geometry.type === "Polygon" ? [f.geometry.coordinates] : f.geometry.coordinates).flat(2);
          return [Math.min(...pts.map((q) => q[0])), Math.min(...pts.map((q) => q[1])), Math.max(...pts.map((q) => q[0])), Math.max(...pts.map((q) => q[1]))]; });
        const inside = SEA.dots.features.map((f) => f.geometry.coordinates).filter(([x, y]) => boxes.some((b) => x >= b[0] && x <= b[2] && y >= b[1] && y <= b[3]));
        if (inside.length) PLACES["coast-centre"] = box([Math.min(...inside.map((q) => q[0])), Math.min(...inside.map((q) => q[1])), Math.max(...inside.map((q) => q[0])), Math.max(...inside.map((q) => q[1]))]);
      }
    }
    if (C) {
      map.addSource("beira-box", { type: "geojson", data: lineBox(C.beira.box) });
      add({ id: "beira-box", type: "line", source: "beira-box", paint: { "line-color": css("--ink"), "line-width": 1.5, "line-dasharray": [3, 2], "line-opacity": 0 } }, "line", 1);
    }
    // provinces: shading, outlines (always), the province picked
    map.addSource("provinces", { type: "geojson", data: geo });
    if (F) {
      // the future: the rain surface; the source's own cells round Chókwè, in the first and in the last year (two layers
      // of one source, so that a step fades into the next); the provinces by the rise of the placeholder loss
      await add2("future-rain", F.rain.image.coordinates, 0.9);
      await add2("future-rain-shift", F.rain.shift.image.coordinates, 0.9);
      if (F.sea) {
        map.addSource("future-sea-cells", { type: "geojson", tolerance: 0, data: F.sea.cells_geojson });
        add({ id: "future-sea-cells", type: "fill", source: "future-sea-cells", filter: [">", ["get", "k1"], 0],
          paint: { "fill-color": ["match", ["get", "k1"], ...F.sea.classes.flatMap((c) => [c.index, css(c.token)]), "rgba(0,0,0,0)"], "fill-opacity": 0, "fill-outline-color": css("--border-province") } }, "fill", 0.85, before);
      }
      map.addSource("future-cells", { type: "geojson", tolerance: 0, data: F.chokwe.cells_geojson });
      for (const [id, k] of [["future-cells-last", "k1"]]) add({ id, type: "fill", source: "future-cells", filter: [">", ["get", k], 0],
        paint: { "fill-color": ["match", ["get", k], ...F.chokwe.classes.flatMap((c) => [c.index, css(c.token)]), "rgba(0,0,0,0)"], "fill-opacity": 0, "fill-outline-color": css("--border-province") } }, "fill", 0.85, before);
      const rise = ["match", ["get", "name"], ...F.loss.provinces.flatMap((r) => [r.name, css(F.loss.classes[r.class].token)]), "rgba(0,0,0,0)"];
      add({ id: "future-loss-fill", type: "fill", source: "provinces", filter: ["==", ["get", "kind"], "outline"], paint: { "fill-color": rise, "fill-opacity": 0 } }, "fill", 1, before);
      // "By decade": every cell of the source, loaded while the reader is in the earlier chapters; the story does not wait for it
      if (D) decadeReady = fetch(FUTURE + "decades_cells.json").then((r) => (r.ok ? r.json() : Promise.reject(new Error("decades_cells.json")))).then((Z) => {
        const features = Z.ids.map((id, i) => { const r = Z.rings[i], ring = []; for (let j = 0; j < r.length; j += 2) ring.push([r[j], r[j + 1]]); ring.push(ring[0]);
          return { type: "Feature", properties: { c: Z.classes[i], j: Z.joins[i] }, geometry: { type: "Polygon", coordinates: [ring] } }; });
        map.addSource("decade-cells", { type: "geojson", tolerance: 0, data: { type: "FeatureCollection", features } });
        for (const id of ["decade-depth", "decade-joins"]) add({ id, type: "fill", source: "decade-cells", paint: { "fill-color": "rgba(0,0,0,0)", "fill-opacity": 0 } }, "fill", 0.92, before);
        decadePaint(); paint();
      }).catch(() => { $("stage-msg").textContent = "The cells of this chapter did not load."; });
    }
    const fill = ["match", ["get", "name"]];
    for (const r of PV.ranked) fill.push(r.name, css(PV.tokens[r.class]));
    fill.push("rgba(0,0,0,0)");
    add({ id: "provinces-fill", type: "fill", source: "provinces", filter: ["==", ["get", "kind"], "outline"], paint: { "fill-color": fill, "fill-opacity": 0 } }, "fill", 1, before);
    map.addLayer({ id: "provinces", type: "line", source: "provinces", filter: ["==", ["get", "kind"], "outline"],
      paint: { "line-color": css("--border-province"), "line-width": 0.6, "line-opacity": 0.9 } }, before);
    add({ id: "province-pick", type: "line", source: "provinces", filter: ["==", ["get", "name"], ""], paint: { "line-color": css("--ink"), "line-width": 3, "line-opacity": 0 } }, "line", 1);
    // cropland in squares of about 20 km: a square's area grows with the value, scaled with zoom
    const scaled = (factor, prop, min) => ["interpolate", ["exponential", 2], ["zoom"],
      fitZoom - 4, ["max", min, ["*", factor / 16, ["sqrt", ["get", prop]]]],
      fitZoom + 8, ["max", min, ["*", factor * 256, ["sqrt", ["get", prop]]]]];
    {
      const n = 64, c = document.createElement("canvas"); c.width = c.height = n;
      const g = c.getContext("2d"); g.fillStyle = css("--land"); g.fillRect(0, 0, n, n); g.fillStyle = css(CROP.colour); g.fillRect(3, 3, n - 6, n - 6);
      map.addImage("crop-square", g.getImageData(0, 0, n, n));
      map.addSource("crop-cells", { type: "geojson", data: DATA + CROP.file });
      add({ id: "crop-cells", type: "symbol", source: "crop-cells", layout: { "icon-image": "crop-square",
        "icon-size": scaled(CROP.square_factor / n, "ha", 3 / n), "icon-allow-overlap": true, "icon-ignore-placement": true, "symbol-sort-key": ["-", ["get", "ha"]] },
        paint: { "icon-opacity": 0 } }, "icon", 0.92, "town-dots");
    }
    const cov = layer("coverage-2026");
    map.addSource("coverage-2026", { type: "geojson", data: DATA + cov.file });
    add({ id: "coverage-2026", type: "line", source: "coverage-2026", paint: { "line-color": css(cov.colour), "line-width": 1.5, "line-dasharray": [3, 2], "line-opacity": 0 } }, "line", 1);
    map.addSource("chokwe-box", { type: "geojson", data: lineBox(L.views.chokwe.bounds) });
    add({ id: "chokwe-box", type: "line", source: "chokwe-box", paint: { "line-color": css("--ink"), "line-width": 1.5, "line-dasharray": [3, 2], "line-opacity": 0 } }, "line", 1);
    // rings and their names, on top of everything
    map.addSource("rings", { type: "geojson", data: RINGS });
    for (const kind of ["chokwe", "place"]) {
      add({ id: `ring-${kind}`, type: "line", source: "rings", filter: ["all", ["==", ["get", "kind"], kind], ["!", ["has", "label"]]],
        paint: { "line-color": css("--ink"), "line-width": 2, "line-opacity": 0 } }, "line", 1);
      add({ id: `ring-${kind}-label`, type: "symbol", source: "rings", filter: ["all", ["==", ["get", "kind"], kind], ["has", "label"]],
        layout: { "text-field": ["get", "name"], "text-font": FONT.regular, "text-size": num("--map-place"), "text-anchor": "bottom", "text-offset": [0, -0.3],
          "text-allow-overlap": true, "text-ignore-placement": true },
        paint: { "text-color": css("--name"), "text-halo-color": css("--halo"), "text-halo-width": 1.5, "text-halo-blur": 1, "text-opacity": 0 } }, "text", 1);
    }
    // the value of the square or the province under the pointer (or the finger); the same numbers are in the panel's tables
    {
      const tip = new maplibregl.Popup({ closeButton: false, closeOnClick: false, offset: 10, maxWidth: "240px" });
      const provincePeople = Object.fromEntries(PV.ranked.map((r) => [r.name, r.people]));
      const READ = {
        "crop-cells": (p) => [`${int(p.ha)} ha`, "of cropland on flooded land in this square"],
        "provinces-fill": (p) => (provincePeople[p.name] == null ? null : [int(provincePeople[p.name]), `people on flooded land in ${p.name}`]),
      };
      const read = (e) => {
        const ids = Object.keys(READ).filter((id) => state.visible.includes(id) && map.getLayer(id));
        const f = ids.length && map.queryRenderedFeatures(e.point, { layers: ids })[0], t = f && READ[f.layer.id](f.properties);
        map.getCanvas().style.cursor = t ? "pointer" : "";
        if (!t) { tip.remove(); return; }
        const el = document.createElement("div"), b = document.createElement("b"); b.textContent = t[0]; el.append(b, t[1]);
        tip.setLngLat(e.lngLat).setDOMContent(el).addTo(map);
      };
      map.on("mousemove", read); map.on("click", read); map.on("mouseout", () => tip.remove());
      hideTip = () => tip.remove();
    }
    // the reader moved the map: offer the way back to the step's view
    const moved = () => { if (!started()) return; userMoved = true; $("reset").hidden = false; play.stop(); };
    for (const t of ["dragstart", "wheel", "dblclick", "touchmove"]) map.on(t, moved);
    for (const b of document.querySelectorAll(".maplibregl-ctrl-zoom-in, .maplibregl-ctrl-zoom-out")) b.addEventListener("click", moved);
    return true;
  }

  // ---------- what each data-layer shows, and its key ----------
  const hotOf = (k) => HOT.find((p) => String(p.rank) === String(k));
  const where = () => (state.place === "country" ? "whole country" : state.place === "chokwe" ? L.views.chokwe.title : state.place === "places" ? "three places" : state.place === "beira" ? "Beira" : state.place === "coast-centre" ? "central coast" : state.place === "future-chokwe" ? `round ${F.chokwe.town.name}` : state.place === "future-beira" ? "round Beira" : (hotOf(state.place.split("-")[1]) || {}).name);
  const SHOW = {
    project: () => ["ring-chokwe", "ring-chokwe-label"],
    "project-extent": () => ["extent", "ring-chokwe", "ring-chokwe-label"],
    places: () => ["population", "extent", "ring-place", "ring-place-label"],
    observed: () => ["observed-2026", "coverage-2026"],
    population: () => ["population"],
    depth: () => ["depth-country", "water-country"],
    people: () => ["population", "extent"],
    provinces: () => ["provinces-fill", ...(state.province ? ["province-pick"] : [])],
    hotspot: () => (state.place === "chokwe" ? ["depth-frame", "water-frame", "hotspot-chokwe", "chokwe-box"] : [`${state.place}-frame`, state.place]),
    crop: () => ["extent", "crop-cells"],
    screen: () => ["extent", "rice-screen-country"],
    "screen-chokwe": () => ["rice-screen-chokwe", "chokwe-box"],
    "screen-observed": () => ["rice-screen-chokwe", "observed-2026", "coverage-2026"],
    satellite: () => ["satellite", "water-chokwe", "chokwe-box"],
    sea: () => ["sea-country", "sea-country-dots"],
    "sea-river": () => ["extent-river", "sea-country", "sea-country-dots"],
    "sea-beira": () => ["sea-beira-aqueduct", "beira-box"],
    "sea-beira-deltares": () => ["sea-beira-deltares90", "beira-box"],
    "future-rain": () => ["future-rain"],
    "future-rain-shift": () => ["future-rain-shift"],
    "future-sea": () => ["future-sea-cells"],
    "future-flood-last": () => ["future-cells-last"],
    "future-loss": () => ["future-loss-fill"],
    "decade-depth": () => ["decade-depth"],
    "decade-joins": () => ["decade-joins"],
  };
  // the key's head: what the map shows (its title) and when and where; it is also the title of the report's figure
  // the key is short and says each thing once (Sandy Tayts, 22 Dec 2026): what is drawn, and when; the place only where
  // the map is not the whole country; resolution, "screening" and the scenario are said in the step's words instead
  const once = () => `once in ${state.rp} years`;
  const at = () => (state.place === "country" ? "" : where());
  const HEAD = {
    project: () => ["Mozambique"],
    "project-extent": () => ["Model flood extent", once()],
    places: () => ["People and flooded land", once(), at()],
    observed: () => ["Observed water", E26 ? day(E26.date) : "[P]", at()],
    population: () => ["People per km²"],
    depth: () => ["Flood depth", once(), at()],
    people: () => ["People and flooded land", once()],
    provinces: () => ["People on flooded land by province", `once in ${PV.period} years`],
    hotspot: () => ["People and flood depth"],
    crop: () => ["Cropland on flooded land", `once in ${CROP.period} years`],
    screen: () => ["Rice screen", `once in ${CROP.period} years`],
    "screen-chokwe": () => ["Rice screen", at()],
    "screen-observed": () => ["Rice screen and observed water", at()],
    satellite: () => ["Model map against satellite image", `model: a flood once in ${SAT.period} years`, `satellite: ${day(SAT.acquired)}`],
    sea: () => ["Sea flood depth", `once in ${K.rp} years`],
    "sea-river": () => ["Sea and river floods", `once in ${K.sr.rp} years`, at()],
    "sea-beira": () => [`Sea flood depth, ${K.beira.a_title.split(",")[0]}`, `once in ${K.beira.rp} years`, at()],
    "sea-beira-deltares": () => [`Sea flood depth, ${K.beira.d90_title.split(",")[0]}`, `once in ${K.beira.rp} years`, at()],
    "future-rain-shift": () => [`How often today's 1 in ${FV.rp} wettest day comes`, `${FV.rain.last}`],
    "future-sea": () => ["Coastal flood depth", `once in ${FV.rp} years`, `climate of ${FV.sea.last}`, at()],
    "future-rain": () => ["Change in the wettest day", `once in ${FV.rp} years`, `${FV.rain.last} against ${FV.rain.first}`],
    "future-flood-last": () => ["River flood depth", `once in ${FV.rp} years`, `climate of ${FV.chokwe.last}`, at()],
    "future-loss": () => ["Rise of the average year's loss", "placeholder book", `${FV.loss.y1} against ${FV.loss.y0}`],
    "decade-depth": () => ["River flood depth", `once in ${state.frp} years`, `climate of ${D.periods[state.fk].label}`],
    "decade-joins": () => [`Where ${D.footprint_m} m of water spreads`, `once in ${state.frp} years`],
  };
  // the key's rows, from the same legends (and the same tokens) the images and layers are drawn in; the data first, as
  // the cover's key shows only the first row
  const sw = (token, cls = "") => `<span class="sw ${cls}" style="--sw:var(${esc(token)})"></span>`;
  const row = (swatch, label) => `<li>${swatch}<span>${label}</span></li>`;
  const ramp = (tokens, from, to, name = "") => `<li class="ramp">${name ? `<span>${esc(name)}</span>` : ""}<span class="swatches">${tokens.map((t) => sw(t)).join("")}</span><span class="ends"><span>${from}</span><span>${to}</span></span></li>`;
  const SAT_SHORT = { hit: "Flooded on both", miss: "Seen flooded, dry on the model map", false_alarm: "Flooded on the model map, seen dry" };
  const rampOf = (classes, name) => ramp(classes.map((c) => c.token), esc(classes[0].label), esc(classes[classes.length - 1].label), name);
  const FLOOD = () => row(sw("--c0", "faint"), "Land the flood reaches");
  const RIVERS = () => row(sw("--c2", "river"), "River flood");
  const WATER = () => row(sw("--sea"), "Permanent water");
  const RING = (label) => row(`<span class="sw ring"></span>`, esc(label));
  const BOX = (label) => row(`<span class="sw box"></span>`, esc(label));
  const OBS = () => row(sw("--obs", "obs"), `Satellite water${E26 ? `, ${esc(day(E26.date))}` : ""}`);
  const EDGE = () => row(`<span class="sw edge"></span>`, "Image edge");
  const SHARE = "Share under deep water";
  // the placeholder mark [P] of the depth classes is in the step's words (See more), not in the key
  const seaRamp = (k, name = "") => { const cls = C.legend.classes.slice(0, k), n = C.depth_classes.labels.length;
    return ramp(cls.map((c) => c.token), esc(k === n ? C.depth_classes.labels[0] : cls[0].label), esc(k === n ? C.depth_classes.labels[n - 1] : cls[k - 1].label), name); };
  const ROWS = {
    project: () => RING("Area of the detailed model"),
    "project-extent": () => FLOOD() + RING("Area of the detailed model"),
    places: () => rampOf(S.population.legend.classes, "People per km²") + FLOOD() + RING("The three places"),
    observed: () => OBS() + EDGE(),
    population: () => rampOf(S.population.legend.classes, ""),
    depth: () => rampOf(layerOf("depth", "country").legend.classes, "") + WATER(),
    people: () => rampOf(S.population.legend.classes, "People per km²") + FLOOD(),
    provinces: () => ramp(PV.tokens, esc(PV.labels[0]), esc(PV.labels[PV.labels.length - 1])),
    hotspot: () => rampOf(S.hotspots.legend.people, "People per km²") + rampOf(S.hotspots.legend.depth, "Depth where few people live") + WATER(),
    crop: () => row(sw(CROP.colour, "square"), "Larger square, more cropland") + FLOOD(),
    screen: () => rampOf(layer("rice-screen-country").legend.classes, "Cropland under deep water") + FLOOD(),
    "screen-chokwe": () => rampOf(layer("rice-screen-chokwe").legend.classes, SHARE) + BOX("The box"),
    "screen-observed": () => rampOf(layer("rice-screen-chokwe").legend.classes, SHARE) + OBS() + EDGE(),
    // the key's words are short: map, then satellite (Sandy Tayts, 22 Dec 2026); the long labels stay in meta.json
    satellite: () => SAT.image.legend.map((x) => row(sw(x.token), esc(SAT_SHORT[x.id] || x.label))).join("") + WATER(),
    sea: () => seaRamp(C.depth_classes.labels.length),
    "sea-river": () => seaRamp(C.depth_classes.labels.length, "Sea flood") + RIVERS(),
    "sea-beira": () => seaRamp(C.legend.classes.length) + BOX("The box"),
    "sea-beira-deltares": () => seaRamp(C.legend.classes.length) + BOX("The box"),
    "future-rain-shift": () => ramp(F.rain.shift.classes.map((c) => c.token), "more often", "as today or rarer"),
    "future-sea": () => ramp(F.sea.classes.map((c) => c.token), esc(F.sea.classes[0].label), esc(F.sea.classes[F.sea.classes.length - 1].label)),
    "future-rain": () => ramp(F.rain.classes.map((c) => c.token), esc(F.rain.classes[0].label), esc(F.rain.classes[F.rain.classes.length - 1].label)),
    "future-flood-last": () => rampOf(F.chokwe.classes, ""),
    "decade-depth": () => rampOf(F.chokwe.classes, ""),
    "decade-joins": () => row(sw("--c1"), `In ${esc(D.periods[0].label)}`) + ramp(JOIN, `by ${esc(D.periods[Math.min(2, D.periods.length - 1)].label)}`, `by ${esc(D.periods[D.periods.length - 1].label)}`, "Later"),
    "future-loss": () => ramp(F.loss.classes.map((c) => c.token), esc(F.loss.classes[0].label), esc(F.loss.classes[F.loss.classes.length - 1].label), "Points of insured value"),
  };
  // the cover is alive: it shows the country maps of the story in turn, each melting slowly into the next; those of
  // Chókwè alone wait for their step
  // a deck's cover names its own maps (data-cover on its first chapter), those of them whose data is there
  const COVER_OWN = (CHAPTERS[0].dataset.cover || "").split(" ").filter((k) => SHOW[k] && (!k.startsWith("future-") || F));
  const COVER = COVER_OWN.length ? COVER_OWN : ["depth", "people", "provinces", "crop", "population", "places", "screen", "project-extent", ...(C ? ["sea"] : [])];
  let coverAt = 0, coverHeld = false, keyShown = "", keyWait = 0;
  function showKey(html, soft) {
    if (html === keyShown) return;
    keyShown = html; clearTimeout(keyWait);
    const set = () => { $("legend").innerHTML = html; $("legend").classList.remove("out"); };
    if (!soft) return set();
    $("legend").classList.add("out"); keyWait = setTimeout(set, num("--cover-fade") / 2);
  }
  const fading = {};
  function paint() {
    const cover = !started();
    const kind = cover ? COVER[coverAt] : SHOW[state.layer] ? state.layer : "depth";
    const [title, ...rest] = HEAD[kind](), sub = rest.filter(Boolean);
    showKey(`<div class="key-head" id="stage-chip"><p class="title">${esc(title)}</p>${sub.length ? `<p class="sub"><span class="sep"> · </span>${esc(sub.join(" · "))}</p>` : ""}</div><ul>${ROWS[kind]()}</ul>`, cover && document.body.dataset.map && !reduced.matches);
    state.visible = SHOW[kind]();
    if (!map || !map.getSource("rings")) return;
    if (started()) for (const id of ["depth-country", "depth-chokwe", "depth-frame", "extent", "extent-river"]) if (loaded.has(id) && shownFile[id] !== fileOf(id)[0]) setImage(id, ...fileOf(id));
    want(state.visible);
    map.setFilter("province-pick", ["==", ["get", "name"], state.province || ""]);
    // a map that names its own places makes room: the names it repeats step aside
    const hideNames = { provinces: ["province-names"], people: ["province-names"], crop: ["province-names"], places: ["province-names"], project: ["province-names"], "project-extent": ["province-names"] }[kind] || [];
    const hideTowns = { people: narrow() ? ["Quelimane", "Tete"] : ["Quelimane"], places: ["Quelimane"] }[kind] || (narrow() && kind.startsWith("project") ? ["Inhambane"] : []);
    const tiny = innerWidth <= 360 && state.place === "country"; // the smallest phones: three towns, no rivers
    if (tiny) hideTowns.push("Lichinga", "Pemba", "Tete", "Quelimane", "Inhambane");
    for (const id of BASE_LABELS) if (map.getLayer(id)) for (const what of ["text", "icon"]) map.setPaintProperty(id, `${what}-opacity`, kind === "places" ? 0 : 1);
    for (const id of OWN_LABELS) map.setLayoutProperty(id, "visibility", hideNames.includes(id) || id === "province-names" ? "none" : "visible");
    map.setFilter("water-names", ["!", ["in", ["get", "name"], ["literal", tiny ? WATER_NAMES.map(([name]) => name) : cover && (innerWidth < 1200 || low()) ? ["Indian Ocean"] : []]]]);
    for (const id of ["town-dots", "town-names"]) map.setFilter(id, ["!", ["in", ["get", "name"], ["literal", hideTowns]]]);
    const on = new Set(state.visible), quick = reduced.matches || !document.body.dataset.map, ms = started() ? num("--fade") : num("--cover-fade");
    for (const id of Object.keys(OPACITY)) {
      if (!map.getLayer(id)) continue;
      const visible = map.getLayoutProperty(id, "visibility") === "visible", prop = `${KIND[id]}-opacity`;
      clearTimeout(fading[id]);
      map.setPaintProperty(id, `${prop}-transition`, { duration: quick ? 0 : ms, delay: 0 });
      if (on.has(id)) {
        if (!visible) map.setLayoutProperty(id, "visibility", "visible");
        map.setPaintProperty(id, prop, OPACITY[id]);
      } else if (visible) {
        map.setPaintProperty(id, prop, 0);
        if (quick) map.setLayoutProperty(id, "visibility", "none");
        else fading[id] = setTimeout(() => map.setLayoutProperty(id, "visibility", "none"), ms + 40);
      }
    }
  }
  // the camera travels to the step's place; with reduced motion, or under the cover, it is simply there
  // the farthest the reader can zoom out is the whole of Mozambique, beside the panel (Sandy Tayts, 22 Dec 2026)
  const floor = (cam) => { const z = map && map.cameraForBounds(PLACES.country, { padding: pad() })?.zoom; if (z != null) map.setMinZoom(Math.min(z, cam ? cam.zoom : z)); };
  function moveTo(place, travel = false) {
    if (!started()) place = "country";
    const cam = map && PLACES[place] && map.cameraForBounds(PLACES[place], { padding: pad() });
    if (!cam) return;
    floor(cam);
    if (travel && !reduced.matches) map.flyTo({ ...cam, duration: num("--fly"), essential: false });
    else map.jumpTo(cam);
    userMoved = false; $("reset").hidden = true;
  }
  $("reset").onclick = () => moveTo(state.place, true);

  // ---------- chapters: tabs along the top (a slideshow where they do not fit), steps in the panel ----------
  const TABS = CHAPTERS.slice(1);
  const tabName = (ch) => { const s = document.createElement("span"); s.textContent = ch.dataset.title; titleCase(s); return s.textContent; };
  // each step carries its chapter's name above its headline (story.css, .item::before), so the panel says where the reader is
  for (const ch of CHAPTERS.slice(1)) for (const x of ch.querySelectorAll(".item")) x.dataset.chapterName = tabName(ch);
  $("tabs").innerHTML = TABS.map((ch, k) => `<button type="button" data-i="${k + 1}"><span class="name">${esc(tabName(ch))}</span><span class="marks" aria-hidden="true">${"<i></i>".repeat(itemsOf(ch).length)}</span></button>`).join("");
  $("tabs").onclick = (e) => { const b = e.target.closest("button"); if (b) go(Number(b.dataset.i)); };
  // the slideshow: the arrows flip the chapters, and a tap on a chapter's mark in the strip opens it; there is no list
  // of chapters (Sandy Tayts, 22 Dec 2026)
  for (const [id, by] of [["chapter-prev", -1], ["chapter-next", 1]]) $(id).onclick = () => go(Math.max(1, state.chapter + by));
  $("menu-marks").onclick = (e) => { const b = e.target.closest("button"); if (b) go(Number(b.dataset.i)); };
  // tabs where all of them fit on one line, above 1000px; the slideshow otherwise
  const WIDE = matchMedia("(min-width: 1001px)");
  function fold() {
    const nav = $("chapters"); nav.classList.remove("fold");
    const fits = WIDE.matches && $("tabs").scrollWidth <= $("tabs").clientWidth + 1;
    nav.classList.toggle("fold", !fits);
  }
  // on phones the panel is a sheet as tall as its words, up to half the screen; the key and the map stay above it
  const fitSheet = () => { for (const [name, id] of [["--sheet", "panel"], ["--cover-strip", "hero-text"]]) document.body.style.setProperty(name, `${narrow() && started() || id === "hero-text" && narrow() ? $(id).offsetHeight : 0}px`); };

  function show(item) {
    const ch = CHAPTERS[state.chapter], items = itemsOf(ch), k = items.indexOf(item);
    for (const x of items) { x.hidden = x !== item; x.classList.toggle("is-active", x === item); }
    $("count").textContent = items.length > 1 ? `${k + 1} of ${items.length}` : "";
    const g = ITEMS.indexOf(item);
    for (const [j, m] of [...$("tabs").querySelectorAll("i")].entries()) m.classList.toggle("on", j <= g);
    $("next").textContent = g === ITEMS.length - 1 ? "Start again" : "Next";
    $("next").classList.toggle("again", g === ITEMS.length - 1);
    $("steps").scrollTop = 0;
  }
  // pick(item): the step shown, and the map it sets
  // on a phone the sheet is a drawer: its handle pulls it up over most of the map, or a tap does; up, the map's key and
  // its buttons step aside; a new step lowers it again (Sandy Tayts, 22 Dec 2026)
  const drawer = (on) => {
    document.body.classList.toggle("drawer-up", on); $("handle").setAttribute("aria-expanded", String(on));
    $("panel").style.removeProperty("height"); $("panel").classList.remove("dragging"); fitSheet();
    // up, the whole step is open and reads from the top: Try this first
    if (on) { if (state.item) open(state.item, true); $("steps").scrollTop = 0; }
  };
  {
    let y0 = null, h0 = 0, dy = 0;
    $("handle").addEventListener("pointerdown", (e) => { if (!narrow()) return; y0 = e.clientY; h0 = $("panel").offsetHeight; dy = 0; $("handle").setPointerCapture(e.pointerId); $("panel").classList.add("dragging"); });
    $("handle").addEventListener("pointermove", (e) => { if (y0 == null) return; dy = e.clientY - y0; $("panel").style.height = `${Math.max(80, Math.min(innerHeight - $("chapters").offsetHeight - 16, h0 - dy))}px`; });
    const end = () => { if (y0 == null) return; y0 = null; const up = document.body.classList.contains("drawer-up"); drawer(Math.abs(dy) < 8 ? !up : dy < 0); };
    $("handle").addEventListener("pointerup", end); $("handle").addEventListener("pointercancel", end);
    $("handle").addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); drawer(!document.body.classList.contains("drawer-up")); } });
    NARROW.addEventListener("change", () => drawer(false));
  }
  // ---------- the deck plays itself (a deck only): each slide stays --deck-hold, then the next comes ----------
  // One animation is the clock: the line #deck-line fills over --deck-hold and its end brings the next slide, so what
  // the reader sees is what is counted. It waits while the pointer is on the words, while the keyboard is in them and
  // while the page is hidden; it stops when the reader takes over (See more, a control in the words, a drag of the
  // map, Pause, the space bar) until Play. It stops on the last slide, and does not start under reduced motion.
  const play = (() => {
    if (!DECK) return { restart() {}, stop() {}, sync() {}, toggle() {} };
    const HOLD = num("--deck-hold"), line = $("deck-line"), buttons = [...document.querySelectorAll("[data-play]")], held = new Set();
    let on = !reduced.matches, anim = null;
    const last = () => started() && state.item === ITEMS[ITEMS.length - 1];
    const draw = () => {
      document.body.classList.toggle("playing", on);
      for (const b of buttons) { const say = on ? "Pause" : last() ? "Play again" : "Play"; b.setAttribute("aria-label", say); b.title = say; if (b.dataset.play === "words") b.textContent = say; }
    };
    const sync = () => { if (!anim) return; if (on && !held.size && document.body.dataset.map) anim.play(); else anim.pause(); };
    const clear = () => { if (anim) { anim.onfinish = null; anim.cancel(); anim = null; } };
    function restart() {
      clear();
      if (last()) on = false;
      draw();
      if (!on) return;
      anim = line.animate([{ transform: "scaleX(0)" }, { transform: "scaleX(1)" }], { duration: HOLD, easing: "linear", fill: "forwards" });
      anim.onfinish = () => { anim = null; if (started()) step(1); else go(1); };
      sync();
    }
    const stop = () => { if (!on) return; on = false; clear(); draw(); };
    const toggle = () => { if (on) return stop(); on = true; if (last()) go(1); else restart(); };
    const hold = (why, yes) => { if (yes) held.add(why); else held.delete(why); sync(); };
    for (const b of buttons) b.onclick = toggle;
    $("panel").addEventListener("pointerenter", (e) => { if (e.pointerType === "mouse") hold("pointer", true); });
    $("panel").addEventListener("pointerleave", () => hold("pointer", false));
    $("panel").addEventListener("focusin", (e) => hold("focus", e.target.matches(":focus-visible") && e.target !== $("steps")));
    $("panel").addEventListener("focusout", () => hold("focus", false));
    document.addEventListener("visibilitychange", () => hold("hidden", document.hidden));
    $("steps").addEventListener("click", (e) => { if (e.target.closest("button, summary, input, a")) stop(); });
    $("steps").addEventListener("input", stop);
    return { restart, stop, sync, toggle, on: () => on };
  })();
  function pick(item, o = {}) {
    if (!item) return;
    drawer(false);
    const moved = item.dataset.place !== state.place || o.chapter;
    if (state.chapter >= 1) show(item);
    state.item = item;
    state.rp = rpOf(item.dataset.rp || "default");
    state.layer = item.dataset.layer || null;
    state.place = item.dataset.place || "country";
    state.province = null;
    if (D && item.dataset.decade) { state.fk = item.dataset.decade === "last" ? D.periods.length - 1 : 0; decadeShow(); }
    hideTip(); bars(); provinceBars(); paint(); fitSheet();
    if (moved || narrow() || o.jump) moveTo(state.place, !o.jump && started());
    play.restart();
  }
  // go(i): chapter i; 0 is the cover
  function go(i, o = {}) {
    i = Math.max(0, Math.min(CHAPTERS.length - 1, i));
    const was = state.chapter;
    if (i === was && !o.force) return;
    state.chapter = i;
    const on = i > 0;
    document.body.classList.toggle("started", on);
    $("viewer").inert = !on;
    $("legend").setAttribute("aria-live", on ? "polite" : "off");
    CHAPTERS.forEach((ch, k) => { ch.hidden = k > 0 && k !== i; });
    const ch = CHAPTERS[i];
    for (const item of itemsOf(ch)) open(item, false);
    for (const b of $("tabs").children) if (Number(b.dataset.i) === i) b.setAttribute("aria-current", "step"); else b.removeAttribute("aria-current");
    if (on) {
      $("menu-name").textContent = tabName(ch); $("menu-count").textContent = `${i} of ${TABS.length}`;
      $("menu-marks").innerHTML = TABS.map((c, j) => `<button type="button" data-i="${j + 1}" aria-label="${esc(tabName(c))}"${j + 1 === i ? ' aria-current="step"' : ""}><i${j < i ? ' class="on"' : ""}></i></button>`).join("");
      $("chapter-prev").disabled = i === 1; $("chapter-next").disabled = i === CHAPTERS.length - 1;
    } else state.rp = RP.default;
    document.body.dataset.chapter = ch.dataset.chapter;
    const items = itemsOf(ch);
    pick(o.last ? items[items.length - 1] : items[0], { chapter: true, jump: o.jump });
    if (!o.quiet) history.replaceState(null, "", on ? `#${ch.dataset.chapter}` : location.pathname + location.search);
    themeLinks();
    // back on the cover the keyboard lands on See the maps; not when the page opens, where the focus ring would be a frame
    if (on) fold(); else if (!o.jump) $("start").focus({ preventScroll: true });
  }
  const step = (by) => {
    const items = itemsOf(CHAPTERS[state.chapter]), k = items.indexOf(state.item) + by;
    if (items[k]) return pick(items[k]);
    if (by > 0) return state.chapter === CHAPTERS.length - 1 ? go(1) : go(state.chapter + 1);
    return go(state.chapter - 1, { last: state.chapter > 1 });
  };
  const fromHash = () => Math.max(0, CHAPTERS.findIndex((ch) => ch.dataset.chapter === location.hash.slice(1)));
  $("start").onclick = () => { go(1); $("steps").focus({ preventScroll: true }); };
  $("home").onclick = () => go(0);
  // the round arrows at the foot of the map step the same way as Back and Next
  $("turn-prev").onclick = () => step(-1);
  $("turn-next").onclick = () => step(1);
  $("prev").onclick = () => step(-1);
  $("next").onclick = () => step(1);
  addEventListener("hashchange", () => go(fromHash(), { quiet: true }));
  addEventListener("keydown", (e) => {
    if (e.altKey || e.ctrlKey || e.metaKey || e.target.closest("input, textarea, select")) return;
    if (DECK && e.key === " " && !e.target.closest("button, a, summary, [tabindex='0']")) { e.preventDefault(); play.toggle(); }
    else if (e.key === "ArrowRight" || e.key === "PageDown") { e.preventDefault(); go(state.chapter + 1); }
    else if (e.key === "ArrowLeft" || e.key === "PageUp") { e.preventDefault(); go(state.chapter - 1); }
    else if (started() && (e.key === "ArrowDown" || e.key === "ArrowUp")) {
      // up and down step through the chapter's steps
      const items = itemsOf(CHAPTERS[state.chapter]), k = items.indexOf(state.item) + (e.key === "ArrowDown" ? 1 : -1);
      if (items[k]) { e.preventDefault(); pick(items[k]); }
    }
  });
  // a sideways swipe on the panel steps a chapter
  {
    let t0 = null;
    $("panel").addEventListener("touchstart", (e) => { t0 = e.touches.length === 1 ? { x: e.touches[0].clientX, y: e.touches[0].clientY } : null; }, { passive: true });
    $("panel").addEventListener("touchend", (e) => {
      if (!t0) return;
      const dx = e.changedTouches[0].clientX - t0.x, dy = e.changedTouches[0].clientY - t0.y; t0 = null;
      if (Math.abs(dx) > 60 && Math.abs(dx) > 2 * Math.abs(dy)) go(Math.max(1, state.chapter + (dx < 0 ? 1 : -1)));
    }, { passive: true });
  }

  go(fromHash(), { quiet: true, jump: true });
  const ok = await makeMap();
  if (!ok) $("stage-msg").textContent = "The map could not be loaded: the map library or the background map did not answer. The story's text and figures work without it.";
  paint(); moveTo(state.place);
  // the cover clears once, over a finished map; then its maps take turns, until the reader starts. When all is drawn, or
  // after --cover-wait at most while the relief still comes in
  let revealed = false;
  if (ok) setTimeout(() => map.fire("idle"), num("--cover-wait"));
  if (ok) map.on("idle", () => {
    if (revealed) return;
    revealed = true;
    document.body.dataset.map = "1";
    play.sync();
    for (const id of Object.keys(OPACITY)) if (map.getLayer(id) && map.getLayoutProperty(id, "visibility") === "none") map.setPaintProperty(id, `${KIND[id]}-opacity`, 0);
    // the maps of the cover in their order, then the rest
    want(COVER.flatMap((k) => SHOW[k]()).concat(Object.keys(OPACITY)), false);
    // the cover moves on once the next map's pictures are there; with reduced motion it holds its first map
    setInterval(() => {
      if (started() || document.hidden || coverHeld || reduced.matches) return;
      const next = (coverAt + 1) % COVER.length, need = rastersOf(SHOW[COVER[next]]());
      if (need.length) return want(need);
      coverAt = next; paint();
    }, num("--cover-hold"));
  });
  reduced.addEventListener?.("change", () => { coverAt = 0; paint(); });
  addEventListener("resize", () => { fitSheet(); if (started()) fold(); if (!ok) return; map.resize(); map.getSource("town-names")?.setData(towns()); paint(); if (!userMoved) moveTo(state.place); else floor(); });
  fitSheet();

  // the colours the map draws now: of the raster layers shown (read from their painted images) and of the vector layers;
  // the smoke test holds the key's swatches against them
  async function drawnColours() {
    const out = new Set(), hex = (c) => { const e = document.createElement("i"); e.style.color = c; document.body.append(e); const v = getComputedStyle(e).color; e.remove(); return v; };
    for (const id of state.visible) {
      if (!map || !map.getLayer(id)) continue;
      if (KIND[id] === "raster" && fileOf(id)) {
        const img = await picture(await repaint(...fileOf(id)));
        const c = document.createElement("canvas"); c.width = img.width; c.height = img.height; const g = c.getContext("2d"); g.drawImage(img, 0, 0);
        const d = g.getImageData(0, 0, c.width, c.height).data;
        for (let i = 0; i < d.length; i += 4) if (d[i + 3] > 200) out.add(`rgb(${d[i]}, ${d[i + 1]}, ${d[i + 2]})`);
      } else if (id === "sea-country-dots") { const ks = new Set(SEA.dots.features.map((f) => f.properties.k));
        for (const c of C.legend.classes) if (ks.has(c.index)) out.add(hex(css(c.token))); }
      else if (id === "crop-cells") out.add(hex(css(CROP.colour)));
      else if (id === "provinces-fill") for (const t of PV.tokens) out.add(hex(css(t)));
      else if (id === "future-loss-fill") for (const r of F.loss.provinces) out.add(hex(css(F.loss.classes[r.class].token)));
      else if (id === "future-sea-cells") { const ks = new Set(F.sea.cells_geojson.features.map((f) => f.properties.k1)); for (const c of F.sea.classes) if (ks.has(c.index)) out.add(hex(css(c.token))); }
      else if (id === "decade-depth") for (const c of F.chokwe.classes) out.add(hex(css(c.token)));
      else if (id === "decade-joins") { out.add(hex(css("--c1"))); for (let k = 1; k <= state.fk; k++) out.add(hex(css(joinToken(k)))); }
      else if (id.startsWith("future-cells-")) { const k = "k1", ks = new Set(F.chokwe.cells_geojson.features.map((f) => f.properties[k]));
        for (const c of F.chokwe.classes) if (ks.has(c.index)) out.add(hex(css(c.token))); }
    }
    return [...out];
  }

  window.__mozambiqueStory = { state, go, pick, open, step, chapters: CHAPTERS, items: ITEMS, play,
    setRp: (rp) => { state.rp = rp; bars(); paint(); }, meta: M, layers: L, map: () => map, places: PLACES, managed: () => Object.keys(OPACITY),
    fadeMs: num("--fade"), flyMs: num("--fly"), theme: THEME, shownFile: (id) => shownFile[id], drawnColours,
    decades: D ? { ready: () => decadeReady, set: (rp, k) => { state.frp = rp; state.fk = k; decadeShow(); paint(); } } : null,
    cover: (k) => { if (k != null) { coverHeld = true; coverAt = k % COVER.length; paint(); } return COVER.slice(); },
    // the report's figures: the map alone, framed with even margins
    capture: (on) => { document.body.classList.toggle("capture", on); if (map) { map.resize(); moveTo(state.place); } } };
  document.body.dataset.ready = "1";
})();
