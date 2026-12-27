"""RAG : import -> extraction -> nettoyage -> découpage -> embeddings -> FAISS -> recherche avec sources."""
import hashlib
import json
import re
import threading
from functools import lru_cache
from pathlib import Path

import faiss
import numpy as np
from docx import Document as Docx
from pypdf import PdfReader

from app.config import ROOT, settings
from app.services.catalog import fold

CORPUS_DIR = ROOT / "data" / "corpus"
EXTENSIONS = {".txt", ".md", ".pdf", ".docx"}
META_KEYS = ("destination", "theme", "public", "saison", "date_maj", "source")
MAX_CHARS = 1500
MOROCCO = {"fes", "marrakech", "tanger", "agadir", "chefchaouen", "rabat", "casablanca", "essaouira", "meknes"}
_lock = threading.Lock()
_INDEX_CACHE: dict[str, object] = {}
_EMBEDDER_CACHE: dict[tuple[str, str], object] = {}


def _chunk_text_for_embed(c: dict) -> str:
    return f"{c['destination']} - {c['section']}\n{c['text']}"


def _get_embedder(model_name: str, api_key: str):
    key = (model_name, api_key)
    model = _EMBEDDER_CACHE.get(key)
    if model is None:
        from langchain_google_genai import GoogleGenerativeAIEmbeddings

        model = GoogleGenerativeAIEmbeddings(model=model_name, google_api_key=api_key)
        _EMBEDDER_CACHE[key] = model
    return model


@lru_cache(maxsize=128)
def _cached_query_vector(query_text: str, provider: str, model_name: str, api_key: str) -> bytes:
    if provider == "local":
        vectors = _local_embed([query_text])
    else:
        model = _get_embedder(model_name, api_key)
        vectors = np.array([model.embed_query(query_text)], dtype="float32")
    faiss.normalize_L2(vectors)
    return vectors.tobytes()


def _load_index_cached() -> tuple[dict, object]:
    index_file = settings.storage_dir / "index.faiss"
    chunks_file = settings.storage_dir / "chunks.json"
    if not index_file.exists() or not chunks_file.exists():
        raise RuntimeError("Index absent : lancez « python -m scripts.build_index ».")
    sig = (str(index_file), index_file.stat().st_mtime_ns, chunks_file.stat().st_mtime_ns)
    if _INDEX_CACHE.get("sig") == sig:
        return _INDEX_CACHE["data"], _INDEX_CACHE["index"]
    data = json.loads(chunks_file.read_text(encoding="utf-8"))
    index = faiss.deserialize_index(np.frombuffer(index_file.read_bytes(), dtype="uint8"))
    _INDEX_CACHE.clear()
    _INDEX_CACHE.update({"sig": sig, "data": data, "index": index})
    return data, index


def upload_dir() -> Path:
    return settings.storage_dir / "uploads"


def read_pages(path: Path) -> list[tuple[int, str]]:
    ext = path.suffix.lower()
    if ext == ".pdf":
        return [(i, p.extract_text() or "") for i, p in enumerate(PdfReader(path).pages, 1)]
    if ext == ".docx":
        lines = []
        for p in Docx(path).paragraphs:
            lines.append(("## " if p.style.name.startswith("Heading") else "") + p.text)
        return [(1, "\n".join(lines))]
    return [(1, path.read_text(encoding="utf-8", errors="replace"))]


def chunk_document(path: Path) -> tuple[dict, list[dict]]:
    """Un fragment par section « ## lieu/quartier » : description, durée et conseils restent ensemble."""
    meta = {"destination": "générale", "theme": "pratique", "public": "tous", "saison": "toute",
            "date_maj": "non précisée", "source": ""}
    chunks, title, buffer, start_page = [], path.stem, [], 1

    def flush():
        text = "\n".join(buffer).strip()
        buffer.clear()
        while len(text) > 0:
            cut = len(text) if len(text) <= MAX_CHARS else (text.rfind("\n", 200, MAX_CHARS) + 1 or MAX_CHARS)
            piece, text = text[:cut].strip(), text[cut:].strip()
            if len(piece) >= 7:
                chunks.append({"section": title, "page": start_page, "text": piece})

    for page, raw in read_pages(path):
        for line in raw.splitlines():
            line = re.sub(r"[ \t]+", " ", line).strip()
            header = re.match(r"^(\w+)\s*:\s*(.+)$", line)
            if header and header[1].lower() in META_KEYS and not chunks and len(buffer) == 0:
                meta[header[1].lower()] = header[2]
                continue
            if line.startswith("## "):
                flush()
                title, start_page = line[3:].strip(), page
                continue
            if line and not line.startswith("# "):
                if not buffer:
                    start_page = page
                buffer.append(line)
    flush()
    for c in chunks:
        c.update(meta, document=path.name)
    return meta, chunks


