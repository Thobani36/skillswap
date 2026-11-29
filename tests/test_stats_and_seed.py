import stats
from auth import login
from models import Swap, User
from seed_data import DEMO_PIN, DEMO_USERS, seed_demo_data


def load(backend):
    users = [User.from_dict(d) for d in backend.list("users")]
    swaps = [Swap.from_dict(d) for d in backend.list("swaps")]
    return users, swaps


def test_seed_runs_once_and_demo_login_works(backend):
    assert seed_demo_data(backend) == len(DEMO_USERS)
    assert seed_demo_data(backend) == 0  # already seeded
    assert login(backend, "Lerato Mokoena", DEMO_PIN).first_name == "Lerato"


def test_community_stats_on_demo_data(backend):
    seed_demo_data(backend)
    users, swaps = load(backend)

    gaps = {s.skill for s in stats.skill_gaps(users)}
    assert gaps == {"Sign language", "Driving theory"}

    top_user, top_count = stats.leaderboard(users, swaps)[0]
    assert (top_user.name, top_count) == ("Johan van der Merwe", 2)

    wanted = stats.most_wanted(users)
    assert wanted[0].demand >= wanted[-1].demand

    summary = stats.summary(users, swaps)
    assert summary["members"] == 12
    assert summary["completed"] == 4
    assert summary["perfect_pairs"] > 0


def test_needs_teachers_flag():
    assert stats.SkillStat("Excel", demand=3, supply=1).needs_teachers
    assert not stats.SkillStat("Chess", demand=1, supply=2).needs_teachers
