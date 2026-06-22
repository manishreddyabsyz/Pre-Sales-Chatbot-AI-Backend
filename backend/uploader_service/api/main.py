import logging
import os
import sys
import uuid
from typing import Dict, Any
from dotenv import load_dotenv, dotenv_values

# ── Load env files ────────────────────────────────────────────────────────────
# Each .env.<collection> file is the source of truth for that collection.
# Shared credentials (Qdrant, OpenAI, Google OAuth) come from .env.case_studies
# (all 3 files carry the same shared values — only QDRANT_COLLECTION and
# GOOGLE_DRIVE_FOLDER_ID differ per file).

_BASE = os.path.join(os.path.dirname(__file__), "..", "..")

# Load shared credentials into os.environ (pydantic config reads from here)
load_dotenv(os.path.join(_BASE, ".env.case_studies"))

# Read each file into its own dict to extract collection-specific values
_envs = {
    "case_studies":   dotenv_values(os.path.join(_BASE, ".env.case_studies")),
    "videos":         dotenv_values(os.path.join(_BASE, ".env.videos")),
    "industry_tracks":dotenv_values(os.path.join(_BASE, ".env.industry_tracks")),
}

_LABELS = {
    "case_studies":    "Case Studies",
    "videos":          "Videos",
    "industry_tracks": "Industry Tracks",
}

import qdrant_client as qc
from fastapi import BackgroundTasks, FastAPI, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware

sys.path.append(os.path.join(os.path.dirname(__file__), "..", ".."))

from uploader_service.clients.datareader_client import DataReader
from uploader_service.clients.gdrive_client import GoogleDriveClient
from uploader_service.clients.embedding_service import EmbeddingService
from langchain.text_splitter import CharacterTextSplitter
from qdrant_client.http.models import PointStruct

logging.basicConfig(level=logging.INFO)
log = logging.getLogger(__name__)

