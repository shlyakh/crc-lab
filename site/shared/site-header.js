// The one header of every crc-lab page. A page writes
//   <header class="top" data-project="flood"> <div class="top-right">…page items…</div> </header>
//   <script src="<root>/shared/site-header.js"></script>
// right after it (a classic script, so the header is filled before the page draws). This script adds the home link,
// the project switcher and the current project's pages in front of anything the page put in the header.
// Projects and their pages are listed once, here. Paths are from the site root; links are written relative to the page.
// A project published as a site of its own (Mozambique Floods, 24 Dec 2026; tools/build-mozambique-site.py) gets this
// same script with window.CRC_SOLO = "<project id>" set before it: the project's folder is then the site's root, and
// the header shows the project's name and its pages, and no other project.
(() => {
  const PROJECTS = [
    {
      id: "solar", name: "Texas hail and wind risk", href: "solar/",
      pages: [
        { name: "Results", href: "solar/" },
        { name: "Story", href: "solar/story/" },
        { name: "Map and evidence", href: "hail/" },
        { name: "Methods", href: "hail/#tab=methods" },
      ],
    },
    {
      id: "validation", name: "Source validation", href: "validation/",
      pages: [
        { name: "Assessments", href: "validation/" },
        { name: "Data explorer", href: "validation/explore/" },
        { name: "Method", href: "https://github.com/shlyakh/crc-lab/blob/main/docs/validation/method.md" },
        { name: "Inventory as text", href: "https://github.com/shlyakh/crc-lab/blob/main/docs/validation/inventory.md" },
      ],
    },
    {
      id: "flood", name: "Brooklyn flood", href: "flood/",
      pages: [
        { name: "Analyse", href: "flood/analyse/" },
        { name: "Loss", href: "flood/" },
        { name: "Triggers", href: "flood/triggers/" },
        { name: "Test gallery", href: "flood/tests/" },
        { name: "About", href: "flood/about/" },
        { name: "Requirements", href: "https://github.com/shlyakh/crc-lab/blob/main/docs/flood/requirements.md" },
      ],
    },
    {
      id: "citywide", name: "NYC citywide flood", href: "citywide/",
      pages: [
        { name: "City map", href: "citywide/" },
        { name: "My building", href: "flood/mine/" },
        { name: "Building table", href: "https://github.com/shlyakh/crc-lab/releases/tag/flood-nyc-v0.2" },
      ],
    },
    {
      // a site of its own since 24 Dec 2026 (tools/publish-mozambique-site.sh): not offered among crc-lab's projects
      id: "mozambique", name: "Mozambique Floods", href: "mozambique/outlook/", site: "https://shlyakh.github.io/mozambique-floods/",
      pages: [{ name: "Outlook", href: "mozambique/outlook/" }, { name: "Full Story", href: "mozambique/story/" }, { name: "Risk Explorer", href: "mozambique/explorer/" }, { name: "Report", href: "mozambique/report/" }],
    },
  ];

  const script = document.currentScript;
  const header = script && script.previousElementSibling;
  if (!header || header.tagName !== "HEADER") return;
  const root = new URL("../", script.src).pathname; // site root: this file is <root>/shared/site-header.js
  const here = new URL("./", location.href).pathname;
  const segs = (p) => p.split("/").filter(Boolean);
  const hereSegs = segs(here.slice(root.length));
  const rel = (target) => {
    if (/^https?:/.test(target)) return target;
    const at = target.search(/[#?]/); // a fragment or query is kept as it is, after the path
    if (at >= 0) return rel(target.slice(0, at)) + target.slice(at);
    const t = segs(target);
    let i = 0;
    while (i < t.length && i < hereSegs.length && t[i] === hereSegs[i]) i++;
    const out = "../".repeat(hereSegs.length - i) + t.slice(i).map((s) => s + "/").join("");
    return out || "./";
  };
  const herePath = hereSegs.map((s) => s + "/").join("");
  const SOLO = window.CRC_SOLO || null;
  const project = PROJECTS.find((p) => p.id === (SOLO || header.dataset.project));
  // alone, the project's folder is the root: its paths lose the folder's name
  const at = (href) => (SOLO && href.startsWith(SOLO + "/") ? href.slice(SOLO.length + 1) : href);
  const el = (tag, attrs, text) => {
    const e = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs)) if (v != null) e.setAttribute(k, v);
    if (text != null) e.textContent = text;
    return e;
  };

  const home = SOLO && project
    ? el("a", { class: "home", href: rel(at(project.href)) }, project.name)
    : el("a", { class: "home", href: rel(""), "aria-current": herePath === "" ? "page" : null }, "crc-lab");
  const projects = el("nav", { class: "projects", "aria-label": "Projects" });
  // a project that has a site of its own is not offered among the others; on its own pages it is still marked
  if (!SOLO) for (const p of PROJECTS) {
    if (p.site && project !== p) continue;
    projects.append(el("a", { class: "proj", href: rel(p.href), "aria-current": project === p ? "page" : null }, p.name));
  }
  const parts = SOLO ? [home] : [home, projects];
  if (SOLO) header.classList.add("solo");
  if (project && project.pages.length) {
    const pages = el("nav", { class: "pages", "aria-label": project.name + " pages" });
    for (const pg of project.pages) {
      const ext = /^https?:/.test(pg.href);
      pages.append(el("a", { href: rel(at(pg.href)), "aria-current": !ext && at(pg.href) === herePath ? "page" : null, target: ext ? "_blank" : null, rel: ext ? "noopener" : null }, pg.name + (ext ? " ↗" : "")));
    }
    parts.push(pages);
  }
  header.classList.add("site-header");
  header.prepend(...parts);
  // Panes below the header are sized from --top; on a phone the header can take two rows.
  const fit = () => document.documentElement.style.setProperty("--top", header.offsetHeight + "px");
  fit();
  if (window.ResizeObserver) new ResizeObserver(fit).observe(header);
})();
