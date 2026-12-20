// Results page of the Texas hail and wind study (plan step P1). Every number comes from data/results.json, written by
// python -m crc_lab.page_solar from the committed report data files; this script formats and places them and types
// none. Its only arithmetic is layout: a bar's length is its value over the largest value shown beside it.
import { $, esc } from "../shared/util.js";

const money = (v) => (Math.abs(v) >= 1e10 ? `$${(v / 1e9).toLocaleString("en-US", { minimumFractionDigits: 1, maximumFractionDigits: 1 })} B` : `$${(v / 1e6).toLocaleString("en-US", { minimumFractionDigits: 1, maximumFractionDigits: 1 })} M`);
const pct = (s, d = 1) => `${(100 * s).toFixed(d)}%`;
const cents = (v) => v.toFixed(1);
const range = (lo, hi) => (lo === hi ? cents(lo) : `${cents(lo)}–${cents(hi)}`);
const dateOf = (iso) => new Date(iso).toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" });
const deg = (lon) => `${Math.abs(lon)}°W`;

let TAGS = {};
const tagEl = (t) => (t ? ` <span class="tag" tabindex="0" title="${esc(`${t}: ${TAGS[t] || ""}`)}">${esc(t)}</span>` : "");
// Tags written inside a sentence (a wind loss followed by [P]) get the same title as a tag on its own.
const tagged = (text) => esc(text).replace(/\[(S|L|I|P|D)\]/g, (m) => tagEl(m).trim());
const how = (h, extra = "") => `<a class="how${extra}" href="${esc(h.href)}" target="_blank" rel="noopener">${esc(h.label)} ↗</a>`;

function answer(D) {
  document.title = `${D.title}: results (draft)`;
  $("asof").textContent = `Data of ${dateOf(D.data_as_of)}`;
  $("eyebrow").innerHTML = `${esc(D.title)} · ${esc(D.label)} · ${D.portfolio.plants} plants, ${Math.round(D.portfolio.mw).toLocaleString("en-US")} MW, ${money(D.portfolio.value_usd)}`;
  $("question").textContent = D.question;
  $("headline").textContent = D.answer;
  $("explain").textContent = "Expected loss a year is the average yearly cost of repairing storm damage over many simulated years: most years cost little, a few cost a great deal. Each figure shows its range underneath.";
  $("cta-map").href = D.links.map;
  $("figs").innerHTML = D.lead.map((f) => `
    <div class="fig-tile" data-id="${esc(f.id)}">
      <div class="k">${esc(f.label)}${tagEl(f.tag)}</div>
      <div class="v">${money(f.value)}</div>
      <div class="n">${tagged(f.note)}</div>
      <ul class="rng">${f.ranges.map((r) => `<li><span>${esc(r.label)}${tagEl(r.tag)}</span><b>${money(r.value)}</b></li>`).join("")}</ul>
      ${how(f.how)}
    </div>`).join("");
}

const HAZ = [
  { id: "hail", cls: "h-hail" },
  { id: "wind", cls: "h-wind" },
  { id: "tornado", cls: "h-tornado" },
];

function where(D) {
  $("how-where").href = D.where_how.href; $("how-where").target = "_blank";
  $("regions").innerHTML = Object.values(D.regions).map((r) => `
    <div class="tile"><div class="k">${esc(r.label)}</div><div class="v">${money(r.eal_usd)}</div>
    <div class="n">${r.plants} plants, ${money(r.value_usd)}; ${pct(r.share_of_value)} of value a year</div></div>`).join("")
    + D.hazards.map((h) => `
    <div class="tile"><div class="k"><i class="sw ${HAZ.find((x) => x.id === h.id).cls}"></i>${esc(h.label)}${tagEl(h.tag)}</div><div class="v">${money(h.eal_usd)}</div>
    <div class="n">${pct(h.share)} of the total; ${esc(h.note)}</div></div>`).join("");
  $("legend").innerHTML = D.hazards.map((h) => `<span><i class="sw ${HAZ.find((x) => x.id === h.id).cls}"></i>${esc(h.label)}${tagEl(h.tag)}</span>`).join("");
  const max = Math.max(...D.bands.map((b) => b.eal_usd));
  let region = null, html = "";
  for (const b of D.bands) {
    if (b.region !== region) { region = b.region; html += `<div class="band-group" role="presentation">${esc(region)}</div>`; }
    const segs = HAZ.map((h) => { const v = b.by_hazard[h.id]; return `<i class="${h.cls}" style="width:${(100 * v) / max}%" title="${esc(`${D.hazards.find((x) => x.id === h.id).label}: ${money(v)}`)}"></i>`; }).join("");
    html += `<div class="band" role="listitem" data-band="${esc(b.band)}">
      <div class="bl"><b>${esc(b.band)}</b> <span class="mute">${deg(b.lon[0])}–${deg(b.lon[1])}, ${b.lat[0]}–${b.lat[1]}°N</span><br><span class="mute small">${b.plants} plants, ${money(b.value_usd)}</span></div>
      <div class="bar">${segs}</div>
      <div class="bv">${money(b.eal_usd)}<br><span class="mute small">${pct(b.share_of_value)} of value</span></div>
    </div>`;
  }
  $("bands").innerHTML = html;
  $("cap-bands").innerHTML = `Expected loss a year of hail, thunderstorm wind and tornado, by band of longitude. Each plant's radar hail is simulated within its own band; the band edges are placeholders${tagEl(D.bands[0].edges_tag)}. The north is the study area where the radar method was calibrated; the rest of Texas uses the north's conversion of radar to hail size.`;
  const L = D.lost_revenue;
  $("lost-revenue").innerHTML = `<b>Lost revenue</b> while damaged plants are repaired: ${money(L.eal_usd)} a year statewide, a separate line that is never added to the loss (at $${L.price_usd_per_mwh}/MWh${tagEl(L.price_tag)}). With days out ×${L.days_factors[0]} or ×${L.days_factors[1]}${tagEl(L.days_tag)}, the north's ${money(L.north.eal_usd)} runs from ${money(L.north.low_usd)} to ${money(L.north.high_usd)}. ${how(L.how)}`;
}

