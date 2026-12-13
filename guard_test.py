"""Test the quote checker on purpose, with a fake model that makes mistakes."""
from slidecite.parse import load_folder
from slidecite.index import Index
from slidecite.answer import answer_question

idx = Index(load_folder("data"))


def fake_llm(system, user):
    return """{"found": true, "answer": "test",
      "citations": [
        {"source": "L1", "part": 2, "quote": "also called bypassing"},
        {"source": "L1", "part": 2, "quote": "always fed back to the ALU inputs"},
        {"source": "L1", "part": 3, "quote": "forwarding makes the pipeline twice as fast"},
        {"source": "L9", "part": 1, "quote": "a tag that does not exist"}],
      "assignment_links": [{"source": "A1", "how": "test link"}]}"""


res = answer_question(idx, "How does forwarding reduce data hazards?", llm=fake_llm)
for c in res["citations"]:
    print(f"{c['status']:36} | {c['where']}, part {c['part']} | {c['quote']}")
print("links:", [(l["where"], l["how"]) for l in res["assignment_links"]])