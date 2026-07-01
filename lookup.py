"""
lookup.py
─────────
Pure lookup logic for the Phone Number Locator.

Kept separate from the GUI so it can be tested or reused
(e.g. from a CLI or a future web backend) without touching
any Tkinter code.

Everything here is derived from the phone number's own
structure and Google's public libphonenumber metadata
(via the `phonenumbers` package) — there is no GPS tracking,
no live carrier query, and no way to find a person's address.
This tells you what country/region a number is *registered*
to and which carrier originally issued it, nothing more.
"""

from dataclasses import dataclass
from typing import Optional

import phonenumbers
from phonenumbers import carrier as ph_carrier
from phonenumbers import geocoder as ph_geocoder
from phonenumbers import timezone as ph_timezone


@dataclass
class LookupResult:
    raw_input: str
    e164: str
    national_format: str
    international_format: str
    country_code: int
    region_code: Optional[str]
    region_description: str
    carrier_name: str
    timezones: tuple
    number_type: str
    is_valid: bool
    is_possible: bool


class PhoneLookupError(Exception):
    """Raised when a number can't be parsed at all (not just invalid)."""
    pass


_NUMBER_TYPE_LABELS = {
    phonenumbers.PhoneNumberType.FIXED_LINE: "Fixed Line",
    phonenumbers.PhoneNumberType.MOBILE: "Mobile",
    phonenumbers.PhoneNumberType.FIXED_LINE_OR_MOBILE: "Fixed Line or Mobile",
    phonenumbers.PhoneNumberType.TOLL_FREE: "Toll-Free",
    phonenumbers.PhoneNumberType.PREMIUM_RATE: "Premium Rate",
    phonenumbers.PhoneNumberType.SHARED_COST: "Shared Cost",
    phonenumbers.PhoneNumberType.VOIP: "VoIP",
    phonenumbers.PhoneNumberType.PERSONAL_NUMBER: "Personal Number",
    phonenumbers.PhoneNumberType.PAGER: "Pager",
    phonenumbers.PhoneNumberType.UAN: "UAN",
    phonenumbers.PhoneNumberType.VOICEMAIL: "Voicemail",
    phonenumbers.PhoneNumberType.UNKNOWN: "Unknown",
}


def lookup_number(raw_input: str, default_region: Optional[str] = "US") -> LookupResult:
    """
    Parse and enrich a phone number string.

    `default_region` is only used when the number has no leading '+'
    or international prefix — e.g. "2025551234" needs to know which
    country's dialing rules to assume. Numbers already in international
    format (e.g. "+44 20 7946 0958") ignore this and self-identify.
    """
    cleaned = raw_input.strip()
    if not cleaned:
        raise PhoneLookupError("Enter a phone number to locate.")

    try:
        parsed = phonenumbers.parse(cleaned, default_region)
    except phonenumbers.NumberParseException as exc:
        raise PhoneLookupError(_friendly_parse_error(exc)) from exc

    is_possible = phonenumbers.is_possible_number(parsed)
    is_valid = phonenumbers.is_valid_number(parsed)

    region_desc = ph_geocoder.description_for_number(parsed, "en") or "Unknown region"
    carrier_name = ph_carrier.name_for_number(parsed, "en") or "Not publicly available"
    tzs = ph_timezone.time_zones_for_number(parsed)
    number_type = _NUMBER_TYPE_LABELS.get(
        phonenumbers.number_type(parsed), "Unknown"
    )

    return LookupResult(
        raw_input=raw_input,
        e164=phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.E164),
        national_format=phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.NATIONAL),
        international_format=phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.INTERNATIONAL),
        country_code=parsed.country_code,
        region_code=phonenumbers.region_code_for_number(parsed),
        region_description=region_desc,
        carrier_name=carrier_name,
        timezones=tuple(tzs) if tzs else (),
        number_type=number_type,
        is_valid=is_valid,
        is_possible=is_possible,
    )


def _friendly_parse_error(exc: phonenumbers.NumberParseException) -> str:
    error_type = exc.error_type

    if error_type == phonenumbers.NumberParseException.INVALID_COUNTRY_CODE:
        return "Couldn't identify a country code. Try including '+' and the country code, e.g. +1 202 555 0123."
    if error_type == phonenumbers.NumberParseException.NOT_A_NUMBER:
        return "That doesn't look like a phone number."
    if error_type == phonenumbers.NumberParseException.TOO_SHORT_NSN:
        return "That number looks too short."
    if error_type == phonenumbers.NumberParseException.TOO_SHORT_AFTER_IDD:
        return "That number looks too short after the international dialing prefix."
    if error_type == phonenumbers.NumberParseException.TOO_LONG:
        return "That number looks too long."
    return "Couldn't read that as a phone number. Double-check the digits."
