from __future__ import annotations
import re
from typing import List, Dict, Tuple

PAGE_RE = re.compile(r"---\s*Page\s*(\d+)\s*---", re.IGNORECASE)

def split_by_pages(full_text: str) -> List[Dict]:
    """
    Expects text like:
    --- Page 1 ---
    ...
    --- Page 2 ---
    ...
    Returns: [{"page": 1, "text": "..."}, ...]
    """
    parts = PAGE_RE.split(full_text)
    # parts looks like: ["", "1", "text...", "2", "text...", ...]
    pages = []
    if len(parts) < 3:
        return [{"page": None, "text": full_text}]

    i = 1
    while i < len(parts):
        page_num = int(parts[i])
        page_text = parts[i + 1].strip()
        pages.append({"page": page_num, "text": page_text})
        i += 2
    return pages


def chunk_pages(
    pages: List[Dict],
    max_chars: int = 2500,
    overlap_chars: int = 300,
) -> List[Dict]:
    """
    Build chunks from page texts while keeping page range metadata.
    Returns list of:
    {"chunk_id": 0, "page_start": 1, "page_end": 2, "text": "..."}
    """
    chunks = []
    buf = ""
    page_start = None
    page_end = None
    chunk_id = 0

    for p in pages:
        pnum = p["page"]
        ptxt = p["text"]

        if page_start is None:
            page_start = pnum
        page_end = pnum

        candidate = (buf + "\n" + ptxt).strip()
        if len(candidate) <= max_chars:
            buf = candidate
            continue

        # flush current chunk
        if buf.strip():
            chunks.append({
                "chunk_id": chunk_id,
                "page_start": page_start,
                "page_end": page_end,
                "text": buf.strip()
            })
            chunk_id += 1

            # overlap: keep last overlap_chars from previous buffer
            buf = buf[-overlap_chars:].strip() + "\n" + ptxt
            page_start = pnum
            page_end = pnum
        else:
            # edge case: page itself too large
            chunks.append({
                "chunk_id": chunk_id,
                "page_start": pnum,
                "page_end": pnum,
                "text": ptxt[:max_chars]
            })
            chunk_id += 1
            buf = ptxt[max_chars - overlap_chars:max_chars].strip()
            page_start = pnum
            page_end = pnum

    if buf.strip():
        chunks.append({
            "chunk_id": chunk_id,
            "page_start": page_start,
            "page_end": page_end,
            "text": buf.strip()
        })

    return chunks


def _score(text: str, keywords: List[str]) -> int:
    t = text.lower()
    return sum(t.count(k) for k in keywords)


AGENT_KEYWORDS = {
    "structure": ["abstract", "introduction", "methods", "materials", "results", "discussion", "conclusion", "references"],
    "ner": ["patients", "participants", "subjects", "enrolled", "inclusion", "exclusion", "baseline", "years", "male", "female", "n=","n =","sample size"],
    "evidence": ["results", "outcome", "endpoint", "significant", "p<", "p =", "p=", "confidence interval", "ci", "effect", "change", "improved", "reduced", "sensitivity", "specificity"],
    "safety": ["adverse", "serious", "sae", "complication", "risk", "safety", "tolerated", "device-related", "withdrawn", "side effect"],
    "summary": ["objective", "aim", "purpose", "methods", "results", "conclusion"]
}


def select_top_chunks(chunks: List[Dict], agent_type: str, top_k: int = 6) -> List[Dict]:
    keywords = AGENT_KEYWORDS.get(agent_type, [])
    scored = []
    for ch in chunks:
        scored.append(( _score(ch["text"], keywords), ch ))
    scored.sort(key=lambda x: x[0], reverse=True)

    # if everything scores 0, still take first chunks to avoid empty input
    top = [ch for s, ch in scored[:top_k]] if scored and scored[0][0] > 0 else chunks[:top_k]
    return top


def format_chunks_for_prompt(chunks: List[Dict], max_total_chars: int = 18000) -> str:
    """
    Build a prompt text with page-range headers per chunk.
    """
    out = []
    total = 0
    for ch in chunks:
        block = f"\n\n[Chunk {ch['chunk_id']} | Pages {ch['page_start']}–{ch['page_end']}]\n{ch['text']}"
        if total + len(block) > max_total_chars:
            break
        out.append(block)
        total += len(block)
    return "".join(out).strip()