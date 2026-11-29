# SkillSwap

**Teach what you know. Learn what you don't.**

Everyone in a class knows something someone else wants to learn, but nobody knows
*who* knows *what*. SkillSwap fixes that. You list the skills you can teach and the
skills you want to learn, and the app finds the people you should swap with,
starting with **Perfect Swaps**, where you can teach each other.

Built with **Python + Flet 1.1.4**, using **mockapi.io** (REST) or a local JSON file for storage.

---

## Features

| | |
|---|---|
| **Profiles** | Sign up with name, WhatsApp number, 4-digit PIN (stored hashed, never as plain text), bio and skills. Edit any of it later (a new name asks for your PIN). You stay logged in on your device until you log out. |
| **Smart matching** | Ranked matches with a match % ring. **Perfect Swaps** (you can teach each other) score 70–100% and always come first. |
| **Lend a hand** | A shuffled handful of people who want to learn something. **Offer help** with anything they want, even if it's not on your profile, and ask for a skill back or nothing at all. |
| **Search** | Find classmates by name, or by skill ("who teaches Excel?"). Results update as you type, and each result lets you offer help or propose a swap. |
| **Swap requests** | Propose "I'll teach you X if you teach me Y" (or offer free help), then accept, decline, cancel or complete it. |
| **One-tap WhatsApp** | Accepted swaps open WhatsApp with a friendly message already typed. |
| **Live notifications** | The Requests badge updates within 5 seconds when someone sends you a request. No refresh needed. |
| **Community insights** | Most-wanted skills vs. how many people can teach them, skills nobody teaches yet, and a top-swappers leaderboard. |
| **Scan to join** | A QR code screen so the whole class can join from their phones. |
| **Dark mode** | Remembered on the device. |
| **Install as an app** | Chrome offers to install it; it appears as SkillSwap with its own icon. |

---

## Run it

You need **Python 3.10 or newer**. Open a terminal in this folder (the one with `main.py`):

```bash
pip install -r requirements.txt     # once; the first run needs internet
python main.py                      # opens the desktop app
```

On Windows, use `py` if `python` isn't found. The first start takes a minute while Flet
downloads its desktop window. Optional: work in a virtual environment. Create it with
`python -m venv .venv`, then activate it before installing: `.venv\Scripts\activate`
(Windows) or `source .venv/bin/activate` (macOS/Linux).

### Run it for the whole class (phones join with the QR code)

```bash
flet run --web --host "*" --port 8550 main.py
```

On Linux, if the desktop window won't open, this web version always works.

Open the **QR code** screen (the QR icon at the top, or *Invite classmates* on the login
screen). Anyone on the **same Wi-Fi** scans it and SkillSwap opens on their phone.
Everyone shares the same data live.

### Demo accounts

The app starts with 12 demo classmates so it's never empty. **All demo PINs are `1234`.**
Log in as **Lerato Mokoena** to see 2 incoming requests and 2 Perfect Swaps.

---

## Storage: local file or mockapi.io

By default everything is saved in `data/skillswap.json` (works offline).

To use **mockapi.io** instead:

1. Create a mockapi.io project with two resources, `users` and `swaps`. Add these
   fields to each, all of type **String**:
   - **users**: `name`, `phone`, `pin_hash`, `bio`, `teach`, `learn`, `created_at`
   - **swaps**: `from_id`, `to_id`, `offer`, `want`, `message`, `status`, `created_at`
2. Copy the `users` resource URL and remove `/users` from the end, e.g.
   `https://<your-project-id>.mockapi.io/api/v1`
