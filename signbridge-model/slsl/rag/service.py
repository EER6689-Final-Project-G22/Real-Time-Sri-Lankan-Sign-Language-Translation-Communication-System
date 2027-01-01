"""Sinhala text -> approved SLSL concept, using Retrieval-Augmented Generation.

Pipeline (each step is one function below):

    Sinhala text
      -> preprocess()            Unicode NFC, remove punctuation, collapse spaces
      -> embed (LaBSE)           multilingual sentence embedding, L2-normalised
      -> retrieve()              cosine similarity against every approved phrase
                                 and its alternative expressions; best score per
                                 concept; top-K concepts
      -> validate()              meaning checks that embeddings are known to miss:
                                 * negation  ("මට උදව් එපා" must NOT match HELP)
                                 * numbers   ("පැය දෙකක්" - the sign cannot show "2")
                                 * similarity thresholds (match / uncertain / none)
      -> optional LLM re-rank    Claude picks ONE of the retrieved, validated IDs
                                 or NONE. It never writes text and never adds IDs.
      -> approved phrase + its sign video (only if the video file exists)

The "knowledge base" is concepts.json: the only sentences the system can ever
show, each linked to one SLSL concept and its video. Because the output is always
one of these approved entries, the system cannot invent a sign or a translation.

The core works fully offline; Claude is optional (see config.rag_use_llm).
"""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from dataclasses import dataclass, field

import numpy as np

from ..config import settings

# ---------------------------------------------------------------- preprocessing
_PUNCT = re.compile(r"[\"'“”‘’.,!?;:()\[\]{}<>/\\|@#$%^&*_=+~`…-]+")
ZWNJ = "\u200c"  # zero-width non-joiner: never meaningful in Sinhala
# NOTE: ZWJ (U+200D) is kept - Sinhala needs it for yansaya / rakaransaya (ය්‍ය, ්‍ර).


def preprocess(text: str) -> str:
    text = unicodedata.normalize("NFC", text or "").replace(ZWNJ, "")
    text = _PUNCT.sub(" ", text)
    return " ".join(text.split())


# ---------------------------------------------------------------- meaning checks
# Words that turn a Sinhala sentence negative ("not", "don't", "cannot", "no").
NEGATION_WORDS = {
    "එපා", "නැහැ", "නෑ", "නැත", "නැති", "නැතුව", "නැතිව", "නොවේ", "නෙවෙයි", "නෙමෙයි",
    "බැහැ", "බෑ", "බැරි", "නැද්ද", "එපාද",
}
# Words that start with "නො" but are NOT negative verbs.
NO_PREFIX_EXCEPTIONS = ("නොවැම්බර්", "නොමිලේ")
# Fixed expressions that contain a negation word but mean something positive
# ("කමක් නැහැ" = "never mind / it's fine"). They are removed before the check.
# NOTE: "ප්‍රශ්නයක් නැහැ" ("no problem") is deliberately NOT here - it must not
# be shown as the PROBLEM sign.
POSITIVE_IDIOMS = ("කමක් නැහැ", "කමක් නෑ", "කමක් නැත")

_NUMBER_WORD = re.compile(
    r"^(දෙක|තුන|හතර|පහ|හය|හත|අට|නවය|දහය|එකොළහ|දොළහ|විස්ස|තිහ|හතළිහ|පනහ|සියය|දාහ|දහස|ලක්ෂ|කෝටි)"
    r"(ක්|යි|ට|කට|ක|කින්)?$")
_NUMBER_PART = ("සිය", "දහස", "දාහ", "ලක්ෂ")  # compounds: පන්සියයයි, දෙදහසක්
# "එක" (one) is left out on purpose: it is also the Sinhala article ("කාඩ් එක" = "the card").


def has_negation(text: str) -> bool:
    text = preprocess(text)
    for idiom in POSITIVE_IDIOMS:
        text = text.replace(idiom, " ")
    for w in text.split():
        if w in NEGATION_WORDS or any(w.endswith(n) and len(w) > len(n) + 1 for n in ("එපා", "නැහැ", "බැහැ")):
            return True
        if w.startswith("නො") and not w.startswith(NO_PREFIX_EXCEPTIONS):
            return True  # නොකරන්න, නොඑන්න ...
    return False


def numbers_in(text: str) -> set[str]:
    found = set(re.findall(r"\d+", text))
    for w in preprocess(text).split():
        if _NUMBER_WORD.match(w) or any(p in w for p in _NUMBER_PART):
            found.add(w)
    return found


# ---------------------------------------------------------------- data classes
@dataclass
class Candidate:
    concept_id: str
    phrase: str           # the approved Sinhala phrase
    matched_text: str     # which phrase/alternative was closest
    score: float          # cosine similarity, -1..1
    video: str | None     # URL path, only if the file exists
    accepted: bool = True
    reasons: list[str] = field(default_factory=list)


@dataclass
class RagResult:
    query: str
    normalised: str
    status: str                       # "match" | "uncertain" | "no_match"
    best: Candidate | None
    candidates: list[Candidate]
    message: str
    llm_used: bool = False
    llm_choice: str | None = None


