"""Check the HTML structure and internal links of the published files."""

from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit
import sys


class SitePage(HTMLParser):
    def __init__(self):
        super().__init__()
        self.doctype = False
        self.language = None
        self.tags = Counter()
        self.ids = Counter()
        self.links = []
        self.stylesheets = []

    def handle_decl(self, declaration):
        self.doctype |= declaration.lower() == "doctype html"

    def handle_starttag(self, tag, attributes):
        self.tags[tag] += 1
        values = dict(attributes)
        if tag == "html":
            self.language = values.get("lang")
        if values.get("id"):
            self.ids[values["id"]] += 1
        if tag == "a" and values.get("href"):
            self.links.append(values["href"])
        if tag == "link" and "stylesheet" in (values.get("rel") or "").split():
            self.stylesheets.append(values.get("href"))


def check(directory):
    errors = []
    page = SitePage()
    page.feed((directory / "index.html").read_text(encoding="utf-8"))
    page.close()

    if not page.doctype:
        errors.append("Missing <!doctype html>.")
    if page.language != "ru":
        errors.append('Expected <html lang="ru">.')
    for tag in ("html", "head", "title", "body", "main", "h1"):
        if page.tags[tag] != 1:
            errors.append(f"Expected exactly one <{tag}>; found {page.tags[tag]}.")
    for anchor, count in page.ids.items():
        if count > 1:
            errors.append(f"Duplicate ID: {anchor}")

    stylesheet = directory / "style.css"
    if page.stylesheets != ["style.css"]:
        errors.append("Expected one relative stylesheet link: style.css.")
    if not stylesheet.is_file() or not stylesheet.read_text(encoding="utf-8").strip():
        errors.append("style.css is missing or empty.")

    checked_anchors = 0
    for href in page.links:
        url = urlsplit(href)
        if url.scheme or url.netloc:
            continue
        if unquote(url.path) not in ("", ".", "./", "./index.html", "index.html"):
            errors.append(f"Local link points outside the published page: {href}")
            continue
        if url.fragment:
            checked_anchors += 1
            if unquote(url.fragment) not in page.ids:
                errors.append(f"Missing anchor target: {href}")
    return errors, checked_anchors


def main():
    directory = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.cwd()
    try:
        errors, checked_anchors = check(directory)
    except (OSError, ValueError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1
    print(f"OK: index.html, style.css, {checked_anchors} internal anchor links.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
