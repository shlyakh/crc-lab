// Flood page, coastal section (stage C7): reads data/coastal/section.json (python -m flood_lab.page_coastal,
// also run by python -m flood_lab.page) and lays it out. Every number arrives as text formatted in Python;
// this script formats nothing and computes nothing. It stands apart from flood.js so the rain sections
// above it are drawn exactly as before.
import { $, esc } from "./charts.js";

// A link such as "#coastal" names a section that is drawn after the page loads, so the browser
// finds nothing to scroll to. Read the anchor before anything rewrites the address, and scroll
// to it once both scripts have drawn (and again after the figures above it have taken their height).
const ANCHOR = /^[A-Za-z][\w-]*$/.test(location.hash.slice(1)) ? location.hash.slice(1) : "";
async function toAnchor() {
  if (!ANCHOR) return;
  for (let i = 0; i < 60 && !document.body.dataset.ready && !document.body.dataset.error; i++) await new Promise((r) => setTimeout(r, 100));
  const jump = () => document.getElementById(ANCHOR)?.scrollIntoView();
  jump(); setTimeout(jump, 400); setTimeout(jump, 1200);
}

const tagged = (t) => esc(t).replaceAll("[P]", '<span class="tag">[P]</span>');
const badge = (v) => `<span class="badge ${v === "pass" ? "pass" : v === "fail" ? "fail" : "none"}">${esc(v)}</span>`;

// a record's conditions: failed and not judged in full, passed folded with their count
function conds(C) {
  if (!C) return "";
  const list = (xs, cls) => xs.length ? `<ul class="cond ${cls}">${xs.map((x) => `<li>${esc(x)}</li>`).join("")}</ul>` : "";
  const passed = C.passed.length ? `<details class="cond"><summary>${C.passed.length} condition${C.passed.length === 1 ? "" : "s"} passed</summary>${list(C.passed, "cond-pass")}</details>` : "";
  return `${list(C.open, "cond-open")}${passed}`;
}

function table(T) {
  const head = `<thead><tr><th class="l" scope="col">Measure</th>${T.columns.map((c) => `<th class="l" scope="col">${esc(c)}</th>`).join("")}</tr></thead>`;
  const body = T.groups.map((g) => {
    const measures = g.measures.map((m) => `${esc(m.hazard)}: ${tagged(m.text)}`).join("; ");
    const top = `<tr class="site-row${g.headline ? " headline" : ""}" data-site="${esc(g.site)}" data-case="${esc(g.case)}"><th class="l" colspan="${T.columns.length + 1}" scope="rowgroup">${esc(g.name)}, ${esc(g.case_label)}${g.headline ? ' <span class="pill">headline</span>' : ""}<span class="measure">Raise: ${measures}</span></th></tr>`;
    const rows = g.rows.map((r) => `<tr data-key="${esc(r.key)}"><td class="l metric">${tagged(r.metric)}</td>${r.cells.map((c, i) => `<td class="l" data-col="${esc(T.columns[i])}">${esc(c.text)}</td>`).join("")}</tr>`).join("");
    return `<tbody>${top}${rows}</tbody>`;
  }).join("");
  return `<div class="scroll"><table class="data coastal-table" id="coastal-table">${head}${body}</table></div>`;
}

