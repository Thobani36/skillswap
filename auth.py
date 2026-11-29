"""
Accounts: validation, registration, login and profile updates.
"""

import dataclasses
import hashlib
import hmac
import re

from models import User, normalize_phone, now_iso, split_skills
from storage import NotFoundError

MAX_SKILLS = 10
MAX_SKILL_LENGTH = 30
MAX_BIO_LENGTH = 120
NAME_PATTERN = re.compile(r"^[A-Za-zÀ-ÿ' -]{2,30}$")


class ValidationError(Exception):
    """Bad input. `errors` maps a field name to a message for that field."""

    def __init__(self, errors: dict[str, str]):
        super().__init__("; ".join(errors.values()))
        self.errors = errors


def hash_pin(name: str, pin: str) -> str:
    """Never store the PIN itself, only a hash of it (salted with the name)."""
    return hashlib.sha256(f"{name.strip().lower()}:{pin}".encode()).hexdigest()


def validate_skills(teach, learn) -> dict[str, str]:
    errors = {}
    for field_name, label, value in (("teach", "teach", teach), ("learn", "learn", learn)):
        skills = split_skills(value)
        if not skills:
            errors[field_name] = f"Add at least one skill you want to {label}."
        elif len(skills) > MAX_SKILLS:
            errors[field_name] = f"Keep it to {MAX_SKILLS} skills or fewer."
        elif any(len(s) > MAX_SKILL_LENGTH for s in skills):
            errors[field_name] = f"Each skill must be {MAX_SKILL_LENGTH} characters or fewer."
    return errors


def clean_name(name: str) -> str:
    """'  lerato   Mokoena ' -> 'lerato Mokoena'"""
    return " ".join((name or "").split())


def name_error(name: str) -> str | None:
    if not clean_name(name):
        return "Enter your name."
    if not NAME_PATTERN.match(clean_name(name)):
        return "Use 2-30 letters (spaces, - and ' are fine)."
    return None


def phone_error(phone: str) -> str | None:
    digits = normalize_phone(phone)
    if not digits:
        return "Enter your WhatsApp number."
    if not 10 <= len(digits) <= 15:
        return "Enter a valid number, e.g. 082 123 4567."
    return None


def validate_profile(name: str, phone: str, pin: str, bio: str, teach, learn) -> dict[str, str]:
    errors = {}
    if message := name_error(name):
        errors["name"] = message
    if message := phone_error(phone):
        errors["phone"] = message

    if not re.fullmatch(r"\d{4}", pin or ""):
        errors["pin"] = "Your PIN must be exactly 4 digits."

    if len(bio or "") > MAX_BIO_LENGTH:
        errors["bio"] = f"Keep your bio under {MAX_BIO_LENGTH} characters."

    errors.update(validate_skills(teach, learn))
    return errors


def _find_by_name(backend, name: str) -> User | None:
    wanted = clean_name(name).lower()
    for data in backend.list("users"):
        if str(data.get("name", "")).strip().lower() == wanted:
            return User.from_dict(data)
    return None


def register(backend, name: str, phone: str, pin: str, bio: str, teach, learn) -> User:
    """Create a new profile. Raises ValidationError or StorageError."""
    errors = validate_profile(name, phone, pin, bio, teach, learn)
    if "name" not in errors and _find_by_name(backend, name):
        errors["name"] = "That name is taken. Try adding your surname."
    if errors:
        raise ValidationError(errors)

    user = User(
        name=clean_name(name),
        phone=normalize_phone(phone),
        pin_hash=hash_pin(clean_name(name), pin),
        bio=(bio or "").strip(),
        teach=split_skills(teach),
        learn=split_skills(learn),
        created_at=now_iso(),
    )
    return User.from_dict(backend.create("users", user.to_dict()))


def login(backend, name: str, pin: str) -> User:
    """Return the matching user. Raises ValidationError or StorageError."""
    errors = {}
    if not (name or "").strip():
        errors["name"] = "Enter your name."
    if not (pin or "").strip():
        errors["pin"] = "Enter your PIN."
    if errors:
        raise ValidationError(errors)

    user = _find_by_name(backend, name)
    if user is None or user.pin_hash != hash_pin(user.name, pin.strip()):
        raise ValidationError({"pin": "Name or PIN is incorrect."})
    return user


def login_token(user: User) -> str:
    """A "remember me" key saved on the device, so a new session can log straight back in.

    It's made from the stored PIN hash, so it changes when that does (e.g. after a
    rename), which logs other devices out.
    """
    return hashlib.sha256(f"remember:{user.id}:{user.pin_hash}".encode()).hexdigest()


def user_for_token(backend, user_id: str, token: str) -> User | None:
    """The user a saved login belongs to, or None if it's no longer valid."""
    if not user_id or not token:
        return None
    try:
        user = User.from_dict(backend.get("users", user_id))
    except NotFoundError:
        return None
    return user if hmac.compare_digest(login_token(user), token) else None


def update_profile(backend, user: User, bio: str, teach, learn,
                   name: str | None = None, phone: str | None = None, pin: str = "") -> User:
    """Save profile changes. Raises ValidationError or StorageError.

    `name` and `phone` are optional (None = keep the current one).
    The PIN hash is salted with the name, so a new name needs the current PIN.
    """
    errors = validate_skills(teach, learn)
    if len(bio or "") > MAX_BIO_LENGTH:
        errors["bio"] = f"Keep your bio under {MAX_BIO_LENGTH} characters."

    new_name = user.name if name is None else clean_name(name)
    new_hash = user.pin_hash
    if name is not None and (message := name_error(name)):
        errors["name"] = message
    elif new_name.lower() != user.name.lower():
        other = _find_by_name(backend, new_name)
        if other is not None and other.id != user.id:
            errors["name"] = "That name is taken. Try adding your surname."
        elif not (pin or "").strip():
            errors["pin"] = "Enter your PIN to change your name."
        elif hash_pin(user.name, pin.strip()) != user.pin_hash:
            errors["pin"] = "That PIN is incorrect."
        else:
            new_hash = hash_pin(new_name, pin.strip())

    if phone is not None and (message := phone_error(phone)):
        errors["phone"] = message
    if errors:
        raise ValidationError(errors)

    # Work on a copy, so a failed save leaves the logged-in user unchanged.
    updated = dataclasses.replace(
        user,
        name=new_name,
        phone=user.phone if phone is None else normalize_phone(phone),
        pin_hash=new_hash,
        bio=(bio or "").strip(),
        teach=split_skills(teach),
        learn=split_skills(learn),
    )
    return User.from_dict(backend.update("users", user.id, updated.to_dict()))
