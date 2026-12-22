// Sandy Tayts's design on the Texas, Brooklyn and NYC pages (./place.css): Title Case for every h1, h2 and h3
// (AP style: short words stay lower case unless first or last), also for headings the page writes later.
// The same rule as the Mozambique story (../../mozambique/design.js, titleCase). No number is changed.
"use strict";
(function () {
  const SMALL = new Set("a an the and but or nor for so yet as at by in of off on per to up via vs".split(" "));
  function titleCase(root) {
    const nodes = []; const w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT); while (w.nextNode()) nodes.push(w.currentNode);
    const words = nodes.flatMap((n) => [...n.textContent.matchAll(/[A-Za-zÀ-ÿ][\wÀ-ÿ'’-]*/g)].map((m) => ({ n, m })));
    const out = new Map(nodes.map((n) => [n, n.textContent]));
    const lead = (n, i) => nodes.slice(0, nodes.indexOf(n)).map((x) => x.textContent).join("") + n.textContent.slice(0, i);
    const tail = (n, i) => n.textContent.slice(i) + nodes.slice(nodes.indexOf(n) + 1).map((x) => x.textContent).join("");
    for (const { n, m } of words) {
      const word = m[0], first = !/[A-Za-zÀ-ÿ]/.test(lead(n, m.index)), // "1 · The storm": the first word after a number is first last = !/[\wÀ-ÿ]/.test(tail(n, m.index + word.length));
      const after = n.textContent.slice(0, m.index).trimEnd().endsWith(":");
      // numbers, units and words with capitals inside (NOAA, iPhone, U-Net) stay as they are
      if (/\d/.test(word) || /^(km|ha|m|mm|cm|ft|kV|kW|MW|yr)$/.test(word) || /[A-Z]/.test(word.slice(1))) continue;
      const lower = SMALL.has(word.toLowerCase()) && !first && !last && !after;
      const to = lower ? word.toLowerCase() : word.charAt(0).toUpperCase() + word.slice(1);
      if (to !== word) { const s = out.get(n); out.set(n, s.slice(0, m.index) + to + s.slice(m.index + word.length)); }
    }
    for (const [n, s] of out) if (n.textContent !== s) n.textContent = s;
  }
  const HEADS = "main h1, main h2, main h3, h1, h2, h3";
  const run = (root) => { for (const h of root.querySelectorAll(HEADS)) if (!h.closest(".site-header, svg")) titleCase(h); };
  run(document);
  let queued = false;
  new MutationObserver(() => { if (queued) return; queued = true; requestAnimationFrame(() => { queued = false; run(document); }); })
    .observe(document.body, { childList: true, subtree: true, characterData: true });
  window.PlaceDesign = { titleCase };
})();
