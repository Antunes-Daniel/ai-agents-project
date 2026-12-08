"""The index and the two retrievers. TODO 3.

Chroma is a black box here, exactly as the syllabus asks. You put vectors in
with metadata and you get ranked ids out. What is worth your attention is
what you put in and how you score what comes back.

Two retrievers, because block 2 compares them:

  dense     embeddings, cosine similarity. Good at meaning, indifferent to
            exact strings.
  keyword   term overlap. The reverse. Deliberately crude, so it is obvious
            what it is doing.
"""

from __future__ import annotations

import json
import re
import urllib.request

from chunking import Chunk

from project.models import EMBED, OLLAMA_URL

EMBED_MODEL = EMBED.name


def embed(texts: list[str], batch: int = 32) -> list[list[float]]:
    """TODO 3a. Embed a list of texts, in batches.

    One call per chunk is the obvious version and it is roughly thirty times
    slower on this corpus. The endpoint takes a list, so give it one.

    POST to f"{OLLAMA_URL}/api/embed" with a JSON body of
    {"model": EMBED_MODEL, "input": [...]} and read the "embeddings" key.
    """
    if not texts:
        return []
    all_embeddings = []
    for i in range(0, len(texts), batch):
        batch_texts = texts[i:i + batch]
        body = json.dumps({
            "model": EMBED_MODEL,
            "input": batch_texts,
        }).encode()
        req = urllib.request.Request(
            f"{OLLAMA_URL}/api/embed",
            data=body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = json.loads(resp.read().decode())
        all_embeddings.extend(data["embeddings"])
    return all_embeddings


class DenseIndex:
    """TODO 3b. Build once per configuration, then query it."""

    def __init__(self, chunks: list[Chunk], name: str = "run_a"):
        """Build the index.

        chromadb.EphemeralClient(), then get_or_create_collection(name),
        then add() with ids, embeddings, and metadatas carrying doc_id and
        section.

        Give the collection a NAME that encodes the configuration. Two
        chunkings have to be able to coexist during the block 3 sweep, and
        rebuilding without deleting is the classic way to end up with two
        chunkings in one index and numbers nobody can explain.

        Keep a dict from chunk_id to Chunk, because search has to map the
        ids Chroma returns back to objects. Set self.dim so the brief's
        conditions line has something to record.
        """
        import chromadb

        self.chunks_by_id = {c.chunk_id: c for c in chunks}
        self.dim = 0
        if not chunks:
            return
        embeddings = embed([c.text for c in chunks])
        self.dim = len(embeddings[0])
        client = chromadb.EphemeralClient()
        collection = client.get_or_create_collection(name=name)
        collection.add(
            ids=[c.chunk_id for c in chunks],
            embeddings=embeddings,
            metadatas=[{"doc_id": c.doc_id, "section": c.section}
                       for c in chunks],
        )
        self.collection = collection

    def search(self, query: str, k: int = 20) -> list[Chunk]:
        """Embed the query, ask the collection, map ids back to Chunks."""
        if not self.chunks_by_id:
            return []
        [q_emb] = embed([query])
        results = self.collection.query(
            query_embeddings=[q_emb],
            n_results=min(k, len(self.chunks_by_id)),
        )
        ids = results.get("ids", [[]])[0] if results.get("ids") else []
        return [self.chunks_by_id[i] for i in ids if i in self.chunks_by_id]


def keyword_search(chunks: list[Chunk], query: str,
                   k: int = 20) -> list[Chunk]:
    """TODO 3c. Term overlap. No model, no cost.

    Score each chunk by how many query terms appear in it, return the top k.
    Crude on purpose: in block 2 you will see a document that repeats a term
    in the wrong section outrank the section that answers the question.

    Break ties deterministically, by chunk_id, or two runs of your own code
    will disagree and you will spend ten minutes blaming the embedder.
    """
    query_terms = {t.lower() for t in re.split(r"[^a-z0-9]+", query) if t}
    scored = []
    for c in chunks:
        text_terms = {t.lower() for t in re.split(r"[^a-z0-9]+", c.text) if t}
        overlap = len(query_terms & text_terms)
        scored.append((overlap, c.chunk_id, c))
    scored.sort(key=lambda x: (-x[0], x[1]))
    return [c for _, _, c in scored[:k]]
