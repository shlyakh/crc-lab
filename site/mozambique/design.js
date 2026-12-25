// Mozambique river flood: the parts of Sandy Tayts's design (https://sandy.tayts.com; design/mozambique-story/) that the
// Story (story/story.js) and the Explorer (mozambique.js) share. A classic script, loaded before the page's own; it sets
// the design at once and leaves one global, MozDesign. No number of the study is in it.
//
//   MozDesign.theme              "classic" or "crazy": ?theme=classic|crazy picks one and is remembered (localStorage
//                                "moz-theme", shared by both pages); without either, Crazy map. Sets body.crazy and
//                                body[data-theme]. The map reads its colours once, so the switch loads the page again.
//   MozDesign.themeLinks()       points the switch in the header (.themes .theme) at ?theme=<which> plus the address's
//                                #part, so the view is kept; call it again whenever the page rewrites its #part
//   MozDesign.painter()          the repainting of the map images: they carry the colours of ../shared/tokens.css (on
//                                :root), made for a white page; the pages draw them in the design's (design.css, on
//                                body). { PAINT, PALE, repaint(url, colours), picture(url), rgb(hex) }
//   MozDesign.titleCase(el)      Title Case for a heading, in place (AP style)
//   MozDesign.countryRings(geo)  the country's outline from its provinces (provinces.geojson, kind "outline")
//   MozDesign.addRelief(map, before, css)   the land's relief (Mapzen Terrain Tiles): colour by height and hillshade
"use strict";
(function (global) {
  const css = (name) => getComputedStyle(document.body).getPropertyValue(name).trim();
  const rootCss = (name) => getComputedStyle(document.documentElement).getPropertyValue(name).trim();

  // ---------- two design systems: ?theme= picks one, the choice is remembered ----------
  const THEMES = ["classic", "crazy"], DEFAULT = "crazy"; // the Crazy map unless the reader chose the other (owner, 24 Dec 2026)
  const asked = new URLSearchParams(location.search).get("theme");
  let THEME = THEMES.includes(asked) ? asked : null;
  try { if (THEME) localStorage.setItem("moz-theme", THEME); else THEME = THEMES.includes(localStorage.getItem("moz-theme")) ? localStorage.getItem("moz-theme") : DEFAULT; } catch { THEME ||= DEFAULT; }
  document.body.classList.toggle("crazy", THEME === "crazy");
  document.body.dataset.theme = THEME;
  const themeLinks = () => { for (const a of document.querySelectorAll(".themes .theme")) { a.setAttribute("aria-current", String(a.dataset.theme === THEME)); a.href = `?theme=${a.dataset.theme}${location.hash}`; } };
  themeLinks();

  // ---------- the images, in the design's colours ----------
  // river depth and extent, people, cropland, the sea's depth, change between two climates, what the satellite saw, and permanent water (grey in the
  // files, --mute) in the colour of the sea. PALE: the coarse cells round a detailed box, in clean pale blues that recede
  const rgb = (hex) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));
  const PAINTED_TOKENS = [...[0, 1, 2, 3, 4].flatMap((i) => [`--people-${i}`, `--c${i}`]), ...[0, 1, 2, 3].map((i) => `--crop-${i}`), ...[1, 2, 3, 4, 5].map((i) => `--sea-${i}`),
    ...[1, 2, 3].map((i) => `--chg-less-${i}`), "--chg-same", ...[1, 2, 3, 4].map((i) => `--chg-more-${i}`), "--obs"];
  const picture = async (url) => { const img = new Image(); img.src = url; await img.decode(); return img; };
  function painter() {
    const PAINT = new Map([...PAINTED_TOKENS.map((t) => [t, t]), ["--mute", "--sea"]].map(([from, to]) => [rgb(rootCss(from)).join(), rgb(css(to))]));
    const PALE = new Map([...PAINT, ...[0, 1, 2, 3, 4].map((i) => [rgb(rootCss(`--c${i}`)).join(), rgb(css(`--pale-${i}`))])]);
    const painted = new Map(), kinds = new Map(); // a set of colours is told apart by which Map it is
    function repaint(url, colours = PAINT) {
      if (!kinds.has(colours)) kinds.set(colours, kinds.size);
      const key = `${url}|${kinds.get(colours)}`;
      if (!painted.has(key)) painted.set(key, paintOver(url, colours));
      return painted.get(key);
    }
    async function paintOver(url, colours) {
      const img = await picture(url);
      const c = document.createElement("canvas"); c.width = img.naturalWidth; c.height = img.naturalHeight;
      const g = c.getContext("2d"); g.drawImage(img, 0, 0);
      const d = g.getImageData(0, 0, c.width, c.height), p = d.data;
      for (let i = 0; i < p.length; i += 4) { if (!p[i + 3]) continue; const to = colours.get(`${p[i]},${p[i + 1]},${p[i + 2]}`); if (to) [p[i], p[i + 1], p[i + 2]] = to; else if (to === null) p[i + 3] = 0; } // a colour mapped to null is not drawn
      g.putImageData(d, 0, 0);
      return URL.createObjectURL(await new Promise((res) => c.toBlob(res)));
    }
    return { PAINT, PALE, repaint, picture, rgb };
  }

  // ---------- Title Case for the title and every heading (AP style: short words stay lower case unless first or last) ----------
  const SMALL = new Set("a an the and but or nor for so yet as at by in of off on per to up via vs".split(" "));
  const titleCase = (root) => {
    const nodes = []; const w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT); while (w.nextNode()) nodes.push(w.currentNode);
    const words = nodes.flatMap((n) => [...n.textContent.matchAll(/[A-Za-zÀ-ÿ][\wÀ-ÿ'’-]*/g)].map((m) => ({ n, m })));
    const out = new Map(nodes.map((n) => [n, n.textContent]));
    const lead = (n, i) => nodes.slice(0, nodes.indexOf(n)).map((x) => x.textContent).join("") + n.textContent.slice(0, i);
    // the last word is the one only punctuation follows: in "1.0 m in 2100" the number is last, so "in" stays small
    const tail = (n, i) => n.textContent.slice(i) + nodes.slice(nodes.indexOf(n) + 1).map((x) => x.textContent).join("");
    for (const { n, m } of words) {
      const word = m[0], first = !lead(n, m.index).trim(), last = !/[\wÀ-ÿ]/.test(tail(n, m.index + word.length));
      const after = n.textContent.slice(0, m.index).trimEnd().endsWith(":");
      if (/\d/.test(word) || /^(km|ha|m)$/.test(word) || /[A-Z]/.test(word.slice(1))) continue;
      const lower = SMALL.has(word.toLowerCase()) && !first && !last && !after;
      const to = lower ? word.toLowerCase() : word.charAt(0).toUpperCase() + word.slice(1);
      if (to !== word) { const s = out.get(n); out.set(n, s.slice(0, m.index) + to + s.slice(m.index + word.length)); }
    }
    for (const [n, s] of out) if (n.textContent !== s) n.textContent = s;
  };

  // ---------- the country's outline from its provinces: the sides two provinces share cancel out, the rest join into rings ----------
  function countryRings(geo) {
    const sides = new Map();
    for (const f of geo.features) {
      if (f.properties.kind !== "outline") continue;
      for (const r of (f.geometry.type === "Polygon" ? [f.geometry.coordinates] : f.geometry.coordinates).flat()) {
        for (let i = 1; i < r.length; i++) {
          const a = r[i - 1], b = r[i], back = `${b}|${a}`;
          if (sides.has(back)) sides.delete(back); else sides.set(`${a}|${b}`, [a, b]);
        }
      }
    }
    const from = new Map();
    for (const [a, b] of sides.values()) from.set(`${a}`, [...(from.get(`${a}`) || []), b]);
    const rings = [];
    for (const [start, nexts] of from) {
      while (nexts.length) {
        // a point passed twice closes a ring of its own, so no ring touches itself
        const path = [start];
        for (let at = start; from.get(at)?.length;) {
          at = `${from.get(at).pop()}`;
          const seen = path.indexOf(at);
          if (seen >= 0) { const r = path.splice(seen + 1); if (r.length > 1) rings.push([at, ...r, at].map((p) => p.split(",").map(Number))); if (!seen) break; } else path.push(at);
        }
      }
    }
    const area = (r) => r.reduce((s, [x, y], i) => { const [u, v] = r[(i + 1) % r.length]; return s + x * v - u * y; }, 0);
    const way = Math.sign(rings.map(area).reduce((m, a) => (Math.abs(a) > Math.abs(m) ? a : m), 0));
    return rings.filter((r) => Math.sign(area(r)) === way).sort((a, b) => Math.abs(area(b)) - Math.abs(area(a)));
  }

  // ---------- the land's own relief, so the flood plains show as what they are: the low ground ----------
  // Heights: Mapzen Terrain Tiles (AWS open data); like the basemap it is a background, no figure is read from it.
  // Adds the source "relief" and the layers "relief-height" and "relief-shade" under the layer `before`.
  function addRelief(map, before, c = css) {
    map.addSource("relief", { type: "raster-dem", tiles: ["https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png"], encoding: "terrarium", tileSize: 256, maxzoom: 12,
      bounds: [30, -27, 41.1, -10.3], attribution: '<a href="https://github.com/tilezen/joerd/blob/master/docs/attribution.md">Relief: Mapzen Terrain Tiles</a>' });
    map.addLayer({ id: "relief-height", type: "color-relief", source: "relief", paint: { "color-relief-color": ["interpolate", ["linear"], ["elevation"],
      0, c("--relief-0"), 150, c("--relief-1"), 600, c("--relief-2"), 1600, c("--relief-3")] } }, before);
    map.addLayer({ id: "relief-shade", type: "hillshade", source: "relief", paint: { "hillshade-exaggeration": 0.55, "hillshade-illumination-direction": 315,
      "hillshade-highlight-color": c("--relief-light"), "hillshade-shadow-color": c("--relief-shade"), "hillshade-accent-color": c("--relief-shade") } }, before);
  }

  global.MozDesign = { theme: THEME, themes: THEMES, themeLinks, painter, titleCase, countryRings, addRelief, css, rootCss };
})(window);
