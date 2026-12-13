"""Step 1 - Turn slides and assignments into small, labelled pieces ("parts")."""
import re
from pathlib import Path

import pymupdf                    # pip install pymupdf
from pptx import Presentation     # pip install python-pptx
import docx                       # pip install python-docx


def clean(text: str) -> str:
    return " ".join(text.split())            # squash newlines / double spaces


# ---------- LECTURE SLIDES ----------
def parse_slides_pdf(path):
    """One record per slide. Each text block on the slide becomes a numbered part,
    and we keep its position (bbox) so the UI can highlight it later."""
    doc = pymupdf.open(path)
    records = []
    for slide_no, page in enumerate(doc, start=1):
        parts = []
        for x0, y0, x1, y1, text, _, block_type in page.get_text("blocks", sort=True):
            text = clean(text)
            if block_type == 0 and text:      # 0 = text, 1 = image
                parts.append({"n": len(parts) + 1, "text": text,
                              "bbox": [x0, y0, x1, y1]})
        records.append({"kind": "lecture", "file": Path(path).name,
                        "loc": slide_no, "page": slide_no,
                        "label": f"Slide {slide_no}", "parts": parts})
    return records


def parse_slides_pptx(path):
    """Same output shape for PowerPoint files (no bbox; tip: export to PDF instead)."""
    records = []
    for slide_no, slide in enumerate(Presentation(path).slides, start=1):
        parts = []
        for shape in slide.shapes:
            if shape.has_text_frame:
                for para in shape.text_frame.paragraphs:
                    text = clean("".join(run.text for run in para.runs))
                    if text:
                        parts.append({"n": len(parts) + 1, "text": text, "bbox": None})
        if slide.has_notes_slide:                         # speaker notes = bonus info
            notes = clean(slide.notes_slide.notes_text_frame.text)
            if notes:
                parts.append({"n": len(parts) + 1, "text": "Notes: " + notes, "bbox": None})
        records.append({"kind": "lecture", "file": Path(path).name,
                        "loc": slide_no, "page": slide_no,
                        "label": f"Slide {slide_no}", "parts": parts})
    return records


# ---------- ASSIGNMENTS ----------
# Matches "Q1", "Question 1:", "Exercise 1", "Ex. 1", "Problem 1" at the start of a line.
Q_RE = re.compile(r"^\s*(Q(?:uestion)?|Exercise|Ex\.?|Problem)\s*(\d+)\b", re.IGNORECASE)
# Matches sub-questions like "A) ...", "b) ...", "(c) ..." at the start of a line.
SUB_RE = re.compile(r"^\s*\(?([A-Ha-h])\)\s")

def assignment_lines(path):
    """Yield (page_number, line) pairs. DOCX has no real pages, so page = None."""
    if path.suffix.lower() == ".pdf":
        for page_no, page in enumerate(pymupdf.open(path), start=1):
            for line in page.get_text().splitlines():
                if line.strip():
                    yield page_no, line.strip()
    elif path.suffix.lower() == ".docx":
        for para in docx.Document(path).paragraphs:
            if para.text.strip():
                yield None, para.text.strip()


def parse_assignment(path):
    """One record per exercise, and one per sub-question (A, B, C...) inside it.
    If the same label shows up again (e.g. in a solutions section), its lines are
    added to the existing record, so question and answer stay together."""
    path = Path(path)
    by_loc, current, q, word = {}, None, None, None
    for page_no, line in assignment_lines(path):
        m = Q_RE.match(line)                       # "Exercise 1"
        s = SUB_RE.match(line) if current else None  # "A) ..." inside an exercise
        if m or s:
            if m:                                  # an exercise heading
                q = int(m.group(2))
                word = m.group(1).rstrip(".").title()          # "Exercise", "Question"...
                loc = str(q)                                    # "1"
            else:                                  # a sub-question
                loc = f"{q}{s.group(1).upper()}"                # "1A", "1B"...
            if loc not in by_loc:                  # first time: start a new record
                where = f"{word} {loc}" + (f" (page {page_no})" if page_no else "")
                by_loc[loc] = {"kind": "assignment", "file": path.name, "loc": loc,
                               "page": page_no, "label": where, "parts": []}
            current = by_loc[loc]                  # seen before: keep adding to it
        if current:                                # skip text before the first exercise
            current["parts"].append({"n": len(current["parts"]) + 1,
                                     "text": clean(line), "bbox": None})
    return list(by_loc.values())

# ---------- ONE ENTRY POINT ----------
def load_folder(folder):
    """Files with 'assign', 'sheet' or 'hw' in the name are treated as assignments."""
    records = []
    for path in sorted(Path(folder).iterdir()):
        is_assignment = re.search(r"assign|sheet|hw|homework", path.name, re.I)
        if path.suffix.lower() in (".pdf", ".docx") and is_assignment:
            records += parse_assignment(path)
        elif path.suffix.lower() == ".pdf":
            records += parse_slides_pdf(path)
        elif path.suffix.lower() == ".pptx":
            records += parse_slides_pptx(path)
    for r in records:                             # unique id + searchable text
        r["id"] = f"{r['file']}::{r['loc']}"
        r["text"] = "\n".join(p["text"] for p in r["parts"])
    return records


if __name__ == "__main__":
    import sys
    for r in load_folder(sys.argv[1]):
        print(f"\n== {r['file']} | {r['label']} ({r['kind']})")
        for p in r["parts"]:
            print(f"   part {p['n']}: {p['text'][:80]}")