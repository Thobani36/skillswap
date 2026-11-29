"""
Swap requests: propose, offer help, accept/decline, complete, cancel, and WhatsApp links.
"""

from urllib.parse import quote

from models import Swap, User, normalize_phone, now_iso

OPEN_STATUSES = ("pending", "accepted")


class SwapError(Exception):
    """A swap action that isn't allowed (e.g. swapping with yourself)."""


def load_swaps(backend) -> list[Swap]:
    return [Swap.from_dict(d) for d in backend.list("swaps")]


def open_swap_between(swaps: list[Swap], a_id: str, b_id: str) -> Swap | None:
    for swap in swaps:
        if swap.status in OPEN_STATUSES and {swap.from_id, swap.to_id} == {a_id, b_id}:
            return swap
    return None


def propose(backend, me: User, them: User, offer: str, want: str, message: str = "") -> Swap:
    """Ask `them` for a swap: I teach `offer`, they teach me `want`."""
    if me.id == them.id:
        raise SwapError("You can't swap with yourself.")
    if not (offer or "").strip() or not (want or "").strip():
        raise SwapError("Choose what you'll teach and what you want to learn.")
    if open_swap_between(load_swaps(backend), me.id, them.id):
        raise SwapError(f"You already have an open swap with {them.first_name}.")

    swap = Swap(
        from_id=me.id,
        to_id=them.id,
        offer=offer.strip(),
        want=want.strip(),
        message=(message or "").strip()[:200],
        status="pending",
        created_at=now_iso(),
    )
    return Swap.from_dict(backend.create("swaps", swap.to_dict()))


def offer_help(backend, me: User, them: User, skill: str, in_return: str = "", message: str = "") -> Swap:
    """Offer to help `them` with a skill they want to learn.

    The skill doesn't have to be on my profile. `in_return` is a skill they teach me
    back; leave it empty to help for free. It's stored as a swap, so it follows the
    same accept / WhatsApp / complete steps.
    """
    if me.id == them.id:
        raise SwapError("You can't offer help to yourself.")
    if not (skill or "").strip():
        raise SwapError("Choose what you'll help with.")
    if open_swap_between(load_swaps(backend), me.id, them.id):
        raise SwapError(f"You already have an open request with {them.first_name}.")

    swap = Swap(
        from_id=me.id,
        to_id=them.id,
        offer=skill.strip(),
        want=(in_return or "").strip(),
        message=(message or "").strip()[:200],
        status="pending",
        created_at=now_iso(),
    )
    return Swap.from_dict(backend.create("swaps", swap.to_dict()))


def respond(backend, swap: Swap, me: User, accept: bool) -> Swap:
    """The person who received a request accepts or declines it."""
    if swap.to_id != me.id:
        raise SwapError("Only the person who received this request can answer it.")
    if swap.status != "pending":
        raise SwapError("This request has already been answered.")
    swap.status = "accepted" if accept else "declined"
    return Swap.from_dict(backend.update("swaps", swap.id, swap.to_dict()))


def complete(backend, swap: Swap, me: User) -> Swap:
    """Either person marks an accepted swap as done."""
    if not swap.involves(me.id):
        raise SwapError("This isn't your swap.")
    if swap.status != "accepted":
        raise SwapError("Only accepted swaps can be completed.")
    swap.status = "completed"
    return Swap.from_dict(backend.update("swaps", swap.id, swap.to_dict()))


def cancel(backend, swap: Swap, me: User) -> None:
    """The sender withdraws a request that hasn't been answered yet."""
    if swap.from_id != me.id:
        raise SwapError("Only the sender can cancel this request.")
    if swap.status != "pending":
        raise SwapError("Only unanswered requests can be cancelled.")
    backend.delete("swaps", swap.id)


def sort_newest_first(swaps: list[Swap]) -> list[Swap]:
    return sorted(swaps, key=lambda s: s.created_at, reverse=True)


def for_user(swaps: list[Swap], user_id: str) -> dict[str, list[Swap]]:
    """Split one person's swaps into the four tabs of the Requests screen."""
    mine = [s for s in swaps if s.involves(user_id)]
    return {
        "incoming": sort_newest_first([s for s in mine if s.status == "pending" and s.to_id == user_id]),
        "sent": sort_newest_first([s for s in mine if s.status == "pending" and s.from_id == user_id]),
        "active": sort_newest_first([s for s in mine if s.status == "accepted"]),
        "history": sort_newest_first([s for s in mine if s.status in ("declined", "completed")]),
    }


def roles(swap: Swap, user_id: str) -> tuple[str, str]:
    """(what I teach, what I learn) in this swap, from user_id's point of view."""
    if user_id == swap.from_id:
        return swap.offer, swap.want
    return swap.want, swap.offer


def whatsapp_message(me: User, partner: User, swap: Swap) -> str:
    i_teach, i_learn = roles(swap, me.id)
    hello = f"Hi {partner.first_name}! It's {me.first_name} from SkillSwap 👋 "
    if swap.is_free_help and i_teach:
        return hello + f"I'm happy to help you with {i_teach}, nothing needed in return. When suits you?"
    if swap.is_free_help:
        return hello + f"Thanks so much for offering to help me with {i_learn}! When suits you?"
    return (
        f"Hi {partner.first_name}! It's {me.first_name} from SkillSwap 👋 "
        f"Ready for our swap? I'll teach you {i_teach} and you'll teach me {i_learn}. "
        f"When suits you?"
    )


def whatsapp_link(phone: str, message: str) -> str:
    """A link that opens a WhatsApp chat with the message already typed.

    (Not wa.me: its redirect turns emoji like 👋 into "�".)
    """
    return f"https://api.whatsapp.com/send?phone={normalize_phone(phone)}&text={quote(message)}"