3. Paste it into `MOCKAPI_URL` in `config.py`, between the quotes.
4. Load the demo data (this also clears any random sample rows mockapi created):
   ```bash
   python seed.py --reset
   ```
   Or copy **your own local data** instead (replaces everything on mockapi; real-looking
   phone numbers become fake ones, and swaps are re-linked to the users' new ids):
   ```bash
   python copy_to_mockapi.py --dry-run   # see what would be copied
   python copy_to_mockapi.py
   ```

### How the app uses the REST API (`storage.py`)

| Action in the app | HTTP request |
|---|---|
| Load people / swaps | `GET /users`, `GET /swaps` |
| Sign up, propose a swap, offer help | `POST /users`, `POST /swaps` (with `json=`), expecting **201** |
| Edit profile, accept / decline / complete | `PUT /users/{id}`, `PUT /swaps/{id}` |
| Cancel a request | `DELETE /swaps/{id}` |

Every call uses `raise_for_status()` inside `try/except`. Errors become a friendly
message in the app instead of a crash.

---

## Put it online (InfinityFree)

InfinityFree only serves plain files (no Python on the server), so `publish_web.py`
builds a static version of the app where Python runs inside each visitor's browser.
All visitors share the data through mockapi.io.

1. **Set up mockapi.io** (the section above): create `users` and `swaps`, put the URL in
   `MOCKAPI_URL` in `config.py`, and load the demo data with `python seed.py --reset`.
2. **Build the site:**
   ```bash
   python publish_web.py
   ```
   This creates `dist/` with about 60 files (15 MB) and checks them against InfinityFree's
   size limits. It builds from a clean copy of the code, so your local data file, tests
   and docs are never put online.
3. **Create the site:** sign up at infinityfree.com and create a hosting account with a free
   subdomain. A new subdomain can take a while to start working, so do this early.
4. **Upload:** connect with FileZilla using the FTP details from the InfinityFree client area
   (turn on *Server → Force showing hidden files*). Open `htdocs`, delete the placeholder
   file that's there, and upload **everything inside** `dist/`, including `.htaccess` and
   the folders. The online file manager works too, but make sure `.htaccess` is uploaded.
5. **Open your site.** The first visit downloads Python into the browser and can take
   20–40 seconds; later visits are faster. The QR code screen shows your site's address.

Works in current Chrome, Edge, Firefox and Safari 18.2+ (they need WebAssembly GC).
Anyone can see the mockapi.io URL in the online version, so don't store real personal details.

### Or: run it as a Docker container

On a host that runs Docker containers (e.g. Render or Koyeb), the normal Python server
version runs instead: quicker to open, and it works in every browser.

```bash
docker build -t skillswap .
docker run -p 8550:8550 -e SKILLSWAP_API_URL="https://<your-id>.mockapi.io/api/v1" skillswap
```

The container listens on `$PORT` if the host sets it (default 8550). Set
`SKILLSWAP_API_URL` to your mockapi.io URL: free hosts restart containers often, which
wipes any data stored inside them. Your local data file is never copied into the image.

---

## Project structure

```
skillswap/
├── main.py          # entry point: theme, routing, live polling, ft.run(main)
├── app.py           # App context shared by every screen (page, backend, user, helpers)
├── config.py        # API URL, data file, poll interval
├── models.py        # User and Swap classes (pure Python, no Flet)
├── storage.py       # ApiBackend (mockapi.io) + JsonBackend (local file), same interface
├── auth.py          # sign up, log in, PIN hashing, validation
├── matching.py      # skill matching + match score
├── swaps.py         # propose / accept / decline / complete / cancel + WhatsApp links
├── stats.py         # community statistics
├── seed_data.py     # demo classmates
├── seed.py          # load demo data into the configured backend
├── copy_to_mockapi.py  # copy your local data file to mockapi.io
├── publish_web.py   # build the static online version (InfinityFree)
├── Dockerfile       # run as a container on a Docker host
├── assets/          # app name and icons for "Install app" (replace Flet's)
├── ui/              # theme + reusable widgets
├── views/           # one file per screen; each returns an ft.View
├── tests/           # pytest tests (53)
└── docs/design.md   # design document
```

The UI never calls `requests` directly, and the logic modules never import Flet.
Data models, persistence and UI are kept separate, so each can be tested on its own.

## Tests

```bash
pip install -r requirements-dev.txt   # adds pytest
python -m pytest
```

53 tests cover models, both storage backends (the API backend runs against a local
stand-in for mockapi.io), sign-up/login and saved logins, profile edits (including
renaming with your PIN), matching and search, the full swap and free-help lifecycles,
copying data to mockapi.io, and the community stats.

---

## 2-minute demo script (for the vote)

1. **The hook (15 s).** "Everyone in this room knows something someone else wants to learn. But who knows what?"
2. **Scan to join (30 s).** Show the QR screen and ask everyone to scan it and create a profile. The Community screen's member count climbs live.
3. **Perfect Swaps (30 s).** Show Discover: "I can teach Lerato Excel, she can teach me public speaking. 80% match."
4. **Live request (30 s).** Find a volunteer from the audience (search for a skill they listed, or shuffle **💜 Lend a hand**) and offer them free help, "nothing in return". Their Requests badge lights up within 5 seconds, without refreshing.
5. **Close (15 s).** Accept it, tap the green WhatsApp button, and the chat opens with the message ready. "Teach what you know. Learn what you don't."

---

## Limitations

- PINs are hashed, but this is a class project, not bank-grade security.
- Anyone with your mockapi.io URL can read and change the data. Don't store real personal details.
- WhatsApp opens with the message ready, and the user taps send themselves.
- `flet run` only restarts the app when `main.py` changes. After editing any other file, stop it (Ctrl+C) and start it again.
