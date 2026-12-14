"""Day 5 - The web app. Run with:  streamlit run app.py"""
from pathlib import Path

import pymupdf
import streamlit as st
from dotenv import load_dotenv

from slidecite.answer import answer_question
from slidecite.index import Index
from slidecite.parse import load_folder

load_dotenv()                                   # reads your LLM settings from .env
st.set_page_config(page_title="SlideCite", layout="wide")
st.title("SlideCite")
st.caption("Answers from your lecture slides and assignments - with the exact slide, part and quote.")

DATA = Path("data")
DATA.mkdir(exist_ok=True)


def build_index():
    with st.spinner("Reading your files..."):
        st.session_state.index = Index(load_folder(DATA))


# ---------- SIDEBAR: your files ----------
with st.sidebar:
    st.header("Your material")
    uploads = st.file_uploader("Add slides (PDF/PPTX) or assignments (PDF/DOCX)",
                               type=["pdf", "pptx", "docx"], accept_multiple_files=True)
    st.caption("Assignment file names must contain assign, sheet, hw or homework.")
    if st.button("Build index"):
        for f in uploads or []:
            (DATA / f.name).write_bytes(f.getbuffer())
        build_index()
    files = sorted(p.name for p in DATA.iterdir() if p.suffix.lower() in (".pdf", ".pptx", ".docx"))
    st.write("**Files in data/:**")
    for name in files:
        st.write("- " + name)

# load what is already in data/ the first time the page opens
if "index" not in st.session_state and files:
    build_index()


def show_page(file, page_no, quote, bbox):
    """Draw the PDF page and highlight the quoted words in yellow."""
    page = pymupdf.open(DATA / file)[page_no - 1]
    rects = page.search_for(quote)
    if not rects and bbox:                       # fall back to the whole part's box
        rects = [pymupdf.Rect(bbox)]
    for rect in rects:
        page.add_highlight_annot(rect)
    st.image(page.get_pixmap(dpi=110).tobytes("png"))


# ---------- MAIN: ask a question ----------
question = st.chat_input("Ask a question about your lectures...")
if question:
    if "index" not in st.session_state:
        st.warning("Add at least one file in the sidebar and click 'Build index' first.")
        st.stop()
    st.chat_message("user").write(question)
    with st.chat_message("assistant"):
        try:
            with st.spinner("Searching your slides and asking the model..."):
                res = answer_question(st.session_state.index, question)
        except Exception as e:                   # e.g. wrong API key, timeout, no internet
            st.error(f"Something went wrong: {e}")
            st.stop()

        if not res["found"]:
            st.info(res["answer"] or "I could not find this in your material.")
            st.stop()
        st.write(res["answer"])

        st.subheader("Where this comes from")
        for c in res["citations"]:
            ok = c["status"].startswith("verified")
            label = f"{'OK' if ok else 'CHECK'} | {c['file']} - {c['where']}, part {c['part']}"
            with st.expander(label, expanded=ok and c is res["citations"][0]):
                st.markdown(f"> {c['quote']}")
                st.caption(c["status"])
                if not ok:
                    st.error("This quote was not found on that slide - don't rely on it.")
                elif c["file"].lower().endswith(".pdf") and c["page"]:
                    show_page(c["file"], c["page"], c["quote"], c["bbox"])
                else:
                    st.caption("Slide preview with highlight is available for PDF files.")

        st.subheader("Assignments that use this")
        if not res["assignment_links"]:
            st.caption("No assignment question uses this idea.")
        for link in res["assignment_links"]:
            st.markdown(f"- **{link['file']} - {link['where']}**: {link['how']}")