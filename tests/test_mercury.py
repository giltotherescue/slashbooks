import unittest

from bookkeeping.connectors.mercury import _last4, _last_id


class MercuryHelperTests(unittest.TestCase):
    def test_last_id_uses_the_final_row(self):
        self.assertEqual(_last_id([{"id": "older"}, {"uuid": "final"}]), "final")

    def test_last_id_prefers_id_to_uuid(self):
        self.assertEqual(_last_id([{"id": "primary", "uuid": "fallback"}]), "primary")

    def test_last_id_returns_none_without_a_final_cursor(self):
        self.assertIsNone(_last_id([]))
        self.assertIsNone(_last_id([{"id": "older"}, {"name": "no cursor"}]))

    def test_last4_keeps_only_the_final_digits(self):
        self.assertEqual(_last4("12-34 0056"), "0056")
        self.assertEqual(_last4("0-7"), "07")

    def test_last4_returns_none_without_digits(self):
        self.assertIsNone(_last4(None))
        self.assertIsNone(_last4("not available"))
