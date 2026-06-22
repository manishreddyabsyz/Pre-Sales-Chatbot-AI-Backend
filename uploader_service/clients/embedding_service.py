from openai import AzureOpenAI, OpenAI

from uploader_service.config import config

# Use plain OpenAI when key starts with "sk-", otherwise Azure OpenAI
if config.open_api.key.startswith("sk-"):
    _client = OpenAI(api_key=config.open_api.key)
else:
    _client = AzureOpenAI(
        azure_endpoint=config.open_api.base,
        api_version=config.open_api.version,
        api_key=config.open_api.key,
        azure_deployment=config.embeddings.deployment,
    )


class EmbeddingService:

    def __init__(self):
        self.supplier = config.embeddings.supplier
        if self.supplier not in ("HuggingFace", "OpenAI"):
            raise ValueError(f"Unknown supplier: {self.supplier}. Choose 'HuggingFace' or 'OpenAI'")

    def text_to_embedding(self, text: str):
        if self.supplier == "OpenAI":
            return self._openai_embedding(text)
        raise ValueError("HuggingFace not implemented")

    @staticmethod
    def _openai_embedding(text: str):
        response = _client.embeddings.create(input=text, model=config.embeddings.model)
        return response.data[0].embedding