app = FastAPI(title="Data Uploader Admin API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Collection registry built from the 3 env files ───────────────────────────

COLLECTIONS: Dict[str, Dict[str, str]] = {
    slug: {
        "label":     _LABELS[slug],
        "qdrant":    cfg["QDRANT_COLLECTION"],
        "folder_id": cfg["GOOGLE_DRIVE_FOLDER_ID"],
    }
    for slug, cfg in _envs.items()
}

SUPPORTED = (".pdf", ".doc", ".docx", ".msg", ".ppt", ".pptx")

indexing_status: Dict[str, Dict[str, Any]] = {
    k: {"status": "idle", "progress": 0, "total": 0, "errors": []}
    for k in COLLECTIONS
}

# ── Shared clients ────────────────────────────────────────────────────────────

def get_qdrant():
    api_key = os.getenv("QDRANT_API_KEY", "")
    url = os.getenv("QDRANT_URL", "localhost")
    if api_key:
        return qc.QdrantClient(url=url, api_key=api_key)
    return qc.QdrantClient(url=url, port=int(os.getenv("QDRANT_PORT", "6333")))


def get_drive():
    return GoogleDriveClient(
        client_id=os.getenv("GOOGLE_CLIENT_ID"),
        client_secret=os.getenv("GOOGLE_CLIENT_SECRET"),
        refresh_token=os.getenv("GOOGLE_REFRESH_TOKEN"),
        token_uri=os.getenv("GOOGLE_TOKEN_URI", "https://oauth2.googleapis.com/token"),
        shared_drive_id=os.getenv("GOOGLE_DRIVE_PARENT_ID"),
    )

# ── Indexing helpers ──────────────────────────────────────────────────────────

def _extract(filename: str, file_bytes: bytes, reader: DataReader):
    ext = filename.rsplit(".", 1)[-1].lower()
    if ext == "pdf":
        pages = reader.pdf_reader_from_bytes(file_bytes)
        return "".join(p.extract_text() or "" for p in pages)
    elif ext in ["doc", "docx"]:
        return reader.word_reader_from_bytes(file_bytes)
    elif ext == "msg":
        return reader.msg_reader_from_bytes(file_bytes)
    elif ext in ["ppt", "pptx"]:
        return reader.ppt_reader_from_bytes(file_bytes)
    return None


def _build_points(chunks, doc_name, doc_url, mod_time, file_id, embed_fn):
    points = []
    for idx, chunk in enumerate(chunks):
        points.append(PointStruct(
            id=str(uuid.uuid4()),
            vector=embed_fn(chunk),
            payload={
                "id": file_id,
                "document_name": doc_name,
                "document_url": doc_url,
                "timestamp": mod_time,
                "text": chunk,
                "chunk_id": idx,
            },
        ))
    return points


def _index_file(file_bytes, filename, file_id, web_url, mod_time, collection_name):
    reader = DataReader()
    embed = EmbeddingService()
    splitter = CharacterTextSplitter(separator="\n", chunk_size=1000, chunk_overlap=200, length_function=len)
    text = _extract(filename, file_bytes, reader)
    if not text:
        return
    chunks = splitter.split_text(text)
    points = _build_points(chunks, filename, web_url, mod_time, file_id, embed.text_to_embedding)
    get_qdrant().upsert(collection_name=collection_name, wait=True, points=points)
    log.info("Indexed %s → %s (%d chunks)", filename, collection_name, len(chunks))


def _reindex_collection(slug: str):
    col = COLLECTIONS[slug]
    collection_name = col["qdrant"]
    folder_id = col["folder_id"]
    vector_size = int(_envs[slug].get("QDRANT_VECTOR_SIZE", "3072"))

    drive = get_drive()
    qdrant = get_qdrant()
    files = drive.list_files_recursive(folder_id)
    docs = [f for f in files if f["name"].lower().endswith(SUPPORTED)]

    indexing_status[slug] = {"status": "running", "progress": 0, "total": len(docs), "errors": []}
    try:
        qdrant.recreate_collection(
            collection_name=collection_name,
            vectors_config=qc.http.models.VectorParams(size=vector_size, distance=qc.http.models.Distance.COSINE),
        )
        for i, f in enumerate(docs, 1):
            try:
                _index_file(drive.download_file_bytes(f["id"]), f["name"], f["id"],
                            f.get("webViewLink", ""), f.get("modifiedTime", ""), collection_name)
            except Exception as e:
                log.error("Error indexing %s: %s", f["name"], e)
                indexing_status[slug]["errors"].append(f["name"])
            indexing_status[slug]["progress"] = i
    finally:
        indexing_status[slug]["status"] = "idle"


# ── Routes ────────────────────────────────────────────────────────────────────

@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/collections")
def list_collections():
    qdrant = get_qdrant()
    result = []
    for slug, col in COLLECTIONS.items():
        try:
            info = qdrant.get_collection(col["qdrant"])
            vectors_count = info.vectors_count or 0
        except Exception:
            vectors_count = 0
        result.append({
            "slug": slug,
            "label": col["label"],
            "qdrant_collection": col["qdrant"],
            "vectors_count": vectors_count,
            "indexing": indexing_status[slug],
        })
    return result


@app.get("/api/collections/{slug}/files")
def list_files(slug: str):
    if slug not in COLLECTIONS:
        raise HTTPException(status_code=404, detail="Collection not found")
    files = get_drive().list_files_recursive(COLLECTIONS[slug]["folder_id"])
    return [
        {
            "id": f["id"],
            "name": f["name"],
            "modified": f.get("modifiedTime", ""),
            "url": f.get("webViewLink", ""),
            "supported": f["name"].lower().endswith(SUPPORTED),
        }
        for f in files
    ]


@app.post("/api/collections/{slug}/upload")
async def upload_file(slug: str, background_tasks: BackgroundTasks, file: UploadFile = File(...)):
    if slug not in COLLECTIONS:
        raise HTTPException(status_code=404, detail="Collection not found")
    if not file.filename.lower().endswith(SUPPORTED):
        raise HTTPException(status_code=400, detail=f"Unsupported file type. Allowed: {SUPPORTED}")
    col = COLLECTIONS[slug]
    file_bytes = await file.read()
    drive = get_drive()
    uploaded = drive.upload_file(
        file_bytes=file_bytes,
        filename=file.filename,
        mime_type=file.content_type or "application/octet-stream",
        folder_id=col["folder_id"],
    )
    background_tasks.add_task(
        _index_file, file_bytes, file.filename, uploaded["id"],
        uploaded.get("webViewLink", ""), "", col["qdrant"],
    )
    return {"message": "Uploaded and indexing started", "file": uploaded}


@app.delete("/api/collections/{slug}/files/{file_id}")
def delete_file(slug: str, file_id: str):
    if slug not in COLLECTIONS:
        raise HTTPException(status_code=404, detail="Collection not found")
    get_drive().delete_file(file_id)
    return {"message": "File deleted from Google Drive"}


@app.post("/api/collections/{slug}/reindex")
def reindex(slug: str, background_tasks: BackgroundTasks):
    if slug not in COLLECTIONS:
        raise HTTPException(status_code=404, detail="Collection not found")
    if indexing_status[slug]["status"] == "running":
        raise HTTPException(status_code=409, detail="Indexing already in progress")
    background_tasks.add_task(_reindex_collection, slug)
    return {"message": f"Reindexing started for {COLLECTIONS[slug]['label']}"}


@app.get("/api/collections/{slug}/status")
def get_status(slug: str):
    if slug not in COLLECTIONS:
        raise HTTPException(status_code=404, detail="Collection not found")
    return indexing_status[slug]
