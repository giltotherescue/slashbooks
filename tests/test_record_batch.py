"""``queue record-batch``: transfer pairs and category decisions in one call, with per-row outcomes."""

from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
for extra in (ROOT / "src", Path(__file__).resolve().parent):
    if str(extra) not in sys.path:
        sys.path.insert(0, str(extra))

from bookkeeping.ledger.importer import check_store_integrity  # noqa: E402
from bookkeeping.ledger.store import LedgerStore, default_store_path  # noqa: E402
from bookkeeping.queue import read_queue_item  # noqa: E402
from bookkeeping.record_batch import record_batch  # noqa: E402
from test_queue import _add_pending_categorization, _make_entity  # noqa: E402

CAT = "Expenses:Software"


def entry_count(entity) -> int:
    with LedgerStore(default_store_path(entity.path)).connection() as conn:
        return conn.execute("SELECT COUNT(*) FROM entries").fetchone()[0]


class RecordBatchTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.entity = _make_entity(Path(self.tmp.name) / "main")
        patcher = patch.dict(os.environ, clear=False)
        patcher.start()
        self.addCleanup(patcher.stop)
        for name in ("SLASHBOOKS_ACTOR", "SLASHBOOKS_FORBID_SELF_APPROVAL", "SLASHBOOKS_ENFORCE_ASK_FIRST"):
            os.environ.pop(name, None)
        e = self.entity
        _add_pending_categorization(e, "cat-1", "Vendor Alpha", amount="-10.00")
        _add_pending_categorization(e, "cat-2", "Vendor Beta", amount="-20.00")
        _add_pending_categorization(e, "big-1", "Vendor Big", amount="-5000.00")
        _add_pending_categorization(e, "bank-pay", "Card payment", amount="-125.00", txn_date="2026-02-01")
        _add_pending_categorization(e, "card-pay", "Payment received", amount="125.00", txn_date="2026-02-03")
        path = e.staging_dir / "pending-categorization.json"
        rows = json.loads(path.read_text(encoding="utf-8"))
        rows[4]["accountName"] = "Amex"
        rows[4]["accountType"] = "credit_card"
        path.write_text(json.dumps(rows), encoding="utf-8")

    def doc(self, **kw) -> dict:
        base = {"schema_version": 1, "session_id": "s1",
                "transfers": [{"source_ids": ["bank-pay", "card-pay"]}],
                "categories": [{"category": CAT, "source_ids": ["cat-1", "cat-2"]}]}
        base.update(kw)
        return base

    def test_mixed_batch_records_every_row(self) -> None:
        result = record_batch(self.entity, self.doc())
        self.assertEqual(result["counts"], {"recorded": 3, "refused": 0, "held": 0, "replayed": 0, "rows": 3})
        self.assertEqual([o["kind"] for o in result["outcomes"]], ["transfer", "category", "category"])
        self.assertEqual(entry_count(self.entity), 4)  # two-date transfer = 2 entries, plus 2 categories
        self.assertEqual(read_queue_item(self.entity, "cat-1")["status"], "confirmed")
        self.assertEqual(check_store_integrity(LedgerStore(default_store_path(self.entity.path))).status, "ok")

    def test_partial_refusals_and_holds_leave_eligible_rows_recorded(self) -> None:
        self.entity.trust_policy["ask_first_above"] = "1000"
        doc = self.doc(categories=[
            {"category": CAT, "source_ids": ["cat-1", "big-1", "missing"]},
            {"category": "Expenses:Nope", "source_ids": ["cat-2"]},
        ])
        result = record_batch(self.entity, doc)
        by = {o["source_ids"][0]: o for o in result["outcomes"] if o["kind"] == "category"}
        self.assertEqual((by["cat-1"]["status"], by["cat-1"]["code"]), ("recorded", None))
        self.assertEqual((by["big-1"]["status"], by["big-1"]["code"]), ("held", "above_ask_first_amount"))
        self.assertEqual((by["missing"]["status"], by["missing"]["code"]), ("refused", "source_not_staged"))
        self.assertEqual((by["cat-2"]["status"], by["cat-2"]["code"]), ("refused", "unknown_category"))
        self.assertEqual(result["outcomes"][0]["status"], "recorded")  # the transfer pair
        self.assertEqual(result["counts"]["recorded"], 2 + 0)
        self.assertEqual(entry_count(self.entity), 3)

    def test_a_transfer_with_unequal_sides_is_refused_alone(self) -> None:
        _add_pending_categorization(self.entity, "odd", "Odd", amount="9.00")
        result = record_batch(self.entity, self.doc(transfers=[{"source_ids": ["bank-pay", "odd"]}]))
        self.assertEqual((result["outcomes"][0]["status"], result["outcomes"][0]["code"]),
                         ("refused", "transfer_amounts_mismatch"))
        self.assertEqual(result["counts"]["recorded"], 2)

    def test_duplicate_source_across_decisions_is_refused(self) -> None:
        result = record_batch(self.entity, self.doc(categories=[
            {"category": CAT, "source_ids": ["cat-1"]}, {"category": CAT, "source_ids": ["cat-1"]}]))
        self.assertEqual([o["code"] for o in result["outcomes"][1:]], [None, "duplicate_source"])

    def test_replay_writes_nothing_twice(self) -> None:
        record_batch(self.entity, self.doc())
        before = entry_count(self.entity)
        again = record_batch(self.entity, self.doc())
        self.assertEqual(entry_count(self.entity), before)
        self.assertEqual(again["counts"]["recorded"], 3)
        self.assertEqual(again["counts"]["replayed"], 3)
        self.assertTrue(all(o["replayed"] for o in again["outcomes"]))

    def test_replay_with_another_category_is_refused(self) -> None:
        record_batch(self.entity, self.doc())
        other = self.doc(transfers=[], categories=[{"category": "Expenses:Meals", "source_ids": ["cat-1"]}])
        result = record_batch(self.entity, other)
        self.assertEqual(result["outcomes"][0]["code"], "already_recorded_other_category")

    def test_invalid_input_raises_before_any_write(self) -> None:
        with self.assertRaises(ValueError):
            record_batch(self.entity, {"categories": [{"category": CAT}]})
        self.assertEqual(entry_count(self.entity), 0)

    def test_two_spellings_of_one_bank_row_record_once(self) -> None:
        _add_pending_categorization(self.entity, "banksync:dup-1", "Vendor Dup", amount="-7.00")
        before = entry_count(self.entity)
        result = record_batch(self.entity, self.doc(transfers=[], categories=[
            {"category": CAT, "source_ids": ["banksync:dup-1", "dup-1"]}]))
        self.assertEqual([o["status"] for o in result["outcomes"]], ["recorded", "refused"])
        self.assertEqual(result["outcomes"][1]["code"], "duplicate_source")
        self.assertEqual(entry_count(self.entity), before + 1)

    def _stop_after_ledger_commit(self):
        from bookkeeping import queue as qm
        real = qm._remove_many_from_pending_categorization
        calls = {"n": 0}

        def boom(*a, **k):
            calls["n"] += 1
            raise OSError("stopped after ledger commit")
        return patch.object(qm, "_remove_many_from_pending_categorization", boom), real

    def test_resubmit_after_stop_between_ledger_commit_and_queue_confirmation(self) -> None:
        stopper, _ = self._stop_after_ledger_commit()
        with stopper:
            first = record_batch(self.entity, self.doc())
        self.assertGreater(entry_count(self.entity), 0)
        self.assertNotEqual(first["counts"]["recorded"], 3)
        posted = entry_count(self.entity)
        again = record_batch(self.entity, self.doc())
        self.assertEqual(entry_count(self.entity), posted)  # nothing written twice
        self.assertEqual([o["status"] for o in again["outcomes"]], ["recorded"] * 3)
        for item_id in ("cat-1", "cat-2"):
            self.assertEqual(read_queue_item(self.entity, item_id)["status"], "confirmed")
        pair = again["outcomes"][0]["item_id"]
        self.assertEqual(read_queue_item(self.entity, pair)["status"], "confirmed")

    def test_a_category_cannot_take_a_leg_of_an_open_transfer_proposal(self) -> None:
        from bookkeeping.queue import propose_transfer
        propose_transfer(self.entity, ["bank-pay", "card-pay"], "r")
        before = entry_count(self.entity)
        result = record_batch(self.entity, self.doc(transfers=[], categories=[
            {"category": CAT, "source_ids": ["bank-pay", "cat-1"]}]))
        self.assertEqual([o["code"] for o in result["outcomes"]], ["conflicting_proposal", None])
        self.assertEqual(entry_count(self.entity), before + 1)

    def test_cli_prints_json_outcomes_and_replays(self) -> None:
        import contextlib
        import io
        from bookkeeping.cli import main
        path = Path(self.tmp.name) / "batch.json"
        path.write_text(json.dumps(self.doc()), encoding="utf-8")
        runs = []
        for _ in range(2):
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code = main(["queue", "record-batch", "--entity", str(self.entity.path), "--input", str(path)])
            self.assertEqual(code, 0)
            runs.append(json.loads(out.getvalue()))
        self.assertEqual(runs[0]["counts"]["recorded"], 3)
        self.assertEqual(runs[1]["counts"]["replayed"], 3)
        self.assertEqual(entry_count(self.entity), 4)


if __name__ == "__main__":
    unittest.main()
