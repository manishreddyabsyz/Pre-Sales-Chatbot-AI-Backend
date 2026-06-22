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
    api_key: str = ""
    port: int = 6333
    vector_size: int = 1536
    collection: str = ""  # set per-collection env; empty when running the API


class GoogleDrive(BaseSettings):
    class Config:
        env_prefix = "GOOGLE_"

    client_id: str
    client_secret: str
    refresh_token: str
    token_uri: str = "https://oauth2.googleapis.com/token"
    drive_parent_id: str        # Shared Drive root ID (starts with 0A)
    drive_folder_id: str = ""  # Folder for this collection; empty when running the API


class Config(BaseSettings):
    sync: int = 3
    open_api: OpenAPI = Field(default_factory=OpenAPI)
    embeddings: Embeddings = Field(default_factory=Embeddings)
    vbase: VectorBase = Field(default_factory=VectorBase)
    gdrive: GoogleDrive = Field(default_factory=GoogleDrive)


# GLOBAL SHARED CONFIG OBJECT
# DO NOT MUTATE AT RUNTIME
config = Config()