function measureRows(M, rows, max) {
  return rows.map((m) => {
    const be = M.lives.map((y) => `<td class="num">${cents(m.break_even_c_per_w_ac[String(y)])}</td>`).join("");
    const cost = m.costs.length ? m.costs.map((c) => `${range(c.low, c.high)}${tagEl(c.tag)}`).join("<br>") : '<span class="mute">no sourced cost</span>';
    const pays = m.pays === true ? '<span class="pays">Pays</span>' : m.pays === false ? '<span class="nopay">Does not pay</span>' : '<span class="mute">–</span>';
    return `<tr data-id="${esc(m.id)}">
      <th scope="row"><b>${esc(m.id)}</b> ${esc(m.label)}<div class="what">${tagged(m.what)}${[...new Set(m.tag.match(/\[(S|L|I|P|D)\]/g) || [])].map(tagEl).join("")}</div></th>
      <td class="avoided"><div class="mbar"><i style="width:${(100 * m.avoided_eal_usd) / max}%"></i></div><span class="num">${money(m.avoided_eal_usd)}</span> <span class="mute small">${pct(m.share_of_base, 0)}</span><div class="mute small">night mix ${money(m.night_mix_usd)}</div></td>
      ${be}<td class="num">${cost}</td><td>${pays}</td></tr>`;
  }).join("");
}

function measures(D) {
  const M = D.measures;
  $("how-measures").href = M.how.href; $("how-measures").target = "_blank";
  $("cap-measures").innerHTML = `Each measure changes the hail part of the loss; wind and tornado stay as they are. Avoided loss is a year's average over the simulated years. Break-even is the most a measure could cost and still pay for itself: the avoided loss over its life at ${esc(M.rate)}${tagEl(M.rate_tag)}, per watt of the plants it applies to, in ${esc(M.unit)}; lives${tagEl(M.lives_tag)} of ${M.lives.join(", ")} years. "Pays" means every sourced cost is below the break-even over the shortest life. M4 is valued for plants at repowering, M2 for new build.`;
  const head = `<thead><tr><th scope="col">Measure</th><th scope="col">Avoided a year</th>${M.lives.map((y) => `<th scope="col" class="num">Break-even, ${y} years</th>`).join("")}<th scope="col" class="num">Sourced cost</th><th scope="col">At that cost</th></tr></thead>`;
  const max = Math.max(...M.rows.map((m) => m.avoided_eal_usd));
  $("measures-table").innerHTML = head + `<tbody>${measureRows(M, M.rows.filter((m) => m.main), max)}</tbody>`;
  $("variants-table").innerHTML = head + `<tbody>${measureRows(M, M.rows.filter((m) => !m.main), max)}</tbody>`;
  $("not-valued").innerHTML = `<b>Not valued:</b> ${M.not_valued.map((m) => `${esc(m.id)} ${esc(m.label.toLowerCase())} (${tagged(m.reason)})`).join("; ")}.`;
}

function done(D) {
  $("cap-done").innerHTML = `The study ran in stages, each ending with a report and a review. One result of each, and the report that explains it. Plan: <a href="${esc(D.links.plan)}" target="_blank" rel="noopener">hail and wind, version 2 ↗</a>.`;
  $("timeline").innerHTML = D.timeline.map((t) => `
    <li data-stage="${esc(t.stage)}"><div class="st">${esc(t.stage)}</div>
      <div><h3>${esc(t.name)} <span class="mute small">${dateOf(t.built)}</span></h3><p>${tagged(t.result)} <a href="${esc(t.report.href)}" target="_blank" rel="noopener">${esc(t.report.title)} ↗</a></p></div></li>`).join("");
}

function stand(D) {
  const li = (i) => `<li><b>${esc(i.what)}</b>${tagEl(i.tag)}: ${esc(i.value)}${i.source ? `<div class="src">${tagged(i.source)}</div>` : ""}</li>`;
  $("solid").innerHTML = D.standing.solid.map(li).join("");
  $("placeholder").innerHTML = D.standing.placeholder.map(li).join("");
  $("how-stand").href = D.links.methods;
}

function next(D) {
  $("next-list").innerHTML = D.next.map((n) => `<li><b>${esc(n.what)}.</b> ${tagged(n.why)}</li>`).join("");
  const v = Object.entries(D.versions).map(([k, x]) => `${esc(k)} ${esc(x)}`).join(", ");
  $("foot").innerHTML = `Built from the committed report data files by <code>${esc(D.generated_by)}</code>; data of ${dateOf(D.data_as_of)}; ${v}. Tags: ${Object.keys(TAGS).map((t) => tagEl(t).trim()).join(" ")} (hover for their meaning). <a href="${esc(D.links.algorithms)}" target="_blank" rel="noopener">Every calculation ↗</a> · <a href="${esc(D.links.status)}" target="_blank" rel="noopener">Status note ↗</a>`;
}

async function main() {
  const D = await (await fetch("data/results.json")).json();
  TAGS = D.tags;
  $("draft-badge").hidden = !D.draft;
  answer(D); where(D); measures(D); done(D); stand(D); next(D);
  window.__solar = { data: D, money, reference: D.reference, shown: () => document.querySelector(`.fig-tile[data-id="${D.reference.id}"] .v`).textContent };
  document.body.dataset.ready = "1";
}

main().catch((e) => { document.body.dataset.error = String(e); console.error(e); });
