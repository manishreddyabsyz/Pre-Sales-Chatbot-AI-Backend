from typing import List

from azure.storage.fileshare import ShareDirectoryClient, ShareFileClient

from uploader_service.config import config


class AzureStorageClient:
    def __init__(self, share_name: str, dir_path: str):
        self.con_str: str = config.filestorage.cs
        self.share: str = share_name
        self.dir: str = dir_path

    def read_dir_of_share(self) -> List:
        parent_dir = ShareDirectoryClient.from_connection_string(
            conn_str=self.con_str, share_name=self.share, directory_path=self.dir
        )
        list_dirs = list(parent_dir.list_directories_and_files())
        return list_dirs

    def read_content_to_stream(self, filename: str):
        file_client = ShareFileClient.from_connection_string(
            conn_str=self.con_str, share_name=self.share, file_path=filename
        )
        data = file_client.download_file().readall()
        return data
