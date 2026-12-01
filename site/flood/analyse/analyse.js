// Brooklyn flood, Analyse page (design step 2). Reads ../data/analyse/area.json and buildings.json, written by
// `python -m flood_lab.page_analyse`; types no number. Two calculations happen here, both stated on the page:
// a loss scales with the value the reader enters (loss = damage ratio x value), and a break-even cost is the avoided
// annual loss times the annuity factor (1 - (1 + r)^-n) / r, as in flood_lab.risk.benefit_cost.
"use strict";
(async () => {
  const $ = (id) => document.getElementById(id);
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
  const money = (v) => v == null || !isFinite(v) ? "–" : v >= 1e9 ? `$${(v / 1e9).toFixed(2)} B` : v >= 1e6 ? `$${(v / 1e6).toFixed(v >= 1e7 ? 1 : 2)} M`
    : v >= 1e3 ? `$${(v / 1e3).toFixed(v >= 1e5 ? 0 : 1)}k` : `$${Math.round(v)}`;
  const annuity = (r, n) => (r === 0 ? n : (1 - Math.pow(1 + r, -n)) / r);
  const css = (name) => getComputedStyle(document.documentElement).getPropertyValue(name).trim();

  let A, B;
  try {
    [A, B] = await Promise.all(["area.json", "buildings.json"].map((f) => fetch(`../data/analyse/${f}`).then((r) => { if (!r.ok) throw new Error(f); return r.json(); })));
  } catch (e) {
    document.body.dataset.error = "data";
    $("detail").innerHTML = `<div class="sec"><p class="sub">The page's data did not load (${esc(e.message)}). Run <code>python -m flood_lab.page_analyse</code>.</p></div>`;
    return;
  }
  if (!A.draft) { $("draft-badge").hidden = true; $("draft-note").hidden = true; }

  const cols = B.columns;
  const buildings = B.rows.map((r) => { const o = { kind: "b" }; cols.forEach((k, i) => (o[k] = r[i])); return o; });
  const subs = A.substations.map((s) => ({ ...s, kind: "s", role: s.kind, value: s.value_mid }));
  const all = [...subs, ...buildings];
  const famName = Object.fromEntries(A.families.map((f) => [f.id, f.name]));
  const measureLabel = Object.fromEntries(A.measures.map((m) => [m.id, m.label]));
  const occName = (o) => A.occupancy[o] || o || "Building";
  const group = (a) => (a.kind === "s" ? "SUB" : ["RES", "COM", "IND"].includes((a.occ || "").slice(0, 3)) ? a.occ.slice(0, 3) : "OTHER");
  const GROUPS = [["all", "All"], ["RES", "Homes"], ["COM", "Commercial"], ["IND", "Industrial"], ["OTHER", "Public"], ["SUB", "Substations"]];

  const state = { filter: "all", fam: A.family_default, sel: subs.find((s) => s.id === A.reference.site) || subs[0],
    rate: Math.round(A.rates[0] * 1e4) / 100, life: null, measure: null, share: 100 }; // 0.07 -> 7, not 7.000000000000001
  const values = new Map(); // value entered by the reader, by asset id

  const valueOf = (a) => values.get(a.id) ?? a.value;
  const scale = (a) => valueOf(a) / a.value;
  const eal = (a) => (a.kind === "s" ? a.families[state.fam].eal : a.eal) * scale(a);
  const loss100 = (a) => (a.kind === "s" ? a.families[state.fam].loss_rp["100"] : a.l100) * scale(a);
  const depths = (a) => (a.kind === "s" ? ["10", "100", "500"].map((t) => a.depth_rp[t]) : [a.d10, a.d100, a.d500]);
  const labMeasures = (a) => (a.kind === "s" && a.families[state.fam].measures ? a.families[state.fam].measures : null);
  function decision(a) {
    const lab = labMeasures(a);
    const m = lab && state.measure && lab[state.measure];
    const avoided = m ? m.avoided_eal_per_value * valueOf(a) : (eal(a) * state.share) / 100;
    const life = state.life ?? (m ? m.life_y : A.lives.FM1.main);
    return { avoided, life, rate: state.rate, breakEven: avoided * annuity(state.rate / 100, life), lab: !!m };
  }

  // ---------- band ----------
  function kpis() {
    const t = A.totals;
    $("lede").textContent = `Brooklyn waterfront, ${A.area_km2.toFixed(1)} km²: ${t.buildings_in_sums.toLocaleString("en-US")} buildings and ${subs.length} substations, 1,000 synthetic years of rain on a 5 m flood model. Pick an asset on the map or in the list, enter what you know about it, and read the break-even cost of a measure.`;
    $("kpis").innerHTML = [
      [money(t.eal[state.fam]), "expected loss a year, whole area"],
      [money(t.loss_100[state.fam]), "area loss in a 1-in-100-year rain"],
      [t.buildings_with_loss_over_1_usd.toLocaleString("en-US"), "buildings with a modelled loss over $1 a year"],
    ].map(([v, l]) => `<div class="kpi"><div class="v">${v}</div><div class="l">${l}</div></div>`).join("");
  }

  // ---------- list ----------
  function filters() {
    $("filter").innerHTML = GROUPS.map(([k, l]) => `<button type="button" aria-pressed="${state.filter === k}" data-k="${k}">${l}</button>`).join("");
    $("filter").querySelectorAll("button").forEach((b) => (b.onclick = () => { state.filter = b.dataset.k; filters(); rank(); draw(); }));
  }
  const visible = (a) => state.filter === "all" || group(a) === state.filter;
  function rank() {
    const list = all.filter(visible).sort((a, b) => eal(b) - eal(a)).slice(0, 15);
    $("rank").innerHTML = list.map((a, i) => `<li><button type="button" data-id="${esc(a.id)}" aria-selected="${state.sel === a}">
      <span class="rk">${i + 1}</span>
      <span class="nm">${a.kind === "s" ? `${esc(a.name)} substation` : esc(occName(a.occ))}<small>${a.kind === "s" ? `${a.kv} kV ${esc(a.role)}` : [a.storeys ? `${a.storeys} storeys` : null, a.basement === "Y" ? "basement" : null, a.id].filter(Boolean).map(esc).join(" · ")}</small></span>
      <span class="am">${money(eal(a))}</span></button></li>`).join("");
    $("rank").querySelectorAll("button").forEach((b) => (b.onclick = () => select(all.find((a) => a.id === b.dataset.id))));
  }

  // ---------- map ----------
  const cv = $("map"), ctx = cv.getContext("2d");
  const ring = A.outline.flat ? A.outline : [A.outline];
  const kx = Math.cos((ring[0][0][1] * Math.PI) / 180);
  let W = 0, H = 0, dpr = 1, moved = false;
  const view = { cx: 0, cy: 0, k: 1 };
  const px = (lon, lat) => [W / 2 + (lon * kx - view.cx) * view.k, H / 2 - (lat - view.cy) * view.k];
  function fit() {
    const pts = ring.flat(), xs = pts.map((p) => p[0] * kx), ys = pts.map((p) => p[1]);
    const [x0, x1, y0, y1] = [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)];
    view.cx = (x0 + x1) / 2; view.cy = (y0 + y1) / 2; view.k = 0.92 * Math.min(W / (x1 - x0), H / (y1 - y0));
  }
  function resize() {
    const r = cv.getBoundingClientRect(); dpr = window.devicePixelRatio || 1;
    W = r.width; H = r.height; cv.width = W * dpr; cv.height = H * dpr;
    if (!moved) fit();
    draw();
  }
  const cls = (v) => (v < 1 ? 0 : v < 1e3 ? 1 : v < 1e4 ? 2 : v < 1e5 ? 3 : 4);
  const CLASS_TOKENS = ["--rule-2", "--c0", "--c1", "--c3", "--c4"];
  const CLASS_LABELS = ["under $1", "$1 – $1k", "$1k – $10k", "$10k – $100k", "over $100k"];
  function draw() {
    if (!W) return;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0); ctx.clearRect(0, 0, W, H);
    ctx.fillStyle = css("--surface"); ctx.strokeStyle = css("--rule-2"); ctx.lineWidth = 1.2;
    for (const rg of ring) { ctx.beginPath(); rg.forEach((p, i) => { const [x, y] = px(p[0], p[1]); i ? ctx.lineTo(x, y) : ctx.moveTo(x, y); }); ctx.closePath(); ctx.fill(); ctx.stroke(); }
    const colours = CLASS_TOKENS.map(css), r = Math.max(1.3, Math.min(4, view.k / 9000));
    for (let c = 0; c <= 4; c++) {
      ctx.fillStyle = colours[c];
      for (const a of buildings) {
        if (!visible(a) || cls(eal(a)) !== c) continue;
        const [x, y] = px(a.lon, a.lat); if (x < -5 || y < -5 || x > W + 5 || y > H + 5) continue;
        ctx.beginPath(); ctx.arc(x, y, c ? r : r * 0.8, 0, 6.283); ctx.fill();
      }
    }
    // substations: squares; Farragut labelled on its own, the three close together stacked with leader lines
    ctx.font = `600 12px ${css("--font-ui")}`; ctx.textBaseline = "middle";
    const label = (t, x, y, align) => { ctx.textAlign = align; ctx.lineWidth = 4; ctx.strokeStyle = css("--surface"); ctx.strokeText(t, x, y); ctx.fillStyle = css("--ink"); ctx.fillText(t, x, y); };
    const pts = subs.map((s) => ({ s, p: px(s.lon, s.lat) }));
    for (const { p } of pts) { ctx.fillStyle = css("--ink"); ctx.strokeStyle = css("--surface"); ctx.lineWidth = 2; ctx.beginPath(); ctx.rect(p[0] - 6, p[1] - 6, 12, 12); ctx.fill(); ctx.stroke(); }
    const lone = pts.reduce((a, b) => (b.p[0] < a.p[0] ? b : a));
    const group3 = pts.filter((o) => o !== lone).sort((a, b) => a.p[1] - b.p[1]);
    const lx = Math.max(...group3.map((o) => o.p[0])) + 34, my = group3.reduce((t, o) => t + o.p[1], 0) / group3.length;
    group3.forEach((o, i) => {
      const ly = my + (i - (group3.length - 1) / 2) * 18;
      ctx.strokeStyle = css("--ink-2"); ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(o.p[0] + 7, o.p[1]); ctx.lineTo(lx - 4, ly); ctx.stroke();
      label(o.s.name, lx, ly, "left");
    });
    const tw = ctx.measureText(lone.s.name).width;
    lone.p[0] - 10 - tw < 6 ? label(lone.s.name, lone.p[0] - 6, lone.p[1] - 16, "left") : label(lone.s.name, lone.p[0] - 10, lone.p[1] - 12, "right");
    if (state.sel) { const [x, y] = px(state.sel.lon, state.sel.lat); ctx.strokeStyle = css("--accent"); ctx.lineWidth = 2.5; ctx.beginPath(); ctx.arc(x, y, 11, 0, 6.283); ctx.stroke(); }
  }
  function nearest(mx, my) {
    let best = null, bd = 14 * 14;
    for (const a of all) { if (!visible(a)) continue; const [x, y] = px(a.lon, a.lat); const d = (x - mx) ** 2 + (y - my) ** 2; if (d < bd) { bd = d; best = a; } }
    return best;
  }
  function zoomAt(f, mx = W / 2, my = H / 2) {
    moved = true;
    const wx = view.cx + (mx - W / 2) / view.k, wy = view.cy - (my - H / 2) / view.k;
    view.k *= f; view.cx = wx - (mx - W / 2) / view.k; view.cy = wy + (my - H / 2) / view.k; draw();
  }
  let drag = null;
  cv.addEventListener("pointerdown", (e) => { drag = { x: e.clientX, y: e.clientY, cx: view.cx, cy: view.cy, moved: false }; cv.setPointerCapture(e.pointerId); });
  cv.addEventListener("pointermove", (e) => {
    const r = cv.getBoundingClientRect();
    if (drag) {
      const dx = e.clientX - drag.x, dy = e.clientY - drag.y;
      if (Math.abs(dx) + Math.abs(dy) > 3) { drag.moved = moved = true; cv.classList.add("drag"); }
      view.cx = drag.cx - dx / view.k; view.cy = drag.cy + dy / view.k; draw(); return;
    }
    const a = nearest(e.clientX - r.left, e.clientY - r.top), tip = $("tip");
    if (!a) { tip.hidden = true; return; }
    const [x, y] = px(a.lon, a.lat);
    tip.hidden = false; tip.style.left = `${x}px`; tip.style.top = `${y}px`;
    tip.textContent = `${a.kind === "s" ? `${a.name} substation` : occName(a.occ)} · ${money(eal(a))} a year`;
  });
  cv.addEventListener("pointerup", (e) => {
    const r = cv.getBoundingClientRect();
    if (drag && !drag.moved) { const a = nearest(e.clientX - r.left, e.clientY - r.top); if (a) select(a); }
    drag = null; cv.classList.remove("drag");
  });
  cv.addEventListener("pointerleave", () => ($("tip").hidden = true));
  cv.addEventListener("wheel", (e) => { e.preventDefault(); zoomAt(e.deltaY < 0 ? 1.25 : 0.8, e.offsetX, e.offsetY); }, { passive: false });
  $("zin").onclick = () => zoomAt(1.5); $("zout").onclick = () => zoomAt(1 / 1.5);
  $("legend").innerHTML = "<b>Expected loss a year</b>" + CLASS_LABELS.map((l, i) => `<div class="row"><span class="dot" style="background:var(${CLASS_TOKENS[i]})"></span>${l}</div>`).join("")
    + `<div class="row"><span class="sq"></span>Substation</div>`;

  // ---------- asset ----------
  function depthSvg(a) {
    const d = depths(a).map((v) => v || 0), floor = a.kind === "s" ? null : a.ffh_m;
    // labels of the ground and the first floor sit left of the bars, so a bar never covers them
    const max = Math.max(0.6, ...d, floor || 0) * 1.15, w = 340, h = 124, y = (v) => h - 22 - (v / max) * (h - 36), xs = [160, 232, 304];
    let s = `<svg viewBox="0 0 ${w} ${h}" role="img" aria-label="Flood depth at the wall in a 1-in-10, 1-in-100 and 1-in-500-year rain">`;
    s += `<line x1="4" x2="${w - 4}" y1="${y(0)}" y2="${y(0)}" stroke="var(--rule-2)"/><text x="4" y="${y(0) + 14}">ground</text>`;
    if (floor != null) s += `<line x1="4" x2="${w - 4}" y1="${y(floor)}" y2="${y(floor)}" stroke="var(--warn)" stroke-dasharray="4 3"/><text x="4" y="${y(floor) - 5}" style="fill:var(--warn)">first floor ${floor.toFixed(2)} m</text>`;
    ["1 in 10", "1 in 100", "1 in 500"].forEach((l, i) => {
      s += `<rect x="${xs[i] - 20}" y="${y(d[i])}" width="40" height="${Math.max(0, y(0) - y(d[i]))}" fill="var(${["--c1", "--c3", "--c4"][i]})" rx="2"/>`;
      s += `<text x="${xs[i]}" y="${y(d[i]) - 5}" text-anchor="middle" style="fill:var(--ink)">${d[i].toFixed(2)} m</text><text x="${xs[i]}" y="${h - 4}" text-anchor="middle">${l} yr</text>`;
    });
    return s + "</svg>";
  }
  const valueNote = (a) => (a.kind === "s"
    ? `<span class="tag" title="Placeholder: a range from published substation costs, until the owner's figure replaces it">[P]</span> placeholder, the middle of a range from published substation costs`
    : a.value_tag === "S" ? "from the National Structure Inventory"
    : `<span class="tag" title="Inferred: floor area times a Hazus cost per square foot">[I]</span> estimated from floor area and Hazus cost`);

  function detail() {
    const a = state.sel, el = $("detail");
    if (!a) { el.innerHTML = `<div class="sec"><p class="lab">No asset selected</p><p class="sub">Pick a building or a substation on the map or in the list.</p></div>`; return; }
    const isS = a.kind === "s", lab = labMeasures(a);
    if (state.measure && !(lab && lab[state.measure])) state.measure = null;
    const d = decision(a);
    el.innerHTML = `
    <div class="sec">
      <p class="lab">${isS ? `Substation · ${a.kv} kV ${esc(a.role)}` : `Building · ${esc(a.id)}`}</p>
      <h2>${isS ? esc(a.name) : esc(occName(a.occ))}</h2>
      <p class="sub">${isS ? "Value and curve family are placeholders until the owner's figures replace them." : [a.storeys ? `${a.storeys} storeys` : null, a.basement === "Y" ? "has a basement" : a.basement === "N" ? "no basement" : null].filter(Boolean).join(" · ")}</p>
    </div>
    <div class="sec">
      <div class="big">
        <div><div class="v acc" id="out-eal">${money(eal(a))}</div><div class="l">expected loss a year</div></div>
        <div><div class="v" id="out-l100">${money(loss100(a))}</div><div class="l">loss in a 1-in-100-year rain</div></div>
      </div>
      <a class="how" href="../#loss-curves">How these are computed ↗</a>
    </div>
    <div class="sec depth">
      <p class="lab">Flood depth at the wall</p>
      ${depthSvg(a)}
      <a class="how" href="../#checks">How the flood model was checked ↗</a>
    </div>
    <div class="sec">
      <p class="lab">Your inputs</p>
      <div class="field"><label for="in-value">Replacement value, $</label><input id="in-value" inputmode="numeric" value="${Math.round(valueOf(a)).toLocaleString("en-US")}">
        <span class="note">Default ${money(a.value)}, ${valueNote(a)}</span></div>
      ${isS ? `<div class="field"><label for="in-fam">Damage curve family</label><select id="in-fam">${A.families.map((f) => `<option value="${f.id}"${f.id === state.fam ? " selected" : ""}>${esc(f.name)}: ${money(a.families[f.id].eal * scale(a))} a year</option>`).join("")}</select></div>` : ""}
      <div class="field"><label for="in-measure">Measure</label><select id="in-measure">
        ${lab ? Object.keys(lab).map((id) => `<option value="${id}"${state.measure === id ? " selected" : ""}>${esc(measureLabel[id])}: modelled, removes ${money(lab[id].avoided_eal_per_value * valueOf(a))} a year</option>`).join("") : ""}
        <option value=""${state.measure ? "" : " selected"}>Your own measure: enter the share of loss it removes</option></select></div>
      ${d.lab ? "" : `<div class="field"><label for="in-share">Share of loss the measure removes, %</label><input id="in-share" type="number" min="0" max="100" value="${state.share}"></div>`}
      <div class="field"><label for="in-rate">Discount rate, %</label><input id="in-rate" type="number" step="0.1" min="0" max="20" value="${state.rate}">
        <span class="note">${A.rates.map((r) => esc(A.rate_labels[String(r)])).join("; ")}</span></div>
      <div class="field"><label for="in-life">Measure life, years</label><input id="in-life" type="number" min="1" max="100" value="${d.life}"></div>
    </div>
    <div class="sec">
      <div class="callout"><b id="out-breakeven">${money(d.breakEven)}</b>${d.lab ? `Raising or walling as modelled removes ${money(d.avoided)} of loss a year.` : `A measure that removes ${state.share}% of this loss removes ${money(d.avoided)} a year.`} It pays for itself if it costs less than this, at ${state.rate}% over ${d.life} years.</div>
      <a class="how" href="../#breakeven">How break-even is worked out ↗</a>
    </div>
    <div class="foot">Rain only; sea and storm tide are not in these figures. Loss scales with the value you enter. Screening grade: 150 flood-model runs, and 850 more years filled by an emulator trained on them.</div>`;
    const num = (s) => Number(String(s).replace(/[^0-9.]/g, ""));
    $("in-value").onchange = (e) => { const v = num(e.target.value); v > 0 ? values.set(a.id, v) : values.delete(a.id); refresh(); };
    if (isS) $("in-fam").onchange = (e) => { state.fam = e.target.value; refresh(); };
    $("in-measure").onchange = (e) => { state.measure = e.target.value || null; state.life = null; detail(); };
    if ($("in-share")) $("in-share").onchange = (e) => { state.share = Math.max(0, Math.min(100, num(e.target.value))); detail(); };
    $("in-rate").onchange = (e) => { state.rate = Math.max(0, Math.min(20, num(e.target.value))); detail(); };
    $("in-life").onchange = (e) => { state.life = Math.max(1, Math.min(100, num(e.target.value))); detail(); };
  }

  function select(a) { state.sel = a; state.life = null; refresh(); }
  function refresh() { kpis(); rank(); detail(); draw(); }

  // the loss page's question opens selected: the lead substation with its modelled 0.9 m raise
  state.measure = A.reference.measure;
  filters();
  new ResizeObserver(resize).observe(cv);
  refresh();
  // for tools/smoke-analyse.mjs
  window.__analyse = { A, select: (id) => select(all.find((a) => a.id === id)), decision: () => decision(state.sel), state, values };
  document.body.dataset.ready = "1";
})();
