"""Exports the Mermaid diagrams of the documents to docs/so-do/ as SVG and PNG, for the report.

    python scripts/diagrams.py [--check] [--mermaid PATH_OR_URL]

A diagram is a Mermaid block after a line `<!-- so-do: NAME -->`. --check only draws them and reports the errors.
Mermaid comes from the internet unless --mermaid names a local mermaid.min.js. Needs the Chromium of the browser checks.
"""
import argparse
import base64
import io
import json
import re
import sys
import tempfile
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "specs/010-quarterly-production-planning/browser"))
from browser import Browser  # noqa: E402

DOCUMENTS = ("docs/THIET_KE_HE_THONG.md", "docs/SO_DO.md")
TARGET = ROOT / "docs/so-do"
MERMAID = "https://cdn.jsdelivr.net/npm/mermaid@13.0.0/dist/mermaid.min.js"
DRAW = """(async () => {
    mermaid.initialize({startOnLoad: false, htmlLabels: false, flowchart: {htmlLabels: false, wrappingWidth: 320}, class: {htmlLabels: false}, fontFamily: 'Arial, sans-serif', gantt: {useWidth: 900}});
    await mermaid.parse(%s);
    const {svg} = await mermaid.render('d%d', %s);
    document.body.innerHTML = svg;
    const node = document.querySelector('svg'), [, , width, height] = node.getAttribute('viewBox').split(' ').map(Number);
    node.setAttribute('width', Math.ceil(width));
    node.setAttribute('height', Math.ceil(height));
    node.style.maxWidth = '';
    node.style.background = '#fff';
    return {svg: new XMLSerializer().serializeToString(node), width: Math.ceil(width), height: Math.ceil(height)};
})()"""


def blocks():
    for document in DOCUMENTS:
        text = (ROOT / document).read_text(encoding="utf-8")
        named = re.findall(r"<!-- so-do: (\S+) -->\n```mermaid\n(.*?)\n```", text, re.S)
        if len(named) != text.count("```mermaid"):
            sys.exit(f"{document}: a Mermaid block has no name line before it.")
        yield from named


def main():
    options = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    options.add_argument("--check", action="store_true")
    options.add_argument("--mermaid", default=MERMAID)
    options = options.parse_args()
    source = options.mermaid if "://" in options.mermaid else Path(options.mermaid).resolve().as_uri()
    found, failed = dict(blocks()), 0
    TARGET.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as folder, Browser(9390, folder) as browser:
        page = Path(folder) / "page.html"
        page.write_text(f"<!DOCTYPE html><meta charset=utf-8><style>body{{margin:0;background:#fff}}svg{{display:block}}</style><script src='{source}'></script>", encoding="utf-8")
        browser.send("Page.navigate", url=page.as_uri())
        browser.until("Boolean(window.mermaid)", "Mermaid", 30)
        for number, (name, code) in enumerate(found.items()):
            try:
                drawn = browser.js(DRAW % (json.dumps(code), number, json.dumps(code)))
            except RuntimeError as error:
                failed += 1
                print("FAILED", name, str(error)[:400])
                continue
            if options.check:
                continue
            (TARGET / f"{name}.svg").write_text(drawn["svg"], encoding="utf-8")
            browser.send("Emulation.setDeviceMetricsOverride", width=drawn["width"], height=drawn["height"], deviceScaleFactor=2, mobile=False)
            data = browser.send("Page.captureScreenshot", format="png")["data"]
            Image.open(io.BytesIO(base64.b64decode(data))).convert("RGB").quantize(64, dither=Image.Dither.NONE).save(TARGET / f"{name}.png", optimize=True)
            print(name, drawn["width"], "x", drawn["height"])
    if not options.check:
        for old in TARGET.iterdir():
            if old.stem not in found:
                print("Not in the documents any more:", old.name)
    print(f"{len(found)} diagrams, {failed} failed")
    sys.exit(bool(failed))


if __name__ == "__main__":
    main()
