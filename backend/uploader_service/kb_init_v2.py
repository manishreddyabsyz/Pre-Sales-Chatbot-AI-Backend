import logging
import pathlib
import sys
import time
import uuid

from langchain.text_splitter import CharacterTextSplitter
from qdrant_client.http.models import PointStruct

path = pathlib.Path(__file__).parent.parent
sys.path.append(str(path))

from clients.datareader_client import DataReader
from clients.embedding_service import EmbeddingService
from clients.gdrive_client import GoogleDriveClient
from clients.qdrants_client import VectorDBClient
from config import config

logging.basicConfig(level=logging.INFO)
model = EmbeddingService()

SUPPORTED_EXTENSIONS = (".pdf", ".doc", ".docx", ".msg", ".ppt", ".pptx")


def get_text_chunks(text):
    text_splitter = CharacterTextSplitter(
        separator="\n", chunk_size=1000, chunk_overlap=200, length_function=len
    )
    return text_splitter.split_text(text)


def get_embedding(text_chunks, document_name, document_url, doc_mod_time, item_id):
    points = []
    for idx, chunk in enumerate(text_chunks):
        embeddings = model.text_to_embedding(chunk)
        point_id = str(uuid.uuid4())
        points.append(
            PointStruct(
                id=point_id,
                vector=embeddings,
                payload={
                    "id": item_id,
                    "document_name": document_name,
                    "document_url": document_url,
                    "timestamp": doc_mod_time,
                    "text": chunk,
                    "chunk_id": idx,
                },
            )
        )
    return points


def extract(document_name, file_bytes, reader_client=None):
    ext = document_name.rsplit(".", 1)[-1].lower()
    if ext == "pdf":
        pages = reader_client.pdf_reader_from_bytes(file_bytes)
        doc_content = "".join(page.extract_text() or "" for page in pages)
    elif ext in ["doc", "docx"]:
        doc_content = reader_client.word_reader_from_bytes(file_bytes)
    elif ext == "msg":
        doc_content = reader_client.msg_reader_from_bytes(file_bytes)
    elif ext in ["ppt", "pptx"]:
        doc_content = reader_client.ppt_reader_from_bytes(file_bytes)
    else:
        return None
    logging.info("Document extracted: %s", document_name)
    return doc_content if doc_content else None


def transform(document, document_url, doc_mod_time, document_name, item_id):
    chunks = get_text_chunks(document)
    points = get_embedding(chunks, document_name, document_url, doc_mod_time, item_id)
    logging.info("Transformed %s — %d chunks", document_name, len(chunks))
    return points


def load(points, collection_name, client=None):
    client.upload_v2(points, collection_name)
    logging.info("Uploaded to collection: %s", collection_name)


def processing(db_client, reader, gdrive, filename, collection_name, file_id, web_url, moddate):
    logging.info("Processing: %s", filename)
    file_bytes = gdrive.download_file_bytes(file_id)
    content = extract(filename, file_bytes, reader_client=reader)
    if content is None:
        logging.warning("Skipped (no content): %s", filename)
        return
    points = transform(content, web_url, moddate, filename, file_id)
    load(points, collection_name, client=db_client)
    logging.info("Done: %s", filename)


def runner():
    collection_name = config.vbase.collection
    folder_id = config.gdrive.drive_folder_id

    logging.info("Collection : %s", collection_name)
    logging.info("Drive folder: %s", folder_id)

    reader = DataReader()
    db_client = VectorDBClient()
    gdrive = GoogleDriveClient()

    db_client.create_db_v2(collection_name)

    files = gdrive.list_files_recursive(folder_id)
    if not files:
        logging.warning("No files found in folder %s", folder_id)
        return

    for file in files:
        filename = file["name"]
        if not filename.lower().endswith(SUPPORTED_EXTENSIONS):
            logging.info("Skipped: %s", filename)
            continue
        processing(
            db_client,
            reader,
            gdrive,
            filename,
            collection_name,
            file["id"],
            file.get("webViewLink", ""),
            file.get("modifiedTime", ""),
        )


if __name__ == "__main__":
    logging.info("Starting indexer — collection: %s", config.vbase.collection)
    runner()
    logging.info("Indexing complete")
    logging.info("Idling — restart to reindex")
    while True:
        time.sleep(3600)
