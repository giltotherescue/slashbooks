from __future__ import annotations

import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from bookkeeping.ledger.migrate import migrate_beancount_to_store
from bookkeeping.ledger.projections import render_store_ledger
from bookkeeping.ledger.store import LedgerStore
from bookkeeping.ledger.validator import parse_ledger, validate
from bookkeeping.cli import main


def _make_entity(tmp_path: Path, ledger_text: str | None = None) -> Path:
    entity = tmp_path / "entity"
    entity.mkdir()
    (entity / "entity.json").write_text('{"name": "Migration Test"}\n', encoding="utf-8")
    if ledger_text is None:
        ledger_text = (ROOT / "tests" / "fixtures" / "ledger" / "golden.beancount").read_text(encoding="utf-8")
    (entity / "books.beancount").write_text(ledger_text, encoding="utf-8")
    return entity


class LedgerMigrationTests(unittest.TestCase):
    def test_dry_run_reports_counts_without_writing_store(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            entity = _make_entity(Path(tmp))
            result = migrate_beancount_to_store(entity, dry_run=True)

            self.assertTrue(result.success, result.error_message)
            self.assertTrue(result.dry_run)
            self.assertEqual(result.counts.entries, 3)
            self.assertEqual(result.counts.postings, 6)
            self.assertFalse((entity / "ledger.sqlite").exists())

    def test_migration_preserves_fixture_entries(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            entity = _make_entity(Path(tmp))
            result = migrate_beancount_to_store(entity)

            self.assertTrue(result.success, result.error_message)
            store = LedgerStore(entity / "ledger.sqlite")
            entries = store.load_entries()
            self.assertEqual(len(entries), 3)
            self.assertEqual(entries[1].source_id, "txn_001")
            self.assertEqual(entries[1].postings[0].account, "Assets:Mercury")
            self.assertEqual(str(entries[1].postings[0].amount), "2500.00")
            self.assertEqual(store.verify_audit_chain(), [])

    def test_migration_preserves_reversal_and_posting_metadata(self) -> None:
        ledger_text = """\
option "title" "Trace Test"
option "operating_currency" "USD"
option "inferred_tolerance_default" "USD:0.005"

2026-01-01 open Assets:Bank:Checking USD
2026-01-01 open Expenses:Software USD

2026-01-02 * "Original"
  source-id: "orig-1"
  Assets:Bank:Checking  -10.00 USD
    qb-name: "Checking"
  Expenses:Software      10.00 USD

2026-01-03 * "Reversal"
  reverses: "orig-1"
  Assets:Bank:Checking   10.00 USD
  Expenses:Software     -10.00 USD

2026-01-03 * "Corrected"
  source-id: "orig-1-corrected"
  correction-of: "orig-1"
  Assets:Bank:Checking  -12.00 USD
  Expenses:Software      12.00 USD
"""
        with tempfile.TemporaryDirectory() as tmp:
            entity = _make_entity(Path(tmp), ledger_text)
            result = migrate_beancount_to_store(entity)

            self.assertTrue(result.success, result.error_message)
            store = LedgerStore(entity / "ledger.sqlite")
            entries = store.load_entries()
            self.assertEqual(entries[0].postings[0].meta, (("qb-name", "Checking"),))
            self.assertIn(("reverses", "orig-1"), entries[1].meta)
            self.assertIn(("correction-of", "orig-1"), entries[2].meta)

            projected = parse_ledger(render_store_ledger(entity / "ledger.sqlite"))
            self.assertEqual(projected["entries"][0].postings[0].meta, (("qb-name", "Checking"),))
            self.assertIn(("reverses", "orig-1"), projected["entries"][1].meta)

    def test_force_migration_preserves_source_rows_and_transfer_claims(self) -> None:
        from bookkeeping.queue import _transfer_claims

        with tempfile.TemporaryDirectory() as tmp:
            entity = _make_entity(Path(tmp))
            ledger = entity / "books.beancount"
            ledger.write_text(ledger.read_text(encoding="utf-8").replace(
                '  source-id: "txn_001"', '  source-id: "txn_001"\n  paired-source-id: "paired-row"',
            ), encoding="utf-8")
            self.assertTrue(migrate_beancount_to_store(entity))
            store = LedgerStore(entity / "ledger.sqlite")
            rows = [
                ("matched-row", '{"id":"matched-row","transferMatch":{"source_id":"txn_001"}}',
                 "matched_to_entry", "2026-01-02T00:00:00Z"),
                ("banksync:txn_001", '{"id":"banksync:txn_001","amount":"2500.00"}',
                 "posted", "2026-01-03T00:00:00Z"),
                ("paired-row", '{"id":"paired-row"}', "posted", "2026-01-03T00:00:00Z"),
            ]
            with store.transaction() as conn:
                conn.executemany("INSERT INTO source_transactions VALUES (?, ?, ?, ?)", rows)

            def read_rows():
                with store.connection() as conn:
                    return [tuple(row) for row in conn.execute(
                        "SELECT id, payload_json, status, imported_at FROM source_transactions ORDER BY id")]
            before = read_rows()
            claims = _transfer_claims({sid: (json.loads(payload), status)
                                      for sid, payload, status, _ in before})
            for _ in range(2):
                result = migrate_beancount_to_store(entity, force=True)
                self.assertTrue(result.success, result.error_message)
                self.assertEqual(read_rows(), before)
                self.assertEqual(_transfer_claims({sid: (json.loads(payload), status)
                                                  for sid, payload, status, _ in read_rows()}), claims)
                self.assertEqual(store.verify_audit_chain(), [])

    def test_force_migration_drops_only_orphaned_posted_rows_and_reports_them(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            entity = _make_entity(Path(tmp))
            ledger = entity / "books.beancount"
            text = ledger.read_text(encoding="utf-8").replace(
                '  source-id: "txn_001"', '  source-id: "txn_001"\n  paired-source-id: "txn_002"',
            )
            ledger.write_text(text, encoding="utf-8")
            self.assertTrue(migrate_beancount_to_store(entity))
            store = LedgerStore(entity / "ledger.sqlite")
            with store.transaction() as conn:
                conn.execute("INSERT INTO source_transactions VALUES (?, ?, ?, ?)",
                             ("banksync:txn_002", '{"id":"banksync:txn_002"}', "posted", "2026-01-20T00:00:00Z"))
            self.assertTrue(store.source_exists("banksync:txn_002"))
            ledger.write_text(text.split('2026-01-20 *', 1)[0], encoding="utf-8")

            out = StringIO()
            with redirect_stdout(out):
                rc = main(["ledger", "migrate", "--entity", str(entity), "--force"])
            self.assertEqual(rc, 0, out.getvalue())
            self.assertIn("Dropped 1 posted source row", out.getvalue())
            self.assertFalse(store.source_exists("banksync:txn_002"))
            self.assertFalse(store.source_exists("txn_002"))
            self.assertEqual(store.verify_audit_chain(), [])

    def test_unreadable_store_requires_backup_even_with_force(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            entity = _make_entity(Path(tmp))
            dest = entity / "ledger.sqlite"
            dest.write_bytes(b"not sqlite")
            for force in (False, True):
                with self.subTest(force=force):
                    result = migrate_beancount_to_store(entity, force=force)
                    self.assertFalse(result.success)
                    self.assertIn("move the damaged store to a backup location", result.error_message)
                    self.assertNotIn("Re-run with --force", result.error_message)
                    self.assertEqual(dest.read_bytes(), b"not sqlite")
                    self.assertFalse(dest.with_suffix(".sqlite.tmp").exists())
            backup = dest.rename(dest.with_suffix(".sqlite.backup"))
            self.assertTrue(migrate_beancount_to_store(entity))
            self.assertEqual(backup.read_bytes(), b"not sqlite")

    def test_migration_is_idempotent_for_same_ledger(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            entity = _make_entity(Path(tmp))
            first = migrate_beancount_to_store(entity)
            second = migrate_beancount_to_store(entity)

            self.assertTrue(first.success)
            self.assertTrue(second.success)
            self.assertTrue(second.skipped)
            self.assertEqual(first.counts.entries, second.counts.entries)

    def test_invalid_ledger_leaves_existing_store_intact(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            entity = _make_entity(Path(tmp))
            result = migrate_beancount_to_store(entity)
            self.assertTrue(result.success)
            before = (entity / "ledger.sqlite").read_bytes()

            (entity / "books.beancount").write_text(
                '2026-01-01 * "Bad"\n  Assets:Bank:Checking  1.00 USD\n',
                encoding="utf-8",
            )
            failed = migrate_beancount_to_store(entity, force=True)

            self.assertFalse(failed.success)
            self.assertEqual((entity / "ledger.sqlite").read_bytes(), before)

    def test_store_projection_validates_and_matches_semantics(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            entity = _make_entity(Path(tmp))
            migrate_beancount_to_store(entity)

            rendered = render_store_ledger(entity / "ledger.sqlite")
            self.assertEqual(validate(rendered), [])

            original = parse_ledger((entity / "books.beancount").read_text(encoding="utf-8"))
            projected = parse_ledger(rendered)
            self.assertEqual(len(projected["opens"]), len(original["opens"]))
            self.assertEqual(len(projected["entries"]), len(original["entries"]))
            self.assertEqual(
                [(p.account, p.amount) for p in projected["entries"][1].postings],
                [(p.account, p.amount) for p in original["entries"][1].postings],
            )

    def test_cli_migrate_and_snapshot(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            entity = _make_entity(Path(tmp))
            snapshot = Path(tmp) / "snapshot.beancount"
            out = StringIO()

            with redirect_stdout(out):
                migrate_rc = main(["ledger", "migrate", "--entity", str(entity)])
                snapshot_rc = main([
                    "ledger",
                    "snapshot",
                    "--entity",
                    str(entity),
                    "--output",
                    str(snapshot),
                ])

            self.assertEqual(migrate_rc, 0)
            self.assertEqual(snapshot_rc, 0)
            self.assertTrue((entity / "ledger.sqlite").exists())
            self.assertEqual(validate(snapshot.read_text(encoding="utf-8")), [])


INTEROP = ROOT / "tests" / "fixtures" / "beancount_interop"


def _interop_entity(tmp: str, fixture: str, *extra: str, entity_json: str = '{"name": "Interop"}\n') -> Path:
    entity = Path(tmp) / "entity"
    entity.mkdir()
    (entity / "entity.json").write_text(entity_json, encoding="utf-8")
    (entity / "books.beancount").write_text((INTEROP / fixture).read_text(encoding="utf-8"), encoding="utf-8")
    for name in extra:
        (entity / name).write_text((INTEROP / name).read_text(encoding="utf-8"), encoding="utf-8")
    return entity


class BeancountInteropTests(unittest.TestCase):
    """Hand-written Beancount and hledger exports: import what is read, refuse the rest."""

    def _snapshot(self, entity: Path) -> str:
        return render_store_ledger(entity / "ledger.sqlite")

    def test_ordinary_file_round_trips_to_golden_snapshot(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            entity = _interop_entity(tmp, "ordinary.beancount")
            result = migrate_beancount_to_store(entity)
            self.assertTrue(result.success, result.error_message)
            self.assertEqual((result.counts.accounts, result.counts.entries, result.counts.postings,
                              result.counts.balances), (7, 6, 12, 2))
            expected = (INTEROP / "ordinary.snapshot.beancount").read_text(encoding="utf-8")
            self.assertEqual(self._snapshot(entity), expected)

    def test_header_comments_do_not_change_tags_or_links_in_snapshot(self) -> None:
        text = (INTEROP / "ordinary.beancount").read_text(encoding="utf-8").replace(
            '"Logo project, final invoice" #client',
            '"Logo project; final invoice" #client^invoice-1; "quoted" #ignored ^ignored',
        ).replace(
            '"Client lunch"', '"Client lunch" #meal ^receipt-1 ; #ignored ^ignored',
        ).replace(
            '"Pay credit card"', '"Pay credit card"; #ignored ^ignored',
        )
        with tempfile.TemporaryDirectory() as tmp:
            entity = _make_entity(Path(tmp), text)
            result = migrate_beancount_to_store(entity)
            self.assertTrue(result.success, result.error_message)
            snapshot = self._snapshot(entity)
            self.assertIn('"Logo project; final invoice" #client ^invoice-1\n', snapshot)
            self.assertIn('"Client lunch" #meal ^receipt-1\n', snapshot)
            self.assertIn('"Pay credit card"\n', snapshot)
            self.assertNotIn("ignored", snapshot)

    def test_flattened_hledger_export_imports_same_totals(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            entity = _interop_entity(tmp, "hledger-export-flattened.beancount")
            result = migrate_beancount_to_store(entity)
            self.assertTrue(result.success, result.error_message)
            totals: dict[str, Decimal] = {}
            for entry in parse_ledger(self._snapshot(entity))["entries"]:
                for posting in entry.postings:
                    totals[posting.account] = totals.get(posting.account, Decimal("0")) + posting.amount
            self.assertEqual(totals["Assets:Bank:Checking"], Decimal("6142.50"))
            self.assertEqual(totals["Income:Design"], Decimal("-2400.00"))
            self.assertEqual(totals["Liabilities:Creditcard"], Decimal("0.00"))

    def test_raw_hledger_export_is_refused_line_by_line(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            entity = _interop_entity(tmp, "hledger-export.beancount")
            result = migrate_beancount_to_store(entity)
            self.assertFalse(result.success)
            self.assertIn("Nothing was imported", result.error_message)
            self.assertEqual(result.validation_errors[0].line, 15)
            self.assertIn("5,000.00 USD", result.validation_errors[0].message)
            self.assertFalse((entity / "ledger.sqlite").exists())

    def test_unsupported_directives_are_refused_not_dropped(self) -> None:
        cases = {
            "unsupported-pad.beancount": ("'pad'", ()),
            "include-no-balance.beancount": ("'include'", ("included.beancount",)),
            "txn-keyword-no-balance.beancount": ("'txn'", ()),
            "four-space-no-balance.beancount": ("Slashbooks cannot read this line", ()),
        }
        for fixture, (needle, extra) in cases.items():
            with self.subTest(fixture=fixture), tempfile.TemporaryDirectory() as tmp:
                entity = _interop_entity(tmp, fixture, *extra)
                result = migrate_beancount_to_store(entity)
                self.assertFalse(result.success)
                self.assertTrue(any(needle in e.message for e in result.validation_errors),
                                [str(e) for e in result.validation_errors])
                self.assertFalse((entity / "ledger.sqlite").exists())

    def test_cli_refusal_prints_lines_and_does_not_crash(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            entity = _interop_entity(tmp, "four-space-no-balance.beancount")
            out = StringIO()
            with redirect_stdout(out):
                rc = main(["ledger", "migrate", "--entity", str(entity)])
            self.assertEqual(rc, 1)
            self.assertIn("Line 24: Slashbooks cannot read this line", out.getvalue())

    def test_other_currency_is_refused(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            entity = _interop_entity(tmp, "two-currencies.beancount")
            result = migrate_beancount_to_store(entity)
            self.assertFalse(result.success)
            self.assertIn("keeps its books in USD", result.error_message)
            self.assertIn("books entity set-currency", result.error_message)
            self.assertEqual(len(result.validation_errors), 3)

    def test_company_currency_is_kept_in_the_new_store(self) -> None:
        euro = (INTEROP / "ordinary.beancount").read_text(encoding="utf-8").replace("USD", "EUR")
        with tempfile.TemporaryDirectory() as tmp:
            entity = _make_entity(Path(tmp), euro)
            (entity / "entity.json").write_text('{"name": "Euro", "currency": "EUR", "currency_source": "set"}\n',
                                                encoding="utf-8")
            result = migrate_beancount_to_store(entity)
            self.assertTrue(result.success, result.error_message)
            self.assertIn('option "operating_currency" "EUR"', self._snapshot(entity))
            self.assertEqual(LedgerStore(entity / "ledger.sqlite").verify_audit_chain(), [])

    def test_posting_with_trailing_comment_is_read(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            entity = _interop_entity(tmp, "posting-comment.beancount")
            result = migrate_beancount_to_store(entity)
            self.assertTrue(result.success, result.error_message)
            self.assertEqual(result.counts.postings, 12)

    def test_dry_run_checks_file_when_books_already_exist(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            entity = _interop_entity(tmp, "hledger-export-flattened.beancount")
            self.assertTrue(migrate_beancount_to_store(entity).success)
            before = (entity / "ledger.sqlite").read_bytes()
            (entity / "books.beancount").write_text((INTEROP / "ordinary.beancount").read_text(encoding="utf-8"),
                                                    encoding="utf-8")
            out = StringIO()
            with redirect_stdout(out):
                rc = main(["ledger", "migrate", "--entity", str(entity), "--dry-run"])
            self.assertEqual(rc, 0, out.getvalue())
            self.assertIn("balances: 2", out.getvalue())
            self.assertIn("needs --force", out.getvalue())
            self.assertEqual((entity / "ledger.sqlite").read_bytes(), before)

    def test_dry_run_says_when_books_already_hold_the_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            entity = _interop_entity(tmp, "ordinary.beancount")
            self.assertTrue(migrate_beancount_to_store(entity).success)
            out = StringIO()
            with redirect_stdout(out):
                rc = main(["ledger", "migrate", "--entity", str(entity), "--dry-run"])
            self.assertEqual(rc, 0, out.getvalue())
            self.assertIn("A real run changes nothing", out.getvalue())
            self.assertNotIn("needs --force", out.getvalue())

    def test_org_headings_and_byte_order_mark_are_accepted(self) -> None:
        text = "\ufeff* Accounts\n" + (INTEROP / "ordinary.beancount").read_text(encoding="utf-8")
        with tempfile.TemporaryDirectory() as tmp:
            entity = _make_entity(Path(tmp), text)
            result = migrate_beancount_to_store(entity)
            self.assertTrue(result.success, [str(e) for e in result.validation_errors])
            self.assertEqual(result.counts.entries, 6)

    def test_invalid_company_currency_is_refused(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            entity = _interop_entity(tmp, "ordinary.beancount", entity_json='{"name": "X", "currency": "JPY"}\n')
            result = migrate_beancount_to_store(entity)
            self.assertFalse(result.success)
            self.assertIn("company currency could not be read", result.error_message)
            self.assertFalse((entity / "ledger.sqlite").exists())

    def test_euro_company_open_lines_without_currency_stay_euro(self) -> None:
        text = (INTEROP / "ordinary.beancount").read_text(encoding="utf-8").replace("USD", "EUR")
        text = "\n".join(line.rsplit(" ", 1)[0].rstrip() if " open " in line else line for line in text.splitlines())
        with tempfile.TemporaryDirectory() as tmp:
            entity = _make_entity(Path(tmp), text + "\n")
            (entity / "entity.json").write_text('{"name": "Euro", "currency": "EUR", "currency_source": "set"}\n',
                                                encoding="utf-8")
            result = migrate_beancount_to_store(entity)
            self.assertTrue(result.success, result.error_message)
            snapshot = self._snapshot(entity)
            self.assertIn("2025-01-01 open Assets:Bank:Checking EUR", snapshot)
            self.assertNotIn("USD", snapshot)

    def test_pushtag_blocks_keep_their_tags(self) -> None:
        text = (INTEROP / "ordinary.beancount").read_text(encoding="utf-8").replace(
            '2025-01-20 * "Corner Cafe"', 'pushtag #trip\n\n2025-01-20 * "Corner Cafe"').replace(
            '2025-01-28 * "Pay credit card"', 'poptag #trip\n\n2025-01-28 * "Pay credit card"')
        with tempfile.TemporaryDirectory() as tmp:
            entity = _make_entity(Path(tmp), text)
            result = migrate_beancount_to_store(entity)
            self.assertTrue(result.success, [str(e) for e in result.validation_errors])
            snapshot = self._snapshot(entity)
            self.assertIn('2025-01-20 * "Corner Cafe" "Client lunch" #trip', snapshot)
            self.assertIn('2025-01-28 * "Pay credit card"\n', snapshot)

    def test_open_with_two_currencies_is_refused(self) -> None:
        text = (INTEROP / "ordinary.beancount").read_text(encoding="utf-8").replace(
            "2025-01-01 open Assets:Bank:Checking        USD", "2025-01-01 open Assets:Bank:Checking        USD,EUR")
        with tempfile.TemporaryDirectory() as tmp:
            entity = _make_entity(Path(tmp), text)
            result = migrate_beancount_to_store(entity)
            self.assertFalse(result.success)
            self.assertIn("Account 'Assets:Bank:Checking' is opened in EUR.",
                          [e.message for e in result.validation_errors])

    def test_open_with_booking_method_is_refused_not_cut_short(self) -> None:
        text = (INTEROP / "ordinary.beancount").read_text(encoding="utf-8").replace(
            "2025-01-01 open Assets:Bank:Checking        USD", '2025-01-01 open Assets:Bank:Checking USD "FIFO"')
        with tempfile.TemporaryDirectory() as tmp:
            entity = _make_entity(Path(tmp), text)
            result = migrate_beancount_to_store(entity)
            self.assertFalse(result.success)
            self.assertIn("cannot read this 'open' line", result.validation_errors[0].message)

    def test_duplicate_metadata_key_is_refused_cleanly(self) -> None:
        text = (INTEROP / "ordinary.beancount").read_text(encoding="utf-8").replace(
            '2025-01-20 * "Corner Cafe" "Client lunch"\n',
            '2025-01-20 * "Corner Cafe" "Client lunch"\n  receipt: "a"\n  receipt: "b"\n')
        with tempfile.TemporaryDirectory() as tmp:
            entity = _make_entity(Path(tmp), text)
            out = StringIO()
            with redirect_stdout(out):
                rc = main(["ledger", "migrate", "--entity", str(entity)])
            self.assertEqual(rc, 1)
            self.assertIn("duplicate metadata key 'receipt'", out.getvalue())
            self.assertFalse((entity / "ledger.sqlite").exists())


if __name__ == "__main__":
    unittest.main()
