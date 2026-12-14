"""Day 6 - Measure SlideCite.
   python -m eval.run_eval          -> search only (fast, free)
   python -m eval.run_eval --llm    -> also asks the model every question (slower)"""
import json
import sys
import time
from pathlib import Path

from dotenv import load_dotenv

from slidecite.answer import answer_question
from slidecite.index import Index
from slidecite.parse import load_folder

load_dotenv()
index = Index(load_folder("data"))
questions = [json.loads(line) for line in open("eval/questions.jsonl", encoding="utf-8") if line.strip()]
in_scope = [q for q in questions if q["slide"] is not None]
out_scope = [q for q in questions if q["slide"] is None]


def same_slide(record_or_cite, item):
    """Compare by file name without extension, so lecture.pptx and lecture.pdf both count."""
    file = record_or_cite["file"]
    slide = record_or_cite.get("loc", record_or_cite.get("page"))
    return Path(file).stem == Path(item["file"]).stem and slide == item["slide"]


def ask(question, tries=3):
    """Ask the model; if the internet drops, wait and try again instead of crashing."""
    for attempt in range(1, tries + 1):
        try:
            return answer_question(index, question)
        except Exception as e:
            print(f"      ({type(e).__name__} - try {attempt}/{tries}, waiting 20 s...)")
            time.sleep(20)
    return None


# ---------- 1. SEARCH: is the right slide in the top 4? ----------
hits, rr = 0, 0.0
print("SEARCH (right slide in top 4?)")
for item in in_scope:
    top = index.search(item["q"], k=4, kind="lecture")
    rank = next((i for i, r in enumerate(top, start=1) if same_slide(r, item)), None)
    hits += rank is not None
    rr += 1 / rank if rank else 0
    print(f"  {'HIT  #' + str(rank) if rank else 'MISS   '}  {item['q']}")
print(f"\nHit rate @4: {hits}/{len(in_scope)} = {hits / len(in_scope):.0%}")
print(f"MRR:         {rr / len(in_scope):.2f}   (1.00 = right slide always first)")

if "--llm" not in sys.argv:
    sys.exit()

# ---------- 2. ANSWERS: right slide cited? quotes verified? refuses off-topic? ----------
print("\nANSWERS (asking the model - one question every few seconds)")
cited_right, verified, total_cites, refused, answered, skipped = 0, 0, 0, 0, 0, 0
for item in in_scope + out_scope:
    res = ask(item["q"])
    time.sleep(5)                                  # be gentle with free-tier rate limits
    if res is None:
        skipped += 1
        print(f"  SKIPPED (no connection)  {item['q']}")
        continue
    if item["slide"] is None:
        refused += not res["found"]
        print(f"  {'REFUSED ' if not res['found'] else 'ANSWERED'}  (off-topic) {item['q']}")
        continue
    answered += 1
    ok = any(same_slide(c, item) for c in res["citations"])
    cited_right += ok
    total_cites += len(res["citations"])
    verified += sum(c["status"].startswith("verified") for c in res["citations"])
    print(f"  {'CITED RIGHT SLIDE' if ok else 'OTHER SLIDE      '}  {item['q']}")

print(f"\nCited the right slide:       {cited_right}/{answered} = {cited_right / max(answered, 1):.0%}")
print(f"Citations verified:          {verified}/{total_cites} = {verified / max(total_cites, 1):.0%}")
print(f"Refused off-topic questions: {refused}/{len(out_scope)}")
if skipped:
    print(f"Skipped (connection):        {skipped} - run again to include them")