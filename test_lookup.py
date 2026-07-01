"""
test_lookup.py
──────────────
Unit tests for the pure-logic lookup layer (lookup.py).
These do NOT require a display or customtkinter — just:

    pip install phonenumbers
    python -m pytest test_lookup.py -v
or
    python test_lookup.py

Tests are deliberately structured so each one documents what
the tool is expected to return, making it easy to verify
behaviour after updating the phonenumbers library.
"""

import sys
import unittest

# ── Try to import phonenumbers and skip all tests gracefully if not installed.
# This way the file never hard-crashes when run before setup.
try:
    import phonenumbers  # noqa: F401
    PHONENUMBERS_AVAILABLE = True
except ImportError:
    PHONENUMBERS_AVAILABLE = False

SKIP_MSG = "phonenumbers not installed — run: pip install phonenumbers"


@unittest.skipUnless(PHONENUMBERS_AVAILABLE, SKIP_MSG)
class TestLookupNumber(unittest.TestCase):

    # ── Valid international numbers ────────────────────────────────────────

    def test_us_number_e164(self):
        from lookup import lookup_number
        r = lookup_number("+12025550164")
        self.assertTrue(r.is_valid)
        self.assertEqual(r.country_code, 1)
        self.assertEqual(r.region_code, "US")
        self.assertIn("United States", r.region_description)

    def test_uk_mobile_has_carrier_or_region(self):
        from lookup import lookup_number
        r = lookup_number("+447911123456")
        self.assertTrue(r.is_valid)
        self.assertEqual(r.country_code, 44)
        self.assertEqual(r.region_code, "GB")
        # carrier may or may not be available for this test number
        self.assertIsInstance(r.carrier_name, str)

    def test_nigeria_number(self):
        from lookup import lookup_number
        r = lookup_number("+2348012345678")
        self.assertTrue(r.is_valid)
        self.assertEqual(r.country_code, 234)
        self.assertEqual(r.region_code, "NG")
        self.assertIn("Nigeria", r.region_description)

    def test_germany_fixed_line_type(self):
        from lookup import lookup_number
        r = lookup_number("+493012345678")
        # Fixed-line or mobile depending on range; just confirm it parsed
        self.assertTrue(r.is_possible)
        self.assertEqual(r.country_code, 49)

    def test_e164_format_produced(self):
        from lookup import lookup_number
        r = lookup_number("+12025550164")
        self.assertTrue(r.e164.startswith("+1"))
        self.assertTrue(r.e164.startswith("+"))

    def test_international_format_has_plus(self):
        from lookup import lookup_number
        r = lookup_number("+12025550164")
        self.assertTrue(r.international_format.startswith("+"))

    def test_timezones_returned_as_tuple(self):
        from lookup import lookup_number
        r = lookup_number("+12025550164")
        self.assertIsInstance(r.timezones, tuple)
        self.assertGreater(len(r.timezones), 0)

    # ── Auto-protocol correction ───────────────────────────────────────────

    def test_bare_number_with_default_region(self):
        """A bare 10-digit US number should parse using the default_region."""
        from lookup import lookup_number
        r = lookup_number("2025550164", default_region="US")
        self.assertTrue(r.is_valid)
        self.assertEqual(r.country_code, 1)

    # ── Error cases ────────────────────────────────────────────────────────

    def test_empty_string_raises(self):
        from lookup import PhoneLookupError, lookup_number
        with self.assertRaises(PhoneLookupError) as ctx:
            lookup_number("")
        self.assertIn("Enter a phone number", str(ctx.exception))

    def test_whitespace_only_raises(self):
        from lookup import PhoneLookupError, lookup_number
        with self.assertRaises(PhoneLookupError):
            lookup_number("   ")

    def test_gibberish_raises(self):
        from lookup import PhoneLookupError, lookup_number
        with self.assertRaises(PhoneLookupError):
            lookup_number("not a number at all !!!")

    def test_missing_country_code_no_region_raises(self):
        """A number without '+' and no default_region can't be parsed."""
        from lookup import PhoneLookupError, lookup_number
        with self.assertRaises(PhoneLookupError):
            lookup_number("02081234567", default_region=None)

    # ── Number type detection ──────────────────────────────────────────────

    def test_number_type_is_string(self):
        from lookup import lookup_number
        r = lookup_number("+12025550164")
        self.assertIsInstance(r.number_type, str)
        self.assertGreater(len(r.number_type), 0)

    # ── result fields are all populated ───────────────────────────────────

    def test_result_fields_not_none(self):
        from lookup import lookup_number
        r = lookup_number("+447911123456")
        # these must always be non-None for a parseable number
        for field in ("raw_input", "e164", "national_format", "international_format",
                      "country_code", "number_type", "carrier_name", "region_description"):
            self.assertIsNotNone(getattr(r, field), f"field '{field}' was None")


if __name__ == "__main__":
    if not PHONENUMBERS_AVAILABLE:
        print(f"SKIP: {SKIP_MSG}")
        sys.exit(0)
    unittest.main(verbosity=2)
