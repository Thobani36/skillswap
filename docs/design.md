# SkillSwap: Design

> **Teach what you know. Learn what you don't.**

## 1. The problem

Everyone in a class knows something someone else wants to learn: Excel,
public speaking, guitar, Python, CV writing, isiZulu. But nobody knows *who*
knows *what*, so that knowledge never moves. SkillSwap fixes that. Each person
lists what they can teach and what they want to learn, and the app finds the
people they should swap with, including **Perfect Swaps**, where both people
can teach each other something.

## 2. Who it's for

The classmates voting on the capstone apps. They become the app's first
users during the demo: they scan a QR code and join on their own phones.

## 3. Features

| # | Feature | Why it matters |
|---|---|---|
| 1 | Create a profile: name, WhatsApp number, 4-digit PIN, bio, skills to teach, skills to learn | Gets people in within 30 seconds |
| 2 | Log in with name + PIN, with the name remembered on this device | Gets returning users in quickly |
| 3 | **Discover**: ranked matches with a match % and a *Perfect Swap* badge for mutual matches | The core value and the "wow" |
| 4 | Search classmates by name or by skill ("who teaches Excel?"); results offer both *Offer help* and *Propose swap* | Lets people find a person or a skill directly |
| 5 | **Propose a swap**: "I'll teach you *X* if you teach me *Y*" | Turns a match into action |
| 6 | **Requests**: incoming / active / history. Accept, decline, mark complete | Covers the whole swap lifecycle |
| 7 | **One-tap WhatsApp** with an accepted swap partner (pre-filled message) | Gets the swap happening in real life |
| 8 | Live badge on Requests when someone sends you a request (polls every 5 s) | Feels live during the demo |
| 9 | **Community**: most-wanted skills vs. how many can teach them, "nobody teaches this yet" gaps, top swappers leaderboard | Shows the whole class's skills at a glance |
| 10 | **Join screen** with a QR code so the audience can join on their phones | Audience takes part in the demo |
| 11 | Edit profile (name, WhatsApp number, bio, skills), light/dark mode (remembered), log out | Polish |
| 12 | **💜 Lend a hand**: a random handful of people who want to learn something, with **Offer help**. You don't need the skill on your profile, and you choose a skill back or *nothing in return* | Helping isn't only trading; it covers what profiles miss |

## 4. Architecture

```
skillswap/
├── main.py           # entry point: theme, routing, polling, ft.run(main)
├── app.py            # App context shared by every view (page, backend, user, helpers)
├── config.py         # API URL (blank = local JSON file), poll interval, port
├── models.py         # User and Swap classes (pure Python, no Flet)
├── storage.py        # ApiBackend (mockapi.io via requests) + JsonBackend (local file)
├── auth.py           # register / login / PIN hashing / validation
├── matching.py       # skill matching + match score
├── swaps.py          # propose / accept / decline / complete + WhatsApp link
├── stats.py          # community statistics
├── seed_data.py      # demo classmates so the app is never empty
├── seed.py           # pushes demo data to mockapi.io
├── ui/               # theme + shared widgets (skill chips, avatar, nav bar)
├── views/            # one module per screen, each returns an ft.View
├── tests/            # pytest tests for models, storage, auth, matching, swaps, stats
└── docs/design.md    # this file
```

**Layers:** `views` → `auth / matching / swaps / stats` → `storage` → mockapi.io or JSON file.
The UI never calls `requests` directly, and the logic modules never import Flet.
That's the "clean architecture" rule from Unit 8: data models, persistence and
UI are separate, so each one can be tested and changed on its own.

### Storage backends (same interface)

| Method | ApiBackend (mockapi.io) | JsonBackend (local file) |
|---|---|---|
| `list(resource)` | `GET  {base}/{resource}` | read file |
| `get(resource, id)` | `GET  {base}/{resource}/{id}` | find by id |
| `create(resource, data)` | `POST {base}/{resource}` with `json=` | append, new id |
| `update(resource, id, data)` | `PUT  {base}/{resource}/{id}` with `json=` | replace fields |
| `delete(resource, id)` | `DELETE {base}/{resource}/{id}` | remove |

Every API call uses `raise_for_status()` inside `try/except`, and failures become
a friendly `StorageError` that the UI shows as a message instead of crashing.
If `config.API_BASE_URL` is blank, the app uses the JSON file, so it works with
no internet. In web mode every phone shares the same file, because all sessions
run in one Python process.

