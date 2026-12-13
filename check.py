from collections import Counter
from slidecite.parse import load_folder

records = load_folder("data")
print(Counter((r["file"], r["kind"]) for r in records))

ids = Counter(r["id"] for r in records)
print([i for i, n in ids.items() if n > 1] or "no duplicates")
