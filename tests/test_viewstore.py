"""Tests for shard storage of a host view (bookkeeping.viewstore). All data is synthetic."""

from __future__ import annotations

import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from bookkeeping import changeset, cli, queue, viewstore  # noqa: E402
from bookkeeping.entity import load_entity  # noqa: E402

ROWS = 1500
NEW = 8
MAX_SHARE = 0.10


def run(argv: list[str]) -> None:
    out = io.StringIO()
    with redirect_stdout(out), redirect_stderr(out):
        code = cli.main(argv)
    if code != 0:
        raise AssertionError(f"{argv}: {out.getvalue()[-400:]}")


def build(root: Path) -> Path:
    entity = root / "co"
    run(["entity", "init", str(entity), "--name", "Synthetic Studio"])
    names = [f"VENDOR {chr(65 + i // 26)}{chr(65 + i % 26)}" for i in range(200)]
    context = {name: {"canonical_category": "Expenses:Software", "confirmed_count": 9, "last_confirmed_date": "2026-01-01",
                      "last_operation_hash": "0" * 64, "notes": "", "reset": False} for name in names}
    (entity / "learned-context").mkdir(exist_ok=True)
    (entity / "learned-context" / "counterparties.json").write_text(json.dumps(context), encoding="utf-8")
    rows = [{"id": f"b-{i:05d}", "date": f"2026-{1 + i % 9:02d}-{1 + i % 27:02d}", "amount": f"-{10 + i % 90}.{i % 100:02d}",
             "description": names[i % len(names)], "accountName": "Operating Checking", "accountType": "checking"}
            for i in range(ROWS)]
    rows += [{"id": f"new-{i}", "date": "2026-10-05", "amount": "-12.00", "description": "NEW PAYEE",
              "accountName": "Operating Checking", "accountType": "checking"} for i in range(NEW)]
    (root / "in.json").write_text(json.dumps(rows), encoding="utf-8")
    run(["ingest", str(root / "in.json"), "--entity", str(entity), "--session-id", "vs"])
    return entity


class ShardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = tempfile.TemporaryDirectory()
        cls.entity = build(Path(cls.tmp.name))
        cls.view = changeset.read_view(cls.entity, revision=0)

    @classmethod
    def tearDownClass(cls) -> None:
        cls.tmp.cleanup()

    def test_split_and_load_round_trip(self) -> None:
        self.assertGreaterEqual(len(self.view["bank_rows"]), ROWS)
        files = viewstore.split_view(self.view)
        self.assertEqual(viewstore.load_view(files), self.view)
        self.assertEqual(files, viewstore.split_view(viewstore.load_view(files)))  # deterministic bytes

    def test_load_refuses_a_damaged_shard(self) -> None:
        files = viewstore.split_view(self.view)
        victim = next(path for path in files if path.startswith("bank_rows/"))
        files[victim] = files[victim].replace("-", "+", 1)
        with self.assertRaises(ValueError):
            viewstore.load_view(files)

    def test_single_row_writes_stay_under_ten_percent_and_replay(self) -> None:
        view = self.view
        stored = viewstore.split_view(view)
        total = sum(len(text.encode()) for text in stored.values())
        company = load_entity(self.entity)
        revision = 0
        shares = {}

        def mutate(name: str, call) -> None:
            nonlocal view, stored, revision
            with changeset.capture(self.entity, base_revision=revision, books_revision=revision + 1) as receipt:
                call()
            document = receipt.change_set
            self.assertTrue(document["complete"], name)
            view = changeset.apply_change_set(view, json.loads(json.dumps(document)))
            revision += 1
            plan = viewstore.plan_write(view, document, stored)
            self.assertFalse(plan.full, name)
            stored.update(plan.writes)
            for path in plan.deletes:
                stored.pop(path, None)
            size = sum(len(text.encode()) for text in stored.values())
            shares[name] = plan.bytes_written / size
            self.assertLessEqual(shares[name], MAX_SHARE, f"{name} wrote {plan.bytes_written} of {size} bytes")
            self.assertEqual(viewstore.load_view(stored), view, name)
            self.assertEqual(view, changeset.read_view(self.entity, revision=revision), name)

        entity = str(self.entity)
        for number, kind in enumerate(("approve", "decline", "undo", "categorize", "teach")):
            item = f"new-{number}"
            if kind != "teach":
                run(["queue", "propose", "--entity", entity, "--source-id", item, "--category",
                     "Expenses:Software", "--reasoning", "Synthetic."])
            # The propose above is outside a capture: fold it into the view with a full read.
            view = changeset.read_view(self.entity, revision=revision)
            stored = viewstore.split_view(view)
            if kind == "approve":
                mutate(kind, lambda: run(["queue", "confirm", "--entity", entity, "--item", item]))
            elif kind == "decline":
                mutate(kind, lambda: run(["queue", "withdraw", "--entity", entity, "--item", item]))
            elif kind == "undo":
                run(["queue", "confirm", "--entity", entity, "--item", item])
                view = changeset.read_view(self.entity, revision=revision)
                stored = viewstore.split_view(view)
                mutate(kind, lambda: run(["ledger", "reverse", "--entity", entity, "--source-id", item]))
            elif kind == "teach":
                mutate(kind, lambda: queue.set_taught(company, "NEW PAYEE", "Expenses:Meals", by="u1", by_name="Pat",
                                                      ts="2026-10-16T10:00:00Z"))
            else:
                mutate(kind, lambda: run(["queue", "correct", "--entity", entity, "--item", item,
                                          "--category", "Expenses:Fees"]))
        self.assertEqual(len(shares), 5)
        print("shard write shares:", {k: f"{v:.2%}" for k, v in shares.items()}, "of", total, "bytes")

    def test_load_refuses_a_key_of_the_wrong_type(self) -> None:
        files = viewstore.split_view(self.view)
        path = next(p for p in files if p.startswith("audit_events/"))
        document = json.loads(files[path])
        document["rows"][0][0] = str(document["rows"][0][0])
        files[path] = json.dumps(document)
        with self.assertRaises(ValueError):
            viewstore.load_view(files)
        files = viewstore.split_view(self.view)  # clean shards for the second check
        path = next(p for p in files if p.startswith("bank_rows/"))
        document = json.loads(files[path])
        document["rows"][0][0] = 7
        files[path] = json.dumps(document)
        with self.assertRaises(ValueError):
            viewstore.load_view(files)

    def test_rename_and_reset_rewrite_everything(self) -> None:
        change_set = changeset._empty(1)
        change_set["accounts"]["renamed"] = [{"from": "A", "to": "B", "audit_event_id": 1}]
        self.assertIsNone(viewstore.touched_shards(change_set))
        change_set = changeset._empty(1)
        change_set["reset"] = True
        self.assertIsNone(viewstore.touched_shards(change_set))


if __name__ == "__main__":
    unittest.main()
