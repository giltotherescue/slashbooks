"""Tests for `books statement record-opening`.

All fixtures under tests/fixtures/statements/ are synthetic.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import date
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from bookkeeping import provenance  # noqa: E402
from bookkeeping import statement_import as si  # noqa: E402
from bookkeeping import tieout  # noqa: E402
from bookkeeping.cli import main  # noqa: E402
from bookkeeping.entity import init_entity, load_entity  # noqa: E402
from bookkeeping.ledger.model import Entry, Open, Posting  # noqa: E402
from bookkeeping.ledger.store import LedgerStore, default_store_path  # noqa: E402
from bookkeeping.remote_contract import command_spec  # noqa: E402
from bookkeeping.reports.cache import open_cache  # noqa: E402
from bookkeeping.reports.cashflow_statement import opening_entries  # noqa: E402
from bookkeeping.reports.statements import _account_balances_as_of  # noqa: E402
from bookkeeping.statement_opening import StatementOpeningError, record_opening  # noqa: E402

FIXTURES = ROOT / "tests" / "fixtures" / "statements"
CHECKING = "Assets:Bank:Checking"
CARD = "Liabilities:CreditCard:Visa"


def _make_entity(root: Path) -> Path:
    entity_dir = root / "co"
    (entity_dir / "staging").mkdir(parents=True)
    config = {"name": "Synthetic Co", "business_type": "consulting"}
    (entity_dir / "entity.json").write_text(json.dumps(config) + "\n", encoding="utf-8")
    (entity_dir / "trust-policy.json").write_text(
        json.dumps({"auto_post_threshold": 3, "queue_all_until_confirmed": True}) + "\n", encoding="utf-8")
    return entity_dir


def _queue_ids(entity_dir: Path) -> list[str]:
    path = entity_dir / "staging" / "pending-categorization.json"
    return [item["id"] for item in json.loads(path.read_text(encoding="utf-8"))] if path.exists() else []


class RecordOpeningTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.entity = _make_entity(Path(self._tmp.name))

    def tearDown(self):
        self._tmp.cleanup()

    def imp(self, name: str | Path, profile: str, account: str = CHECKING, *, overrides=None, **kwargs) -> dict:
        si.save_profile(self.entity, FIXTURES / name, name=profile, ledger_account=account, overrides=overrides or {})
        result = si.import_file(self.entity, FIXTURES / name, profile=profile, ts="2026-02-01T00:00:00Z", **kwargs)
        return result["statements"][0]["statement"]

    def balances(self, day: str) -> dict:
        conn = open_cache(self.entity)
        try:
            return _account_balances_as_of(conn, date.fromisoformat(day))
        finally:
            conn.close()

    def test_authorized_opening_keeps_earlier_statement_and_outside_rows(self):
        from bookkeeping.ledger.books_policy_check import entry_fingerprint, workspace_digest
        from bookkeeping.source_disposition import confirm, evaluate, load_context, preview
        from bookkeeping.statement_opening import OpeningDispositionBasis

        self.entity = Path(self._tmp.name) / "typed"
        init_entity(self.entity, name="Synthetic", classify_starter_accounts=True)
        self.assertEqual(LedgerStore(default_store_path(self.entity)).load_financial_kinds()[CHECKING], "bank")
        self.imp("chase_like_checking.csv", "earlier", period_start="2026-01-01",
                 period_end="2026-01-31", intake_only=True)
        staged = self.entity / "staging" / "pending-categorization.json"
        before = staged.read_bytes()
        rows = json.loads(before)
        self.assertTrue(rows)
        policy = {"schema_version": 1, "mode": "enforced", "epoch": 2, "accounts": {
            CHECKING: {"state": "authorized_pending_opening", "start_day": "2026-02-01", "version": 1}}}

        later = Path(self._tmp.name) / "later.csv"
        with (FIXTURES / "chase_like_checking.csv").open() as original, later.open("w", newline="") as target:
            rows_csv = csv.DictReader(original)
            writer = csv.DictWriter(target, rows_csv.fieldnames, extrasaction="ignore")
            writer.writeheader()
            for row in rows_csv:
                row["Posting Date"] = row["Posting Date"].replace("01/", "02/").replace("02/02/", "02/01/")
                row["Balance"] = str(Decimal(row["Balance"]) + Decimal("2142.26"))
                writer.writerow(row)
        si.save_profile(self.entity, later, name="later", ledger_account=CHECKING, overrides={})
        latest = si.import_file(self.entity, later, profile="later", period_start="2026-02-01",
                                period_end="2026-02-28", intake_only=True)["statements"][0]["statement"]
        context = load_context(self.entity, policy)
        claims = tuple(confirm(context, preview(context, row["id"], "outside_books")["claim"])["claim"]
                       for row in rows)
        baseline = workspace_digest(self.entity, ignore_empty_lock=True)
        basis = OpeningDispositionBasis(baseline, policy, claims)
        staged_before = staged.read_bytes()
        statements = {p: p.read_bytes() for p in (self.entity / "ingestion" / "statements").glob("*.json")}
        self.assertEqual(len(statements), 2)

        parser = argparse.ArgumentParser()
        si.add_parser(parser.add_subparsers())
        def invoke(*options, trusted_basis=None, fingerprint=None):
            args = parser.parse_args(["statement", "record-opening", "--entity", str(self.entity),
                                      "--statement-id", latest["statement_id"], *options])
            output = io.StringIO()
            with redirect_stdout(output):
                si.run(args, opening_disposition_basis=trusted_basis, expected_opening_entry_fingerprint=fingerprint)
            return json.loads(output.getvalue())

        self.assertEqual(invoke()["reason"], "not_first_statement")
        wrong_base = OpeningDispositionBasis("0" * 64, policy, claims)
        wrong_account = OpeningDispositionBasis(baseline, {**policy, "accounts": {}}, claims)
        wrong_start = OpeningDispositionBasis(baseline, {**policy, "accounts": {
            CHECKING: {**policy["accounts"][CHECKING], "start_day": "2026-02-02"}}}, claims)
        wrong_claim = OpeningDispositionBasis(baseline, policy, ({**claims[0], "source_id": "other-row"}, *claims[1:]))
        wrong_digest = OpeningDispositionBasis(baseline, policy, ({**claims[0], "preview_digest": "0" * 64}, *claims[1:]))
        legacy = OpeningDispositionBasis(baseline, {"schema_version": 1, "mode": "legacy", "epoch": 0, "accounts": {}}, claims)
        for candidate in (wrong_base, wrong_account, wrong_start, wrong_claim, wrong_digest, legacy):
            with self.subTest(candidate=candidate):
                self.assertEqual(invoke(trusted_basis=candidate)["reason"], "opening_disposition_basis_changed")
                self.assertEqual(workspace_digest(self.entity, ignore_empty_lock=True), baseline)
        historical = next(path for path, content in statements.items() if b"2026-01-31" in content)
        old_statement = json.loads(statements[historical])
        for overlap in ("2026-02-01", "not-a-date"):
            historical.write_text(json.dumps({**old_statement, "period_end": overlap}))
            modified = workspace_digest(self.entity, ignore_empty_lock=True)
            self.assertEqual(invoke(trusted_basis=basis)["reason"], "opening_disposition_basis_changed")
            rebound = OpeningDispositionBasis(modified, policy, claims)
            expected = "not_first_statement" if overlap == "2026-02-01" else "opening_disposition_basis_changed"
            self.assertEqual(invoke(trusted_basis=rebound)["reason"], expected)
            self.assertEqual(workspace_digest(self.entity, ignore_empty_lock=True), modified)
        historical.write_bytes(statements[historical])
        self.assertEqual(workspace_digest(self.entity, ignore_empty_lock=True), baseline)
        partial = OpeningDispositionBasis(baseline, policy, claims[:-1])
        self.assertEqual(invoke(trusted_basis=partial)["reason"], "rows_waiting_before")
        self.assertEqual(workspace_digest(self.entity, ignore_empty_lock=True), baseline)
        later_epoch = OpeningDispositionBasis(baseline, {**policy, "epoch": 3}, claims)
        epoch_preview = invoke("--dry-run", trusted_basis=later_epoch)
        self.assertEqual(epoch_preview["status"], "dry_run")
        shown = invoke("--dry-run", trusted_basis=basis)
        self.assertEqual(shown["opening_balance"], "3142.26")
        self.assertTrue(any(row["date"] == "2026-02-01" for row in json.loads(staged_before)))
        fingerprint = shown["proposed_entry_fingerprint"]
        self.assertNotEqual(epoch_preview["proposed_entry_fingerprint"], fingerprint)
        self.assertEqual(invoke(trusted_basis=basis)["reason"], "opening_preview_changed")
        self.assertEqual(invoke(trusted_basis=basis, fingerprint="0" * 64)["reason"], "opening_preview_changed")
        self.assertEqual(workspace_digest(self.entity, ignore_empty_lock=True), baseline)
        self.assertEqual(invoke(trusted_basis=basis, fingerprint=fingerprint)["status"], "recorded")
        entries = LedgerStore(default_store_path(self.entity)).load_entries()
        self.assertEqual(len(entries), 1)
        self.assertEqual(entry_fingerprint(entries[0]), fingerprint)
        self.assertEqual(entries[0].postings[0].amount, Decimal("3142.26"))
        with LedgerStore(default_store_path(self.entity)).connection() as conn:
            audit = [json.loads(row[0]) for row in conn.execute("SELECT payload_json FROM audit_events")
                     if "opening_disposition" in row[0]]
        intent = audit[-1]["opening_disposition"]
        from bookkeeping.ledger.books_policy_check import request_digest
        self.assertEqual(request_digest(intent), dict(entries[0].meta)["opening-disposition-basis"])
        self.assertEqual(audit[-1]["opening_entry_fingerprint"], fingerprint)
        self.assertEqual(intent["base_workspace_sha256"], baseline)
        self.assertEqual([item["statement_id"] for item in intent["retained_statements"]], [old_statement["statement_id"]])
        self.assertEqual({item["preview_digest"] for item in intent["decisions"]}, {claim["preview_digest"] for claim in claims})
        self.assertEqual(staged.read_bytes(), staged_before)
        self.assertEqual({p: p.read_bytes() for p in statements}, statements)
        authorized = {**policy, "epoch": 3, "accounts": {
            CHECKING: {**policy["accounts"][CHECKING], "state": "authorized", "version": 2}}}
        after = load_context(self.entity, authorized)
        pending = evaluate(after, claims)
        self.assertTrue(all(item["status"] == "transition_pending" for item in pending), pending)
        evidence = {claim["preview_digest"]: item["transition_evidence"] for claim, item in zip(claims, pending)}
        self.assertTrue(all(item["status"] == "resolved" for item in evaluate(after, claims, evidence)))

    def test_authorized_typed_opening_uses_exact_base_and_preserves_staged_sources(self):
        from bookkeeping.ledger.books_policy_check import workspace_digest
        from bookkeeping.source_disposition import load_context, preview
        from bookkeeping.statement_opening import OpeningDispositionBasis

        self.entity = Path(self._tmp.name) / "typed"
        init_entity(self.entity, name="Synthetic", classify_starter_accounts=True)
        card = "Liabilities:CreditCard"
        self.assertEqual(LedgerStore(default_store_path(self.entity)).load_financial_kinds()[card], "credit_card")
        self.imp("card_debit_credit.csv", "earlier", account=card, period_start="2026-01-01",
                 period_end="2026-01-31", intake_only=True)
        stage = self.entity / "staging" / "pending-categorization.json"
        staged = stage.read_bytes()
        lock = self.entity / ".books.lock"
        lock.unlink()
        policy = {"schema_version": 1, "mode": "enforced", "epoch": 2, "accounts": {
            card: {"state": "authorized_pending_opening", "start_day": "2026-02-01", "version": 1}}}
        context = load_context(self.entity, policy)
        claims = tuple(preview(context, row["id"], "outside_books")["claim"] for row in json.loads(staged))
        digest = workspace_digest(self.entity)
        basis = OpeningDispositionBasis(digest, policy, claims)
        options = {"account": card, "on": "2026-02-01", "amount": "7907.82", "disposition_basis": basis}
        shown = record_opening(self.entity, dry_run=True, **options)
        self.assertEqual(shown["status"], "dry_run")
        self.assertEqual(shown["postings"][0], {"account": card, "amount": "-7907.82"})
        self.assertEqual(workspace_digest(self.entity, ignore_empty_lock=True), digest)
        self.assertTrue(lock.is_file())
        lock.write_text("unexpected data")
        self.assertEqual(record_opening(self.entity, **options)["reason"], "opening_disposition_basis_changed")
        lock.write_bytes(b"")
        another_file = self.entity / "staging" / ".books.lock"
        another_file.touch()
        self.assertEqual(record_opening(self.entity, **options)["reason"], "opening_disposition_basis_changed")
        another_file.unlink()
        outside = Path(self._tmp.name) / "outside-lock"
        lock.unlink()
        lock.symlink_to(outside)
        self.assertEqual(record_opening(self.entity, **options)["reason"], "opening_disposition_basis_changed")
        self.assertFalse(outside.exists(), "a dangling lock link must not create an external file")
        outside.write_bytes(b"external content")
        self.assertEqual(record_opening(self.entity, **options)["reason"], "opening_disposition_basis_changed")
        self.assertEqual(outside.read_bytes(), b"external content")
        lock.unlink()
        if hasattr(os, "mkfifo"):
            os.mkfifo(lock)
            self.assertEqual(record_opening(self.entity, **options)["reason"], "opening_disposition_basis_changed")
            lock.unlink()
        lock.touch()
        self.assertEqual(workspace_digest(self.entity, ignore_empty_lock=True), digest)
        stage.write_text(json.dumps([*json.loads(staged), {"id": "unmapped"}]))
        malformed_digest = workspace_digest(self.entity, ignore_empty_lock=True)
        malformed_options = {**options, "disposition_basis": OpeningDispositionBasis(malformed_digest, policy, claims)}
        self.assertEqual(record_opening(self.entity, **malformed_options)["reason"], "opening_disposition_basis_changed")
        self.assertEqual(workspace_digest(self.entity, ignore_empty_lock=True), malformed_digest)
        stage.write_bytes(staged)
        self.assertEqual(record_opening(self.entity, **options)["reason"], "opening_preview_changed")
        fingerprint = shown["proposed_entry_fingerprint"]
        self.assertEqual(record_opening(self.entity, **{**options, "amount": "99999.00"},
                                        expected_entry_fingerprint=fingerprint)["reason"], "opening_preview_changed")
        self.assertEqual(workspace_digest(self.entity, ignore_empty_lock=True), digest)
        self.assertEqual(record_opening(self.entity, **options, expected_entry_fingerprint=fingerprint)["status"], "recorded")
        self.assertEqual(stage.read_bytes(), staged)

    def test_reviewed_opening_requires_adjacent_balance_and_retained_statement_sources(self):
        from bookkeeping.ledger.books_policy_check import workspace_digest
        from bookkeeping.source_disposition import load_context, preview
        from bookkeeping.statement_opening import OpeningDispositionBasis

        self.entity = Path(self._tmp.name) / "typed"
        init_entity(self.entity, name="Synthetic", classify_starter_accounts=True)
        self.imp("chase_like_checking.csv", "earlier", period_start="2026-01-01",
                 period_end="2026-01-31", intake_only=True)
        stage = self.entity / "staging" / "pending-categorization.json"
        staged = stage.read_bytes()

        def show(day, amount, *, claims=True):
            policy = {"schema_version": 1, "mode": "enforced", "epoch": 2, "accounts": {
                CHECKING: {"state": "authorized_pending_opening", "start_day": day, "version": 1}}}
            context = load_context(self.entity, policy)
            resolved = tuple(preview(context, row["id"], "outside_books")["claim"]
                             for row in json.loads(stage.read_bytes())) if claims else ()
            base = workspace_digest(self.entity, ignore_empty_lock=True)
            result = record_opening(self.entity, account=CHECKING, on=day, amount=amount, dry_run=True,
                                    disposition_basis=OpeningDispositionBasis(base, policy, resolved))
            self.assertEqual(workspace_digest(self.entity, ignore_empty_lock=True), base)
            return result

        self.assertEqual(show("2026-02-01", "1.00")["reason"], "earlier_statement_closing_mismatch")
        self.assertEqual(show("2026-02-01", "3142.26")["opening_balance"], "3142.26")
        self.assertEqual(show("2026-02-02", "3150.00")["opening_balance"], "3150.00")
        self.assertEqual(show("2026-02-02", "0.00")["status"], "nothing_to_record")
        rows = json.loads(staged)
        rows[0]["amount"] = "unreadable"
        stage.write_text(json.dumps(rows))
        self.assertEqual(show("2026-02-01", "3142.26")["reason"], "rows_waiting_before")
        stage.write_text("[]")
        self.assertEqual(show("2026-02-01", "3142.26", claims=False)["reason"], "earlier_statement_sources_unresolved")
        missing = Path(self._tmp.name) / "missing"
        result = record_opening(missing, account=CHECKING, on="2026-02-01", amount="3142.26",
                                disposition_basis=OpeningDispositionBasis("0" * 64, {}, ()))
        self.assertEqual(result["reason"], "opening_disposition_basis_changed")
        self.assertFalse(missing.exists())

    def test_authorized_opening_cannot_add_or_move_the_catalog_open_date(self):
        from bookkeeping.ledger.books_policy_check import workspace_digest
        from bookkeeping.statement_opening import OpeningDispositionBasis

        original = self.entity
        for with_catalog in (False, True):
            with self.subTest(with_catalog=with_catalog):
                self.entity = Path(self._tmp.name) / "typed" if with_catalog else original
                if with_catalog:
                    init_entity(self.entity, name="Synthetic", cutover_date="2026-02-02", classify_starter_accounts=True)
                self.imp("chase_like_checking.csv", "earlier", period_start="2026-01-01",
                         period_end="2026-01-31", intake_only=True)
                policy = {"schema_version": 1, "mode": "enforced", "epoch": 2, "accounts": {
                    CHECKING: {"state": "authorized_pending_opening", "start_day": "2026-02-01", "version": 1}}}
                digest = workspace_digest(self.entity, ignore_empty_lock=True)
                result = record_opening(self.entity, account=CHECKING, on="2026-02-01", amount="1000.00",
                                        disposition_basis=OpeningDispositionBasis(digest, policy, ()))
                self.assertEqual(result["reason"], "opening_disposition_basis_changed")
                self.assertEqual(workspace_digest(self.entity, ignore_empty_lock=True), digest)

    def test_first_statement_opening_is_recorded_once_against_opening_equity(self):
        record = self.imp("chase_like_checking.csv", "checking", period_start="2026-01-01", period_end="2026-01-31")
        self.assertEqual(record["opening_balance"], "1000.00")
        sid = record["statement_id"]

        from bookkeeping.ledger.books_policy_check import workspace_digest

        before = workspace_digest(self.entity)
        refused = record_opening(self.entity, sid, expected_entry_fingerprint="0" * 64)
        self.assertEqual(refused["reason"], "opening_disposition_basis_required")
        self.assertEqual(workspace_digest(self.entity), before)

        preview = record_opening(self.entity, sid, dry_run=True)
        self.assertEqual(preview["status"], "dry_run")
        self.assertEqual(preview["date"], "2026-01-01")
        self.assertEqual(preview["postings"], [{"account": CHECKING, "amount": "1000.00"},
                                               {"account": "Equity:Opening-Balances", "amount": "-1000.00"}])
        self.assertEqual(self.balances("2026-01-31").get(CHECKING, Decimal(0)), Decimal(0))

        done = record_opening(self.entity, sid)
        self.assertEqual(done["status"], "recorded")
        balances = self.balances("2026-01-01")
        self.assertEqual(balances[CHECKING], Decimal("1000.00"))
        self.assertEqual(balances["Equity:Opening-Balances"], Decimal("-1000.00"))
        self.assertEqual(self.balances("2025-12-31").get(CHECKING, Decimal(0)), Decimal(0))

        again = record_opening(self.entity, sid)
        self.assertEqual(again["status"], "already_recorded")
        with LedgerStore(default_store_path(self.entity)).connection() as conn:
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM entries").fetchone()[0], 1)

        # The cash flow statement takes it as a beginning balance; the statement tie-out leaves it out of the movement.
        conn = open_cache(self.entity)
        try:
            self.assertEqual(len(opening_entries(conn, date(2026, 1, 1), date(2026, 1, 31))), 1)
        finally:
            conn.close()
        postings = tieout.load_postings(self.entity, [CHECKING])[CHECKING]
        period = tieout.period_tieout(account=CHECKING, statement_id=sid, start=date(2026, 1, 1),
                                      end=date(2026, 1, 31), opening=Decimal("1000.00"),
                                      closing=Decimal("1000.00"), postings=postings, waiting=tieout.Series([]))
        self.assertEqual(period["status"], "matches")

    def test_card_opening_uses_the_ledger_sign(self):
        record = self.imp("card_debit_credit.csv", "card", account=CARD, period_start="2026-01-01",
                          period_end="2026-01-31", opening_balance="1000.00", closing_balance="769.99")
        done = record_opening(self.entity, record["statement_id"])
        self.assertEqual(done["status"], "recorded")
        self.assertEqual(done["postings"][0], {"account": CARD, "amount": "-1000.00"})
        self.assertEqual(self.balances("2026-01-01")[CARD], Decimal("-1000.00"))

    def test_only_the_first_statement_of_an_account_carries_the_opening(self):
        first = self.imp("chase_like_checking.csv", "checking", period_start="2026-01-01", period_end="2026-01-31")
        later = self.imp("chase_like_checking_later.csv", "checking-later", period_start="2026-01-15",
                         period_end="2026-02-14", opening_balance="3191.00", closing_balance="3067.26")
        refused = record_opening(self.entity, later["statement_id"])
        self.assertEqual((refused["status"], refused["reason"]), ("not_eligible", "not_first_statement"))
        self.assertEqual(record_opening(self.entity, first["statement_id"])["status"], "recorded")

    def test_entries_before_the_statement_refuse(self):
        record = self.imp("chase_like_checking.csv", "checking", period_start="2026-01-01", period_end="2026-01-31")
        store = LedgerStore(default_store_path(self.entity))
        store.initialize()
        with store.transaction() as conn:
            store.insert_opens([Open(date=date(2025, 12, 1), account=CHECKING),
                                Open(date=date(2025, 12, 1), account="Expenses:Software")], conn)
            store.insert_entries([Entry(date=date(2025, 12, 20), narration="Earlier", meta=(("source-id", "t-1"),),
                                        postings=(Posting(CHECKING, Decimal("-10.00")),
                                                  Posting("Expenses:Software", Decimal("10.00"))))], conn)
        refused = record_opening(self.entity, record["statement_id"])
        self.assertEqual((refused["status"], refused["reason"]), ("not_eligible", "books_before_statement"))
        self.assertEqual(refused["first_posting"], "2025-12-20")

    def test_unconfirmed_period_has_no_saved_statement(self):
        record = self.imp("chase_like_checking.csv", "checking")
        self.assertFalse(record["period_confirmed"])
        with self.assertRaises(StatementOpeningError) as caught:
            record_opening(self.entity, record["statement_id"])
        self.assertEqual(caught.exception.code, "statement_not_found")

    def test_printed_entry_is_marked_printed(self):
        record = self.imp("chase_like_checking.csv", "checking", period_start="2026-01-01", period_end="2026-01-31")
        self.assertEqual(record_opening(self.entity, record["statement_id"])["opening_source"], "printed")
        with LedgerStore(default_store_path(self.entity)).connection() as conn:
            meta = dict(json.loads(conn.execute("SELECT metadata_json FROM entries").fetchone()[0]))
        self.assertEqual(meta["opening-source"], "printed")

    def test_typed_amount_is_refused_when_the_statement_has_a_printed_opening(self):
        record = self.imp("chase_like_checking.csv", "checking", period_start="2026-01-01", period_end="2026-01-31")
        refused = record_opening(self.entity, record["statement_id"], amount="5000.00")
        self.assertEqual((refused["status"], refused["reason"]), ("not_eligible", "printed_opening_exists"))
        self.assertEqual(refused["printed_opening"], "1000.00")
        by_account = record_opening(self.entity, account=CHECKING, on="2026-01-01", amount="5000.00")
        self.assertEqual((by_account["status"], by_account["reason"]), ("not_eligible", "printed_opening_exists"))
        self.assertEqual(by_account["statement_id"], record["statement_id"])
        with LedgerStore(default_store_path(self.entity)).connection() as conn:
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM entries").fetchone()[0], 0)

    def test_statement_without_a_printed_opening_takes_a_typed_amount(self):
        # A card CSV with no balance column has no printed opening balance.
        record = self.imp("card_debit_credit.csv", "card", account=CARD, period_start="2026-01-01",
                          period_end="2026-01-31")
        self.assertIsNone(record["opening_balance"])
        asked = record_opening(self.entity, record["statement_id"])
        self.assertEqual((asked["status"], asked["reason"]), ("not_eligible", "no_opening_balance"))
        done = record_opening(self.entity, record["statement_id"], amount="250.00")
        self.assertEqual((done["status"], done["opening_source"]), ("recorded", "person"))
        self.assertEqual(done["postings"][0], {"account": CARD, "amount": "-250.00"})
        with LedgerStore(default_store_path(self.entity)).connection() as conn:
            meta = dict(json.loads(conn.execute("SELECT metadata_json FROM entries").fetchone()[0]))
        self.assertEqual((meta["opening-source"], meta["statement-id"]), ("person", record["statement_id"]))
        self.assertEqual(record_opening(self.entity, record["statement_id"], amount="250.00")["status"],
                         "already_recorded")
        changed = record_opening(self.entity, record["statement_id"], amount="300.00")
        self.assertEqual((changed["status"], changed["reason"]), ("not_eligible", "opening_exists"))

    def test_a_typed_opening_records_who_typed_it(self):
        record = self.imp("card_debit_credit.csv", "card", account=CARD, period_start="2026-01-01",
                          period_end="2026-01-31")
        with provenance.use_caller_kind("agent"):
            done = record_opening(self.entity, record["statement_id"], amount="250.00")
        self.assertEqual((done["status"], done["opening_source"], done["caller_kind"]),
                         ("recorded", "agent", "agent"))
        with LedgerStore(default_store_path(self.entity)).connection() as conn:
            narration, raw = conn.execute("SELECT narration, metadata_json FROM entries").fetchone()
            events = [json.loads(r[0]) for r in conn.execute("SELECT payload_json FROM audit_events")]
        self.assertIn("entered by an agent", narration)
        self.assertEqual(dict(json.loads(raw))["opening-source"], "agent")
        self.assertTrue(any(e.get("caller_kind") == "agent" for e in events))
        self.assertEqual(LedgerStore(default_store_path(self.entity)).verify_audit_chain(), [])

    def test_account_and_day_take_a_typed_amount_under_the_same_rules(self):
        store = LedgerStore(default_store_path(self.entity))
        store.initialize()
        with store.transaction() as conn:
            store.insert_opens([Open(date=date(2026, 1, 1), account=CHECKING),
                                Open(date=date(2026, 1, 1), account="Expenses:Software")], conn)
            store.insert_entries([Entry(date=date(2026, 1, 5), narration="Later", meta=(("source-id", "t-1"),),
                                        postings=(Posting(CHECKING, Decimal("-10.00")),
                                                  Posting("Expenses:Software", Decimal("10.00"))))], conn)
        late = record_opening(self.entity, account=CHECKING, on="2026-01-06", amount="7907.82")
        self.assertEqual((late["status"], late["reason"]), ("not_eligible", "books_before_statement"))
        preview = record_opening(self.entity, account=CHECKING, on="2026-01-01", amount="7,907.82", dry_run=True)
        self.assertEqual((preview["status"], preview["opening_source"]), ("dry_run", "person"))
        self.assertIsNone(preview["statement_id"])
        done = record_opening(self.entity, account=CHECKING, on="2026-01-01", amount="7907.82")
        self.assertEqual(done["status"], "recorded")
        self.assertEqual(self.balances("2026-01-05")[CHECKING], Decimal("7897.82"))
        self.assertEqual(record_opening(self.entity, account=CHECKING, on="2026-01-01", amount="7907.82")["status"],
                         "already_recorded")
        unknown = record_opening(self.entity, account="Assets:Bank:Nowhere", on="2026-01-01", amount="1.00")
        self.assertEqual(unknown["reason"], "unknown_account")
        income = record_opening(self.entity, account="Expenses:Software", on="2026-01-01", amount="1.00")
        self.assertEqual(income["reason"], "not_a_balance_account")
        for kwargs in ({"account": CHECKING, "on": "2026-01-01"}, {"amount": "1.00"},
                       {"account": CHECKING, "on": "2026-13-01", "amount": "1.00"},
                       {"account": CHECKING, "on": "2026-01-01", "amount": "1.001"}):
            with self.assertRaises(StatementOpeningError):
                record_opening(self.entity, **kwargs)

    def ledger_state(self) -> tuple:
        import hashlib
        path = default_store_path(self.entity)
        store = LedgerStore(path)
        return hashlib.sha256(path.read_bytes()).hexdigest(), store.content_digest(), store.load_entries()

    def applied_entry(self, source_id: str) -> Entry:
        found = [e for e in LedgerStore(default_store_path(self.entity)).load_entries() if e.source_id == source_id]
        self.assertEqual(len(found), 1)
        return found[0]

    def test_a_preview_shows_the_complete_entry_that_apply_records(self):
        from bookkeeping.ledger.books_policy_check import entry_fingerprint
        from bookkeeping.source_disposition import entry_from_document
        record = self.imp("chase_like_checking.csv", "checking", period_start="2026-01-01", period_end="2026-01-31")
        before = self.ledger_state()
        preview = record_opening(self.entity, record["statement_id"], dry_run=True)
        self.assertEqual(self.ledger_state(), before, "a preview adds no ledger entry and changes no ledger byte")
        reviewed = entry_from_document(preview["proposed_entry"])
        self.assertEqual(entry_fingerprint(reviewed), preview["proposed_entry_fingerprint"])
        self.assertEqual((reviewed.source_id, dict(reviewed.meta)["statement-id"]),
                         (preview["source_id"], record["statement_id"]))
        done = record_opening(self.entity, record["statement_id"])
        self.assertEqual(done["status"], "recorded")
        applied = self.applied_entry(done["source_id"])
        self.assertEqual(applied, reviewed)
        self.assertEqual(entry_fingerprint(applied), preview["proposed_entry_fingerprint"])

    def test_a_replace_preview_names_the_source_id_and_entry_that_apply_records(self):
        from bookkeeping.ledger.books_policy_check import entry_fingerprint
        store = LedgerStore(default_store_path(self.entity))
        store.initialize()
        with store.transaction() as conn:
            store.insert_opens([Open(date=date(2026, 1, 1), account=CHECKING)], conn)
        first = record_opening(self.entity, account=CHECKING, on="2026-01-01", amount="100.00")
        self.assertEqual(first["status"], "recorded")
        before = self.ledger_state()
        preview = record_opening(self.entity, account=CHECKING, on="2026-01-01", amount="250.00", replace=True,
                                 dry_run=True)
        self.assertEqual(self.ledger_state(), before)
        self.assertEqual(preview["source_id"], first["source_id"] + "-2")
        moved = record_opening(self.entity, account=CHECKING, on="2026-01-01", amount="250.00", replace=True)
        self.assertEqual((moved["status"], moved["source_id"]), ("replaced", preview["source_id"]))
        self.assertEqual(entry_fingerprint(self.applied_entry(moved["source_id"])),
                         preview["proposed_entry_fingerprint"])

    def write_csv(self, name: str, rows: list[tuple[str, str, str, str]]) -> Path:
        """Synthetic Chase-like checking export: (MM/DD/YYYY, description, amount, running balance), newest first."""
        lines = ["Details,Posting Date,Description,Amount,Type,Balance,Check or Slip #"]
        for day, text, amount, balance in rows:
            kind = "CREDIT" if not amount.startswith("-") else "DEBIT"
            lines.append(f'{kind},{day},"{text}",{amount},ACH_{kind},{balance},,')
        path = Path(self._tmp.name) / name
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return path

    def import_path(self, path: Path, profile: str, account: str = CHECKING, **kwargs) -> dict:
        si.save_profile(self.entity, path, name=profile, ledger_account=account, overrides={})
        return si.import_file(self.entity, path, profile=profile, ts="2026-09-01T00:00:00Z", **kwargs)

    def july_august(self) -> tuple[Path, Path]:
        # July opens at 1000.00 and closes at 1300.00; August opens at 1300.00 and closes at 1250.00.
        july = self.write_csv("july.csv", [("07/15/2026", "NORTHWIND COFFEE", "-200.00", "1300.00"),
                                           ("07/02/2026", "ACME PAYROLL", "500.00", "1500.00")])
        august = self.write_csv("august.csv", [("08/20/2026", "INTEREST PAYMENT", "50.00", "1250.00"),
                                               ("08/03/2026", "CONTOSO SOFTWARE", "-100.00", "1200.00")])
        return july, august

    def books_balance(self, account: str, day: str) -> Decimal:
        """Posted rows plus rows waiting in review, as the statement tie-out counts the books."""
        end = date.fromisoformat(day)
        posted = tieout.load_postings(self.entity, [account])[account].through(end)
        waiting = tieout.load_waiting(load_entity(self.entity), [account])[account].through(end)
        return posted + waiting

    def test_rows_before_the_opening_are_refused_with_nothing_written(self):
        july, august = self.july_august()
        aug = self.import_path(august, "aug", period_start="2026-08-01", period_end="2026-08-31")
        self.assertEqual(record_opening(self.entity, aug["statements"][0]["statement"]["statement_id"])["status"],
                         "recorded")
        queued = _queue_ids(self.entity)
        statements_before = sorted(p.name for p in (self.entity / "ingestion" / "statements").glob("*.json"))
        for dry_run in (True, False):
            refused = self.import_path(july, "jul", period_start="2026-07-01", period_end="2026-07-31", dry_run=dry_run)
            self.assertEqual(refused["status"], "error")
            error = refused["error"]
            self.assertEqual(error["code"], "before_opening_balance")
            self.assertEqual((error["opening_date"], error["first_row_date"], error["rows_before_opening"]),
                             ("2026-08-01", "2026-07-02", 2))
            self.assertIn("2026-08-01", error["message"])
            self.assertEqual((error["statement_period_start"], error["statement_opening_balance"]),
                             ("2026-07-01", "1000.00"))
            self.assertIn("--replace", error["action"])
        self.assertEqual(_queue_ids(self.entity), queued)
        self.assertEqual(sorted(p.name for p in (self.entity / "ingestion" / "statements").glob("*.json")),
                         statements_before)
        out = io.StringIO()
        with redirect_stdout(out):
            code = main(["statement", "import", str(july), "--entity", str(self.entity), "--profile", "jul",
                         "--period-start", "2026-07-01", "--period-end", "2026-07-31"])
        self.assertEqual(code, 1)
        self.assertEqual(json.loads(out.getvalue())["error"]["code"], "before_opening_balance")

    def test_replace_moves_the_opening_earlier_and_the_balance_ties_to_the_latest_statement(self):
        july, august = self.july_august()
        aug = self.import_path(august, "aug", period_start="2026-08-01", period_end="2026-08-31")
        aug_id = aug["statements"][0]["statement"]["statement_id"]
        self.assertEqual(record_opening(self.entity, aug_id)["status"], "recorded")
        self.assertEqual(self.books_balance(CHECKING, "2026-08-31"), Decimal("1250.00"))
        self.assertEqual(self.import_path(july, "jul", period_start="2026-07-01",
                                          period_end="2026-07-31")["error"]["code"], "before_opening_balance")

        # Without --replace the existing opening wins; a later day is refused even with --replace.
        self.assertEqual(record_opening(self.entity, account=CHECKING, on="2026-07-01", amount="1000.00")["reason"],
                         "opening_exists")
        self.assertEqual(record_opening(self.entity, account=CHECKING, on="2026-08-05", amount="1000.00",
                                        replace=True)["reason"], "replace_not_earlier")
        preview = record_opening(self.entity, account=CHECKING, on="2026-07-01", amount="1000.00", replace=True,
                                 dry_run=True)
        self.assertEqual((preview["status"], preview["replaces"]["date"]), ("dry_run", "2026-08-01"))
        moved = record_opening(self.entity, account=CHECKING, on="2026-07-01", amount="1000.00", replace=True)
        self.assertEqual((moved["status"], moved["date"], moved["replaces"]["amount"]),
                         ("replaced", "2026-07-01", "1300.00"))
        self.assertEqual(record_opening(self.entity, account=CHECKING, on="2026-07-01", amount="1000.00",
                                        replace=True)["status"], "already_recorded")

        jul = self.import_path(july, "jul", period_start="2026-07-01", period_end="2026-07-31")
        self.assertEqual(jul["status"], "imported")
        self.assertEqual(self.books_balance(CHECKING, "2026-07-31"), Decimal("1300.00"))
        self.assertEqual(self.books_balance(CHECKING, "2026-08-31"), Decimal("1250.00"))
        balances = self.balances("2026-08-31")
        self.assertEqual(balances["Equity:Opening-Balances"], Decimal("-1000.00"))
        # Both statements still tie out: the moved opening and its reversal are not period movement.
        for statement_id, start, end, opening, closing in (
                (jul["statements"][0]["statement"]["statement_id"], "2026-07-01", "2026-07-31", "1000.00", "1300.00"),
                (aug_id, "2026-08-01", "2026-08-31", "1300.00", "1250.00")):
            period = tieout.period_tieout(
                account=CHECKING, statement_id=statement_id, start=date.fromisoformat(start),
                end=date.fromisoformat(end), opening=Decimal(opening), closing=Decimal(closing),
                postings=tieout.load_postings(self.entity, [CHECKING])[CHECKING],
                waiting=tieout.load_waiting(load_entity(self.entity), [CHECKING])[CHECKING])
            # Rows waiting in review count with the posted rows, as the import check counts them.
            books = Decimal(period["books_balance_through"]) + Decimal(period["waiting_total"])
            self.assertEqual(books, Decimal(closing), statement_id)
        conn = open_cache(self.entity)
        try:
            self.assertEqual([o["date"] for o in opening_entries(conn, date(2026, 7, 1), date(2026, 8, 31))],
                             [date(2026, 7, 1)])
        finally:
            conn.close()
        # Once the July statement is saved, its printed opening balance wins over a typed one.
        self.assertEqual(record_opening(self.entity, account=CHECKING, on="2026-07-01", amount="1000.00",
                                        replace=True)["reason"], "printed_opening_exists")
        self.assertEqual(record_opening(self.entity, aug_id)["reason"], "opening_exists")

    def test_replace_needs_an_opening_and_no_earlier_entries(self):
        self.assertEqual(record_opening(self.entity, account=CHECKING, on="2026-07-01", amount="1.00",
                                        replace=True)["reason"], "unknown_account")
        july, august = self.july_august()
        aug = self.import_path(august, "aug", period_start="2026-08-01", period_end="2026-08-31")
        self.assertEqual(record_opening(self.entity, aug["statements"][0]["statement"]["statement_id"],
                                        replace=True)["reason"], "no_opening_to_replace")
        record_opening(self.entity, aug["statements"][0]["statement"]["statement_id"])
        store = LedgerStore(default_store_path(self.entity))
        with store.transaction() as conn:
            store.insert_opens([Open(date=date(2026, 6, 1), account="Expenses:Software")], conn)
            store.insert_entries([Entry(date=date(2026, 7, 10), narration="Earlier", meta=(("source-id", "t-1"),),
                                        postings=(Posting(CHECKING, Decimal("-10.00")),
                                                  Posting("Expenses:Software", Decimal("10.00"))))], conn)
        refused = record_opening(self.entity, account=CHECKING, on="2026-07-15", amount="1000.00", replace=True)
        self.assertEqual((refused["status"], refused["reason"]), ("not_eligible", "books_before_statement"))

    def test_accounts_without_an_opening_are_not_affected(self):
        july, august = self.july_august()
        aug = self.import_path(august, "aug", period_start="2026-08-01", period_end="2026-08-31")
        record_opening(self.entity, aug["statements"][0]["statement"]["statement_id"])
        savings = "Assets:Bank:Savings"
        store = LedgerStore(default_store_path(self.entity))
        with store.transaction() as conn:
            store.insert_opens([Open(date=date(2026, 1, 1), account=savings)], conn)
        other = self.import_path(july, "jul-savings", account=savings, period_start="2026-07-01",
                                 period_end="2026-07-31")
        self.assertEqual(other["status"], "imported")
        self.assertEqual(self.books_balance(savings, "2026-07-31"), Decimal("300.00"))

    def test_shared_importer_skips_rows_before_the_opening_for_every_source(self):
        from bookkeeping.ledger.importer import import_transactions

        july, august = self.july_august()
        aug = self.import_path(august, "aug", period_start="2026-08-01", period_end="2026-08-31")
        record_opening(self.entity, aug["statements"][0]["statement"]["statement_id"])
        entity = load_entity(self.entity)
        rows = [{"id": f"feed-{n}", "date": day, "amount": "-5.00", "description": "FEED ROW", "account": "Checking",
                 "accountId": "feed-chk", "currency": "USD"} for n, day in enumerate(("2026-07-20", "2026-08-10"))]
        config = json.loads((self.entity / "entity.json").read_text())
        config["bank_account_mappings"] = {"feed-chk": CHECKING}
        (self.entity / "entity.json").write_text(json.dumps(config) + "\n", encoding="utf-8")
        entity = load_entity(self.entity)
        result = import_transactions(entity, rows, session_id="feed-test")
        self.assertEqual([(r["source_id"], r["opening_date"]) for r in result.before_opening],
                         [("feed-0", "2026-08-01")])
        self.assertEqual(result.pending_categorization, 1)
        self.assertNotIn("feed-0", _queue_ids(self.entity))

    def test_period_from_rows_uses_the_balance_column_opening_on_the_first_row_day(self):
        record = self.imp("chase_like_checking.csv", "checking", period_from_rows=True)
        self.assertEqual((record["period_confirmed"], record["coverage_basis"]), (False, "transactions"))
        self.assertEqual((record["period_start"], record["opening_balance"], record["closing_balance"]),
                         ("2026-01-02", "1000.00", "3142.26"))
        sid = record["statement_id"]
        # The printed (file) balance wins, so a typed amount is refused and the plain form succeeds.
        typed = record_opening(self.entity, sid, amount="5.00")
        self.assertEqual((typed["status"], typed["reason"]), ("not_eligible", "printed_opening_exists"))
        done = record_opening(self.entity, sid)
        self.assertEqual((done["status"], done["date"], done["opening_source"], done["period_source"]),
                         ("recorded", "2026-01-02", "printed", "transactions"))
        self.assertIn("first row day", done["notes"][0])
        with LedgerStore(default_store_path(self.entity)).connection() as conn:
            meta = dict(json.loads(conn.execute("SELECT metadata_json FROM entries").fetchone()[0]))
        self.assertEqual((meta["opening-source"], meta["period-source"]), ("printed", "transactions"))
        self.assertEqual(self.books_balance(CHECKING, "2026-01-31"), Decimal("3142.26"))

    def test_period_from_rows_without_a_balance_takes_a_typed_amount(self):
        record = self.imp("card_debit_credit.csv", "card", account=CARD, period_from_rows=True)
        self.assertEqual((record["coverage_basis"], record["opening_balance"]), ("transactions", None))
        sid = record["statement_id"]
        asked = record_opening(self.entity, sid)
        self.assertEqual((asked["status"], asked["reason"]), ("not_eligible", "no_opening_balance"))
        done = record_opening(self.entity, sid, amount="1000.00")
        self.assertEqual((done["status"], done["date"], done["opening_source"]), ("recorded", "2026-01-04", "person"))
        # The card owes 1000.00, then 49.99 + 120.00 in charges and a 400.00 payment: 769.99 owed.
        self.assertEqual(self.books_balance(CARD, "2026-01-31"), Decimal("-769.99"))

    def test_closing_balance_bank_preview_and_write(self):
        path = Path(self._tmp.name) / "bank.csv"
        path.write_text("Date,Description,Amount\n09/02/2026,Rent,-1200.00\n11/11/2026,Supplies,-38.75\n")
        record = self.imp(path, "bank", overrides={"date_format": "%m/%d/%Y", "sign": "standard"},
                          closing_balance="13761.25")
        argv = ["statement", "record-opening", "--entity", str(self.entity), "--statement-id",
                record["statement_id"], "--closing-balance", "13761.25"]
        for options, status in [(["--dry-run"], "dry_run"), ([], "recorded")]:
            out = io.StringIO()
            with redirect_stdout(out):
                self.assertEqual(main(argv + options), 0)
            result = json.loads(out.getvalue())
            self.assertEqual(result["status"], status)
            self.assertEqual(result["opening_source"], "person_closing_balance")
            self.assertEqual(result["date"], "2026-09-02")
            self.assertEqual((result["opening_balance"], result["rows_total"]), ("15000.00", "-1238.75"))

    def test_closing_balance_card(self):
        record = self.imp("card_debit_credit.csv", "card", account=CARD, period_from_rows=True)
        done = record_opening(self.entity, record["statement_id"], closing_balance="19.99")
        self.assertEqual((done["opening_balance"], done["rows_total"]), ("250.00", "-230.01"))
        self.assertEqual(done["postings"][0], {"account": CARD, "amount": "-250.00"})

    def test_closing_balance_refuses_printed_opening(self):
        bank = self.imp("chase_like_checking.csv", "checking", period_start="2026-01-01", period_end="2026-01-31")
        refused = record_opening(self.entity, bank["statement_id"], closing_balance="1.00")
        self.assertEqual(refused["reason"], "printed_opening_exists")

    def test_dated_opening_with_running_balance(self):
        path = Path(self._tmp.name) / "checking.csv"
        path.write_text("Business Checking ending 4455\nBeginning balance as of 09/01/2026,,,15000.00\n"
                        "Date,Description,Amount,Balance\n09/02/2026,Rent,-1200.00,13800.00\n"
                        "11/11/2026,Supplies,-38.75,13761.25\n")
        record = self.imp(path, "bank", overrides={"date_format": "%m/%d/%Y"})
        self.assertFalse(record["period_confirmed"])
        self.assertEqual(record["closing_balance"], "13761.25")
        self.assertEqual(record["tieout"]["status"], "matches")
        done = record_opening(self.entity, record["statement_id"])
        self.assertEqual((done["status"], done["date"], done["opening_balance"]), ("recorded", "2026-09-01", "15000.00"))

    def test_dated_opening_does_not_use_ambiguous_or_inconsistent_balances(self):
        for index, rows in enumerate([
            "11/11/2026,Rent,-1200.00,13800.00\n11/11/2026,Supplies,-38.75,13761.25\n",
            "09/02/2026,Rent,-1200.00,13800.00\n11/11/2026,Supplies,-38.75,13761.24\n",
            "11/11/2026,Supplies,-38.75,13761.25\n09/02/2026,Rent,-1200.00,13800.00\n",
        ]):
            with self.subTest(index=index):
                path = Path(self._tmp.name) / f"bank{index}.csv"
                path.write_text("Business Checking ending 4455\nBeginning balance as of 09/01/2026,,,15000.00\n"
                                "Date,Description,Amount,Balance\n" + rows)
                record = self.imp(path, f"bank{index}", overrides={"date_format": "%m/%d/%Y", "sign": "standard"})
                self.assertIsNone(record["closing_balance"])
                self.assertEqual(record["tieout"]["status"], "no_balances")

    def test_cli_and_remote_contract(self):
        record = self.imp("chase_like_checking.csv", "checking", period_start="2026-01-01", period_end="2026-01-31")
        argv = ["statement", "record-opening", "--entity", str(self.entity), "--statement-id", record["statement_id"]]
        self.assertFalse(command_spec([*argv, "--dry-run"])["mutates"])
        self.assertTrue(command_spec(argv)["mutates"])
        typed = ["statement", "record-opening", "--entity", str(self.entity), "--account", CHECKING,
                 "--on", "2026-01-01", "--amount", "5.00"]
        self.assertFalse(command_spec([*typed, "--dry-run"])["mutates"])
        self.assertTrue(command_spec(typed)["mutates"])
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(main([*typed, "--dry-run"]), 0)
        self.assertEqual(json.loads(out.getvalue())["reason"], "printed_opening_exists")
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(main(argv), 0)
        self.assertEqual(json.loads(out.getvalue())["status"], "recorded")
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(main(["statement", "record-opening", "--entity", str(self.entity),
                                   "--statement-id", "missing"]), 1)
        self.assertEqual(json.loads(out.getvalue())["error"]["code"], "statement_not_found")


if __name__ == "__main__":
    unittest.main()
