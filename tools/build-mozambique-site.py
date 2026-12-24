#!/usr/bin/env python3
"""Mozambique Floods as a site of its own (owner, 24 Dec 2026).

The Mozambique pages are written and tested in this repository, under ``site/mozambique/``, and
published as a separate site: this script assembles that site, and the stubs that forward the old
crc-lab addresses to it.

    python3 tools/build-mozambique-site.py site <out dir> [--url https://<host>/<path>/]
    python3 tools/build-mozambique-site.py stubs <crc-lab site dir> --url https://<host>/<path>/

``site``: ``<out dir>`` becomes the site's root. It holds a copy of ``site/mozambique/`` (so the
Outlook is ``outlook/``, the Full Story ``story/``, the Risk Explorer ``explorer/``; the root forwards
to the Outlook) and ``shared/`` with the three files the pages take from ``site/shared/``: the
tokens, and the header's stylesheet and script. Only addresses are changed, in the copies:

- a page's path to ``shared/`` is one step shorter, the folder ``mozambique/`` being the root now;
- the header script is told it runs alone (``window.CRC_SOLO``, read by ``site-header.js``): it then
  shows the project's name and pages and no other project;
- links that leave the folder for another crc-lab page (``../flood/…``) become full crc-lab addresses;
- with ``--url``, the pages' own full addresses (``og:url``, ``og:image``, canonical) are the new site's.

The build fails if a page still points outside the root. No figure or word of a page is touched.

``stubs``: replaces ``<crc-lab site dir>/mozambique/`` with one small page per old address
(``mozambique/``, ``outlook/``, ``story/``, ``explorer/``, ``report/``, ``forward/``) that forwards
to the same page of the new site and keeps the address's ``#part``. The pages workflow runs it on the
copy of ``site/`` it publishes, never on the working tree.
"""

from __future__ import annotations

import argparse
import re
import shutil
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SOURCE = REPO / "site" / "mozambique"
SHARED = REPO / "site" / "shared"
SHARED_FILES = ("tokens.css", "site-header.css", "site-header.js")
CRC_LAB = "https://shlyakh.github.io/crc-lab/"
OLD_URL = CRC_LAB + "mozambique/"
PROJECT = "mozambique"
TEXT = {".html", ".js", ".css", ".json", ".mjs"}
README = """# Mozambique Floods

The published site: {url}

This repository holds only the built site. It is written, tested and built in
[crc-lab](https://github.com/shlyakh/crc-lab) (`site/mozambique/`, `tools/build-mozambique-site.py`), and every
push to crc-lab's `main` replaces what is here. Do not edit these files: a change made here is lost at the next
build. To contribute, fork crc-lab and open a pull request there.

Draft. Independent screening study using public data. Not an official flood hazard map and not endorsed by any
Mozambican authority. The future-climate figures use CRC Open data (CC BY-NC 4.0: non-commercial, with
attribution); every source is credited on the pages.
"""
# an address in an attribute or a string: what follows href=", src=", url(, or opens a quoted string
ADDRESS = re.compile(r"""(?<![-\w])(?:href|src)\s*=\s*["']([^"'#?]+)|url\(\s*["']?([^"')]+)""")


