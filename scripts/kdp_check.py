#!/usr/bin/env python3
"""Check the files of a KDP paperback before upload. Measures only: it never uploads, edits or logs in anywhere.

  kdp_check.py size     --trim 6x9 --pages 200 --paper cream
  kdp_check.py interior book.pdf  --trim 6x9 --paper cream [--bleed]
  kdp_check.py cover    cover.pdf --trim 6x9 --paper cream --pages 200
  kdp_check.py kindle   cover.jpg

Add --json for machine-readable output. Exit code: 0 no failure, 1 at least one FAIL, 2 the file could not be read.
Needs pypdf. Poppler (pdffonts, pdfimages, pdftotext) and Pillow add checks; without them a check says SKIP.
"""
from __future__ import annotations

import argparse
import html
import json
import re
import shutil
import subprocess
import sys

BLEED = 0.125
# inches per page
SPINE = {"white": 0.002252, "cream": 0.0025, "groundwood": 0.00235, "standard-color": 0.002252, "premium-color": 0.002347}
PAPERS = list(SPINE)
# (last page of the band, inside margin)
GUTTER = [(150, 0.375), (300, 0.5), (500, 0.625), (700, 0.75), (828, 0.875)]
OUTSIDE = {False: 0.25, True: 0.375}
_A = ((24, 828), (24, 776), (24, 812), (72, 600), (24, 828))
_B = ((24, 800), (24, 750), (24, 784), (72, 600), (24, 800))
_C = ((24, 590), (24, 550), (24, 578), (72, 600), (24, 590))
# trim -> page range per paper, in the order of PAPERS (kdp.amazon.com; Japan has its own table)
TRIMS = {
    **{t: _A for t in ("5x8", "5.06x7.81", "5.25x8", "5.5x8.5", "6x9", "6.14x9.21", "6.69x9.61", "7x10", "7.44x9.69",
                       "7.5x9.25", "8x10")},
    "8.25x6": _B, "8.25x8.25": _B, "8.5x8.5": _C, "8.5x11": _C,
    "8.27x11.69": ((24, 780), (24, 730), (24, 764), None, (24, 590)),
}
MIN_PPI = 300
# Our own tolerances, KDP does not publish any:
PAGE_TOL = 0.01       # a page or cover may be off by a rounding step
COVER_TOL = 0.0625    # beyond this a wrong cover size is a FAIL, below it a WARN
TEXT_TOL = 0.01
SPINE_FAIL = 0.04     # spine text: KDP wants SPINE_CLEAR, a near miss is a WARN
SPINE_CLEAR = 0.0625


class Report:
    def __init__(self, title: str):
        self.title, self.rows = title, []

    def add(self, status: str, check: str, measured: str, wanted: str = "") -> None:
        self.rows.append({"status": status, "check": check, "measured": measured, "wanted": wanted})

    @property
    def failed(self) -> bool:
        return any(r["status"] == "FAIL" for r in self.rows)

    def show(self, as_json: bool) -> int:
        if as_json:
            print(json.dumps({"title": self.title, "failed": self.failed, "checks": self.rows}, indent=1))
        else:
            print(self.title)
            for r in self.rows:
                print(f"  {r['status']:<4}  {r['check']}: {r['measured']}" + (f"  (wanted: {r['wanted']})" if r["wanted"] else ""))
            n = {s: sum(r["status"] == s for r in self.rows) for s in ("FAIL", "WARN", "SKIP", "PASS")}
            print("  " + ", ".join(f"{v} {k}" for k, v in n.items()))
        return 1 if self.failed else 0


def trim_of(text: str) -> tuple[str, float, float]:
    m = re.fullmatch(r"\s*([\d.]+)\s*[xX×*]\s*([\d.]+)\s*", text)
    if not m:
        raise argparse.ArgumentTypeError(f"write the trim size in inches as WxH, for example 6x9, not {text!r}")
    w, h = float(m[1]), float(m[2])
    return f"{w:g}x{h:g}", w, h


def spine_width(pages: int, paper: str) -> float:
    return pages * SPINE[paper]


