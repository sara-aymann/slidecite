from slidecite.parse import load_folder
from slidecite.index import Index

idx = Index(load_folder("data"))

questions = [
    "What are the three classes of pipeline hazards?",   # should find Slide 61
    "How does forwarding reduce data hazards?",          # should find Slide 70
    "How does a 2-bit branch predictor work?",           # should find Slide 78
]

for q in questions:
    print("\nQ:", q)
    for r in idx.search(q, k=4, kind="lecture"):
        print("   lecture    ->", r["label"])
    for r in idx.search(q, k=2, kind="assignment"):
        print("   assignment ->", r["label"])