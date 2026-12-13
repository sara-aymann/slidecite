from dotenv import load_dotenv

from slidecite.parse import load_folder
from slidecite.index import Index
from slidecite.answer import answer_question

load_dotenv()
idx = Index(load_folder("data"))

question = "How does forwarding reduce data hazards?"
res = answer_question(idx, question)

print("QUESTION:", question)
print("\nANSWER:" if res["found"] else "\nNOT FOUND IN YOUR MATERIAL:")
print(res["answer"])

print("\nWHERE THIS COMES FROM:")
for c in res["citations"]:
    print(f"  [{c['status']}] {c['file']} - {c['where']}, part {c['part']}")
    print(f"      \"{c['quote']}\"")

print("\nASSIGNMENTS THAT USE THIS:")
for link in res["assignment_links"]:
    print(f"  - {link['file']} - {link['where']}: {link['how']}")
if not res["assignment_links"]:
    print("  (none)")