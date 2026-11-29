from models import Swap, User, join_skills, normalize_phone, split_skills


def test_split_skills_trims_dedupes_and_drops_empties():
    assert split_skills(" Excel, python ,, EXCEL,  Public   speaking ") == ["Excel", "python", "Public speaking"]
    assert split_skills(["Guitar", "guitar"]) == ["Guitar"]
    assert split_skills("") == []
    assert split_skills(None) == []


def test_join_skills():
    assert join_skills(["Excel", "Python"]) == "Excel, Python"


def test_normalize_phone_converts_sa_numbers():
    assert normalize_phone("082 123 4567") == "27821234567"
    assert normalize_phone("+27 82 123 4567") == "27821234567"
    assert normalize_phone("") == ""


def test_user_round_trip_and_helpers():
    user = User(name="Lerato Mokoena", teach=["Public speaking"], learn=["Python", "Excel"], id="7")
    data = user.to_dict()
    assert data["learn"] == "Python, Excel"
    again = User.from_dict(data)
    assert again == user
    assert again.first_name == "Lerato"
    assert again.initials == "LM"


def test_user_to_dict_omits_missing_id():
    assert "id" not in User(name="New Person").to_dict()


def test_swap_from_dict_rejects_unknown_status():
    swap = Swap.from_dict({"id": 3, "from_id": "1", "to_id": "2", "offer": "A", "want": "B", "status": "weird"})
    assert swap.status == "pending"
    assert swap.id == "3"
    assert swap.partner_id("1") == "2"
    assert swap.partner_id("2") == "1"
