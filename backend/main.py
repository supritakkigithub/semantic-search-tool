from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, HttpUrl
import httpx, uuid
from bs4 import BeautifulSoup
from typing import List, Dict
from sentence_transformers import SentenceTransformer
from transformers import AutoTokenizer
import weaviate

# --- FastAPI setup ---
app = FastAPI(title="Semantic Search Assignment")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # allow frontend access (restrict in production)
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Request schema ---
class SearchRequest(BaseModel):
    url: HttpUrl
    query: str

# --- Embedding model + tokenizer ---
MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
model = SentenceTransformer(MODEL_NAME)
tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)

MAX_TOKENS = 500  # per-chunk budget

# --- Connect to Weaviate (v3 client) ---
client = weaviate.Client("http://localhost:8080")

# --- Schema definition ---
schema = {
    "classes": [
        {
            "class": "WebChunk",
            "properties": [
                {"name": "chunk_id", "dataType": ["string"]},
                {"name": "text", "dataType": ["text"]},
                {"name": "html", "dataType": ["text"]},
                {"name": "url", "dataType": ["string"]},
                {"name": "word_count", "dataType": ["int"]},
                {"name": "token_count", "dataType": ["int"]},
            ],
            "vectorizer": "none"
        }
    ]
}

# Reset schema on startup (dev mode)
existing = client.schema.get()
existing_classes = [c["class"] for c in existing.get("classes", [])]
if "WebChunk" in existing_classes:
    client.schema.delete_class("WebChunk")
client.schema.create(schema)

# --- Health check routes ---
@app.get("/")
async def root():
    return {"message": "Semantic Search API is running. Try /health or POST /api/search"}

@app.get("/health")
async def health():
    return {"status": "ok"}

# --- Helpers ---
def extract_blocks(html: str) -> List[Dict]:
    """Extract readable DOM blocks and return text + prettified HTML for each block."""
    soup = BeautifulSoup(html, "html.parser")
    for t in soup(["script", "style", "noscript"]):
        t.decompose()

    blocks: List[Dict] = []
    for tag in soup.find_all(["section", "article", "div", "p", "h1", "h2", "h3", "h4", "h5", "h6"]):
        txt = tag.get_text("\n", strip=True)
        if txt and len(txt) > 20:
            raw_html = tag.prettify()
            blocks.append({"text": txt, "html": raw_html})

    if not blocks and soup.body:
        raw_html = soup.body.prettify()
        blocks = [{"text": soup.body.get_text("\n", strip=True), "html": raw_html}]

    return blocks

def token_len(text: str) -> int:
    return len(tokenizer.encode(text, add_special_tokens=False))

def split_text_by_tokens(text: str, max_tokens: int) -> List[str]:
    ids = tokenizer.encode(text, add_special_tokens=False)
    parts, i = [], 0
    while i < len(ids):
        j = min(i + max_tokens, len(ids))
        sub = tokenizer.decode(ids[i:j], skip_special_tokens=True)
        if sub.strip():
            parts.append(sub.strip())
        i = j
    return parts

def chunk_blocks_by_tokens(blocks: List[Dict], max_tokens: int = MAX_TOKENS) -> List[Dict]:
    chunks: List[Dict] = []
    cur_texts, cur_htmls, cur_tokens = [], [], 0

    def flush():
        nonlocal cur_texts, cur_htmls, cur_tokens
        if cur_texts:
            full_text = " ".join(cur_texts).strip()
            soup = BeautifulSoup("", "html.parser")
            wrapper = soup.new_tag("div")
            for h in cur_htmls:
                frag = BeautifulSoup(h, "html.parser")
                for child in frag.contents:
                    wrapper.append(child)
            full_html = wrapper.prettify()
            chunks.append({
                "id": uuid.uuid4().hex,
                "text": full_text,
                "html": full_html,
                "word_count": len(full_text.split()),
                "token_count": token_len(full_text)
            })
            cur_texts, cur_htmls, cur_tokens = [], [], 0

    for b in blocks:
        t, h = b["text"], b["html"]
        tl = token_len(t)

        if tl <= max_tokens:
            if cur_tokens + tl <= max_tokens:
                cur_texts.append(t)
                cur_htmls.append(h)
                cur_tokens += tl
            else:
                flush()
                cur_texts.append(t)
                cur_htmls.append(h)
                cur_tokens = tl
        else:
            slices = split_text_by_tokens(t, max_tokens)
            for s in slices:
                sl = token_len(s)
                if sl == 0: 
                    continue
                if cur_tokens + sl <= max_tokens:
                    cur_texts.append(s)
                    cur_htmls.append(f"<p>{s}</p>")
                    cur_tokens += sl
                else:
                    flush()
                    cur_texts.append(s)
                    cur_htmls.append(f"<p>{s}</p>")
                    cur_tokens = sl

    flush()
    return chunks

# --- Main API ---
@app.post("/api/search")
async def search(req: SearchRequest):
    url = str(req.url)
    q = req.query.strip()
    if not q:
        raise HTTPException(400, "Query required")

    # 1. Fetch page
    try:
        async with httpx.AsyncClient(timeout=20) as client_http:
            r = await client_http.get(url, follow_redirects=True)
            r.raise_for_status()
            html = r.text
    except Exception as e:
        raise HTTPException(400, f"Failed to fetch URL: {e}")

    # 2. Extract + chunk
    blocks = extract_blocks(html)
    chunks = chunk_blocks_by_tokens(blocks, max_tokens=MAX_TOKENS)
    if not chunks:
        raise HTTPException(400, "No readable text on page.")

    # 3. Encode
    texts = [c["text"] for c in chunks]
    embeddings = model.encode(texts, convert_to_numpy=True).tolist()

    # 4. Remove old chunks for this URL (works with batch.delete_objects)
    client.batch.delete_objects(
    class_name="WebChunk",
    where={
        "operator": "Equal",
        "path": ["url"],
        "valueText": url
        }
    )


    # 5. Store new chunks
    with client.batch as batch:
        for c, emb in zip(chunks, embeddings):
            batch.add_data_object(
                {
                    "chunk_id": c["id"],
                    "text": c["text"],
                    "html": c["html"],
                    "url": url,
                    "word_count": c["word_count"],
                    "token_count": c["token_count"],
                },
                class_name="WebChunk",
                vector=emb,
            )

    # 6. Semantic search
    q_emb = model.encode([q], convert_to_numpy=True).tolist()[0]
    response = (
        client.query
        .get("WebChunk", [
            "chunk_id", "text", "html", "url", 
            "word_count", "token_count", 
            "_additional { distance }"
        ])
        .with_near_vector({"vector": q_emb})
        .with_where({
            "path": ["url"],
            "operator": "Equal",
            "valueString": url,
        })
        .with_limit(20)  # fetch more, we’ll dedupe before sending top 10
        .do()
    )

    # 7. Format + deduplicate results
    results = []
    seen_texts = set()
    for r in response["data"]["Get"]["WebChunk"]:
        dist = r.get("_additional", {}).get("distance")
        score = round(1.0 - float(dist), 4) if dist is not None else None
        text = r["text"].strip()
        if text not in seen_texts:
            seen_texts.add(text)
            results.append({
                "chunk_id": r["chunk_id"],
                "text": text,
                "html": r["html"],
                "word_count": r["word_count"],
                "token_count": r["token_count"],
                "score": score,
                "source_url": r["url"],
            })

    return {"url": url, "query": q, "results": results[:10]}  # ✅ top 10 unique
