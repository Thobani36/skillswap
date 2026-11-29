"""
Demo classmates and swaps, so the app has life in it from the first launch.
All demo accounts use the PIN 1234. Phone numbers are fake.
"""

from datetime import datetime, timedelta

from auth import hash_pin
from models import Swap, User, normalize_phone

DEMO_PIN = "1234"

DEMO_USERS = [
    ("Lerato Mokoena", "0600000001", "Toastmasters regular. I'll get you interview-ready.",
     "Public speaking, CV writing, isiZulu", "Python, Excel, Photography"),
    ("Sipho Ndlovu", "0600000002", "Builds Flet apps for fun. Terrible at presentations.",
     "Python, Flet, Chess", "Public speaking, Guitar, Cooking"),
    ("Ayesha Patel", "0600000003", "Spreadsheet wizard. Pivot tables are my love language.",
     "Excel, Data analysis, Budgeting", "Graphic design, isiZulu, Video editing"),
    ("Johan van der Merwe", "0600000004", "Weekend photographer and campfire guitarist.",
     "Afrikaans, Guitar, Photography", "Python, SQL, Baking"),
    ("Nomvula Dlamini", "0600000005", "Designer. I make posters people actually read.",
     "Graphic design, Canva, Drawing", "Excel, Afrikaans, Public speaking"),
    ("Thabo Khumalo", "0600000006", "YouTuber in training. 2k subs and counting.",
     "Video editing, Content creation, Photography", "Flet, Excel, Chess"),
    ("Zanele Mthembu", "0600000007", "Feeds the whole class on Fridays.",
     "Cooking, Baking, Hair braiding", "Photography, Canva, Spanish"),
    ("Kyle Adams", "0600000008", "Backend dev and gym regular.",
     "SQL, Web design, Fitness training", "Afrikaans, Cooking, Sign language"),
    ("Palesa Molefe", "0600000009", "Pianist. Ask me about interview nerves.",
     "Piano, Spanish, Job interviews", "Web design, Data analysis, Driving theory"),
    ("Bongani Zulu", "0600000010", "Chess club captain. Saves every cent.",
     "Chess, Budgeting, isiZulu", "Video editing, Piano, Sign language"),
    ("Megan Fourie", "0600000011", "Runs three Instagram pages and a baking side hustle.",
     "Content creation, Canva, Baking", "SQL, Python, Job interviews"),
    ("Kagiso Sithole", "0600000012", "Personal trainer who sketches between sets.",
     "Fitness training, Drawing, Excel", "Guitar, Spanish, Driving theory"),
]

# (from, to, offer, want, status, message, days_ago)
DEMO_SWAPS = [
    ("Sipho Ndlovu", "Johan van der Merwe", "Python", "Guitar", "completed", "", 9),
    ("Ayesha Patel", "Nomvula Dlamini", "Excel", "Graphic design", "completed", "", 7),
    ("Kyle Adams", "Johan van der Merwe", "SQL", "Afrikaans", "completed", "", 5),
    ("Bongani Zulu", "Thabo Khumalo", "Chess", "Video editing", "completed", "", 3),
    ("Sipho Ndlovu", "Lerato Mokoena", "Python", "Public speaking", "pending",
     "Hey Lerato! I have a presentation next week and I'm panicking 😅", 0),
    ("Ayesha Patel", "Lerato Mokoena", "Excel", "isiZulu", "pending",
     "I'd love to finally speak isiZulu with my neighbours!", 1),
]


def seed_demo_data(backend, force: bool = False) -> int:
    """Add the demo users and swaps. Skips if users already exist (unless force)."""
    if backend.list("users") and not force:
        return 0

    now = datetime.now()
    ids: dict[str, str] = {}
    for index, (name, phone, bio, teach, learn) in enumerate(DEMO_USERS):
        user = User.from_dict({
            "name": name, "phone": normalize_phone(phone), "bio": bio, "teach": teach, "learn": learn,
            "pin_hash": hash_pin(name, DEMO_PIN),
            "created_at": (now - timedelta(days=14 - index)).isoformat(timespec="seconds"),
        })
        ids[name] = backend.create("users", user.to_dict())["id"]

    for sender, receiver, offer, want, status, message, days_ago in DEMO_SWAPS:
        swap = Swap(
            from_id=ids[sender], to_id=ids[receiver], offer=offer, want=want,
            message=message, status=status,
            created_at=(now - timedelta(days=days_ago, hours=1)).isoformat(timespec="seconds"),
        )
        backend.create("swaps", swap.to_dict())
    return len(DEMO_USERS)
