import logging

import qdrant_client.http.models as qmodels
from qdrant_client.conversions import common_types as types
import qdrant_client as qc
from uploader_service.config import config


class VectorDBClient:
    def __init__(self):
        if config.vbase.api_key:
            # Qdrant Cloud — URL already contains protocol+host, no port needed
            self.client = qc.QdrantClient(url=config.vbase.url, api_key=config.vbase.api_key)
        else:
            # Local Qdrant
            self.client = qc.QdrantClient(url=config.vbase.url, port=config.vbase.port)
        self.dimension = config.vbase.vector_size
        self.METRIC = qmodels.Distance.DOT
        self.METRICv2 = qmodels.Distance.COSINE
        self.log = logging.getLogger()

    def create_db_v2(self, collection):
        self.client.recreate_collection(
            collection_name=collection,
            vectors_config=qmodels.VectorParams(size=self.dimension, distance=self.METRICv2),
        )
        self.log.info("Created collection with name %s", self.client.get_collection(collection_name=collection))

    def create_db(self, collection):
        """
        Delete and create empty knowledgebase
        """
        self.client.recreate_collection(
            collection_name=collection,
            vectors_config=qmodels.VectorParams(
                size=self.dimension,
                distance=self.METRIC,
            )
        )
        self.log.info("Created collection with name %s", collection)

    def upload_v2(self, get_points, collection):
        """
        Upload vectors into the knowledgebase
        :param get_points: Points of vectors
        :param collection: Name of the target collection
        """
        self.client.upsert(
            collection_name=collection,
            wait=True,
            points=get_points
        )
        self.log.debug("Success")

    def upload(self, ids, vectors, payloads, collection):
        """
        Upload vectors into the knowledgebase
        :param ids: IDs of points
        :param vectors: Coordinates of points
        :param payloads: Data of points
        :param collection: Name of the target collection
        """
        self.client.upsert(
            collection_name=collection,
            points=qmodels.Batch(
                ids=ids,
                vectors=vectors,
                payloads=payloads
            ),
        )
        self.log.debug("Success")

    def check_collection(self, collection) -> types.CollectionInfo:
        """
        Get detailed information about the knowledgebase
        :return: Detailed information about the knowledgebase or nothing
        :rtype: types.CollectionInfo
        """
        try:
            self.client.get_collection(collection_name=collection)
            return True
        except Exception as e:
            return False

    def search_payload(self, document_name: str, collection: str):
        """
        Get detailed information about the payload by filter
        :return: Detailed information about the payload record or nothing
        """
        return self.client.scroll(
            collection_name=collection,
            scroll_filter=qmodels.Filter(
                must=[
                    qmodels.FieldCondition(
                        key="document_name",
                        match=qmodels.MatchValue(value=document_name),
                    ),
                ]
            ),
        )

    def update_payload(self, id_rec, vectors, payloads, collection):
        self.client.overwrite_payload(
            collection_name=collection,
            payload=payloads,
            points=[id_rec],
        )

