import importlib.util
import zlib
from pathlib import Path

spec = importlib.util.spec_from_file_location("ol", Path(__file__).parents[1] / "scripts/overleaf.py")
ol = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ol)


def test_parse_frames():
    assert ol.parse_frames("1::") == ["1::"]
    two = "�3�1::�8�5:::{}xx"
    assert ol.parse_frames(two) == ["1::", "5:::{}xx"]


def test_pdf_pages_plain_and_compressed():
    plain = b"%PDF-1.4\n1 0 obj<</Type /Pages /Count 2>>\n2 0 obj<</Type /Page>>\n3 0 obj<</Type/Page>>"
    assert ol.pdf_pages(plain) == 2
    objstm = zlib.compress(b"<</Type /Page /Parent 1 0 R>> <</Type /Page>> <</Type /Page>> <</Type /Pages>>")
    assert ol.pdf_pages(b"%PDF-1.5\nstream\n" + objstm + b"endstream") == 3


def test_multipart_contains_fields():
    body, ctype = ol.multipart({"name": "a.tex"}, "qqfile", "a.tex", b"\\x")
    b = ctype.split("boundary=")[1]
    assert body.startswith(f"--{b}".encode()) and b'name="qqfile"; filename="a.tex"' in body and body.endswith(f"--{b}--\r\n".encode())


def test_find_doc():
    find_doc = ol.find_doc
    tree = {"docs": [{"_id": "a", "name": "main.tex"}, {"_id": "b", "name": "main-vi.tex"}],
            "folders": [{"name": "sec", "docs": [{"_id": "c", "name": "intro.tex"}], "folders": []}]}
    assert find_doc(tree, "main-vi.tex") == "b"
    assert find_doc(tree, "sec/intro.tex") == "c"
    assert find_doc(tree, "x.tex") is None
