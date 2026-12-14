# SlideCite

**Ask questions about your lecture slides and assignments. Every answer shows the exact slide, part and quote it came from, and every quote is checked by code.**

<!-- DEMO VIDEO: when editing this file on GitHub, drag your demo .mp4 onto this line -->

Before an exam, finding one definition in an 80-slide PDF means a lot of scrolling. SlideCite lets you ask in plain English and answers **only from your own course material**. It tells you where each fact came from, down to the bullet point, highlights it on the slide, and lists the assignment questions that use the same idea. If the answer isn't in your files, it says so instead of guessing.

## Features

- **Cited answers:** every fact points to a file, slide number, part number and a word-for-word quote.
- **Quote checker:** each quote is verified against the real slide text. Wrong part numbers are corrected, and quotes that don't exist on the slide are flagged.
- **Highlighted slides:** for PDF slides, the app shows the slide with the quoted words highlighted.
- **Assignment links:** lists the exercises, down to sub-questions like *Exercise 1C*, that use the same idea, and how.
- **Says "not found"** for questions your material doesn't cover.
- **Hybrid search:** meaning-based search (embeddings) plus keyword search (BM25), merged with Reciprocal Rank Fusion.
- **Works with any LLM:** Gemini, OpenAI, or a local model through Ollama. You switch by editing `.env`.

## Quickstart

Requires **Python 3.11–3.13**.

```bash
git clone https://github.com/YOUR-USERNAME/slidecite.git
cd slidecite
python -m venv .venv
.venv\Scripts\activate            # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env            # macOS/Linux: cp .env.example .env
```

Open `.env` and add your API key (see [Choosing a model](#choosing-a-model)). Then:

```bash
streamlit run app.py
```

Upload your slides and assignments in the sidebar and click **Build index**. To try it straight away, upload the two demo files in [`sample_data/`](sample_data) and ask *"How does forwarding help with data hazards?"*.

**File tips**

- Slides: **PDF** works best (it enables highlighting). PowerPoint `.pptx` also works.
- Assignments (PDF or Word): the file name must contain *assign*, *sheet*, *hw* or *homework*. Questions should start with labels like `Exercise 1`, `Q1` or `Question 1`. Sub-questions like `A)` or `(b)` are split into their own chunks automatically.

## Choosing a model

`.env` holds three settings, so you can switch provider without touching the code:

| Provider | `LLM_BASE_URL` | `LLM_MODEL` |
|---|---|---|
| Google Gemini (free tier available) | `https://generativelanguage.googleapis.com/v1beta/openai/` | e.g. `gemini-3.5-flash-lite` |
| OpenAI (paid) | `https://api.openai.com/v1` | a current model from OpenAI's docs |
| Ollama (local, free, private) | `http://localhost:11434/v1` | e.g. `qwen3:8b`, and also set `LLM_TEMPERATURE=0` |

**Privacy:** the text of the retrieved slides is sent to the LLM provider you choose. For fully local use, choose Ollama.

## How it works

```
 Files ──► Parse ──► Index ──► Search ──► LLM ──► Verify ──► App
```

1. **Parse** (`slidecite/parse.py`): PyMuPDF, python-pptx and python-docx turn files into records: one per slide or per (sub-)exercise, each split into numbered parts, with page positions for highlighting.
2. **Index** (`slidecite/index.py`): each record is embedded with `all-MiniLM-L6-v2` (through ChromaDB) and added to a BM25 keyword index.
3. **Search:** exact cosine similarity plus BM25, merged with Reciprocal Rank Fusion. The top 4 slides and top 3 assignment questions go to the model.
4. **Answer** (`slidecite/answer.py`): a strict prompt. Use only the sources, cite source, part and an exact quote for every fact, list related assignment questions, and reply in JSON.
5. **Verify:** each quote is fuzzy-matched (rapidfuzz) against the part it cites. It's marked *verified*, *part corrected*, or *not found*.
6. **Show** (`app.py`): a Streamlit web app.

## Results

Evaluated on one 86-slide computer architecture lecture plus one assignment, with **20 hand-written questions** (reworded, not copied from the slides) and **3 off-topic questions**, using `gemini-3.5-flash-lite`.

| Metric | Result |
|---|---|
| Right slide in the top 4 search results (hit rate @4) | **20/20 (100%)** |
| Mean reciprocal rank (1.00 = right slide always first) | **0.87** |
| Answers citing the right slide | **20/20 (100%)** |
| Citations passing the quote check | **34/34 (100%)** |
| Off-topic questions answered with "not found" | **3/3** |

This is a small test set on one lecture, so treat it as a sanity check rather than a benchmark.

Run the evaluation on your own material: write questions in `eval/questions.jsonl`, then run `python -m eval.run_eval` (search only) or `python -m eval.run_eval --llm` (full answers).

## What I learned building it

- **Measure before trusting.** The first evaluation runs gave different results for the same question. The cause was Chroma's *approximate* nearest-neighbour search (HNSW), which changes slightly every time the index is rebuilt. For a course-sized collection, exact search is only milliseconds, so I switched to it, and results became identical across runs.
- **Parsers must match real documents.** Assignments label questions as "Exercise 1" with sub-parts "A)", "B)", and solution sections repeat those labels. The parser splits sub-questions and merges repeated labels, so each question stays together with its answer.
- **Don't trust the model's citations, check them.** The model must quote its sources word for word, and code verifies every quote before it is shown.

## Testing

```bash
python -m pytest -q          # unit tests: parsing, assignment splitting, quote checker
```

## Limitations

- Text inside images, diagrams and equation objects isn't read, so neither is a scanned PDF.
- Highlighting works for PDF slides only.
- The PowerPoint reader skips tables and grouped shapes. Exporting slides to PDF avoids this.
- The default embedding model is English-focused.
- It's designed as a single-user local app (uploads are stored in `data/`).

## Roadmap

- Reranking with a cross-encoder
- OCR and a vision model for scanned slides and diagrams
- Multilingual embeddings (e.g. Arabic and German slides)
- Quiz mode: practice questions generated from a lecture, each with its slide citation
- A hosted demo with per-user sessions

## Project structure

```
slidecite/
├── app.py                  # Streamlit web app
├── slidecite/
│   ├── parse.py            # files → slides / exercises → numbered parts
│   ├── index.py            # embeddings + BM25, hybrid search
│   └── answer.py           # prompt, LLM call, quote checker
├── eval/                   # evaluation questions and script
├── tests/                  # unit tests
├── sample_data/            # demo slides and assignment (free to use)
├── requirements.txt
└── .env.example
```

## License

MIT
