from copy_to_mockapi import copy_data
from models import User
from storage import ApiBackend


def add_user(backend, name, phone):
    return backend.create("users", User(name=name, phone=phone, teach=["Excel"], learn=["Python"]).to_dict())


def add_swap(backend, from_id, to_id, offer="Python", want=""):
    return backend.create("swaps", {"from_id": from_id, "to_id": to_id, "offer": offer, "want": want,
                                    "message": "", "status": "pending", "created_at": "2026-11-29T08:00:00"})


def local_data_with_a_gap(backend):
    """Ann (id 1), a deleted user (id 2), Ben (id 3): mockapi will number them 1 and 2."""
    ann = add_user(backend, "Ann Real", "27821234567")
    gone = add_user(backend, "Gone Person", "27600000002")
    ben = add_user(backend, "Ben Demo", "27600000003")
    backend.delete("users", gone["id"])
    add_swap(backend, ben["id"], ann["id"])
    add_swap(backend, gone["id"], ann["id"])          # points at someone who no longer exists
    return ann, ben


def test_copy_replaces_old_data_and_keeps_swaps_on_the_right_people(backend, api_url):
    local_data_with_a_gap(backend)
    target = ApiBackend(api_url)
    target.create("users", {"name": "Old sample row"})

    report = copy_data(backend, target)

    users = {u["name"]: u for u in target.list("users")}
    assert set(users) == {"Ann Real", "Ben Demo"}
    [swap] = target.list("swaps")
    assert (swap["from_id"], swap["to_id"]) == (users["Ben Demo"]["id"], users["Ann Real"]["id"])
    assert report == {"users": 2, "swaps": 1, "skipped_swaps": 1, "fake_phones": 1}


def test_copy_swaps_real_numbers_for_fake_ones(backend, api_url):
    local_data_with_a_gap(backend)
    target = ApiBackend(api_url)
    copy_data(backend, target)
    phones = {u["name"]: u["phone"] for u in target.list("users")}
    assert phones["Ben Demo"] == "27600000003"                     # demo numbers stay
    assert phones["Ann Real"] != "27821234567" and phones["Ann Real"].startswith("2760000")


def test_copy_can_keep_real_numbers(backend, api_url):
    local_data_with_a_gap(backend)
    target = ApiBackend(api_url)
    report = copy_data(backend, target, keep_phones=True)
    assert {u["phone"] for u in target.list("users")} == {"27821234567", "27600000003"}
    assert report["fake_phones"] == 0
