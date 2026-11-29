"""
Load demo data into the configured backend (mockapi.io or the local JSON file).

    python seed.py           # add demo data if the store is empty
    python seed.py --reset   # DELETE everything first, then add demo data
"""

import sys

import config
from seed_data import seed_demo_data
from storage import RESOURCES, StorageError, get_backend


def main() -> None:
    backend = get_backend()
    target = config.API_BASE_URL or config.DATA_FILE
    print(f"Backend: {type(backend).__name__} -> {target}")

    try:
        if "--reset" in sys.argv:
            for resource in RESOURCES:
                records = backend.list(resource)
                for record in records:
                    backend.delete(resource, record["id"])
                print(f"Deleted {len(records)} {resource}.")

        added = seed_demo_data(backend)
        if added:
            print(f"Added {added} demo users and their swaps. Demo PIN: 1234")
        else:
            print("Data already exists, nothing added. Use --reset to start fresh.")
    except StorageError as err:
        print("Error:", err)
        sys.exit(1)


if __name__ == "__main__":
    main()
