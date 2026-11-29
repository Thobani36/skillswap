from matching import find_matches, match_with, search_teachers, skills_match
from models import User


def make(uid, name, teach, learn):
    return User(id=uid, name=name, teach=teach, learn=learn)


def test_skills_match_whole_words_only():
    assert skills_match("Python", "python")
    assert skills_match("Python", "Python programming")
    assert skills_match("C", "C programming")
    assert not skills_match("C", "Public speaking")
    assert not skills_match("Excel", "")


def test_perfect_swap_scores_100_when_both_fully_covered():
    me = make("1", "Me", ["Public speaking"], ["Python"])
    them = make("2", "Them", ["Python"], ["Public speaking"])
    match = match_with(me, them)
    assert match.is_perfect
    assert match.score == 100
    assert match.they_teach_me == ["Python"]
    assert match.i_teach_them == ["Public speaking"]


def test_one_way_match_is_not_perfect_and_scores_lower():
    me = make("1", "Me", ["Guitar"], ["Python", "Excel"])
    them = make("2", "Them", ["Python"], ["Cooking"])
    match = match_with(me, them)
    assert not match.is_perfect
    assert match.score == 40  # one-way band 20-60: they cover 1 of my 2 wants


def test_partial_perfect_swap_still_beats_best_one_way():
    me = make("1", "Me", ["Public speaking"], ["Python", "Excel", "Photography"])
    partial_perfect = make("2", "P", ["Excel"], ["Public speaking", "Chess", "Guitar"])
    full_one_way = make("3", "O", ["Python", "Excel", "Photography"], ["Cooking"])
    assert match_with(me, partial_perfect).score == 80   # 70 + 30 * (1/3 + 1/3) / 2
    assert match_with(me, full_one_way).score == 60       # best possible one-way
    assert match_with(me, partial_perfect).score > match_with(me, full_one_way).score


def test_find_matches_orders_perfect_first_and_skips_self_and_zero():
    me = make("1", "Me", ["Public speaking"], ["Python", "Excel"])
    perfect = make("2", "Perfect", ["Python"], ["Public speaking"])
    one_way = make("3", "OneWay", ["Python", "Excel"], ["Cooking"])
    nobody = make("4", "Nobody", ["Knitting"], ["Surfing"])
    matches = find_matches(me, [me, one_way, nobody, perfect])
    assert [m.user.name for m in matches] == ["Perfect", "OneWay"]


def test_search_teachers_matches_partial_words():
    users = [make("1", "A", ["Excel"], []), make("2", "B", ["Advanced Excel", "SQL"], []), make("3", "C", ["SQL"], [])]
    results = search_teachers("exc", users, exclude_id="1")
    assert [(u.name, hits) for u, hits in results] == [("B", ["Advanced Excel"])]
    assert search_teachers("   ", users) == []


def test_people_to_help_skips_me_and_people_who_want_nothing():
    import random
    from matching import people_to_help
    me = User(id="1", name="Me", teach=["Excel"], learn=["Python"])
    a = User(id="2", name="A", teach=["Chess"], learn=["Guitar"])
    b = User(id="3", name="B", teach=["Chess"], learn=[])
    c = User(id="4", name="C", teach=[], learn=["Knitting"])
    found = people_to_help(me, [me, a, b, c], rng=random.Random(1))
    assert {u.id for u in found} == {"2", "4"}


def test_people_to_help_prefers_people_not_already_listed_and_limits():
    import random
    from matching import people_to_help
    me = User(id="1", name="Me", teach=["Excel"], learn=["Python"])
    others = [User(id=str(i), name=f"P{i}", learn=["Guitar"]) for i in range(2, 12)]
    found = people_to_help(me, [me, *others], skip_ids={"2", "3"}, limit=4, rng=random.Random(1))
    assert len(found) == 4 and not {"2", "3"} & {u.id for u in found}
    # if everyone is skipped, fall back to anyone who wants help
    assert len(people_to_help(me, [me, *others[:2]], skip_ids={"2", "3"}, rng=random.Random(1))) == 2
    # people I can't send a request to (open swap) are never shown
    assert people_to_help(me, [me, *others[:2]], never_ids={"2", "3"}) == []


def test_search_people_finds_names_first_then_skills():
    from matching import search_people
    me = make("1", "Me Myself", ["Excel"], [])
    lerato = make("2", "Lerato Mokoena", ["Public speaking"], ["Python"])
    sipho = make("3", "Sipho Ndlovu", ["Python"], ["Public speaking"])
    lebo = make("4", "Lebo Pythonson", ["Chess"], [])
    users = [me, lerato, sipho, lebo]

    assert [(u.name, hits) for u, hits in search_people("le", users, exclude_id="1")] == [
        ("Lebo Pythonson", []), ("Lerato Mokoena", [])]
    assert [u.name for u, _ in search_people("mokoena", users)] == ["Lerato Mokoena"]      # surname
    assert [u.name for u, _ in search_people("lerato mo", users)] == ["Lerato Mokoena"]    # full name
    # a name match comes before people who only teach the skill
    assert [(u.name, hits) for u, hits in search_people("python", users)] == [
        ("Lebo Pythonson", []), ("Sipho Ndlovu", ["Python"])]


def test_search_people_ignores_middle_of_names_and_blank_queries():
    from matching import search_people
    users = [make("1", "Lerato Mokoena", ["Public speaking"], []), make("2", "Me", ["Excel"], [])]
    assert search_people("rato", users) == []
    assert search_people("  ", users) == []
    assert search_people("me", users, exclude_id="2") == []     # never yourself
