"""python3 -m pytest tests -q      needs pypdf, reportlab, Pillow and Poppler"""
import io, os, sys
import pytest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import kdp_check as K
from PIL import Image
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
import reportlab

FONT = os.path.join(os.path.dirname(reportlab.__file__), "fonts", "Vera.ttf")
pdfmetrics.registerFont(TTFont("V", FONT))
IN = 72


def book(path, n=40, w=6, h=9, x=1.0, y=1.0, font="V", ppi=None, blank=()):
    c = canvas.Canvas(str(path), pagesize=(w * IN, h * IN), initialFontName=font)
    for i in range(1, n + 1):
        if i not in blank:
            c.setFont(font, 11)
            c.drawString((x(i) if callable(x) else x) * IN, y * IN, f"Page {i}")
            if ppi and i == 3:
                b = io.BytesIO(); Image.new("RGB", (2 * ppi, 2 * ppi), "red").save(b, "PNG"); b.seek(0)
                c.drawImage(ImageReader(b), 2 * IN, 3 * IN, 2 * IN, 2 * IN)
        c.showPage()
    c.save()
    return str(path)


def wrap(path, w, h, texts=()):
    c = canvas.Canvas(str(path), pagesize=(w * IN, h * IN), initialFontName="V")
    for x, y, t, size in texts:
        c.setFont("V", size); c.drawString(x * IN, y * IN, t)
    c.showPage(); c.save()
    return str(path)


def st(r, check):
    return next(x["status"] for x in r.rows if x["check"] == check)


def msg(r, check):
    return next(x["measured"] for x in r.rows if x["check"] == check)


def test_official_example_and_all_papers():
    assert K.cover_size(6, 9, 300, "cream") == pytest.approx((13.0, 9.25))
    assert K.spine_width(300, "white") == pytest.approx(0.6756)
    assert K.spine_width(300, "groundwood") == pytest.approx(0.705)
    assert [K.gutter(n) for n in (24, 150, 151, 300, 301, 500, 501, 700, 701, 828)] == [.375, .375, .5, .5, .625, .625, .75, .75, .875, .875]


def test_good_interior(tmp_path):
    r = K.interior(book(tmp_path / "a.pdf", ppi=300), "6x9", 6, 9, "cream", False)
    assert not r.failed, r.rows


def test_wrong_page_size_names_bleed(tmp_path):
    r = K.interior(book(tmp_path / "a.pdf", w=6.125, h=9.25), "6x9", 6, 9, "cream", False)
    assert st(r, "page size") == "FAIL" and "with bleed" in msg(r, "page size")
    assert not K.interior(book(tmp_path / "b.pdf", w=6.125, h=9.25), "6x9", 6, 9, "cream", True).failed


def test_page_count_and_paper(tmp_path):
    assert st(K.interior(book(tmp_path / "a.pdf", n=20), "6x9", 6, 9, "white", False), "page count") == "FAIL"
    assert st(K.interior(book(tmp_path / "b.pdf", n=40), "6x9", 6, 9, "standard-color", False), "page count") == "FAIL"
    assert st(K.size("8.27x11.69", 8.27, 11.69, 100, "standard-color"), "paper") == "FAIL"


def test_inside_margin_follows_left_and_right_pages(tmp_path):
    r = K.interior(book(tmp_path / "a.pdf", x=0.30), "6x9", 6, 9, "white", False)
    assert st(r, "inside margin") == "FAIL" and "1, 3, 5" in msg(r, "inside margin")     # left edge = inside on odd pages only
    assert st(r, "outside, top and bottom margin") == "PASS"
    r = K.interior(book(tmp_path / "b.pdf", x=lambda i: 1 if i % 2 else 0.1), "6x9", 6, 9, "white", False)
    assert st(r, "outside, top and bottom margin") == "FAIL" and st(r, "inside margin") == "PASS"


