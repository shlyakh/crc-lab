// About page of the flood lab: reads ../data/about.json (python -m flood_lab.page_about) and lays it
// out. Every number arrives as text formatted in Python; this script formats and computes nothing.
import { $, esc } from "../charts.js";

const tagged = (t) => esc(t).replaceAll("[P]", '<span class="tag">[P]</span>');
const badge = (v) => `<span class="badge ${v === "pass" ? "pass" : v === "fail" ? "fail" : "none"}">${esc(v)}</span>`;

function answer(A, D) {
  $("question").textContent = A.question;
  $("answer-rain").innerHTML = `<b>Rain.</b> ${tagged(A.rain)}`;
  $("answer-coastal").innerHTML = `<b>Coastal.</b> ${tagged(A.coastal)}`;
  $("answer-limit").innerHTML = `<b>Limit.</b> ${tagged(A.rain_limit)}`;
  if (D.draft) $("draft-badge").hidden = false;
}

function diagram(host, G) {
  host.innerHTML = `<a class="pan" href="${esc(G.png)}"><img src="${esc(G.png)}" alt="${esc(G.alt)}" loading="lazy"></a>
    <figcaption>${esc(G.caption)} Source: <code>${esc(G.source)}</code>; <a href="${esc(G.svg)}">SVG</a>.</figcaption>`;
}

function architecture(G) {
  $("legend").innerHTML = G.legend.map((l) => `<span data-owner="${esc(l.id)}"><i style="background:${esc(l.fill)};border-color:${esc(l.stroke)}"></i>${esc(l.label)}</span>`).join("");
  diagram($("fig-architecture"), G.architecture);
  diagram($("fig-stages"), G.stages);
  const owner = Object.fromEntries(G.legend.map((l) => [l.id, l]));
  $("owners-table").innerHTML = `<thead><tr><th class="l">Lane</th><th class="l">Box</th><th class="l">Who does it</th><th class="l">Evidence</th></tr></thead>
    <tbody>${G.boxes.map((b) => `<tr data-box="${esc(b.id)}" data-owner="${esc(b.owner)}"><td class="l">${esc(b.lane)}</td><td class="l wrap">${esc(b.label)}</td><td class="l"><span class="sw" style="background:${esc(owner[b.owner].fill)};border:1px solid ${esc(owner[b.owner].stroke)}"></span>${esc(owner[b.owner].label)}</td><td class="l wrap"><code>${esc(b.evidence)}</code></td></tr>`).join("")}</tbody>`;
}

function steps(S) {
  $("steps").innerHTML = S.map((s, i) => `<li class="step" id="step-${i + 1}"><h3>${esc(s.title)}</h3>
    ${s.text.map((t) => `<p>${esc(t)}</p>`).join("")}
    <p class="used"><b>Used:</b> ${s.used.map(esc).join("; ")}</p>
    <p class="links">${s.links.map((l) => `<a href="${esc(l.href)}">${esc(l.label)}</a>`).join("")}</p></li>`).join("");
}

