"""RAG: (1) Retrieve  (2) LLM eken thoraganna  (3) Officer confirm karanawa.
LLM eka aluth wakya liyanne naha, approved ID ekak witharak denawa."""
import json, os
from sentence_transformers import SentenceTransformer

with open("../slsl/rag/knowledge_base/concepts.json", encoding="utf-8") as f:
    concepts = json.load(f)

# Wakyaya saha eya kiyana wenath widi ("examples")
texts, ids = [], []
for cid, c in concepts.items():
    for t in [c["si"]] + c.get("examples", []):
        texts.append(t)
        ids.append(cid)

embedder = SentenceTransformer("sentence-transformers/LaBSE")
index = embedder.encode(texts, normalize_embeddings=True)

def retrieve(query, k=3):
    scores = index @ embedder.encode([query], normalize_embeddings=True)[0]
    found = []
    for i in scores.argsort()[::-1]:
        if ids[i] not in found:
            found.append(ids[i])
        if len(found) == k:
            break
    return found

def llm_pick(query, candidates):
    if not os.getenv("ANTHROPIC_API_KEY"):
        return None
    try:
        import anthropic
        options = "\n".join(f"{c}: {concepts[c]['si']}" for c in candidates)
        msg = anthropic.Anthropic(timeout=10).messages.create(
            model="claude-haiku-5-5", max_tokens=200,
            system="Pick the ID whose meaning is the same as the officer's Sinhala "
                   "message. Watch negation and numbers. If none is exactly right, "
                   "answer NONE. Answer with the ID or NONE only.",
            messages=[{"role": "user",
                       "content": f"Message: {query}\nOptions:\n{options}"}])
        answer = "".join(b.text for b in msg.content if b.type == "text").strip()
        return answer if answer in candidates else "NONE"
    except Exception as e:
        print("LLM error:", e)
        return None

def suggest(query):
    candidates = retrieve(query)
    pick = llm_pick(query, candidates)
    if pick == "NONE":
        return []
    if pick:
        candidates = [pick]
    return [concepts[c]["si"] for c in candidates]