function stress(S) {
  return S.lines.map((L, i) => `<p class="caption stress-label"><b>${tagged(L.label)}</b></p>
    <div class="scroll"><table class="data coastal-stress" id="coastal-stress-${i}"><thead><tr><th class="l">Site</th>${S.columns.map((c) => `<th class="l">${tagged(c)}</th>`).join("")}</tr></thead>
    <tbody>${L.rows.map((r) => `<tr><td class="l">${esc(r.name)}, ${esc(r.case)}</td>${r.cells.map((c) => `<td class="l">${esc(c.text)}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`).join("");
}

function figures(F) {
  return F.map((f) => `<figure class="fig coastal-fig" id="coastal-fig-${esc(f.id)}" data-verdict="${esc(f.verdict)}">
    <h3>${esc(f.title)} ${badge(f.verdict)}</h3>
    <a href="${esc(f.src)}"><img src="${esc(f.src)}" alt="${esc(f.alt)}" loading="lazy"></a>
    <figcaption>${tagged(f.caption)} <a href="${esc(f.href)}">Gallery entry (${esc(f.stage)})</a>${conds(f.conditions)}</figcaption>
  </figure>`).join("");
}

function checks(C) {
  const rows = C.map((c) => `<tr data-stage="${esc(c.stage)}" data-verdict="${esc(c.verdict)}"><td class="l"><a href="${esc(c.href)}">${esc(c.stage)}</a></td><td class="l wrap">${esc(c.title)}</td><td class="l">${badge(c.verdict)}</td><td class="l wrap">${c.reason ? `<p class="reason">${esc(c.reason)}</p>` : ""}${conds(c.conditions)}</td></tr>`).join("");
  return `<div class="scroll"><table class="data coastal-checks" id="coastal-checks"><thead><tr><th class="l">Stage</th><th class="l">Record</th><th class="l">Verdict</th><th class="l">Conditions (why, when not a pass)</th></tr></thead><tbody>${rows}</tbody></table></div>`;
}

function sandy(S) {
  const items = S.items.map((i) => `<div class="sandy-item"><h4>${esc(i.label)}</h4><p>${tagged(i.text)}</p></div>`).join("");
  return `<div class="sandy-grid" id="coastal-sandy-items">${items}</div>
    <p class="caption inference" id="coastal-inference"><b>${esc(S.inference.label)}.</b> ${esc(S.inference.text)}</p>`;
}

async function main() {
  const host = $("coastal-body");
  if (!host) return;
  let D;
  try {
    D = await (await fetch("data/coastal/section.json", { cache: "no-store" })).json();
  } catch (e) {
    host.innerHTML = `<p class="empty">The coastal section's data is missing: run <code>python -m flood_lab.page</code>.</p>`;
    document.body.dataset.coastal = "error";
    return;
  }
  const T = D.table;
  host.innerHTML = `
    <div class="coastal-intro">${D.intro.map((p) => `<p>${esc(p)}</p>`).join("")}
      <p class="lead" id="coastal-answer">${esc(D.answer.text)}</p>
      <p class="caption">Water level to depth: ${esc(D.transfer_function)}. Losses at the ${tagged(T.value_level)} replacement value; curve families: ${T.families.map(esc).join("; ")}.</p>
    </div>
    <h3 class="sub">Rain, coastal and combined, side by side</h3>
    ${table(T)}
    <p class="caption" id="coastal-depth-line"><b>Depths.</b> ${esc(T.depth_line)}</p>
    <ul class="caption coastal-notes" id="coastal-notes">${T.notes.map((n) => `<li>${tagged(n.text)}</li>`).join("")}</ul>
    <p class="caption" id="coastal-benchmarks"><b>Cost benchmarks.</b> ${tagged(T.benchmarks.text)}</p>
    <h3 class="sub">Sea-level stress lines</h3>
    ${stress(D.stress)}
    <h3 class="sub">Figures</h3>
    <div class="grid2 coastal-figs">${figures(D.figures)}</div>
    <h3 class="sub">What the checks say</h3>
    ${checks(D.checks)}
    <h3 class="sub">Sandy at ${esc(D.sandy.site)}: three accounts side by side</h3>
    ${sandy(D.sandy)}
    <h3 class="sub">Limitations</h3>
    <ul class="coastal-limits" id="coastal-limits">${D.limitations.map((l) => `<li>${tagged(l.text)} <span class="mute">(${esc(l.source)})</span></li>`).join("")}</ul>
    <p class="disclaimer" id="coastal-disclaimer">${esc(D.disclaimer)}</p>`;
  document.body.dataset.coastal = "1";
}
main().finally(toAnchor);
