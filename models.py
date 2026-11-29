"""
Data models: plain Python classes with no Flet code, so they can be tested
and reused independently of how they're displayed.
"""

from dataclasses import dataclass, field
from datetime import datetime

SWAP_STATUSES = ("pending", "accepted", "declined", "completed")


def now_iso() -> str:
    """Current local time as an ISO string, e.g. '2026-11-28T14:05:00'."""
    return datetime.now().isoformat(timespec="seconds")


def split_skills(value) -> list[str]:
    """Turn 'Excel, python,  Excel' (or a list) into ['Excel', 'python'].

    Trims spaces, drops empty items and removes case-insensitive duplicates,
    keeping the first spelling.
    """
    if value is None:
        return []
    items = value if isinstance(value, list) else str(value).split(",")
    skills, seen = [], set()
    for item in items:
        skill = " ".join(str(item).split())
        if skill and skill.lower() not in seen:
            seen.add(skill.lower())
            skills.append(skill)
    return skills


def join_skills(skills: list[str]) -> str:
    """['Excel', 'Python'] -> 'Excel, Python' (how skills are stored)."""
    return ", ".join(skills)


def normalize_phone(phone: str) -> str:
    """Keep digits only and convert South African 0XX numbers to 27XX.

    '082 123 4567' -> '27821234567'   (the format WhatsApp links need)
    """
    digits = "".join(ch for ch in str(phone or "") if ch.isdigit())
    if len(digits) == 10 and digits.startswith("0"):
        digits = "27" + digits[1:]
    return digits


@dataclass
class User:
    name: str
    phone: str = ""
    pin_hash: str = ""
    bio: str = ""
    teach: list[str] = field(default_factory=list)
    learn: list[str] = field(default_factory=list)
    created_at: str = ""
    id: str | None = None

    @property
    def first_name(self) -> str:
        return self.name.split()[0] if self.name.split() else self.name

    @property
    def initials(self) -> str:
        parts = self.name.split()
        letters = "".join(p[0] for p in parts[:2]) if parts else "?"
        return letters.upper()

    @classmethod
    def from_dict(cls, data: dict) -> "User":
        return cls(
            id=str(data["id"]) if data.get("id") is not None else None,
            name=str(data.get("name", "")),
            phone=str(data.get("phone", "")),
            pin_hash=str(data.get("pin_hash", "")),
            bio=str(data.get("bio", "")),
            teach=split_skills(data.get("teach")),
            learn=split_skills(data.get("learn")),
            created_at=str(data.get("created_at", "")),
        )

    def to_dict(self) -> dict:
        data = {
            "name": self.name,
            "phone": self.phone,
            "pin_hash": self.pin_hash,
            "bio": self.bio,
            "teach": join_skills(self.teach),
            "learn": join_skills(self.learn),
            "created_at": self.created_at,
        }
        if self.id is not None:
            data["id"] = self.id
        return data


@dataclass
class Swap:
    """A swap request: from_id teaches `offer` and learns `want` from to_id.

    A free help offer is a swap with nothing wanted in return (`want` is empty).
    """

    from_id: str
    to_id: str
    offer: str
    want: str
    message: str = ""
    status: str = "pending"
    created_at: str = ""
    id: str | None = None

    def involves(self, user_id: str) -> bool:
        return user_id in (self.from_id, self.to_id)

    @property
    def is_free_help(self) -> bool:
        """Help offered with nothing asked in return."""
        return not self.want

    def partner_id(self, user_id: str) -> str:
        """The other person in this swap."""
        return self.to_id if user_id == self.from_id else self.from_id

    @classmethod
    def from_dict(cls, data: dict) -> "Swap":
        status = str(data.get("status", "pending"))
        return cls(
            id=str(data["id"]) if data.get("id") is not None else None,
            from_id=str(data.get("from_id", "")),
            to_id=str(data.get("to_id", "")),
            offer=str(data.get("offer", "")),
            want=str(data.get("want", "")),
            message=str(data.get("message", "")),
            status=status if status in SWAP_STATUSES else "pending",
            created_at=str(data.get("created_at", "")),
        )

    def to_dict(self) -> dict:
        data = {
            "from_id": self.from_id,
            "to_id": self.to_id,
            "offer": self.offer,
            "want": self.want,
            "message": self.message,
            "status": self.status,
            "created_at": self.created_at,
        }
        if self.id is not None:
            data["id"] = self.id
        return data
