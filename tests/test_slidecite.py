"""Day 6 - Automated tests. Run with:  python -m pytest -q"""
import pymupdf

from slidecite.answer import verify
from slidecite.parse import load_folder


def make_pdf(path, pages):
    """Create a small PDF: one list of lines per page."""
    doc = pymupdf.open()
    for lines in pages:
        page = doc.new_page()
        for i, line in enumerate(lines):
            page.insert_text((72, 72 + i * 60), line)    # far apart = separate blocks
    doc.save(path)


def test_slides_get_numbers_and_parts(tmp_path):
    make_pdf(tmp_path / "lecture.pdf", [["Intro"], ["Pipeline hazards", "Structural hazards", "Data hazards"]])
    slide2 = next(r for r in load_folder(tmp_path) if r["id"] == "lecture.pdf::2")
    assert slide2["label"] == "Slide 2"
    assert [p["text"] for p in slide2["parts"]] == ["Pipeline hazards", "Structural hazards", "Data hazards"]


def test_assignment_split_and_merge(tmp_path):
    make_pdf(tmp_path / "assignment.pdf", [
        ["Exercise 1", "Consider the code", "A) List the dependencies", "B) Show the timing"],
        ["Exercise 2", "What is a hazard?", "Solutions", "Exercise 1", "A) R1 depends on LD"]])
    recs = [r for r in load_folder(tmp_path) if r["kind"] == "assignment"]
    labels = [r["label"] for r in recs]
    assert labels == ["Exercise 1 (page 1)", "Exercise 1A (page 1)", "Exercise 1B (page 1)", "Exercise 2 (page 2)"]
    ex1a = next(r for r in recs if r["loc"] == "1A")
    assert "A) R1 depends on LD" in ex1a["text"]                 # answer merged into 1A
    assert len({r["id"] for r in recs}) == len(recs)             # no duplicate ids


def test_quote_checker():
    rec = {"parts": [{"n": 1, "text": "Forwarding", "bbox": None},
                     {"n": 2, "text": "A hardware technique, also called bypassing", "bbox": None}]}
    assert verify({"part": 2, "quote": "also called bypassing"}, rec)[0] == "verified"
    status, part = verify({"part": 1, "quote": "also called bypassing"}, rec)
    assert status == "verified (part corrected)" and part["n"] == 2
    assert verify({"part": 2, "quote": "makes the CPU twice as fast"}, rec)[0].startswith("NOT FOUND")
    assert verify({"part": 2, "quote": "also called bypassing and it is always free"}, rec)[0].startswith("NOT FOUND")