def cover_size(w: float, h: float, pages: int, paper: str) -> tuple[float, float]:
    return 2 * BLEED + 2 * w + spine_width(pages, paper), h + 2 * BLEED


def gutter(pages: int) -> float:
    return next((g for last, g in GUTTER if pages <= last), GUTTER[-1][1])


def pages_check(r: Report, trim: str, pages: int, paper: str) -> None:
    if trim not in TRIMS:
        r.add("WARN", "page count", str(pages), f"{trim} is not a standard KDP trim: look up its page range on the KDP help page")
        return
    span = TRIMS[trim][PAPERS.index(paper)]
    if span is None:
        r.add("FAIL", "paper", f"{paper} at {trim}", "KDP does not offer this paper for this trim size")
        return
    r.add("PASS" if span[0] <= pages <= span[1] else "FAIL", "page count", str(pages), f"{span[0]} to {span[1]} for {trim}, {paper}")
    if pages % 2:
        r.add("WARN", "even page count", str(pages), "KDP rounds up to an even number: use the even number for the spine")


def tool(*cmd: str) -> str | None:
    """Output of a Poppler tool, or None when it is not installed or fails."""
    if not shutil.which(cmd[0]):
        return None
    p = subprocess.run(cmd, capture_output=True, text=True, errors="replace")
    return p.stdout if p.returncode == 0 else None


def open_pdf(path: str):
    from pypdf import PdfReader
    pdf = PdfReader(path)
    if pdf.is_encrypted:
        return pdf, []
    sizes = []
    for p in pdf.pages:
        b, unit = p.cropbox, float(p.get("/UserUnit", 1))
        w, h = float(b.width) * unit / 72, float(b.height) * unit / 72
        sizes.append((h, w) if (p.rotation or 0) % 180 else (w, h))
    return pdf, sizes


def spans(numbers: list[int], most: int = 8) -> str:
    """[1,2,3,7] -> '1-3, 7'"""
    out: list[list[int]] = []
    for n in numbers:
        if out and n == out[-1][1] + 1:
            out[-1][1] = n
        else:
            out.append([n, n])
    text = ", ".join(str(a) if a == b else f"{a}-{b}" for a, b in out[:most])
    return text + (f" and {len(out) - most} more places" if len(out) > most else "")


def fonts_check(r: Report, path: str) -> None:
    out = tool("pdffonts", path)
    if out is None:
        r.add("SKIP", "fonts embedded", "pdffonts (Poppler) is not available")
        return
    # name, type, encoding, then emb sub uni object ID: read from the end, a long name shifts the columns
    rows = [m for m in (re.match(r"(.*?)\s+(yes|no)\s+(?:yes|no)\s+(?:yes|no)\s+\d+\s+\d+\s*$", x) for x in out.splitlines()[2:]) if m]
    if not rows:
        r.add("PASS", "fonts embedded", "no live fonts in the file")
        return
    bad = sorted({m[1].split("  ")[0].strip()[:40] or "(unnamed)" for m in rows if m[2] == "no"})
    r.add("FAIL" if bad else "PASS", "fonts embedded", "not embedded: " + ", ".join(bad) if bad else f"{len(rows)} fonts, all embedded",
          "every font embedded")


def images_check(r: Report, path: str) -> None:
    out = tool("pdfimages", "-list", path)
    if out is None:
        r.add("SKIP", "image resolution", "pdfimages (Poppler) is not available")
        return
    low, n = [], 0
    for line in out.splitlines()[2:]:
        c = line.split()
        if len(c) < 14 or c[2] != "image":          # masks and stencils have no resolution of their own
            continue
        n += 1
        ppi = min(int(c[12]), int(c[13]))
        if ppi < MIN_PPI:
            low.append((int(c[0]), ppi))
    if not n:
        r.add("PASS", "image resolution", "no placed pictures")
    elif low:
        r.add("FAIL", "image resolution", f"{len(low)} of {n} pictures too low, lowest {min(p for _, p in low)} ppi, pages {spans(sorted({p for p, _ in low}))}",
              f"at least {MIN_PPI} ppi at printed size")
    else:
        r.add("PASS", "image resolution", f"{n} pictures, all {MIN_PPI} ppi or more")


