#!/usr/bin/env python3
"""Inject the shared navbar partial into every static HTML page.

The single source of truth is partials/nav.html. It uses {{root}} as the
relative prefix to the site root, which this script expands to "" for root
pages and "../" for pages in blog/. The current page's top-level section
(marked by data-nav="...") automatically gets the "active" class.

Usage:
    python3 sync_nav.py            # rewrite nav block in every page
    python3 sync_nav.py --check    # exit 1 if any page is out of sync

Each page's generated block is wrapped in NAV:START / NAV:END comments.
Edit partials/nav.html, never the copied nav markup inside the pages.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PARTIAL = ROOT / "partials" / "nav.html"

NAV_BLOCK_RE = re.compile(
    r"<!-- NAV:START -->.*?<!-- NAV:END -->"
    r'|<nav class="navbar">.*?</nav>',
    re.DOTALL,
)

# Top-level menu item to highlight for each page. Pages under blog/ use "blog".
ACTIVE_BY_PAGE = {
    "index.html": "home",
    "loongarch-port.html": "hardware",
    "products.html": "products",
    "products-mini.html": "products",
    "products-enterprise.html": "products",
    "products-thirdparty.html": "products",
    "project.html": "about",
    "team.html": "about",
}


def page_files() -> list[Path]:
    return sorted(
        p
        for p in list(ROOT.glob("*.html")) + list((ROOT / "blog").glob("*.html"))
        if p.is_file()
    )


def render_nav(rel_path: Path) -> str:
    template = PARTIAL.read_text(encoding="utf-8").strip()
    if rel_path.parts[0] == "blog":
        root_prefix = "../"
        active = "blog"
    else:
        root_prefix = ""
        active = ACTIVE_BY_PAGE.get(rel_path.name, "")

    nav = template.replace("{{root}}", root_prefix)

    if active:
        pattern = re.compile(
            r'(<a\b[^>]*\bclass="nav-link)([^"]*"[^>]*\bdata-nav="'
            + re.escape(active)
            + r'")'
        )
        nav, count = pattern.subn(r"\1 active\2", nav, count=1)
        if count != 1:
            raise SystemExit(
                f'ERROR: data-nav="{active}" not found in {PARTIAL.name}'
            )

    return f"<!-- NAV:START -->\n{nav}\n<!-- NAV:END -->"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check",
        action="store_true",
        help="only report pages whose nav differs from the shared partial",
    )
    args = parser.parse_args()

    if not PARTIAL.exists():
        print(f"ERROR: missing {PARTIAL}", file=sys.stderr)
        return 1

    changed: list[Path] = []
    out_of_sync: list[Path] = []
    errors = False

    for path in page_files():
        rel = path.relative_to(ROOT)
        html = path.read_text(encoding="utf-8")
        match = NAV_BLOCK_RE.search(html)
        if not match:
            print(f"ERROR: no navbar block found in {rel}", file=sys.stderr)
            errors = True
            continue

        expected = render_nav(rel)
        if match.group(0) == expected:
            continue

        out_of_sync.append(rel)
        if not args.check:
            new_html = html[: match.start()] + expected + html[match.end() :]
            path.write_text(new_html, encoding="utf-8")
            changed.append(rel)

    if args.check:
        if errors or out_of_sync:
            if out_of_sync:
                print("Navbar is out of sync with partials/nav.html in:")
                for rel in out_of_sync:
                    print(f"  {rel}")
                print("Run: python3 sync_nav.py")
            return 1
        print("All pages match partials/nav.html.")
        return 0

    if changed:
        print(f"Updated navbar in {len(changed)} page(s):")
        for rel in changed:
            print(f"  {rel}")
    else:
        print("Already in sync; nothing to change.")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
