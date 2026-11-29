"""
Copy your local data (data/skillswap.json) to mockapi.io, e.g. to test the online version.

    ../.venv/bin/python copy_to_mockapi.py --dry-run   # show what would be copied, change nothing
    ../.venv/bin/python copy_to_mockapi.py             # asks before replacing what's on mockapi

- Everything already on mockapi.io is DELETED first, then replaced by your local data.
- mockapi gives every user a new id, so each swap is updated to point at the right people.
- Real-looking phone numbers are replaced by fake ones, because anyone with the mockapi
  URL can read the data. Use --keep-phones to copy them as they are.
- PINs keep working: the stored PIN hashes are copied unchanged.

The mockapi URL comes from MOCKAPI_URL in config.py (or SKILLSWAP_API_URL, or --api-url).
"""

import argparse
import sys

import config
from storage import RESOURCES, ApiBackend, JsonBackend, StorageError

FAKE_PREFIX = "2760000"        # demo numbers (27600000001...) are already fake


def by_id(record: dict):
    """Sort key that keeps records in the order they were created."""
    value = str(record.get("id", ""))
    return (0, int(value)) if value.isdigit() else (1, value)


def is_fake(phone: str) -> bool:
    return str(phone or "").startswith(FAKE_PREFIX)


def copy_data(source, target, keep_phones: bool = False) -> dict:
    """Replace everything in `target` with the users and swaps from `source`."""
    users = sorted(source.list("users"), key=by_id)
    swaps = sorted(source.list("swaps"), key=by_id)

    for resource in RESOURCES:
        for record in target.list(resource):
            target.delete(resource, record["id"])

    new_ids: dict[str, str] = {}       # local user id -> mockapi user id
    fake_phones = 0
    for user in users:
        data = {key: value for key, value in user.items() if key != "id"}
        if not keep_phones and not is_fake(data.get("phone")):
            fake_phones += 1
            data["phone"] = f"27600000{100 + fake_phones:03d}"     # 27600000101, 27600000102, ...
        new_ids[str(user["id"])] = str(target.create("users", data)["id"])

    copied = skipped = 0
    for swap in swaps:
        from_id, to_id = new_ids.get(str(swap.get("from_id"))), new_ids.get(str(swap.get("to_id")))
        if from_id is None or to_id is None:
            skipped += 1               # points at a user that no longer exists
            continue
        data = {key: value for key, value in swap.items() if key != "id"}
        data["from_id"], data["to_id"] = from_id, to_id
        target.create("swaps", data)
        copied += 1

    return {"users": len(users), "swaps": copied, "skipped_swaps": skipped, "fake_phones": fake_phones}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--api-url", default=config.API_BASE_URL, help="mockapi.io base URL")
    parser.add_argument("--file", default=config.DATA_FILE, help="local JSON data file")
    parser.add_argument("--keep-phones", action="store_true", help="copy real phone numbers as they are")
    parser.add_argument("--dry-run", action="store_true", help="only show what would be copied")
    parser.add_argument("--yes", action="store_true", help="don't ask for confirmation")
    args = parser.parse_args()

    api_url = args.api_url.strip().rstrip("/")
    if not api_url:
        sys.exit("Set MOCKAPI_URL in config.py first (or pass --api-url).")
    source = JsonBackend(args.file)
    users, swaps = source.list("users"), source.list("swaps")
    real = [u["name"] for u in users if not is_fake(u.get("phone"))]

    print(f"From: {args.file}  ({len(users)} users, {len(swaps)} swaps)")
    print(f"To:   {api_url}")
    if real:
        action = "copied as they are" if args.keep_phones else "replaced by fake numbers"
        print(f"Real-looking phone numbers ({action}): {', '.join(real)}")
    if args.dry_run:
        print("Dry run: nothing was changed.")
        return
    if not args.yes:
        answer = input("This DELETES everything on mockapi.io and replaces it. Type yes to continue: ")
        if answer.strip().lower() != "yes":
            sys.exit("Cancelled, nothing was changed.")

    try:
        report = copy_data(source, ApiBackend(api_url), keep_phones=args.keep_phones)
    except StorageError as err:
        sys.exit(f"Error: {err}")
    print(f"Copied {report['users']} users and {report['swaps']} swaps.")
    if report["skipped_swaps"]:
        print(f"Skipped {report['skipped_swaps']} swaps that point at deleted users.")
    if report["fake_phones"]:
        print(f"Replaced {report['fake_phones']} real-looking phone numbers with fake ones.")


if __name__ == "__main__":
    main()
