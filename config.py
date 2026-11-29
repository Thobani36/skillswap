"""
SkillSwap settings. Edit the values below.
"""

import os
import sys

# mockapi.io base URL, WITHOUT the resource name at the end, e.g.
#   MOCKAPI_URL = "https://<your-project-id>.mockapi.io/api/v1"
# The app adds "/users" and "/swaps" itself.
# Leave it blank ("") to store everything in a local JSON file instead (works offline).
# The online version (publish_web.py, e.g. for InfinityFree) needs it filled in.
MOCKAPI_URL = ""
API_BASE_URL = os.environ.get("SKILLSWAP_API_URL", MOCKAPI_URL)

# True when the app runs inside a web browser (the static online version).
IN_BROWSER = sys.platform == "emscripten"

# Local JSON file used when API_BASE_URL is blank.
DATA_FILE = os.environ.get(
    "SKILLSWAP_DATA_FILE",
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "skillswap.json"),
)

# Fill an empty local JSON store with demo classmates, so the app is never empty.
SEED_DEMO_DATA = True

# How often (seconds) the app checks for new incoming swap requests.
POLL_SECONDS = 5

# Seconds before a network request gives up.
REQUEST_TIMEOUT = 10

# Port used when running in web mode (for the "scan to join" QR code).
WEB_PORT = 8550
