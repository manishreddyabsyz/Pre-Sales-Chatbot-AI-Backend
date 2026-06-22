import io
import logging
from typing import List, Optional

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload, MediaIoBaseUpload

logging.basicConfig(level=logging.INFO)

FOLDER_MIME = "application/vnd.google-apps.folder"


def _build_credentials(client_id, client_secret, refresh_token, token_uri) -> Credentials:
    creds = Credentials(
        token=None,
        refresh_token=refresh_token,
        token_uri=token_uri,
        client_id=client_id,
        client_secret=client_secret,
    )
    creds.refresh(Request())
    return creds


class GoogleDriveClient:

    def __init__(
        self,
        client_id: Optional[str] = None,
        client_secret: Optional[str] = None,
        refresh_token: Optional[str] = None,
        token_uri: Optional[str] = None,
        shared_drive_id: Optional[str] = None,
    ):
        # Fall back to config when not explicitly provided
        if not client_id:
            from uploader_service.config import config as _cfg
            client_id = _cfg.gdrive.client_id
            client_secret = _cfg.gdrive.client_secret
            refresh_token = _cfg.gdrive.refresh_token
            token_uri = _cfg.gdrive.token_uri
            shared_drive_id = shared_drive_id or _cfg.gdrive.drive_parent_id

        creds = _build_credentials(client_id, client_secret, refresh_token, token_uri or "https://oauth2.googleapis.com/token")
        self.service = build("drive", "v3", credentials=creds)
        self.shared_drive_id = shared_drive_id

    # ── Private ───────────────────────────────────────────────────────────────

    def _list_items(self, folder_id: str) -> List[dict]:
        results = (
            self.service.files()
            .list(
                q=f"'{folder_id}' in parents and trashed=false",
                fields="files(id, name, mimeType, modifiedTime, webViewLink)",
                pageSize=1000,
                supportsAllDrives=True,
                includeItemsFromAllDrives=True,
                corpora="drive",
                driveId=self.shared_drive_id,
            )
            .execute()
        )
        return results.get("files", [])

    # ── Public ────────────────────────────────────────────────────────────────

    def list_files_recursive(self, folder_id: str) -> List[dict]:
        """Recursively list all files (non-folders) inside a folder."""
        all_files = []
        for item in self._list_items(folder_id):
            if item["mimeType"] == FOLDER_MIME:
                logging.info("Entering sub-folder: %s", item["name"])
                all_files.extend(self.list_files_recursive(item["id"]))
            else:
                all_files.append(item)
        return all_files

    def download_file_bytes(self, file_id: str) -> bytes:
        """Download a file's content as bytes."""
        request = self.service.files().get_media(fileId=file_id, supportsAllDrives=True)
        buffer = io.BytesIO()
        downloader = MediaIoBaseDownload(buffer, request)
        done = False
        while not done:
            _, done = downloader.next_chunk()
        return buffer.getvalue()

    def upload_file(self, file_bytes: bytes, filename: str, mime_type: str, folder_id: str) -> dict:
        """Upload a file into a specific Google Drive folder."""
        metadata = {"name": filename, "parents": [folder_id]}
        media = MediaIoBaseUpload(io.BytesIO(file_bytes), mimetype=mime_type, resumable=True)
        uploaded = (
            self.service.files()
            .create(
                body=metadata,
                media_body=media,
                fields="id, name, webViewLink",
                supportsAllDrives=True,
            )
            .execute()
        )
        logging.info("Uploaded %s → Drive id %s", filename, uploaded.get("id"))
        return uploaded

    def delete_file(self, file_id: str) -> None:
        """Permanently delete a file from Google Drive."""
        self.service.files().delete(fileId=file_id, supportsAllDrives=True).execute()
        logging.info("Deleted Drive file %s", file_id)
