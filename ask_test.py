import json
from dotenv import load_dotenv

from slidecite.parse import load_folder
from slidecite.index import Index
from slidecite.answer import SYSTEM_PROMPT, build_sources, call_llm, parse_json

load_dotenv()                                   # reads your settings from .env
idx = Index(load_folder("data"))

question = "What is the capital of France?"
lectures = idx.search(question, k=4, kind="lecture")
assignments = idx.search(question, k=3, kind="assignment")
tagged, sources = build_sources(lectures, assignments)

raw = call_llm(SYSTEM_PROMPT, f"SOURCES:\n{sources}\n\nQUESTION: {question}")
result = parse_json(raw)

print("Tags sent to the model:")
for tag, r in tagged.items():
    print(f"   {tag} = {r['file']} - {r['label']}")
print("\nModel's reply:")
print(json.dumps(result, indent=2, ensure_ascii=False))