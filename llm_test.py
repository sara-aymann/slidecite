import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()                       # reads the 3 settings from .env
client = OpenAI(base_url=os.getenv("LLM_BASE_URL"), api_key=os.getenv("LLM_API_KEY"))

resp = client.chat.completions.create(
    model=os.getenv("LLM_MODEL"),
    messages=[{"role": "user", "content": "In one sentence, what is pipelining in a CPU?"}])

print(resp.choices[0].message.content)