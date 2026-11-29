import pytest

from storage import ApiBackend, JsonBackend, NotFoundError, StorageError, get_backend


def run_crud(backend):
    """The same CRUD story must work on both backends."""
    assert backend.list("users") == []
    created = backend.create("users", {"name": "Lerato", "id": "ignored"})
    assert created["name"] == "Lerato"
    assert created["id"] != "ignored"

    fetched = backend.get("users", created["id"])
    assert fetched == created

    updated = backend.update("users", created["id"], {"name": "Lerato M"})
    assert updated["name"] == "Lerato M"
    assert backend.list("users") == [updated]

    backend.delete("users", created["id"])
    assert backend.list("users") == []
    with pytest.raises(NotFoundError):
        backend.get("users", created["id"])


def test_json_backend_crud(backend):
    run_crud(backend)


def test_json_backend_persists_to_disk(tmp_path):
    path = str(tmp_path / "store.json")
    JsonBackend(path).create("swaps", {"offer": "Excel"})
    assert JsonBackend(path).list("swaps")[0]["offer"] == "Excel"


def test_json_backend_damaged_file_raises_storage_error(tmp_path):
    path = tmp_path / "broken.json"
    path.write_text("{not json")
    with pytest.raises(StorageError):
        JsonBackend(str(path)).list("users")


def test_json_backend_rejects_unknown_resource(backend):
    with pytest.raises(StorageError):
        backend.list("songs")


def test_api_backend_crud_against_fake_server(api_url):
    run_crud(ApiBackend(api_url))


def test_api_backend_unreachable_server_raises_friendly_error():
    backend = ApiBackend("http://127.0.0.1:9", timeout=2)  # nothing listens on port 9
    with pytest.raises(StorageError, match="Couldn't reach the server"):
        backend.list("users")


def test_get_backend_picks_api_when_url_set(tmp_path):
    assert isinstance(get_backend("https://example.mockapi.io/api/v1"), ApiBackend)
    assert isinstance(get_backend("", str(tmp_path / "x.json")), JsonBackend)
