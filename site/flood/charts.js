// Shared chart and format helpers of the flood pages (Demo 1 at site/flood/, Demo 2 at site/flood/triggers/).
// Plain SVG, no library, no build step. Moved out of flood.js so both pages draw charts the same way.
export const $ = (id) => document.getElementById(id);
export const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
export const NS = "http://www.w3.org/2000/svg";

export function usd(v) {
  if (v === null || v === undefined || !Number.isFinite(v)) return "–";
  const a = Math.abs(v);
  if (a >= 1e9) return `$${(v / 1e9).toFixed(2)} B`;
  if (a >= 1e6) return `$${(v / 1e6).toFixed(2)} M`;
  if (a >= 1e3) return `$${(v / 1e3).toFixed(1)}k`;
  return `$${v.toFixed(0)}`;
}
export const usdRange = (xs) => { const lo = Math.min(...xs), hi = Math.max(...xs); return lo === hi ? usd(lo) : `${usd(lo)} to ${usd(hi)}`; };
export const pct = (v, d = 1) => (v === null || v === undefined ? "–" : `${(100 * v).toFixed(d)}%`);
export const metres = (v, d = 2) => `${v.toFixed(d)} m`;
export const oneIn = (p) => (p > 0 ? `about 1 in ${p >= 0.5 ? (1 / p).toFixed(1) : Math.round(1 / p).toLocaleString("en-US")} years` : "never in the catalogue");
export const P = '<span class="tag">[P]</span>';


// ---------------------------------------------------------------------------------------- charts
export function el(tag, attrs = {}, parent) { const n = document.createElementNS(NS, tag); for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, v); if (parent) parent.appendChild(n); return n; }
export function scale(ax, r0, r1) {
  const log = ax.type === "log";
  const t = (v) => (log ? Math.log10(Math.max(v, ax.min)) : v);
  const a = t(ax.min), b = t(ax.max);
  const f = (v) => r0 + ((t(v) - a) / (b - a)) * (r1 - r0);
  f.inv = (px) => { const u = a + ((px - r0) / (r1 - r0)) * (b - a); return log ? 10 ** u : u; };
  return f;
}
export function ticks(ax) {
  if (ax.ticks) return ax.ticks;
  if (ax.type === "log") { const out = []; for (let e = Math.ceil(Math.log10(ax.min)); e <= Math.floor(Math.log10(ax.max)); e++) out.push(10 ** e); return out; }
  const span = ax.max - ax.min, raw = span / 5, mag = 10 ** Math.floor(Math.log10(raw)), step = [1, 2, 2.5, 5, 10].map((m) => m * mag).find((s) => span / s <= 6);
  const out = []; for (let v = Math.ceil(ax.min / step) * step; v <= ax.max + 1e-12; v += step) out.push(+v.toPrecision(12)); return out;
}
// Exceedance points [[x, p]] (P(X > x) for x_i <= x < x_{i+1}) to a step path in data space.
export function steps(points, xmax) {
  const out = [];
  points.forEach(([x, p], i) => { const next = i + 1 < points.length ? points[i + 1][0] : xmax; out.push([x, p], [next, p]); });
  return out;
}
export const pAt = (points, x) => { let p = 1; for (const [xi, pi] of points) { if (xi <= x) p = pi; else break; } return p; };

