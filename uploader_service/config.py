from pydantic import BaseSettings, Field


class OpenAPI(BaseSettings):
    class Config:
        env_prefix = "OPENAI_API_"

    key: str
    base: str = "https://az-adgm-myadgm-azureopenai.openai.azure.com"
    version: str = "2023-07-01-preview"


class Embeddings(BaseSettings):
    class Config:
        env_prefix = "EMBEDDING_"

    supplier: str
    model: str
    temperature: float
    token_count: int
    deployment: str


class VectorBase(BaseSettings):
    class Config:
        env_prefix = "QDRANT_"

    url: str
    port: int
    vector_size: int = 1536
    collection: str = "POLICIESv2"


class FileStorage(BaseSettings):
    class Config:
        env_prefix = "AZURE_STORAGE_"

    cs: str


class SharePoint(BaseSettings):
    tenant_id: str
    client_id: str
    client_secret: str
    scope: str


class SharePointURLBuilder(BaseSettings):
    token: str
    site_id: str
    drive_id: str
    target_path: str


class Config(BaseSettings):
    sync: int = 3
    open_api: OpenAPI = Field(default_factory=OpenAPI)
    embeddings: Embeddings = Field(default_factory=Embeddings)
    vbase: VectorBase = Field(default_factory=VectorBase)
    filestorage: FileStorage = Field(default_factory=FileStorage)
    sharepoint: SharePoint = Field(default_factory=SharePoint)
    spointbuilder: SharePointURLBuilder = Field(default_factory=SharePointURLBuilder)


# GLOBAL SHARED CONFIG OBJECT
# DO NOT MUTATE AT RUNTIME
config = Config()
