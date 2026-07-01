# Phone Number Locator

A desktop app built with Python that looks up the **country, region, carrier, timezone,
and number type** for any phone number you enter — all offline, from the number's own
structure.

![Language](https://img.shields.io/badge/Python-3.8%2B-blue)
![UI](https://img.shields.io/badge/GUI-CustomTkinter-green)
![Library](https://img.shields.io/badge/Data-phonenumbers%20%28libphonenumber%29-orange)

---

## What it actually tells you

| Field | Example |
|---|---|
| Country / Region | Nigeria, Lagos |
| Carrier | MTN (where publicly available) |
| Number Type | Mobile / Fixed Line / Toll-Free / VoIP … |
| Country Code | +234 (NG) |
| Timezone(s) | Africa/Lagos |
| E.164 Format | +2348012345678 |

**What it does NOT do:** There is no GPS tracking, no live carrier query, no address
lookup, and no way to find a person's name or location from a phone number. All results
come from Google's public libphonenumber numbering-plan database — the same metadata that
your phone's dialler uses to validate numbers. That's not a limitation of this build;
it's the honest limit of what any phone-number lookup can legitimately do.

---

## Setup

**Requirements:** Python 3.8 or newer.

```bash
# 1. Clone or download this folder
cd phone-locator

# 2. (Recommended) Create a virtual environment
python -m venv venv
source venv/bin/activate        # macOS / Linux
venv\Scripts\activate.bat       # Windows

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run
python phone_locator.py
```

---

## Files

```
phone-locator/
├── phone_locator.py   The CustomTkinter GUI (run this)
├── lookup.py          Pure lookup logic — no GUI dependency
├── test_lookup.py     Unit tests for the logic layer
├── requirements.txt   pip dependencies
└── README.md          This file
```

### Why two files?

`lookup.py` has zero GUI imports. You can call `lookup_number("+12025550164")` from the
command line, a Flask route, a Telegram bot — anything — without touching Tkinter at all.
`phone_locator.py` is purely presentation; it imports the logic and draws the window.

---

## Running the tests

```bash
python -m pytest test_lookup.py -v
# or, without pytest:
python test_lookup.py
```

Tests cover valid numbers from several countries, error cases (empty input, gibberish,
missing country code), field types, and format outputs.

---

## Usage tips

- **Always include the `+` and country code** for the most accurate result:
  `+234 801 234 5678` rather than `0801 234 5678`.
- Numbers without a `+` are assumed to be US numbers unless you change `default_region`
  in `lookup.py`.
- Press **Enter** in the number field to trigger a lookup — you don't have to click the button.

---

## Built with

- [phonenumbers](https://pypi.org/project/phonenumbers/) — Python port of Google's
  libphonenumber (country, carrier, geocoder, timezone metadata)
- [CustomTkinter](https://github.com/TomSchimansky/CustomTkinter) — modern, dark-themed
  Tkinter widgets
