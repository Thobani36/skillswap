"""
Community statistics: what the class wants, what it can teach, and who swaps most.
"""

from collections import Counter
from dataclasses import dataclass

from matching import find_matches, normalize
from models import Swap, User


@dataclass
class SkillStat:
    skill: str   # display name (first spelling seen)
    demand: int  # how many people want to learn it
    supply: int  # how many people can teach it

    @property
    def needs_teachers(self) -> bool:
        return self.demand > self.supply


def skill_stats(users: list[User]) -> list[SkillStat]:
    names: dict[str, str] = {}
    demand: Counter = Counter()
    supply: Counter = Counter()
    for user in users:
        for skill in user.learn:
            names.setdefault(normalize(skill), skill)
            demand[normalize(skill)] += 1
        for skill in user.teach:
            names.setdefault(normalize(skill), skill)
            supply[normalize(skill)] += 1
    return [SkillStat(names[key], demand[key], supply[key]) for key in names]


def most_wanted(users: list[User], limit: int = 6) -> list[SkillStat]:
    wanted = [s for s in skill_stats(users) if s.demand > 0]
    wanted.sort(key=lambda s: (-s.demand, s.supply, s.skill.lower()))
    return wanted[:limit]


def skill_gaps(users: list[User], limit: int = 8) -> list[SkillStat]:
    """Skills people want that nobody offers yet."""
    gaps = [s for s in skill_stats(users) if s.demand > 0 and s.supply == 0]
    gaps.sort(key=lambda s: (-s.demand, s.skill.lower()))
    return gaps[:limit]


def leaderboard(users: list[User], swaps: list[Swap], limit: int = 5) -> list[tuple[User, int]]:
    """People with the most completed swaps."""
    counts: Counter = Counter()
    for swap in swaps:
        if swap.status == "completed":
            counts[swap.from_id] += 1
            counts[swap.to_id] += 1
    by_id = {u.id: u for u in users}
    ranked = [(by_id[uid], n) for uid, n in counts.items() if uid in by_id]
    ranked.sort(key=lambda r: (-r[1], r[0].name.lower()))
    return ranked[:limit]


def perfect_pairs(users: list[User]) -> int:
    """How many pairs of people could teach each other something."""
    pairs = set()
    for user in users:
        for match in find_matches(user, users):
            if match.is_perfect:
                pairs.add(frozenset((user.id, match.user.id)))
    return len(pairs)


def summary(users: list[User], swaps: list[Swap]) -> dict[str, int]:
    return {
        "members": len(users),
        "skills": len({normalize(s) for u in users for s in u.teach}),
        "completed": sum(1 for s in swaps if s.status == "completed"),
        "perfect_pairs": perfect_pairs(users),
    }
