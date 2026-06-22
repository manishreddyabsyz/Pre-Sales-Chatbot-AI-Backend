import logging
import pathlib
import sys
import time
import uuid

import requests
from langchain.text_splitter import CharacterTextSplitter
from qdrant_client.http.models import PointStruct

path = pathlib.Path(__file__).parent.parent
sys.path.append(str(path))

from clients.datareader_client import DataReader
from clients.embedding_service import EmbeddingService
from clients.qdrants_client import VectorDBClient
from clients.spoint_client import SPoint_client
from config import config

logging.basicConfig(level=logging.INFO)
model = EmbeddingService()


def get_text_chunks(text):
    text_splitter = CharacterTextSplitter(
        separator="\n", chunk_size=1000, chunk_overlap=200, length_function=len
    )
    chunks = text_splitter.split_text(text)
    return chunks


def get_embedding(text_chunks, document_name, document_url, doc_mod_time, item_id):
    points = []
    for idx, chunk in enumerate(text_chunks):
        embeddings = model.text_to_embedding(chunk)
        point_id = str(uuid.uuid4())  # Generate a unique ID for the point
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


def extract(document_name, d_url, reader_client=None):
    """read documents"""
    bytes_doc = requests.get(d_url)

    if document_name.rsplit(".", 1)[1] == "pdf":
        doc_construct = reader_client.pdf_reader_from_bytes(bytes_doc.content)
        doc_content = ""
        for page in doc_construct:
            doc_content += page.extract_text()
    elif document_name.rsplit(".", 1)[1] in ["doc", "docx"]:
        doc_content = reader_client.word_reader_from_bytes(bytes_doc.content)
    elif document_name.rsplit(".", 1)[1] == "msg":
        doc_content = reader_client.msg_reader_from_bytes(bytes_doc.content)
    elif document_name.rsplit(".", 1)[1] in ["ppt", "pptx"]:
        doc_content = reader_client.ppt_reader_from_bytes(bytes_doc.content)

    logging.info(f"Document has been extracted")
    return doc_content if doc_content else None


def transform(document, document_url, doc_mod_time, document_name, item_id):
    """transform documents to embeddings"""
    chunks = get_text_chunks(document)
    document_set_of_points = get_embedding(
        chunks, document_name, document_url, doc_mod_time, item_id
    )
    logging.info(
        f"Document {document_name} transformed. Chunk count of documents: {len(chunks)}"
    )
    return document_set_of_points


def load(points, collectionname, client=None):
    """save embeddings to the knowledgebase"""
    client.upload_v2(points, collectionname)
    logging.info("Document added to database")


def processing(client, reader, filename, collectionname, download_url, url, moddate, item_id):
    logging.info("Processing file: %s", filename)
    content = extract(filename, download_url, reader_client=reader)
    document_set_of_points = transform(content, url, moddate, filename, item_id)
    load(document_set_of_points, collectionname, client=client)
    logging.info(f"Processing {filename} completed")


def runner():
    reader = DataReader()
    db_client = VectorDBClient()
    spoint_client = SPoint_client()
    target_list = config.spointbuilder.target_path.split(",")

    recreate = True

    for item in target_list:
        fold_id = spoint_client.get_folder_id(
            config.spointbuilder.site_id,
            config.spointbuilder.drive_id,
            item,
        )
        if not fold_id:
            continue

        if recreate:
            db_client.create_db_v2(config.vbase.collection)
            recreate = False

        response = spoint_client.get_list_of_directory(
            config.spointbuilder.site_id,
            config.spointbuilder.drive_id,
            fold_id,
        )
        if not hasattr(response, "value"):
            continue

        for file_item in range(len(response.value)):
            if any(
                x in response.value[file_item].name
                for x in [".pdf", ".doc", ".msg", ".ppt"]
            ):
                processing(
                    db_client,
                    reader,
                    response.value[file_item].name,
                    config.vbase.collection,
                    response.value[file_item].downloadUrl,
                    response.value[file_item].webUrl,
                    response.value[file_item].lastModifiedDateTime,
                    response.value[file_item].id,
                )
            else:
                logging.info(f"Skipped {response.value[file_item].name}")
                continue


if __name__ == "__main__":
    logging.info("Starting document indexing... ")
    runner()
    logging.info("Document indexing completed")
    logging.info(
        "Indexer is in IDLE state. Restart the service to reindex documents and refresh the vector database"
    )
    while True:
        time.sleep(3600)
