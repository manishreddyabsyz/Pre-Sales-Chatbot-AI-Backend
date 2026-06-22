from openai import AzureOpenAI as OpenAI

from uploader_service.config import config

client = OpenAI(
    azure_endpoint=config.open_api.base,
    api_version=config.open_api.version,
    api_key=config.open_api.key,
    azure_deployment=config.embeddings.deployment,
)


class EmbeddingService:

    def __init__(self):
        self.supplier = config.embeddings.supplier
        if self.supplier == "HuggingFace" or self.supplier == "OpenAI":
            pass
        else:
            raise ValueError(
                f"Unknown supplier: {self.supplier}. Choose between 'HuggingFace' and 'OpenAI'"
            )

    def text_to_embedding(self, text):
        """
        Transform text to embedding
        :param text: text for conversion
        :return: an embedding
        """
        if self.supplier == "HuggingFace":
            return self.__create_huggingface_embedding(text)
        if self.supplier == "OpenAI":
            return self.__create_openai_embedding(text)
        raise ValueError("Unknown supplier")

    @staticmethod
    def __create_huggingface_embedding(text):
        raise NotImplemented

    @staticmethod
    def __create_openai_embedding(text):
        response = client.embeddings.create(
            input=text,
            model=config.embeddings.model,
        )
        return response.data[0].embedding
