"""Run python template/check_guides.py from any directory. Standard library only."""
import inspect
import re
import sys
from pathlib import Path
from html.parser import HTMLParser

import guide_template


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.hrefs = set()
        self.images = []
        self.plans = []
        self.tabs = set()
        self.steps = 0
        self.html = path.read_text(encoding="utf-8")
        self.feed(self.html)
        self.close()

    def handle_starttag(self, tag, attrs):
        attr = dict(attrs)
        classes = (attr.get("class") or "").split()
        if tag == "a":
            self.hrefs.add(attr.get("href") or "")
        if tag == "img" and attr.get("id") != "lbImg":
            self.images.append(attr)
        if "tier-panel" in classes:
            self.plans.append(attr.get("data-tier"))
        if "t-tab" in classes:
            self.tabs.add(attr.get("data-tier"))
        if "ac-chk" in classes:
            self.steps += 1


def check(root):
    render = guide_template.render_page
    reference = render(**{key: "sample" for key in inspect.signature(render).parameters})
    # These two blocks are independent of the build title and storage key.
    blocks = [reference[reference.index(marker):reference.index(end, reference.index(marker))].strip()
              for marker, end in [("/* Visual checklist", "</style>"),
                                  ("// One section at a time.", "</script>")]]
    hub = Page(root / "index.html")
    listed = {m[1] for href in hub.hrefs
              if (m := re.fullmatch(r"(?:\./)?([\w-]+)/(?:index\.html)?", href))}
    paths = {p.parent.name: p for p in root.glob("*/index.html")
             if not p.parent.name.startswith((".", "_")) and p.parent.name != "template"}
    errors = []
    if not paths:
        errors.append("No guides found")
    for name in sorted(listed - paths.keys()):
        errors.append(f"{name}: missing guide")
    for name, path in sorted(paths.items()):
        page = Page(path)
        if name not in listed:
            errors.append(f"{name}: missing from hub")
        if not all(block in page.html for block in blocks):
            errors.append(f"{name}: regenerate with guide_template.render_page")
        if not page.steps or not page.plans or not all(page.plans) or set(page.plans) != page.tabs or len(set(page.plans)) != len(page.plans):
            errors.append(f"{name}: check steps, plan panels and tabs")
        if not page.images or any(not (img.get("src") or "").startswith("data:image/") or
                                  not (img.get("alt") or "").strip() for img in page.images):
            errors.append(f"{name}: missing embedded image or label")
        links = {url: url for url in page.hrefs if "/trade2/" in url}
        try:
            guide_template.verify_securable_urls(links)
        except Exception as exc:
            errors.append(f"{name}: invalid Trade2 query ({type(exc).__name__})")
        print(f"{name}: {len(page.plans)} plans, {page.steps} steps, {len(links)} unique Trade2 URLs")
    return errors


if __name__ == "__main__":
    problems = check(Path(__file__).resolve().parents[1])
    for problem in problems:
        print(problem, file=sys.stderr)
    sys.exit(bool(problems))
