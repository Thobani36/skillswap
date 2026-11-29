import pytest

import auth
from auth import ValidationError


def register_lerato(backend, **overrides):
    fields = dict(name="Lerato Mokoena", phone="082 123 4567", pin="1234", bio="Hi!",
                  teach="Public speaking", learn="Python, Excel")
    fields.update(overrides)
    return auth.register(backend, **fields)


def test_register_creates_user_with_hashed_pin(backend):
    user = register_lerato(backend)
    assert user.id
    assert user.phone == "27821234567"
    assert user.learn == ["Python", "Excel"]
    assert user.pin_hash != "1234"
    assert len(backend.list("users")) == 1


def test_register_reports_every_bad_field(backend):
    with pytest.raises(ValidationError) as err:
        auth.register(backend, name="", phone="12", pin="12a", bio="x" * 200, teach="", learn="")
    assert set(err.value.errors) == {"name", "phone", "pin", "bio", "teach", "learn"}


def test_register_rejects_duplicate_name_case_insensitive(backend):
    register_lerato(backend)
    with pytest.raises(ValidationError) as err:
        register_lerato(backend, name="lerato  mokoena")
    assert "taken" in err.value.errors["name"]


def test_login_success_and_wrong_pin(backend):
    register_lerato(backend)
    assert auth.login(backend, "lerato mokoena", "1234").name == "Lerato Mokoena"
    with pytest.raises(ValidationError) as err:
        auth.login(backend, "Lerato Mokoena", "9999")
    assert err.value.errors == {"pin": "Name or PIN is incorrect."}
    with pytest.raises(ValidationError):
        auth.login(backend, "Nobody", "1234")


def test_login_requires_both_fields(backend):
    with pytest.raises(ValidationError) as err:
        auth.login(backend, "", "")
    assert set(err.value.errors) == {"name", "pin"}


def test_update_profile_saves_and_validates(backend):
    user = register_lerato(backend)
    updated = auth.update_profile(backend, user, "New bio", "Public speaking, Chess", "Guitar")
    assert updated.teach == ["Public speaking", "Chess"]
    assert backend.get("users", user.id)["learn"] == "Guitar"
    with pytest.raises(ValidationError):
        auth.update_profile(backend, user, "", "", "Guitar")


def test_update_profile_changes_phone_without_pin(backend):
    user = register_lerato(backend)
    updated = auth.update_profile(backend, user, "Hi!", "Public speaking", "Python", phone="+27 71 555 0000")
    assert updated.phone == "27715550000"
    assert backend.get("users", user.id)["phone"] == "27715550000"


def test_update_profile_rejects_bad_phone_and_name(backend):
    user = register_lerato(backend)
    with pytest.raises(ValidationError) as err:
        auth.update_profile(backend, user, "Hi!", "Public speaking", "Python", name="L", phone="12")
    assert set(err.value.errors) == {"name", "phone"}


def test_rename_needs_correct_pin_and_keeps_login_working(backend):
    user = register_lerato(backend)
    with pytest.raises(ValidationError) as err:
        auth.update_profile(backend, user, "Hi!", "Public speaking", "Python", name="Lerato Dlamini")
    assert "pin" in err.value.errors
    with pytest.raises(ValidationError) as err:
        auth.update_profile(backend, user, "Hi!", "Public speaking", "Python", name="Lerato Dlamini", pin="9999")
    assert err.value.errors["pin"] == "That PIN is incorrect."
    assert user.name == "Lerato Mokoena"           # a failed save changes nothing

    renamed = auth.update_profile(backend, user, "Hi!", "Public speaking", "Python",
                                  name="  Lerato   Dlamini ", pin="1234")
    assert renamed.name == "Lerato Dlamini"
    assert auth.login(backend, "Lerato Dlamini", "1234").id == user.id
    with pytest.raises(ValidationError):
        auth.login(backend, "Lerato Mokoena", "1234")


def test_changing_only_capitals_needs_no_pin(backend):
    user = register_lerato(backend, name="lerato mokoena")
    renamed = auth.update_profile(backend, user, "Hi!", "Public speaking", "Python", name="Lerato Mokoena")
    assert renamed.name == "Lerato Mokoena"
    assert auth.login(backend, "Lerato Mokoena", "1234").id == user.id


def test_rename_to_someone_elses_name_is_rejected(backend):
    user = register_lerato(backend)
    register_lerato(backend, name="Sipho Ndlovu")
    with pytest.raises(ValidationError) as err:
        auth.update_profile(backend, user, "Hi!", "Public speaking", "Python", name="sipho ndlovu", pin="1234")
    assert "taken" in err.value.errors["name"]


def test_login_works_when_name_was_typed_with_extra_spaces(backend):
    register_lerato(backend, name="  Lerato   Mokoena ")
    assert auth.login(backend, "Lerato Mokoena", "1234").name == "Lerato Mokoena"


def test_saved_login_logs_the_same_user_back_in(backend):
    user = register_lerato(backend)
    token = auth.login_token(user)
    assert auth.user_for_token(backend, user.id, token).name == "Lerato Mokoena"


def test_saved_login_rejects_wrong_token_missing_user_and_blanks(backend):
    user = register_lerato(backend)
    assert auth.user_for_token(backend, user.id, "not-the-token") is None
    assert auth.user_for_token(backend, "999", auth.login_token(user)) is None
    assert auth.user_for_token(backend, "", "") is None


def test_renaming_changes_the_saved_login(backend):
    user = register_lerato(backend)
    old_token = auth.login_token(user)
    renamed = auth.update_profile(backend, user, "Hi!", "Public speaking", "Python", name="Lerato Dlamini", pin="1234")
    assert auth.user_for_token(backend, user.id, old_token) is None        # other devices must log in again
    assert auth.user_for_token(backend, user.id, auth.login_token(renamed)).id == user.id
