from urllib.parse import unquote

import pytest

import swaps
from models import User
from swaps import SwapError


@pytest.fixture
def people(backend):
    def add(name, teach, learn):
        data = backend.create("users", User(name=name, phone="0821234567", teach=teach, learn=learn).to_dict())
        return User.from_dict(data)
    return add("Sipho Ndlovu", ["Python"], ["Public speaking"]), add("Lerato Mokoena", ["Public speaking"], ["Python"])


def test_full_swap_lifecycle(backend, people):
    sipho, lerato = people
    swap = swaps.propose(backend, sipho, lerato, "Python", "Public speaking", "Help!")
    assert swap.status == "pending"

    tabs = swaps.for_user(swaps.load_swaps(backend), lerato.id)
    assert [s.id for s in tabs["incoming"]] == [swap.id]
    assert swaps.for_user(swaps.load_swaps(backend), sipho.id)["sent"][0].id == swap.id

    accepted = swaps.respond(backend, swap, lerato, accept=True)
    assert accepted.status == "accepted"
    assert swaps.for_user(swaps.load_swaps(backend), sipho.id)["active"][0].id == swap.id

    done = swaps.complete(backend, accepted, sipho)
    assert done.status == "completed"
    assert swaps.for_user(swaps.load_swaps(backend), lerato.id)["history"][0].id == swap.id


def test_cannot_swap_with_self_or_duplicate(backend, people):
    sipho, lerato = people
    with pytest.raises(SwapError):
        swaps.propose(backend, sipho, sipho, "Python", "Python")
    swaps.propose(backend, sipho, lerato, "Python", "Public speaking")
    with pytest.raises(SwapError, match="already have an open swap"):
        swaps.propose(backend, lerato, sipho, "Public speaking", "Python")


def test_only_receiver_can_respond_and_only_once(backend, people):
    sipho, lerato = people
    swap = swaps.propose(backend, sipho, lerato, "Python", "Public speaking")
    with pytest.raises(SwapError):
        swaps.respond(backend, swap, sipho, accept=True)
    swaps.respond(backend, swap, lerato, accept=False)
    with pytest.raises(SwapError):
        swaps.respond(backend, swap, lerato, accept=True)


def test_complete_requires_accepted(backend, people):
    sipho, lerato = people
    swap = swaps.propose(backend, sipho, lerato, "Python", "Public speaking")
    with pytest.raises(SwapError):
        swaps.complete(backend, swap, sipho)


def test_cancel_deletes_pending_request(backend, people):
    sipho, lerato = people
    swap = swaps.propose(backend, sipho, lerato, "Python", "Public speaking")
    with pytest.raises(SwapError):
        swaps.cancel(backend, swap, lerato)  # only the sender may cancel
    swaps.cancel(backend, swap, sipho)
    assert backend.list("swaps") == []


def test_whatsapp_link_and_message_point_of_view(backend, people):
    sipho, lerato = people
    swap = swaps.propose(backend, sipho, lerato, "Python", "Public speaking")
    assert swaps.roles(swap, sipho.id) == ("Python", "Public speaking")
    assert swaps.roles(swap, lerato.id) == ("Public speaking", "Python")

    message = swaps.whatsapp_message(lerato, sipho, swap)
    assert "I'll teach you Public speaking and you'll teach me Python" in message
    link = swaps.whatsapp_link("082 123 4567", message)
    # api.whatsapp.com directly: wa.me's redirect turns emoji like 👋 into "�"
    assert link.startswith("https://api.whatsapp.com/send?phone=27821234567&text=")
    assert unquote(link.split("text=")[1]) == message


def test_offer_free_help_lifecycle(backend, people):
    sipho, lerato = people
    offer = swaps.offer_help(backend, lerato, sipho, "Guitar", message="Happy to help!")
    assert offer.is_free_help and offer.status == "pending"
    assert (offer.offer, offer.want) == ("Guitar", "")
    assert swaps.roles(offer, lerato.id) == ("Guitar", "")
    assert swaps.roles(offer, sipho.id) == ("", "Guitar")

    accepted = swaps.respond(backend, offer, sipho, accept=True)
    assert "help you with Guitar" in swaps.whatsapp_message(lerato, sipho, accepted)
    assert "Thanks so much for offering to help me with Guitar" in swaps.whatsapp_message(sipho, lerato, accepted)
    assert swaps.complete(backend, accepted, sipho).status == "completed"


def test_offer_help_can_ask_for_something_back(backend, people):
    sipho, lerato = people
    offer = swaps.offer_help(backend, lerato, sipho, "Guitar", in_return="Python")
    assert not offer.is_free_help
    assert swaps.roles(offer, lerato.id) == ("Guitar", "Python")


def test_offer_help_rules(backend, people):
    sipho, lerato = people
    with pytest.raises(SwapError):
        swaps.offer_help(backend, lerato, lerato, "Guitar")
    with pytest.raises(SwapError):
        swaps.offer_help(backend, lerato, sipho, "  ")
    swaps.offer_help(backend, lerato, sipho, "Guitar")
    with pytest.raises(SwapError, match="already have an open"):
        swaps.offer_help(backend, lerato, sipho, "Chess")