export function plot(host, o) {
  const W = o.w || 520, H = o.h || 260, m = { l: 58, r: 14, t: 10, b: 40, ...(o.m || {}) };
  host.querySelector("svg.chart")?.remove();
  const svg = el("svg", { class: "chart", viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": o.title || "" });
  host.insertBefore(svg, host.querySelector("figcaption") || null);
  const X = scale(o.x, m.l, W - m.r), Y = scale(o.y, H - m.b, m.t);
  const g = el("g", { class: "grid" }, svg), ax = el("g", { class: "axis" }, svg);
  for (const b of o.bands || []) {
    const x0 = X(Math.max(b.x0, o.x.min)), x1 = X(Math.min(b.x1, o.x.max));
    if (x1 > x0) el("rect", { x: x0, y: b.top ? m.t : H - m.b - (b.h || (H - m.b - m.t)), width: x1 - x0, height: b.h || H - m.b - m.t, fill: b.fill, opacity: b.opacity ?? 1, class: b.cls || "" }, svg);
  }
  for (const v of ticks(o.x)) { el("line", { x1: X(v), x2: X(v), y1: m.t, y2: H - m.b }, g); const t = el("text", { x: X(v), y: H - m.b + 14, "text-anchor": "middle" }, ax); t.textContent = o.x.fmt ? o.x.fmt(v) : v; }
  for (const v of ticks(o.y)) { el("line", { x1: m.l, x2: W - m.r, y1: Y(v), y2: Y(v) }, g); const t = el("text", { x: m.l - 6, y: Y(v) + 4, "text-anchor": "end" }, ax); t.textContent = o.y.fmt ? o.y.fmt(v) : v; }
  el("line", { x1: m.l, x2: W - m.r, y1: H - m.b, y2: H - m.b }, ax); el("line", { x1: m.l, x2: m.l, y1: m.t, y2: H - m.b }, ax);
  const xl = el("text", { x: (m.l + W - m.r) / 2, y: H - 6, "text-anchor": "middle" }, ax); xl.textContent = o.x.label;
  const yl = el("text", { x: 12, y: (m.t + H - m.b) / 2, "text-anchor": "middle", transform: `rotate(-90 12 ${(m.t + H - m.b) / 2})` }, ax); yl.textContent = o.y.label;
  const clipId = `c${Math.random().toString(36).slice(2)}`;
  el("rect", { x: m.l, y: m.t - 1, width: W - m.l - m.r, height: H - m.t - m.b + 2 }, el("clipPath", { id: clipId }, svg));
  const body = el("g", { "clip-path": `url(#${clipId})` }, svg);
  for (const h of o.hlines || []) { el("line", { x1: m.l, x2: W - m.r, y1: Y(h.y), y2: Y(h.y), stroke: h.color, "stroke-width": 1.2, "stroke-dasharray": h.dash || "" }, body); if (h.label) { const t = el("text", { x: m.l + 6, y: Y(h.y) - 5, "text-anchor": "start", class: "lbl" }, svg); t.textContent = h.label; } }
  for (const v of o.vlines || []) { el("line", { y1: m.t, y2: H - m.b, x1: X(v.x), x2: X(v.x), stroke: v.color, "stroke-width": 1, "stroke-dasharray": v.dash || "" }, body); }
  for (const s of o.lines || []) {
    const pts = s.pts.filter(([x, y]) => Number.isFinite(x) && Number.isFinite(y)).map(([x, y]) => [X(Math.min(Math.max(x, o.x.min), o.x.max)), Y(Math.min(Math.max(y, o.y.min), o.y.max))]);
    if (pts.length < 2) continue;
    el("path", { d: "M" + pts.map((p) => p.map((v) => v.toFixed(1)).join(",")).join("L"), fill: "none", stroke: s.color, "stroke-width": s.width || 2, "stroke-dasharray": s.dash || "", "stroke-linejoin": "round", "data-series": s.id || "" }, body);
    if (s.label) { const [lx, ly] = pts[s.labelAt === "start" ? 0 : pts.length - 1]; const t = el("text", { x: Math.min(lx + 4, W - m.r - 2), y: ly - 12, "text-anchor": s.labelAt === "start" ? "start" : "end", class: "lbl" }, svg); t.textContent = s.label; }
  }
  for (const d of o.dots || []) {
    if (!(d.x >= o.x.min && d.x <= o.x.max && d.y >= o.y.min && d.y <= o.y.max)) continue;
    const r = d.r || 5, common = { fill: d.color, stroke: "#fcfcfb", "stroke-width": 2, class: d.cls || "", ...(d.data || {}) };
    if (d.shape === "square") el("rect", { x: X(d.x) - r, y: Y(d.y) - r, width: 2 * r, height: 2 * r, ...common }, svg);
    else el("circle", { cx: X(d.x), cy: Y(d.y), r, ...common }, svg);
    if (d.label) { const t = el("text", { x: X(d.x) + (d.anchor === "end" ? -8 : 8), y: Y(d.y) + (d.dy ?? -8), "text-anchor": d.anchor || "start", class: "lbl" }, svg); t.textContent = d.label; }
  }
  if (o.hover) {
    const cross = el("line", { class: "crosshair", y1: m.t, y2: H - m.b, x1: 0, x2: 0, visibility: "hidden" }, svg);
    const hit = el("rect", { class: "hit", x: m.l, y: m.t, width: W - m.l - m.r, height: H - m.t - m.b }, svg);
    const tip = $("tip");
    hit.addEventListener("pointermove", (e) => {
      const r = svg.getBoundingClientRect(), px = ((e.clientX - r.left) / r.width) * W;
      cross.setAttribute("x1", px); cross.setAttribute("x2", px); cross.setAttribute("visibility", "visible");
      tip.innerHTML = o.hover(X.inv(px)); tip.hidden = false;
      tip.style.left = `${Math.min(e.clientX + 14, innerWidth - 290)}px`; tip.style.top = `${e.clientY + 14}px`;
    });
    hit.addEventListener("pointerleave", () => { tip.hidden = true; cross.setAttribute("visibility", "hidden"); });
  }
  return svg;
}
export function keyHtml(items) { return `<div class="key">${items.map((k) => `<span><i class="${k.dash ? "dash" : ""}${k.box ? " box" : ""}" style="${k.box ? `background:${k.color}` : `border-color:${k.color}`}"></i>${esc(k.label)}</span>`).join("")}</div>`; }
export const famColor = (f) => getComputedStyle(document.documentElement).getPropertyValue(`--fam-${f}`).trim();
export function setFigure(id, title, key, caption) {
  const f = $(id); f.querySelector("h3")?.remove(); f.querySelector(".key")?.remove();
  f.insertAdjacentHTML("afterbegin", `<h3>${title}</h3>${key ? keyHtml(key) : ""}`);
  f.querySelector("figcaption").innerHTML = caption;
}
