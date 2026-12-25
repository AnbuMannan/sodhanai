"""Draw the test sentences as printed pages for Document AI: one clean and one blurred copy each.

Needs Google Chrome (for correct Tamil letters) and Pillow. The pages are already in doc_pages/.
"""
import html
import subprocess
import sys

from PIL import Image, ImageFilter

from product_tests import PAGES
from runner import load_cases
from sarvam_api import ROOT

CHROME = sys.argv[1] if len(sys.argv) > 1 else "chrome"
STYLE = "body{margin:70px;font:26px/1.0 'Nirmala UI','Noto Sans Tamil';background:#fff;color:#111}p{margin:0 0 30px}"


def main():
    folder = ROOT / "doc_pages"
    folder.mkdir(exist_ok=True)
    work = ROOT / "cache" / "pages"
    work.mkdir(parents=True, exist_ok=True)
    for category in PAGES:
        lines = "".join(f"<p>{html.escape(c['spoken_text'])}</p>" for c in load_cases() if c["category"] == category)
        source = work / f"{category}.html"
        source.write_text(f"<!DOCTYPE html><meta charset=utf-8><style>{STYLE}</style>{lines}", encoding="utf-8")
        clean = folder / f"{category}-clean.png"
        subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--window-size=1240,1754",
                        f"--user-data-dir={work / 'chrome'}", f"--screenshot={clean}", source.as_uri()],
                       check=True, capture_output=True, timeout=60)
        page = Image.open(clean).convert("L")
        # Like a poor phone photo: small, slightly turned, soft and grey
        small = page.resize((page.width // 2, page.height // 2), Image.LANCZOS)
        blurred = small.rotate(1.2, fillcolor=255, resample=Image.BICUBIC).filter(ImageFilter.GaussianBlur(0.9))
        blurred.point(lambda v: int(60 + v * 0.62)).save(folder / f"{category}-blurred.png")
        page.save(clean)


if __name__ == "__main__":
    main()