function sandy(S) {
  $("sandy-run").textContent = S.run;
  $("sandy-boundary").innerHTML = `<b>How the boundary was set (from the record).</b> ${esc(S.boundary_note)}`;
  $("sandy-figs").innerHTML = S.figures.map((f) => `<figure class="fig"><a href="${esc(f.src)}"><img src="${esc(f.src)}" alt="${esc(f.alt)}" loading="lazy"></a>
    <figcaption>${esc(f.caption)} <a href="${esc(f.href)}">Gallery entry</a></figcaption></figure>`).join("");
  const M = S.marks;
  const keys = ["mark", "stn_id", "where", "level", "inside", "model", "difference"];
  $("marks-table").innerHTML = `<thead><tr>${M.columns.map((c) => `<th class="l">${esc(c)}</th>`).join("")}</tr></thead>
    <tbody>${M.rows.map((r) => `<tr class="${r.in_square ? "sel" : ""}" data-inside="${r.in_square}">${keys.map((k, i) => `<td class="l" data-col="${esc(M.columns[i])}">${esc(r[k])}</td>`).join("")}</tr>`).join("")}</tbody>`;
  $("marks-caption").textContent = M.caption;
  $("extent-text").textContent = S.extent.text;
  $("extent-condition").innerHTML = `<b>Check.</b> ${esc(S.extent.condition)}`;
  const A = S.accounts;
  $("accounts-title").textContent = `Three accounts of Sandy at ${A.site}`;
  $("accounts").innerHTML = A.items.map((i) => `<div class="sandy-item"><h4>${esc(i.label)}</h4><p>${tagged(i.text)}</p></div>`).join("");
  $("inference").innerHTML = `<b>${esc(A.inference.label)}.</b> ${esc(A.inference.text)}`;
  $("sandy-verdict").textContent = S.verdict;
  $("why-text").textContent = S.why.text;
  $("why-failed").innerHTML = S.why.failed.map((c) => `<li data-verdict="fail">${badge("fail")} ${esc(c)}</li>`).join("");
  $("why-nj-lead").hidden = !S.why.not_judged.length;
  $("why-nj").innerHTML = S.why.not_judged.map((c) => `<li data-verdict="not judged">${badge("not judged")} ${esc(c)}</li>`).join("");
  const P = S.why.plain;
  $("plain-lead").textContent = P.lead;
  $("plain-table").innerHTML = `<thead><tr><th class="l">Condition and result</th><th class="l">Why it was chosen</th><th class="l">What the result means</th></tr></thead>
    <tbody>${P.rows.map((r) => `<tr data-verdict="${esc(r.verdict)}"><td class="l wrap">${badge(r.verdict)} ${esc(r.condition)}</td><td class="l wrap">${esc(r.why)}</td><td class="l wrap">${esc(r.means)}</td></tr>`).join("")}</tbody>`;
  $("plain-bottom").textContent = P.bottom_line;
}

function stages(T) {
  $("stage-table").innerHTML = `<thead><tr><th class="l">Stage</th><th class="l">What it does</th><th class="l">Framework behind it</th><th class="l">Records and verdicts</th></tr></thead>
    <tbody>${T.rows.map((r) => `<tr data-stage="${esc(r.stage)}"><td class="l"><b>${esc(r.stage)}</b></td><td class="l wrap">${esc(r.does)}</td><td class="l wrap">${esc(r.framework)}</td>
      <td class="l wrap"><ul class="recs">${r.records.map((x) => `<li>${badge(x.verdict)} <a href="${esc(x.href)}">${esc(x.title)}</a></li>`).join("")}</ul></td></tr>`).join("")}</tbody>`;
  $("stages-missing").textContent = T.missing.length ? `Planned stages without a record in the gallery: ${T.missing.map((m) => `${m.stage} (${m.title})`).join("; ")}.` : "";
}

function limits(L, D) {
  $("limits-rain").innerHTML = L.rain.map((l) => `<li>${tagged(l)}</li>`).join("");
  $("limits-coastal").innerHTML = L.coastal.map((l) => `<li>${tagged(l.text)} <span class="mute">(${esc(l.source)})</span></li>`).join("");
  $("disclaimer").textContent = D.disclaimer;
  $("foot").innerHTML = `Generated by <code>${esc(D.generated_by)}</code>. Software: ${Object.entries(D.software).map(([k, v]) => `${esc(k)} ${esc(v)}`).join(", ")}.`;
}

async function main() {
  let D;
  try {
    D = await (await fetch("../data/about.json", { cache: "no-store" })).json();
  } catch (e) {
    document.querySelector("main").insertAdjacentHTML("afterbegin", `<p class="empty">The page's data is missing: run <code>python -m flood_lab.page_about</code>.</p>`);
    document.body.dataset.error = "1";
    return;
  }
  answer(D.answer, D);
  architecture(D.diagrams);
  steps(D.steps);
  sandy(D.sandy);
  stages(D.stages);
  limits(D.limitations, D);
  document.body.dataset.ready = "1";
}
main();