def test_fonts_pictures_blanks(tmp_path):
    assert st(K.interior(book(tmp_path / "a.pdf", font="Helvetica"), "6x9", 6, 9, "white", False), "fonts embedded") == "FAIL"
    r = K.interior(book(tmp_path / "b.pdf", ppi=150), "6x9", 6, 9, "white", False)
    assert st(r, "image resolution") == "FAIL" and "150 ppi" in msg(r, "image resolution")
    r = K.interior(book(tmp_path / "c.pdf", blank=(36, 37, 38, 39, 40)), "6x9", 6, 9, "white", False)
    assert st(r, "blank pages") == "WARN" and "36-40" in msg(r, "blank pages")


def test_long_font_names_do_not_shift_the_columns(monkeypatch):
    head = "name                                 type              encoding         emb sub uni object ID\n" + "-" * 90 + "\n"
    for emb, want in (("yes", "PASS"), ("no ", "FAIL")):
        monkeypatch.setattr(K, "tool", lambda *a: head + f"QVFLPP+EBGaramond12-Regular-Identity-H CID Type 0C       Identity-H       {emb} yes yes    128  0\n")
        r = K.Report("x"); K.fonts_check(r, "x"); assert st(r, "fonts embedded") == want


def test_locked_file(tmp_path):
    from pypdf import PdfReader, PdfWriter
    w = PdfWriter(clone_from=PdfReader(book(tmp_path / "a.pdf"))); w.encrypt("x")
    w.write(str(tmp_path / "l.pdf"))
    assert st(K.interior(str(tmp_path / "l.pdf"), "6x9", 6, 9, "white", False), "file security") == "FAIL"


def test_cover_size_and_wrong_paper(tmp_path):
    cw, ch = K.cover_size(6, 9, 300, "cream")
    ok = wrap(tmp_path / "a.pdf", cw, ch, [(8, 7, "Title", 30), (1, 7, "Back", 10)])
    assert not K.cover(ok, "6x9", 6, 9, "cream", 300).failed
    r = K.cover(ok, "6x9", 6, 9, "white", 300)
    assert st(r, "cover size") == "FAIL" and "cream" in msg(r, "cover size")
    r = K.cover(ok, "6x9", 6, 9, "cream", 200)
    assert st(r, "cover size") == "FAIL" and "300 pages" in msg(r, "cover size")


def test_spine_text_rules(tmp_path):
    cw, ch = K.cover_size(6, 9, 60, "cream")
    r = K.cover(wrap(tmp_path / "a.pdf", cw, ch, [(6.17, 5, "ab", 4)]), "6x9", 6, 9, "cream", 60)
    assert st(r, "spine text") == "FAIL"
    cw, ch = K.cover_size(6, 9, 300, "cream")
    assert st(K.cover(wrap(tmp_path / "b.pdf", cw, ch, [(6.3, 5, "Book", 10)]), "6x9", 6, 9, "cream", 300), "spine text") == "PASS"
    assert st(K.cover(wrap(tmp_path / "c.pdf", cw, ch, [(6.13, 5, "Book", 10)]), "6x9", 6, 9, "cream", 300), "spine text") == "FAIL"
    assert st(K.cover(wrap(tmp_path / "d.pdf", cw, ch, [(0.15, 5, "Edge", 10)]), "6x9", 6, 9, "cream", 300), "text and trim line") == "FAIL"


def test_kindle_cover(tmp_path):
    def s(w, h):
        p = tmp_path / f"{w}.jpg"; Image.new("RGB", (w, h)).save(p); return st(K.kindle(str(p)), "pixels")
    assert [s(1600, 2560), s(1000, 1600), s(500, 800)] == ["PASS", "WARN", "FAIL"]


def test_command_line(tmp_path, capsys):
    f = book(tmp_path / "a.pdf")
    assert K.main(["interior", f, "--trim", "6x9", "--paper", "cream"]) == 0
    assert K.main(["interior", f, "--trim", "5x8", "--paper", "cream", "--json"]) == 1
    (tmp_path / "x.pdf").write_text("no pdf")
    assert K.main(["interior", str(tmp_path / "x.pdf"), "--trim", "6x9", "--paper", "cream"]) == 2