class RagService:
    def __init__(self, knowledge_base: dict, video_lookup):
        """knowledge_base: concepts.json content. video_lookup(concept_id) -> URL or None."""
        from sentence_transformers import SentenceTransformer  # heavy import, load once

        self.kb = knowledge_base
        self.video_lookup = video_lookup
        self.model_name = settings.embedding_model
        self.embedder = SentenceTransformer(self.model_name)
        # E5 models expect "query: " / "passage: " prefixes; LaBSE does not.
        self._is_e5 = "e5" in self.model_name.lower()

        self.texts, self.ids = [], []
        for cid, c in knowledge_base.items():
            for t in [c["si"], *c.get("examples", [])]:
                self.texts.append(preprocess(t))
                self.ids.append(cid)
        self.ids = np.array(self.ids)
        self.index = self._load_or_build_index()
        self._query_cache: dict[str, np.ndarray] = {}
        self.negative_concepts = {cid for cid, c in knowledge_base.items() if has_negation(c["si"])}

    # ---- embeddings, cached on disk so start-up is fast after the first run
    def _encode(self, texts, kind):
        if self._is_e5:
            texts = [f"{kind}: {t}" for t in texts]
        return self.embedder.encode(texts, normalize_embeddings=True, convert_to_numpy=True)

    def _load_or_build_index(self) -> np.ndarray:
        key = hashlib.sha1(json.dumps([self.model_name, self.texts], ensure_ascii=False).encode()).hexdigest()[:16]
        settings.cache_dir.mkdir(parents=True, exist_ok=True)
        path = settings.cache_dir / f"rag_index_{key}.npy"
        if path.exists():
            return np.load(path)
        index = self._encode(self.texts, "passage").astype(np.float32)
        np.save(path, index)
        return index

    # ---- step: retrieve
    def retrieve(self, text: str, k: int | None = None) -> list[Candidate]:
        k = k or settings.rag_top_k
        norm = preprocess(text)
        if norm not in self._query_cache:  # repeated queries (evaluation, retries) are free
            self._query_cache[norm] = self._encode([norm], "query")[0]
        q = self._query_cache[norm]
        scores = self.index @ q                       # cosine (vectors are normalised)
        best: dict[str, tuple[float, str]] = {}
        for i in np.argsort(scores)[::-1]:
            cid = self.ids[i]
            if cid not in best:
                best[cid] = (float(scores[i]), self.texts[i])
            if len(best) == k:
                break
        return [Candidate(cid, self.kb[cid]["si"], txt, s, self.video_lookup(cid))
                for cid, (s, txt) in best.items()]

    # ---- step: validate
    def validate(self, text: str, cands: list[Candidate]) -> None:
        q_neg, q_num = has_negation(text), numbers_in(text)
        for rank, c in enumerate(cands):
            if c.score < settings.rag_uncertain_threshold:
                c.accepted = False
                c.reasons.append("similarity too low")
            negative = c.concept_id in self.negative_concepts
            if q_neg != negative:
                c.accepted = False
                c.reasons.append("negation changes the meaning" if q_neg
                                 else "the phrase is negative but the input is not")
            elif q_neg and negative and rank > 0:
                # "Don't sign here" is closest to SIGN, not to NO. Showing only the
                # NO sign would hide WHAT is refused, so it is accepted only when
                # the message itself is mainly "no" (NO ranked first).
                c.accepted = False
                c.reasons.append("the message negates another action; 'No' alone would lose the meaning")
            missing = q_num - numbers_in(c.phrase)
            if missing:
                # Not rejected outright, but never auto-played: the officer must
                # confirm, because the sign cannot express the number.
                c.reasons.append("number not expressed by the sign: " + ", ".join(sorted(missing)))
            if c.video is None:
                c.reasons.append("no sign video available")

    # ---- optional step: LLM re-rank among validated candidates only
    def _llm_pick(self, text: str, cands: list[Candidate]) -> str | None:
        if not settings.llm_enabled or not cands:
            return None
        try:
            import anthropic
            options = "\n".join(f"{c.concept_id}: {c.phrase}" for c in cands)
            msg = anthropic.Anthropic(timeout=10).messages.create(
                model=settings.llm_model, max_tokens=50,
                system=("You map a government officer's Sinhala message to ONE approved "
                        "sign-language concept. Choose the ID whose meaning matches the "
                        "message. Watch negation and numbers. If none matches, answer NONE. "
                        "Answer with the ID or NONE only."),
                messages=[{"role": "user", "content": f"Message: {text}\nOptions:\n{options}"}])
            answer = "".join(b.text for b in msg.content if b.type == "text").strip()
            return answer if answer in {c.concept_id for c in cands} else "NONE"
        except Exception as e:  # network/API problem -> fall back to local result
            print("LLM re-rank skipped:", e)
            return None

    # ---- full pipeline
    def query(self, text: str) -> RagResult:
        norm = preprocess(text)
        if not norm:
            return RagResult(text, norm, "no_match", None, [], "Please type a Sinhala message.")
        cands = self.retrieve(norm)
        self.validate(norm, cands)
        valid = [c for c in cands if c.accepted]

        llm_choice = self._llm_pick(norm, valid)
        if llm_choice == "NONE":
            valid = []
        elif llm_choice:
            valid = [c for c in valid if c.concept_id == llm_choice]

        if not valid:
            reason = next((r for c in cands for r in c.reasons if "negat" in r), None)
            msg = ("No approved sign has the same meaning (" + reason + ")." if reason
                   else "No approved sign phrase is similar enough. Try simpler words.")
            return RagResult(text, norm, "no_match", None, cands, msg, llm_choice is not None, llm_choice)

        best = valid[0]
        confident = (best.score >= settings.rag_match_threshold and not best.reasons) or (
            llm_choice is not None and not best.reasons)
        status = "match" if confident else "uncertain"
        msg = ("Matched an approved sign phrase." if confident
               else "Not fully sure. Please confirm the correct phrase below.")
        return RagResult(text, norm, status, best, cands, msg, llm_choice is not None, llm_choice)
