"""
Persistence: two interchangeable backends with the same methods.

    ApiBackend   - talks to mockapi.io with GET / POST / PUT / DELETE (requests)
    JsonBackend  - stores everything in a local JSON file (offline fallback)

Both return plain dicts. Any failure becomes a StorageError with a friendly
message, so the UI can show it instead of crashing.
"""

import copy
import json
import os
import threading

import requests

import config

RESOURCES = ("users", "swaps")


class StorageError(Exception):
    """Something went wrong reading or writing data."""


class NotFoundError(StorageError):
    """The requested record doesn't exist."""


class ApiBackend:
    """REST backend for a mockapi.io project with 'users' and 'swaps' resources."""

    def __init__(self, base_url: str, timeout: float = config.REQUEST_TIMEOUT):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def _url(self, resource: str, item_id: str | None = None) -> str:
        url = f"{self.base_url}/{resource}"
        return f"{url}/{item_id}" if item_id is not None else url

    def _request(self, method: str, url: str, **kwargs):
        try:
            response = requests.request(method, url, timeout=self.timeout, **kwargs)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.HTTPError as err:
            if err.response is not None and err.response.status_code == 404:
                raise NotFoundError("That record no longer exists.") from err
            raise StorageError(f"The server returned an error ({err}).") from err
        except requests.exceptions.RequestException as err:
            raise StorageError(
                "Couldn't reach the server. Check your internet connection."
            ) from err
        except ValueError as err:  # response wasn't valid JSON
            raise StorageError("The server sent back something unexpected.") from err

    def list(self, resource: str) -> list[dict]:
        try:
            return self._request("GET", self._url(resource))
        except NotFoundError:
            return []  # mockapi can answer 404 for an empty resource

    def get(self, resource: str, item_id: str) -> dict:
        return self._request("GET", self._url(resource, item_id))

    def create(self, resource: str, data: dict) -> dict:
        payload = {k: v for k, v in data.items() if k != "id"}  # the server assigns ids
        return self._request("POST", self._url(resource), json=payload)

    def update(self, resource: str, item_id: str, data: dict) -> dict:
        return self._request("PUT", self._url(resource, item_id), json=data)

    def delete(self, resource: str, item_id: str) -> dict:
        return self._request("DELETE", self._url(resource, item_id))


class JsonBackend:
    """Local JSON-file backend. Thread-safe, so several web sessions can share it."""

    _locks: dict[str, threading.Lock] = {}
    _locks_guard = threading.Lock()

    def __init__(self, path: str):
        self.path = os.path.abspath(path)
        with JsonBackend._locks_guard:
            self._lock = JsonBackend._locks.setdefault(self.path, threading.Lock())

    # -- file helpers -------------------------------------------------------
    def _load(self) -> dict:
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except FileNotFoundError:
            data = {}
        except (json.JSONDecodeError, OSError) as err:
            raise StorageError(f"The data file is damaged or unreadable: {err}") from err
        for resource in RESOURCES:
            data.setdefault(resource, [])
        return data

    def _save(self, data: dict) -> None:
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        tmp_path = self.path + ".tmp"
        try:
            with open(tmp_path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
            os.replace(tmp_path, self.path)  # atomic: never leaves a half-written file
        except OSError as err:
            raise StorageError(f"Couldn't save data: {err}") from err

    @staticmethod
    def _check(resource: str) -> None:
        if resource not in RESOURCES:
            raise StorageError(f"Unknown resource '{resource}'.")

    @staticmethod
    def _find(records: list[dict], item_id: str) -> dict:
        for record in records:
            if str(record.get("id")) == str(item_id):
                return record
        raise NotFoundError("That record no longer exists.")

    # -- public API (same as ApiBackend) -------------------------------------
    def list(self, resource: str) -> list[dict]:
        self._check(resource)
        with self._lock:
            return copy.deepcopy(self._load()[resource])

    def get(self, resource: str, item_id: str) -> dict:
        self._check(resource)
        with self._lock:
            return copy.deepcopy(self._find(self._load()[resource], item_id))

    def create(self, resource: str, data: dict) -> dict:
        self._check(resource)
        with self._lock:
            store = self._load()
            records = store[resource]
            next_id = max((int(r["id"]) for r in records if str(r.get("id", "")).isdigit()), default=0) + 1
            record = {k: v for k, v in data.items() if k != "id"}
            record["id"] = str(next_id)
            records.append(record)
            self._save(store)
            return copy.deepcopy(record)

    def update(self, resource: str, item_id: str, data: dict) -> dict:
        self._check(resource)
        with self._lock:
            store = self._load()
            record = self._find(store[resource], item_id)
            record.update({k: v for k, v in data.items() if k != "id"})
            self._save(store)
            return copy.deepcopy(record)

    def delete(self, resource: str, item_id: str) -> dict:
        self._check(resource)
        with self._lock:
            store = self._load()
            record = self._find(store[resource], item_id)
            store[resource].remove(record)
            self._save(store)
            return copy.deepcopy(record)


def get_backend(api_base_url: str | None = None, data_file: str | None = None):
    """ApiBackend if an API URL is configured, otherwise the local JSON backend."""
    url = config.API_BASE_URL if api_base_url is None else api_base_url
    if url.strip():
        return ApiBackend(url.strip())
    return JsonBackend(data_file or config.DATA_FILE)
