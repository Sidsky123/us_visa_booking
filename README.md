# US Visa Appointment Rescheduler (Canada)

Automatically monitors [ais.usvisa-info.com](https://ais.usvisa-info.com/en-ca/) for earlier US visa interview slots at your Canadian consulate and reschedules when a date in your range appears.

Built on top of the community [usvisa-ca](https://github.com/kcajc/usvisa-ca) project, with faster API-based booking, smarter retries, and more configuration options.

## Features

- Polls for available appointment dates on a schedule you control (default: every 2 minutes)
- Books via **fast HTTP API** when possible, with **Selenium UI fallback**
- Configurable acceptable date range and up to 9 exclusion ranges
- Gmail notifications on successful reschedule and when the script exits
- **Test mode** — runs the full flow without confirming the final booking
- Stops automatically when the site reports “system busy” / unavailable
- Optional max runtime (default 7 hours) and max session limits
- Headless mode for unattended runs

## Prerequisites

- **Python 3.9+**
- **Google Chrome** installed
- An **existing US visa appointment** on [ais.usvisa-info.com/en-ca](https://ais.usvisa-info.com/en-ca/)
- Gmail account with an [App Password](https://support.google.com/mail/answer/185833) (for email notifications)

## Quick start

### 1. Clone and install

```bash
git clone https://github.com/Sidsky123/us_visa_booking.git
cd us_visa_booking

python -m venv .venv

# Windows
.\.venv\Scripts\activate

# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
```

### 2. Configure

Copy the example env file and edit it:

```bash
copy .env.example .env   # Windows
cp .env.example .env     # macOS / Linux
```

Required in `.env`:

| Variable | Description |
|----------|-------------|
| `USER_EMAIL` | Login email for ais.usvisa-info.com |
| `USER_PASSWORD` | Login password |
| `EARLIEST_ACCEPTABLE_DATE` | Earliest date you want (YYYY-MM-DD) |
| `LATEST_ACCEPTABLE_DATE` | Latest date you want (YYYY-MM-DD) |
| `USER_CONSULATE` | One of: Calgary, Halifax, Montreal, Ottawa, Quebec, Toronto, Vancouver |

Optional (for email):

| Variable | Description |
|----------|-------------|
| `GMAIL_SENDER_NAME` | Display name for sender |
| `GMAIL_EMAIL` | Gmail address |
| `GMAIL_APPLICATION_PWD` | Gmail App Password (not your normal password) |
| `RECEIVER_NAME` | Notification recipient name |
| `RECEIVER_EMAIL` | Notification recipient email |

Optional tuning (in `.env`):

| Variable | Default | Description |
|----------|---------|-------------|
| `DATE_REQUEST_DELAY` | `120` | Seconds between date checks |
| `DATE_REQUEST_MAX_RETRY` | `5` | Max failed API calls per browser session |
| `DATE_REQUEST_MAX_TIME` | `900` | Max seconds per browser session (15 min) |
| `MAX_RUNTIME_HOURS` | `7` | Stop after this many hours (`0` = no limit) |
| `MAX_SESSIONS` | `0` | Stop after N sessions (`0` = no limit) |

Exclusion ranges (optional): `EXCLUSION_START_DATE_1` / `EXCLUSION_END_DATE_1` through `_9`.

### 3. Review `settings.py`

| Setting | Default | Description |
|---------|---------|-------------|
| `TEST_MODE` | `False` | `True` = run booking flow but **do not** click final confirm |
| `USE_API_BOOKING` | `True` | Try fast HTTP booking first; fall back to UI if it fails |
| `SHOW_GUI` | `True` | `False` = headless Chrome |

**Always test with `TEST_MODE = True` first.** Set `LATEST_ACCEPTABLE_DATE` to a date you would genuinely accept before turning test mode off.

### 4. Run

```bash
python reschedule.py
```

On Windows with a venv:

```bash
.\.venv\Scripts\python.exe reschedule.py
```

The script logs in, opens the appointment page, and checks for slots until it books one, hits a limit, sees “system busy”, or you stop it (Ctrl+C).

## How it works

```
Login (once) → loop:
  New browser session
    → GET available dates (API, same cookies as browser)
    → If slot in your range:
         1. API booking (GET times + POST appointment) — fast
         2. If API fails → UI booking (datepicker + confirm)
         3. If booked → send Gmail notification
    → Wait DATE_REQUEST_DELAY, repeat until session time/failure limit
  → Wait NEW_SESSION_DELAY, start next session
```

- Dates are read from `.env` **at startup** — restart the script after changing `.env`.
- Booking happens **before** the success email is sent.
- If Gmail credentials are wrong, the reschedule may still succeed but email will fail.

## Consulates

| City | ID |
|------|-----|
| Calgary | 89 |
| Halifax | 90 |
| Montreal | 91 |
| Ottawa | 92 |
| Quebec | 93 |
| Toronto | 94 |
| Vancouver | 95 |

Toronto and Vancouver are the most tested. Other cities may work but are not guaranteed.

## Troubleshooting

| Issue | What to try |
|-------|-------------|
| Login failed | Check `USER_EMAIL` / `USER_PASSWORD` in `.env` |
| Wrong date range in logs | Restart script after editing `.env` |
| `SSLError` / connection errors | Transient; script retries and starts a new session |
| `System is busy` | Script stops intentionally; run again later |
| Gmail `535 BadCredentials` | Use a Gmail **App Password**, not your login password |
| Slot found but booking fails | Slot may have been taken; API path falls back to UI |
| `day not selectable` in UI | Slot gone between API check and click; normal for competitive slots |

## Project structure

```
reschedule.py          Main entry point
api_rescheduler.py     Fast HTTP booking (times API + POST)
legacy_rescheduler.py  Selenium UI booking fallback
settings.py            App settings and consulate IDs
request_tracker.py     Per-session retry/time limits
legacy/gmail/          Email notifications
```

## Disclaimer

This tool is provided as-is with no warranty. Use at your own risk. You are responsible for understanding what the script does and for complying with the visa site’s terms of service. Rescheduling limits may apply on the official site — use `TEST_MODE` before running for real.

## Credits

- Based on [kcajc/usvisa-ca](https://github.com/kcajc/usvisa-ca)
- Gmail notifications from [@jywyq](https://github.com/jywyq)
- Legacy rescheduler fixes from [@bsingh-kpt](https://github.com/bsingh-kpt)