def words(path: str) -> list[list[tuple[float, float, float, float, str]]] | None:
    """Per page the boxes of live words in inches: x0, y0, x1, y1, text."""
    out = tool("pdftotext", "-bbox", path, "-")
    if out is None:
        return None
    got = []
    for page in re.findall(r"<page\b[^>]*>(.*?)</page>", out, re.S):
        got.append([(*(float(v) / 72 for v in m[:4]), html.unescape(m[4])) for m in re.findall(
            r'<word xMin="([-\d.]+)" yMin="([-\d.]+)" xMax="([-\d.]+)" yMax="([-\d.]+)">(.*?)</word>', page, re.S)])
    return got


def locked(r: Report, pdf) -> bool:
    if pdf.is_encrypted:
        r.add("FAIL", "file security", "the PDF is locked or encrypted", "no security")
        return True
    r.add("PASS", "file security", "not locked")
    return False


def interior(path: str, trim: str, w: float, h: float, paper: str, bleed: bool) -> Report:
    r = Report(f"Interior {path}: {trim} in, {paper} paper, {'with' if bleed else 'no'} bleed")
    pdf, sizes = open_pdf(path)
    if locked(r, pdf):
        return r
    n = len(sizes)
    pages_check(r, trim, n, paper)
    want = (w + BLEED, h + 2 * BLEED) if bleed else (w, h)
    off = [i for i, s in enumerate(sizes, 1) if abs(s[0] - want[0]) > PAGE_TOL or abs(s[1] - want[1]) > PAGE_TOL]
    if off:
        a = sizes[off[0] - 1]
        other = (w, h) if bleed else (w + BLEED, h + 2 * BLEED)
        hint = ""
        if abs(a[0] - other[0]) <= PAGE_TOL and abs(a[1] - other[1]) <= PAGE_TOL:
            hint = "; the file is set up " + ("without" if bleed else "with") + " bleed"
        r.add("FAIL", "page size", f"{a[0]:.3f} x {a[1]:.3f} in on pages {spans(off)}{hint}", f"{want[0]:g} x {want[1]:g} in")
    else:
        r.add("PASS", "page size", f"all {n} pages {want[0]:g} x {want[1]:g} in")
    fonts_check(r, path)
    images_check(r, path)

    text = words(path)
    if text is None:
        r.add("SKIP", "text margins", "pdftotext (Poppler) is not available")
    elif off:
        r.add("SKIP", "text margins", "measured after the page size is right")
    else:
        g, o, cut = gutter(n), OUTSIDE[bleed], BLEED if bleed else 0
        # KDP states the outside margin with bleed as 0.375 in and without as 0.25 in: both leave the text 0.25 in
        # inside the trim line. Here it is measured from the page edge, which includes the bleed.
        assert abs((o - cut) - 0.25) < 1e-9
        inner, outer = {}, {}
        for i, ws in enumerate(text, 1):
            for x0, y0, x1, y1, t in ws:
                left, right = x0, want[0] - x1
                inside, outside = (left, right) if i % 2 else (right, left)      # odd pages are right-hand pages
                if inside < g - TEXT_TOL:
                    inner.setdefault(i, (inside, t))
                if min(outside, y0, want[1] - y1) < o - TEXT_TOL:
                    outer.setdefault(i, (min(outside, y0, want[1] - y1), t))
        for name, bad, limit in (("inside margin", inner, g), ("outside, top and bottom margin", outer, o)):
            if bad:
                p, (gap, t) = min(bad.items(), key=lambda x: x[1][0])
                r.add("FAIL", name, f"text too close on pages {spans(sorted(bad))}; worst: {gap:.3f} in at \"{t[:24]}\" on page {p}", f"at least {limit:g} in")
            else:
                r.add("PASS", name, f"all live text keeps {limit:g} in")
        blank = [i for i, (ws, p) in enumerate(zip(text, pdf.pages), 1) if not ws and not (p.get_contents() and p.get_contents().get_data().strip())]
        run = max((len(x) for x in _runs(blank)), default=0)
        r.add("WARN" if run > 2 or len(blank) > max(4, n // 10) else "PASS", "blank pages",
              f"{len(blank)} blank" + (f" (pages {spans(blank)})" if blank else ""), "KDP rejects «excessive» blank pages and gives no number")
    notes = [i for i, p in enumerate(pdf.pages, 1) if any(a.get_object().get("/Subtype") != "/Link" for a in (p.get("/Annots") or []))]
    if notes:
        r.add("FAIL", "comments", f"annotations on pages {spans(notes)}", "none")
    if pdf.outline:
        r.add("WARN", "bookmarks", "the PDF has bookmarks", "KDP lists bookmarks among the things to remove")
    r.add("PASS", "for the cover", f"spine {spine_width(n + n % 2, paper):.4f} in; full cover %.4f x %.4f in" % cover_size(w, h, n + n % 2, paper))
    return r


def _runs(numbers: list[int]) -> list[list[int]]:
    out: list[list[int]] = []
    for n in numbers:
        if out and n == out[-1][-1] + 1:
            out[-1].append(n)
        else:
            out.append([n])
    return out


def cover(path: str, trim: str, w: float, h: float, paper: str, pages: int) -> Report:
    r = Report(f"Cover {path}: {trim} in, {pages} pages, {paper} paper")
    pdf, sizes = open_pdf(path)
    if locked(r, pdf):
        return r
    pages_check(r, trim, pages, paper)
    pages += pages % 2
    r.add("PASS" if len(sizes) == 1 else "FAIL", "one page", str(len(sizes)), "back, spine and front in one single page")
    sp, (cw, ch) = spine_width(pages, paper), cover_size(w, h, pages, paper)
    got = sizes[0]
    diff = max(abs(got[0] - cw), abs(got[1] - ch))
    hint = ""
    if diff > PAGE_TOL and abs(got[1] - ch) <= PAGE_TOL:
        fits = [p for p in PAPERS if p != paper and abs(got[0] - cover_size(w, h, pages, p)[0]) <= PAGE_TOL]
        guess = (got[0] - 2 * BLEED - 2 * w) / SPINE[paper]
        hint = f"; it fits {' or '.join(fits)} paper" if fits else f"; it fits about {guess:.0f} pages" if guess > 0 else ""
    r.add("PASS" if diff <= PAGE_TOL else "WARN" if diff <= COVER_TOL else "FAIL", "cover size", f"{got[0]:.4f} x {got[1]:.4f} in{hint}", f"{cw:.4f} x {ch:.4f} in, spine {sp:.4f} in")
    fonts_check(r, path)
    images_check(r, path)
    text = words(path)
    if text is None:
        r.add("SKIP", "text position", "pdftotext (Poppler) is not available")
    elif diff > COVER_TOL or len(sizes) != 1:
        r.add("SKIP", "text position", "measured after the cover size is right")
    else:
        left = (got[0] - sp) / 2
        right = left + sp
        on_spine = [x for x in text[0] if left < (x[0] + x[2]) / 2 < right]
        if on_spine and pages < 79:
            r.add("FAIL", "spine text", f"\"{on_spine[0][4][:24]}\" on a book of {pages} pages", "no spine text under 79 pages")
        elif on_spine:
            gap, t = min((min(x[0] - left, right - x[2]), x[4]) for x in on_spine)
            # the measured box is the height of the font, a little more than the ink: a near miss is for the eye
            r.add("PASS" if gap >= SPINE_CLEAR else "WARN" if gap >= SPINE_FAIL else "FAIL", "spine text",
                  f"\"{t[:24]}\" is {gap:.3f} in from the fold" + (" (box of the font, the ink is a little smaller)" if gap < SPINE_CLEAR else ""),
                  f"{SPINE_CLEAR} in on each side")
        else:
            r.add("PASS", "spine text", "no live text on the spine")
        near = [x for x in text[0] if x not in on_spine and min(x[0], x[1], got[0] - x[2], got[1] - x[3]) < 2 * BLEED - TEXT_TOL]
        r.add("FAIL" if near else "PASS", "text and trim line", f"\"{near[0][4][:24]}\" is too close to the edge" if near else "front and back text keeps clear", "0.125 in inside the trim line")
    r.add("WARN", "look yourself", "text that is part of a picture, the barcode area, crop marks and flattened transparency are not measured here")
    return r


def kindle(path: str) -> Report:
    r = Report(f"Kindle cover {path}")
    try:
        from PIL import Image
    except ImportError:
        r.add("SKIP", "image", "Pillow is not installed")
        return r
    import os
    Image.MAX_IMAGE_PIXELS = 200_000_000
    with Image.open(path) as im:
        w, h, mode, kind = im.width, im.height, im.mode, im.format
    r.add("PASS" if kind in ("JPEG", "TIFF", "PNG", "GIF") else "FAIL", "format", str(kind), "JPEG preferred")
    r.add("FAIL" if h < 1000 or w < 625 or max(w, h) > 10000 else "PASS" if h >= 2500 else "WARN", "pixels", f"{w} wide x {h} high", "ideal 1600 x 2560; at least 625 x 1000; at most 10000 a side")
    r.add("PASS" if h / w >= 1.59 else "WARN", "proportion", f"{h / w:.2f} : 1", "1.6 : 1")
    r.add("PASS" if mode in ("RGB", "RGBA", "P", "L") else "WARN", "colour", mode, "RGB")
    mb = os.path.getsize(path) / 1e6
    r.add("PASS" if mb < 50 else "FAIL", "file size", f"{mb:.1f} MB", "under 50 MB")
    return r


def size(trim: str, w: float, h: float, pages: int, paper: str) -> Report:
    r = Report(f"Sizes for {trim} in, {pages} pages, {paper} paper")
    pages_check(r, trim, pages, paper)
    even = pages + pages % 2
    cw, ch = cover_size(w, h, even, paper)
    r.add("PASS", "spine", f"{spine_width(even, paper):.4f} in ({spine_width(even, paper) * 25.4:.2f} mm)")
    r.add("PASS", "full cover with bleed", f"{cw:.4f} x {ch:.4f} in, {round(cw * MIN_PPI)} x {round(ch * MIN_PPI)} px at {MIN_PPI} ppi")
    r.add("PASS", "interior page", f"no bleed {w:g} x {h:g} in; with bleed {w + BLEED:g} x {h + 2 * BLEED:g} in")
    r.add("PASS", "margins", f"inside {gutter(even):g} in; outside, top, bottom {OUTSIDE[False]:g} in, with bleed {OUTSIDE[True]:g} in")
    r.add("PASS", "spine text", "allowed" if even > 79 else "leave the spine without text")
    return r


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="what", required=True)
    for name in ("size", "interior", "cover", "kindle"):
        p = sub.add_parser(name)
        p.add_argument("--json", action="store_true")
        if name != "size":
            p.add_argument("file")
        if name != "kindle":
            p.add_argument("--trim", type=trim_of, required=True, help="inches, WxH, for example 6x9")
            p.add_argument("--paper", choices=PAPERS, required=True)
        if name in ("size", "cover"):
            p.add_argument("--pages", type=int, required=True, help="final page count of the interior")
        if name == "interior":
            p.add_argument("--bleed", action="store_true", help="pictures or colour run to the page edge")
    a = ap.parse_args(argv)
    try:
        if a.what == "size":
            r = size(*a.trim, a.pages, a.paper)
        elif a.what == "interior":
            r = interior(a.file, *a.trim, a.paper, a.bleed)
        elif a.what == "cover":
            r = cover(a.file, *a.trim, a.paper, a.pages)
        else:
            r = kindle(a.file)
    except ImportError:
        print("pypdf is missing: pip install pypdf", file=sys.stderr)
        return 2
    except Exception as e:  # noqa: BLE001 - a broken file is a result, not a crash
        print(f"cannot read the file: {type(e).__name__}: {e}", file=sys.stderr)
        return 2
    return r.show(a.json)


if __name__ == "__main__":
    sys.exit(main())