**Online version (static hosting such as InfinityFree).** `publish_web.py` runs
`flet publish`, which gives a plain-files site where Python runs in each visitor's
browser (Pyodide, loaded from a CDN). Each browser has its own Python, so the data
must come from mockapi.io (`MOCKAPI_URL`). There are no threads in the browser, so
`App.run` calls functions directly there. The build uses the WebAssembly renderer
(`main.dart.wasm`, under InfinityFree's 10 MB file limit), drops the 11 MB
`main.dart.js` fallback (over the limit, only for old browsers), and adds an `.htaccess`
so `.wasm` files are served with the right type.

### Resources (mockapi.io: 2 resources, all string fields)

**users**: `id, name, phone, pin_hash, bio, teach, learn, created_at`
(`teach` and `learn` are comma-separated strings, turned into lists by `models.py`)

**swaps**: `id, from_id, to_id, offer, want, message, status, created_at`
(`status` is one of `pending`, `accepted`, `declined`, `completed`)
A **free help offer** is a swap with an empty `want`, so it uses the same accept /
WhatsApp / complete steps and needs no new resource.

## 5. Matching

Skills are compared case-insensitively after trimming, and a skill matches if
one name contains the other ("python" matches "Python programming").

For me (M) and another person (P):
- **they_teach_me** = P's teach skills that match M's learn skills
- **i_teach_them** = M's teach skills that match P's learn skills
- **Perfect Swap** = both lists are non-empty
- **coverage**: the share of one person's wanted skills that the other can teach (0 to 1)
- **score**: a Perfect Swap scores **70–100** (70 + 30 × the average of both coverages);
  a one-way match scores **20–60** (20 + 40 × its coverage); no overlap scores 0.
  So a Perfect Swap always ranks, and reads, stronger than any one-way match.

Only people with a score above 0 appear. Perfect Swaps are listed first, then by score.

**Lend a hand** (`matching.people_to_help`) picks up to 4 random people who want to learn
something. It prefers people not already listed as matches, and never shows someone you
already have an open request with (the request would be refused). A shuffle button deals again.

## 6. Screens and routes

| Route | Screen |
|---|---|
| `/` | Login (name + PIN), links to Register and Join QR |
| `/register` | Create profile with live skill-chip preview and validation |
| `/discover` | Matches + Lend a hand + search by skill + Propose swap / Offer help dialogs |
| `/requests` | Incoming / Active / History (segmented control) |
| `/community` | Skill demand vs. supply, gaps, leaderboard |
| `/profile` | Edit name, WhatsApp number, bio and skills, dark mode, log out |
| `/join` | QR code + URL for the audience |

Logged-in screens share a bottom `NavigationBar`. Opening a logged-in route
without a session redirects to `/`. Unknown routes fall back to `/`.

## 7. Error handling

- Validation errors appear under the field (`TextField.error`) and are cleared as the user types.
- Network/storage errors appear as a SnackBar ("Couldn't reach the server, check your internet").
- Destructive or important actions (decline, complete, log out) use a modal `AlertDialog`.
- Network calls run in a worker thread (`asyncio.to_thread`) so the UI never freezes.
- In Flet, an unhandled error in an event handler ends the session (red "Error running app"
  box until the page is reloaded). So:
  - the WhatsApp button is a plain link (`url=`) that the phone opens itself. Awaiting
    `UrlLauncher.launch_url()` could fail on Android Chrome and crash the session;
  - device preferences are read and saved through `App.recall` / `App.remember`, which
    ignore failures;
  - each screen is built inside a catch-all that logs the traceback and shows a
    "Try again" screen instead;
  - a slow screen load is dropped if a newer navigation has started (no stale screens);
  - refreshing the screen you're on updates the existing View in place. Replacing the
    View while a dialog is open or closing leaves that dialog stuck on screen for good.
- Changing your name needs your PIN, because the stored PIN hash is salted with the name.
- The login is remembered on the device (a key made from the user id and PIN hash, in
  `SharedPreferences`), so a new session logs straight back in. New sessions happen whenever
  the server restarts (free hosts restart it after being idle) or a dropped connection can't
  be resumed; without this the user was thrown back to the login screen. Log out forgets it.
- After a server restart, a reconnected browser ignores our `SharedPreferences` service (its
  id clashes with the one from before the restart). `App._prefs` waits 2 s at most, then
  swaps in a fresh service and tries again, instead of hanging 10 s per call.

## 8. Testing

- `pytest` unit tests for every logic module and both storage backends
  (the API backend is tested against a local stand-in server).
- Manual run-through of every screen in desktop and web mode, with screenshots.

## 9. Out of scope (for now)

Real authentication and encryption, chat inside the app, ratings and reviews,
scheduling and calendars, photo uploads.
