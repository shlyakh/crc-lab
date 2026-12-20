// Mozambique river flood story, illustrated: renders the shared words (../story-text.html, via ../story-text.js) as a
// plain article, with the stills listed in media/media.json (capture-stills.mjs): one calm map per chapter, on the
// step that carries the chapter's point (matched by step id); the other steps are text only. No scroll engine, no map library. Interactive-only parts of the
// cards ("Try this", place buttons, clickable bars) are left out, their values are in the tables; a step without a
// picture also drops its map key and its "About this figure" note. A clip is played muted, looped and inline, paused
// under reduced motion, if media.json lists one.
"use strict";
(async () => {
  const $ = (id) => document.getElementById(id);
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
  const reduced = matchMedia("(prefers-reduced-motion: reduce)").matches;
  let T, media;
  try {
    [T, media] = await Promise.all([MozStoryText.load("../"), fetch("media/media.json").then((r) => (r.ok ? r.json() : { steps: [], clips: [] }))]);
  } catch (e) {
    document.body.dataset.error = "data";
    $("hero-text").insertAdjacentHTML("afterbegin", `<p class="hero-note">The story's data did not load (${esc(e.message)}).</p>`);
    return;
  }
  const clipFor = (step) => media.clips.find((c) => c.step === step);
  // a clip: muted, looping, inline; paused under reduced motion; a button pauses and plays it
  const video = (c) => `<div class="clip"><video muted loop playsinline preload="metadata" ${reduced ? "" : "autoplay"} poster="media/${esc(c.poster)}" aria-label="${esc(c.alt)}">`
    + `<source src="media/${esc(c.file)}" type="video/mp4"></video>`
    + `<button type="button" class="clip-toggle" aria-pressed="${reduced}">${reduced ? "Play" : "Pause"}</button></div>`;
  // a still belongs to the step with its id (so a version with other steps, ?places=long, keeps the right pictures),
  // or to its index when it has no id
  const stillOf = (step, i) => media.steps.find((x) => (x.id ? x.id === step.id : x.index === i));
  const figure = (step, i) => {
    const s = stillOf(step, i), c = clipFor(i);
    if (!s && !c) return "";
    const [w, h] = (s && s.viewport) || media.viewport;
    const inner = c ? video(c) : `<img src="media/${esc(s.still)}" alt="Map: ${esc(s.alt)}" width="${w}" height="${h}" loading="lazy">`;
    return `<figure class="still">${inner}${c ? `<figcaption class="fine">Map, ${esc(c.seconds)} s loop: ${esc(c.alt)}.</figcaption>` : ""}</figure>`;
  };

  // title card
  $("hero-text").prepend(...T.part("hero").childNodes);
  $("hero-map").innerHTML = `<img src="${esc(T.data)}${esc(T.M.story_hero_files[String(T.L.default_period)])}" alt="Mozambique with the once-in-${T.L.default_period}-years river flood drawn in light blue">`;

  // the steps, in order, each with its picture
  const article = $("article");
  let kicker = "";
  T.steps().forEach((step, i) => {
    const sec = document.createElement("section");
    sec.className = "beat";
    if (step.id) sec.id = step.id;
    sec.dataset.step = String(i);
    sec.append(...step.querySelector(".scrolly-card").childNodes);
    for (const el of sec.querySelectorAll(".try, .places, #bars, #province-bars")) el.remove();
    if (!stillOf(step, i) && !clipFor(i)) for (const el of sec.querySelectorAll("ul.key, .minikey, .chips, details.caption")) el.remove();
    const k = sec.querySelector(".kicker");
    if (k) { if (k.textContent === kicker) k.remove(); else kicker = k.textContent; }
    const before = sec.querySelector("ul.key, .chips, ul.tiles, details.caption, details.values, details.context");
    const fig = document.createRange().createContextualFragment(figure(step, i));
    if (before) before.before(fig); else sec.append(fig);
    article.append(sec);
  });
  $("beat-8").append(...T.part("after").childNodes);
  for (const el of $("beat-8").querySelectorAll(".try")) el.remove();
  $("end").append(...T.part("end").childNodes);
  T.fill(document);
  for (const d of document.querySelectorAll("details.caption, details.context, details.values")) d.open = true;
  for (const b of document.querySelectorAll(".clip-toggle")) {
    b.onclick = () => { const v = b.previousElementSibling; if (v.paused) { v.play(); b.textContent = "Pause"; b.setAttribute("aria-pressed", "false"); } else { v.pause(); b.textContent = "Play"; b.setAttribute("aria-pressed", "true"); } };
  }
  document.body.dataset.ready = "1";
})();
