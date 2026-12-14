"""Steps 2-3 - Build the search index and find the best slides/questions for a query."""
import json
import re

import chromadb                       # pip install chromadb
import numpy as np
from chromadb.utils.embedding_functions import DefaultEmbeddingFunction
from rank_bm25 import BM25Okapi       # pip install rank-bm25


def tokenize(text):
    return re.findall(r"\w+", text.lower())


class Index:
    def __init__(self, records, db_path="index_db", embedding_function=None):
        self.records = {r["id"]: r for r in records}
        self.ids = [r["id"] for r in records]
        # the embedding model (default: all-MiniLM-L6-v2, downloaded once)
        self.embed = embedding_function or DefaultEmbeddingFunction()
        client = chromadb.PersistentClient(path=db_path)
        self.col = client.get_or_create_collection(
            "slides", configuration={"hnsw": {"space": "cosine"}}, embedding_function=self.embed)
        self.col.upsert(
            ids=self.ids,
            documents=[r["text"] for r in records],
            metadatas=[{"kind": r["kind"], "file": r["file"], "loc": r["loc"],
                        "label": r["label"], "parts": json.dumps(r["parts"])}
                       for r in records])
        # remove anything left over from files you deleted, so the index matches data/
        stale = set(self.col.get(include=[])["ids"]) - set(self.records)
        if stale:
            self.col.delete(ids=list(stale))
        # load every chunk's vector into one matrix, for exact (not approximate) search
        got = self.col.get(ids=self.ids, include=["embeddings"])
        vectors = dict(zip(got["ids"], got["embeddings"]))
        self.matrix = np.array([vectors[i] for i in self.ids], dtype=float)
        self.matrix /= np.linalg.norm(self.matrix, axis=1, keepdims=True) + 1e-12
        # keyword index (catches exact terms like "CYP3A4" or "Tomasulo")
        self.bm25 = BM25Okapi([tokenize(r["text"]) for r in records])

    def semantic(self, query, k, kind):
        """Cosine similarity between the question and EVERY chunk - exact and repeatable."""
        q = np.array(self.embed([query])[0], dtype=float)
        q /= np.linalg.norm(q) + 1e-12
        order = np.argsort(-(self.matrix @ q), kind="stable")
        return [self.ids[i] for i in order if self.records[self.ids[i]]["kind"] == kind][:k]

    def keyword(self, query, k, kind):
        scores = self.bm25.get_scores(tokenize(query))
        ranked = sorted(zip(self.ids, scores), key=lambda x: -x[1])
        return [i for i, s in ranked if s > 0 and self.records[i]["kind"] == kind][:k]

    def search(self, query, k=4, kind="lecture"):
        """Hybrid search: merge both ranked lists with Reciprocal Rank Fusion."""
        fused = {}
        for ranked in (self.semantic(query, 10, kind), self.keyword(query, 10, kind)):
            for rank, rid in enumerate(ranked):
                fused[rid] = fused.get(rid, 0) + 1 / (60 + rank)
        best = sorted(fused, key=fused.get, reverse=True)[:k]
        return [self.records[i] for i in best]