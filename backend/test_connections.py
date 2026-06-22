"""
Quick connectivity test — run this before the full uploader.
Usage:
    export $(cat .env.case_studies | grep -v '^#' | xargs)
    python test_connections.py
"""

import os
import sys

# ── 1. Google Drive ──────────────────────────────────────────────────────────
print("\n[1] Testing Google Drive connection...")
try:
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build

    creds = Credentials(
        token=None,
        refresh_token=os.environ["GOOGLE_REFRESH_TOKEN"],
        token_uri=os.environ.get("GOOGLE_TOKEN_URI", "https://oauth2.googleapis.com/token"),
        client_id=os.environ["GOOGLE_CLIENT_ID"],
        client_secret=os.environ["GOOGLE_CLIENT_SECRET"],
    )
    creds.refresh(Request())
    service = build("drive", "v3", credentials=creds)

    folder_id = os.environ["GOOGLE_DRIVE_FOLDER_ID"]
    drive_id = os.environ["GOOGLE_DRIVE_PARENT_ID"]
    results = service.files().list(
        q=f"'{folder_id}' in parents and trashed=false",
        fields="files(id, name, mimeType)",
        pageSize=10,
        supportsAllDrives=True,
        includeItemsFromAllDrives=True,
        corpora="drive",
        driveId=drive_id,
    ).execute()
    files = results.get("files", [])
    print(f"  Connected. Found {len(files)} item(s) in folder (showing first 10):")
    for f in files:
        print(f"    - {f['name']}  [{f['mimeType']}]")
except Exception as e:
    print(f"  FAILED: {e}")
    sys.exit(1)

# ── 2. Qdrant ────────────────────────────────────────────────────────────────
print("\n[2] Testing Qdrant connection...")
try:
    import qdrant_client as qc

    url = os.environ["QDRANT_URL"]
    api_key = os.environ.get("QDRANT_API_KEY", "")
    collection = os.environ["QDRANT_COLLECTION"]

    client = qc.QdrantClient(url=url, api_key=api_key) if api_key else qc.QdrantClient(url=url)
    collections = [c.name for c in client.get_collections().collections]
    print(f"  Connected. Existing collections: {collections or '(none yet)'}")
    print(f"  Target collection for this run : {collection}")
except Exception as e:
    print(f"  FAILED: {e}")
    sys.exit(1)

# ── 3. OpenAI Embedding ──────────────────────────────────────────────────────
print("\n[3] Testing OpenAI embedding...")
try:
    from openai import OpenAI, AzureOpenAI

    api_key = os.environ["OPENAI_API_KEY"]
    model = os.environ["EMBEDDING_MODEL"]
    base = os.environ.get("OPENAI_API_BASE", "")

    # Use AzureOpenAI if base URL is set, otherwise plain OpenAI
    if base:
        client_oai = AzureOpenAI(
            azure_endpoint=base,
            api_key=api_key,
            api_version="2023-07-01-preview",
        )
    else:
        client_oai = OpenAI(api_key=api_key)

    response = client_oai.embeddings.create(input="test", model=model)
    dim = len(response.data[0].embedding)
    expected = int(os.environ.get("QDRANT_VECTOR_SIZE", "1536"))
    match = "" if dim == expected else f"  WARNING: expected {expected}, got {dim} — update QDRANT_VECTOR_SIZE"
    print(f"  Connected. Embedding dimension: {dim} {match}")
except Exception as e:
    print(f"  FAILED: {e}")
    sys.exit(1)

print("\nAll checks passed. Ready to run the uploader.\n")
