"""
Matching: who can teach me what I want, and who wants what I can teach.
"""

import random
from dataclasses import dataclass

from models import User


def normalize(skill: str) -> str:
    """'  Public   Speaking ' -> 'public speaking'"""
    return " ".join(str(skill).lower().split())


def skills_match(a: str, b: str) -> bool:
    """True if the skills are the same, or one is a whole-word part of the other.

    'Python' matches 'Python programming' and 'C' matches 'C programming',
    but 'C' does NOT match 'Public speaking'.
    """
    words_a, words_b = normalize(a).split(), normalize(b).split()
    if not words_a or not words_b:
        return False
    short, long = sorted((words_a, words_b), key=len)
    return any(long[i:i + len(short)] == short for i in range(len(long) - len(short) + 1))


def matching_offers(offers: list[str], wants: list[str]) -> list[str]:
    """The offered skills that satisfy at least one wanted skill."""
    return [offer for offer in offers if any(skills_match(offer, want) for want in wants)]


def coverage(wants: list[str], offers: list[str]) -> float:
    """Fraction (0-1) of the wanted skills that the offers cover."""
    if not wants:
        return 0.0
    covered = sum(1 for want in wants if any(skills_match(offer, want) for offer in offers))
    return covered / len(wants)


@dataclass
class Match:
    user: User
    they_teach_me: list[str]
    i_teach_them: list[str]
    score: int  # 0-100

    @property
    def is_perfect(self) -> bool:
        """A Perfect Swap: both people can teach each other something."""
        return bool(self.they_teach_me and self.i_teach_them)


def match_score(they_cover_me: float, i_cover_them: float) -> int:
    """Perfect Swaps score 70-100, one-way matches 20-60, no match 0.

    Inside each band, the more of each other's wanted skills you cover, the higher.
    """
    if they_cover_me and i_cover_them:
        return round(70 + 30 * (they_cover_me + i_cover_them) / 2)
    one_way = max(they_cover_me, i_cover_them)
    return round(20 + 40 * one_way) if one_way else 0


def match_with(me: User, them: User) -> Match:
    they_teach_me = matching_offers(them.teach, me.learn)
    i_teach_them = matching_offers(me.teach, them.learn)
    score = match_score(coverage(me.learn, them.teach), coverage(them.learn, me.teach))
    return Match(them, they_teach_me, i_teach_them, score)


def find_matches(me: User, users: list[User]) -> list[Match]:
    """Everyone with something to swap, Perfect Swaps first, then by score."""
    matches = [match_with(me, other) for other in users if other.id != me.id]
    matches = [m for m in matches if m.score > 0]
    matches.sort(key=lambda m: (not m.is_perfect, -m.score, m.user.name.lower()))
    return matches


def search_teachers(query: str, users: list[User], exclude_id: str | None = None) -> list[tuple[User, list[str]]]:
    """People who teach a skill containing `query` (partial words work while typing)."""
    q = normalize(query)
    if not q:
        return []
    results = []
    for user in users:
        if user.id == exclude_id:
            continue
        hits = [skill for skill in user.teach if q in normalize(skill)]
        if hits:
            results.append((user, hits))
    results.sort(key=lambda r: r[0].name.lower())
    return results


def name_matches(query: str, name: str) -> bool:
    """'le' matches 'Lerato Mokoena', so do 'mok' and 'lerato mo'; 'rato' doesn't."""
    q, full = normalize(query), normalize(name)
    return bool(q) and (full.startswith(q) or any(word.startswith(q) for word in full.split()))


def search_people(query: str, users: list[User], exclude_id: str | None = None) -> list[tuple[User, list[str]]]:
    """Classmates whose name matches `query` first, then people who teach a matching skill.

    Each result is (user, their teach skills that contain the query).
    """
    if not normalize(query):
        return []
    by_name, by_skill = [], []
    for user, hits in [(u, [s for s in u.teach if normalize(query) in normalize(s)])
                       for u in users if u.id != exclude_id]:
        if name_matches(query, user.name):
            by_name.append((user, hits))
        elif hits:
            by_skill.append((user, hits))
    by_name.sort(key=lambda r: r[0].name.lower())
    by_skill.sort(key=lambda r: r[0].name.lower())
    return by_name + by_skill


def people_to_help(me: User, users: list[User], skip_ids=frozenset(), never_ids=frozenset(),
                   limit: int = 4, rng=random) -> list[User]:
    """A random handful of people who want to learn something (for "Lend a hand").

    `skip_ids`: people already shown elsewhere; used only if nobody else is left.
    `never_ids`: people who must not be shown at all (e.g. an open request with them).
    """
    wanting = [u for u in users if u.id != me.id and u.learn and u.id not in never_ids]
    fresh = [u for u in wanting if u.id not in skip_ids]
    pool = fresh or wanting
    return rng.sample(pool, min(limit, len(pool)))
