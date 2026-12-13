"""Steps 3-4 - Ask the LLM, then check every citation against the real slide text."""
import json
import os
import re

from openai import OpenAI            # works with Gemini, OpenAI, Ollama... (set in .env)

SYSTEM_PROMPT = """You are a study assistant. Answer ONLY from the SOURCES below.
Sources tagged [L..] are lecture slides; sources tagged [A..] are assignment questions/answers.
Every line inside a source starts with a part number like (p2).

Rules:
1. Use only facts found in the sources. If the answer is not there, set "found" to false
   and say you could not find it in the material. Never use outside knowledge.
2. For every fact you use, add a citation with the source tag, the part number,
   and a SHORT quote copied word-for-word from that part.
3. In "assignment_links", list every [A..] source whose question or answer uses the same
   idea as your answer, and say in one sentence how it uses it. Use [] if none do.

Reply with JSON only, in exactly this shape:
{"found": true,
 "answer": "...",
 "citations": [{"source": "L1", "part": 3, "quote": "exact words"}],
 "assignment_links": [{"source": "A1", "how": "..."}]}"""


def build_sources(lectures, assignments):
    """Give each retrieved record a short tag (L1, L2, A1...) and number its parts."""
    tagged, blocks = {}, []
    for prefix, records in (("L", lectures), ("A", assignments)):
        for i, r in enumerate(records, start=1):
            tag = f"{prefix}{i}"
            tagged[tag] = r
            lines = "\n".join(f"  (p{p['n']}) {p['text']}" for p in r["parts"])
            blocks.append(f"[{tag}] {r['file']} - {r['label']}\n{lines}")
    return tagged, "\n\n".join(blocks)


def call_llm(system, user):
    client = OpenAI(base_url=os.getenv("LLM_BASE_URL"), api_key=os.getenv("LLM_API_KEY"))
    extra = {}
    if os.getenv("LLM_TEMPERATURE"):        # leave unset for Gemini 3; e.g. 0 for Ollama
        extra["temperature"] = float(os.getenv("LLM_TEMPERATURE"))
    resp = client.chat.completions.create(
        model=os.getenv("LLM_MODEL"),
        response_format={"type": "json_object"},
        messages=[{"role": "system", "content": system},
                  {"role": "user", "content": user}],
        **extra)
    return resp.choices[0].message.content


def parse_json(text):
    """Models sometimes wrap JSON in ```json fences or add a sentence - grab the {...}."""
    match = re.search(r"\{.*\}", text, re.DOTALL)
    return json.loads(match.group(0)) if match else {"found": False, "answer": text,
                                                     "citations": [], "assignment_links": []}