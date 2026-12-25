"""Checks docs/HUONG_DAN_SU_DUNG.md against the page and the pictures. No site needed.

    python specs/014-guide-and-diagrams/checks/guide.py

1. Every text of the page (button, column, tile, state, note, message) is in the guide, in Vietnamese. {0} in a text stands for a value and a
   full stop ends a piece; the pieces are looked for one by one.
2. Every numbered picture is in the guide, and every number in it is explained next to it.
"""
import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
APP = ROOT / "custom_apps/led_planning/led_planning"
GUIDE = (ROOT / "docs/HUONG_DAN_SU_DUNG.md").read_text(encoding="utf-8")
sys.path.insert(0, str(ROOT / "specs/014-guide-and-diagrams/browser"))
import pictures  # noqa: E402

SILENT = {"Planning steps"}  # Only read aloud by a screen reader.


def plain(text):
    return re.sub(r"\s+", " ", re.sub(r"[*`“”\"]", "", text)).lower()


def texts():
    """English texts of the page: __("...") and the constants that reach __() through a variable."""
    page = (APP / "led_planning/page/led_planner/led_planner.js").read_text(encoding="utf-8")
    head = page[page.index("const LED_STEPS"):page.index("class LEDPlanner")]
    return dict.fromkeys([*re.findall(r'__\("((?:[^"\\]|\\.)*)"', page), *(s for s in re.findall(r'"([^"]+)"', head) if not s.islower()),
        "Draft", "Approved", "Cancelled", "Closed", "Plan", "Order materials", "Receive and inspect", "Produce", "Sell", "Stock on hand", "Entered",
        "Smooth", "Erratic", "Intermittent", "Lumpy", "Unknown", "Breakdown", "Maintenance", "Staff shortage", "Overtime",
        "Lowest amount in time", "In time and reliable", "In time, but often late", "Late", "In stock", "No supplier"])


class Anything(dict):
    """Stands for any answer of the browser."""
    def __missing__(self, key):
        return 0

    def __iter__(self):
        return iter([Anything()])


class Listener:
    """Runs the picture script without a browser and keeps the numbers of each picture."""
    def __init__(self):
        self.numbers = {}

    def take(self, name, area, marks=(), **options):
        self.numbers[name] = [mark[0] for mark in marks]

    def __getattr__(self, name):
        return lambda *args, **options: Anything()


def main():
    with (APP / "translations/vi.csv").open(encoding="utf-8") as file:
        vietnamese = {row[0]: row[1] for row in csv.reader(file) if len(row) > 1}
    guide, count, wrong = plain(GUIDE), 0, []
    for text in texts():
        shown = vietnamese.get(text, text)
        if text in SILENT:
            continue
        count += 1
        lost = [part for part in (p.strip(" .,:;()%?") for p in re.split(r"\{\d\}|(?<=[.;:?]) ", plain(shown))) if len(part) > 2 and part not in guide]
        if lost:
            wrong.append(f"text not in the guide: {shown}")

    listener = Listener()
    pictures.time.sleep = lambda seconds: None
    for group in pictures.GROUPS.values():
        group(listener)
    files = {file.stem for file in (ROOT / "docs/images/huong-dan").glob("*.png")}
    pieces = re.split(r"(!\[[^\]]*\]\(images/huong-dan/[\w-]+\.png\))", GUIDE)
    used = [re.search(r"huong-dan/([\w-]+)", piece)[1] for piece in pieces[1::2]]
    wrong += [f"picture not in the script, the folder and the guide at once: {name}" for name in sorted((files ^ set(used)) | (files ^ set(listener.numbers)))]
    for index, name in enumerate(used):
        before = re.split(r"\n#+ ", pieces[2 * index])[-1]
        near = before + re.split(r"\n#+ ", pieces[2 * index + 2])[0]
        said = {int(n) for cell in re.findall(r"^\| ([\d, ]+) \|", near, re.M) + re.findall(r"[Ss]ố (\d+)\b", near) for n in re.findall(r"\d+", cell)}
        lost = [n for n in listener.numbers.get(name, []) if n not in said]
        if lost:
            wrong.append(f"picture {name}: numbers without an explanation: {lost}")
    print(*wrong, sep="\n")
    print(f"{count} texts of the page; {len(used)} pictures with {sum(map(len, listener.numbers.values()))} numbers; {len(wrong)} problems")
    sys.exit(bool(wrong))


if __name__ == "__main__":
    main()
