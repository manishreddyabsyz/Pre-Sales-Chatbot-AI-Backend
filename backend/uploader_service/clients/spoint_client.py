import json
import logging
from functools import cache
from types import SimpleNamespace

import msal
import requests

from uploader_service.config import config

logging.basicConfig(level=logging.INFO)


class SPoint_client:

    def __init__(self):
        self.tenantID = config.sharepoint.tenant_id
        self.clientID = config.sharepoint.client_id
        self.clientSecret = config.sharepoint.client_secret
        self.authority = "https://login.microsoftonline.com/" + self.tenantID
        self.scope = config.sharepoint.scope.split(",")

    @cache
    def get_access_token(self):
        app = msal.ConfidentialClientApplication(
            self.clientID, authority=self.authority, client_credential=self.clientSecret
        )
        access_token = app.acquire_token_for_client(scopes=self.scope)
        try:
            TOKEN = access_token["access_token"]
            logging.info("Token has been obtained")
            return TOKEN
        except Exception as e:
            return access_token

    def make_request(self, url):
        # TODO: delete token from config when application token will workon all envs
        token = config.spointbuilder.token or self.get_access_token()
        logging.getLogger().info(f"config.spointbuilder.token {config.spointbuilder.token}")
        logging.getLogger().info(f"self.get_access_token() {self.get_access_token()}")
        logging.getLogger().info(f"token selected {token}")
        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        }
        response = requests.get(url, headers=headers)
        logging.getLogger().info(f"result in make_request {response.text}")
        result = response.text.replace("@microsoft.graph.downloadUrl", "downloadUrl")
        logging.getLogger().info(f"result in make_request after substitution {response.text}")
        response_object = json.loads(result, object_hook=lambda d: SimpleNamespace(**d))
        return response_object

    def get_list_of_directory(self, spoint_id, drive_id, target_folder_id):
        url = f"https://graph.microsoft.com/v1.0/sites/{spoint_id}/drives/{drive_id}/items/{target_folder_id}/children"
        return self.make_request(url)

    def get_folder_id(self, spoint_id, drive_id, path_to_folder):
        url = f"https://graph.microsoft.com/v1.0/sites/{spoint_id}/drives/{drive_id}/root:/{path_to_folder}"
        logging.getLogger().info(f"url before result in get_folder_id {url}")
        result = self.make_request(url)
        try:
            return result.id
        except Exception as e:
            logging.error(f"ERROR IN SPOINT CLIENT: {e}")