def build_site(out: Path, url: str | None) -> list[str]:
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(SOURCE, out, ignore=shutil.ignore_patterns(".DS_Store"))
    (out / "shared").mkdir()
    for name in SHARED_FILES:
        text = (SHARED / name).read_text(encoding="utf-8")
        if name == "site-header.js":
            if "CRC_SOLO" not in text:
                raise SystemExit("site/shared/site-header.js does not read window.CRC_SOLO")
            text = f'window.CRC_SOLO = "{PROJECT}"; // set by tools/build-mozambique-site.py\n' + text
        (out / "shared" / name).write_text(text, encoding="utf-8")
    (out / ".nojekyll").write_text("", encoding="utf-8")
    (out / "README.md").write_text(README.format(url=url or "(not published)"), encoding="utf-8")

    changed = []
    for path in sorted(out.rglob("*")):
        if not path.is_file() or path.suffix not in TEXT or path.parent.name == "shared":
            continue
        depth = len(path.relative_to(out).parts) - 1
        old = path.read_text(encoding="utf-8")
        new = old
        up, here = "../" * (depth + 1), "../" * depth
        if path.suffix == ".html":
            # shared/ was beside the folder mozambique/; it is inside the root now
            new = new.replace(f'"{up}shared/', f'"{here}shared/')
        # the crc-lab site's root, named once in the Explorer (LAB): crc-lab's full address
        if path.name == "mozambique.js":
            if 'const LAB = "../../";' not in new:
                raise SystemExit("explorer/mozambique.js: the line `const LAB = \"../../\";` is gone")
            new = new.replace('const LAB = "../../";', f'const LAB = "{CRC_LAB}";')
        # another crc-lab project, reached by leaving the folder: a full address
        new = re.sub(rf'(["\'`]){re.escape(up)}(?!shared/)([a-z][\w-]*/)', rf"\g<1>{CRC_LAB}\g<2>", new)
        if url and path.suffix == ".html":
            new = new.replace(OLD_URL, url)
        if new != old:
            path.write_text(new, encoding="utf-8")
            changed.append(str(path.relative_to(out)))

    problems = []
    for path in sorted(out.rglob("*.html")):
        folder = path.parent
        for m in ADDRESS.finditer(path.read_text(encoding="utf-8")):
            target = m.group(1) or m.group(2)
            if re.match(r"^(https?:|data:|mailto:|//)", target) or "${" in target or "{{" in target:
                continue
            resolved = (folder / target).resolve()
            if out.resolve() not in resolved.parents and resolved != out.resolve():
                problems.append(f"{path.relative_to(out)}: {target} leaves the site")
            elif not resolved.exists():
                problems.append(f"{path.relative_to(out)}: {target} is not in the site")
    if problems:
        raise SystemExit("mozambique site: " + "; ".join(problems))
    return changed


def stub(to: str, title: str = "Mozambique Floods") -> str:
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<link rel="canonical" href="{to}">
<meta http-equiv="refresh" content="0; url={to}">
<script>location.replace("{to}" + location.search + location.hash);</script>
</head>
<body>
<p>Mozambique Floods has a site of its own: <a href="{to}">{to}</a></p>
</body>
</html>
"""


def build_stubs(site: Path, url: str) -> list[str]:
    old = site / PROJECT
    if not old.is_dir():
        raise SystemExit(f"{old} is not a folder")
    if old.resolve() == SOURCE.resolve():
        raise SystemExit("stubs: refusing to replace the working tree's site/mozambique; run on a copy of site/")
    pages = sorted(p.parent.relative_to(old) for p in old.rglob("index.html"))
    shutil.rmtree(old)
    written = []
    for page in pages:
        rel = "" if str(page) == "." else page.as_posix() + "/"
        (old / page).mkdir(parents=True, exist_ok=True)
        (old / page / "index.html").write_text(stub(url + rel), encoding="utf-8")
        written.append(f"{PROJECT}/{rel}")
    return written


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("what", choices=("site", "stubs"))
    parser.add_argument("folder", type=Path)
    parser.add_argument("--url", help="the new site's address, ending in /")
    args = parser.parse_args()
    if args.url and not re.match(r"^https://[^ ]+/$", args.url):
        raise SystemExit("--url must be an https address ending in /")
    if args.what == "site":
        changed = build_site(args.folder, args.url)
        size = sum(p.stat().st_size for p in args.folder.rglob("*") if p.is_file()) / 1e6
        print(f"mozambique site: {args.folder} ({size:.1f} MB), addresses changed in {len(changed)} files")
    else:
        if not args.url:
            raise SystemExit("stubs needs --url")
        written = build_stubs(args.folder, args.url)
        print(f"mozambique stubs: {len(written)} old addresses forward to {args.url}: {', '.join(written)}")


if __name__ == "__main__":
    sys.exit(main())