def _local_embed(texts: list[str]) -> np.ndarray:
    """Secours hors ligne : sac de mots haché. Suffisant pour tester, moins bon que Gemini."""
    out = np.zeros((len(texts), 1024), dtype="float32")
    for i, text in enumerate(texts):
        for word in re.findall(r"[a-z0-9]{3,}", fold(text)):
            out[i, int(hashlib.md5(word[:6].encode()).hexdigest(), 16) % 1024] += 1
    return out


def embed(texts: list[str], query: bool = False) -> np.ndarray:
    if query and len(texts) == 1:
        raw_bytes = _cached_query_vector(
            texts[0], settings.embeddings_provider, settings.embedding_model, settings.google_api_key
        )
        return np.frombuffer(raw_bytes, dtype="float32").reshape(1, -1).copy()
    if settings.embeddings_provider == "local":
        vectors = _local_embed(texts)
    else:
        model = _get_embedder(settings.embedding_model, settings.google_api_key)
        raw = [model.embed_query(texts[0])] if query else model.embed_documents(texts)
        vectors = np.array(raw, dtype="float32")
    faiss.normalize_L2(vectors)
    return vectors


def all_files() -> list[Path]:
    files = {}
    for folder in (CORPUS_DIR, upload_dir()):
        if folder.exists():
            files.update({p.name: p for p in sorted(folder.iterdir()) if p.suffix.lower() in EXTENSIONS})
    return list(files.values())


def build_index() -> list[dict]:
    """Reconstruit tout l'index. Réutilise les vecteurs inchangés pour garder l'ajout de document rapide."""
    with _lock:
        documents, chunks = [], []
        for path in all_files():
            meta, parts = chunk_document(path)
            documents.append({"filename": path.name, "meta": meta, "chunks": len(parts)})
            chunks.extend(parts)
        if not chunks:
            raise RuntimeError("Aucun document à indexer.")

        reuse_vectors: dict[str, np.ndarray] = {}
        index_file = settings.storage_dir / "index.faiss"
        chunks_file = settings.storage_dir / "chunks.json"
        if index_file.exists() and chunks_file.exists():
            try:
                old_data = json.loads(chunks_file.read_text(encoding="utf-8"))
                if (old_data.get("provider") == settings.embeddings_provider
                        and old_data.get("model", settings.embedding_model) == settings.embedding_model):
                    old_index = faiss.deserialize_index(np.frombuffer(index_file.read_bytes(), dtype="uint8"))
                    old_chunks = old_data.get("chunks", [])
                    if old_index.ntotal == len(old_chunks):
                        for i, oc in enumerate(old_chunks):
                            reuse_vectors[_chunk_text_for_embed(oc)] = old_index.reconstruct(i)
            except Exception:
                reuse_vectors.clear()

        texts = [_chunk_text_for_embed(c) for c in chunks]
        missing_idx = [i for i, t in enumerate(texts) if t not in reuse_vectors]
        if missing_idx:
            new_vecs = embed([texts[i] for i in missing_idx])
            for pos, i in enumerate(missing_idx):
                reuse_vectors[texts[i]] = new_vecs[pos]

        vectors = np.vstack([reuse_vectors[t] for t in texts]).astype("float32")
        index = faiss.IndexFlatIP(vectors.shape[1])
        index.add(vectors)
        settings.storage_dir.mkdir(parents=True, exist_ok=True)
        # Sérialisation en mémoire : faiss.write_index échoue sur les chemins Windows accentués.
        index_file.write_bytes(faiss.serialize_index(index).tobytes())
        chunks_file.write_text(
            json.dumps({
                "provider": settings.embeddings_provider,
                "model": settings.embedding_model,
                "chunks": chunks,
            }, ensure_ascii=False),
            encoding="utf-8")
        _INDEX_CACHE.clear()
        return documents


def search(query: str, destination: str | None = None, k: int = 5) -> list[dict]:
    with _lock:
        data, index = _load_index_cached()
    if data["provider"] != settings.embeddings_provider:
        raise RuntimeError("Le fournisseur d'embeddings a changé : reconstruisez l'index.")
    chunks = data["chunks"]
    scores, ids = index.search(embed([query], query=True), len(chunks))
    wanted = fold(destination) if destination else None
    results = []
    for score, i in zip(scores[0], ids[0]):
        c = chunks[i]
        allowed = {wanted, "generale"} | ({"maroc"} if wanted in MOROCCO else set())
        if wanted and fold(c["destination"]) not in allowed:
            continue
        results.append({**c, "score": round(float(score), 3)})
        if len(results) == k:
            break
    return results


def source_label(c: dict) -> str:
    return f"{c['document']}, p. {c['page']}, « {c['section']} »"
