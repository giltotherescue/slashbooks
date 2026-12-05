from __future__ import annotations

"""Tests for fictional demo company scaffolding."""

import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from bookkeeping.cli import main  # noqa: E402
from bookkeeping.demo import DEMO_AS_OF_ENV, DEMO_COMPANY_NAME, demo_store_counts, init_demo  # noqa: E402
from bookkeeping.entity import init_entity, load_entity  # noqa: E402
from bookkeeping.ledger.projections import render_store_ledger  # noqa: E402
from bookkeeping.ledger.store import LedgerStore  # noqa: E402
from bookkeeping.ledger.validator import validate  # noqa: E402
from bookkeeping.migration_bundle import build_bundle, load_bundle, validate_files  # noqa: E402
from bookkeeping.reports.workbook import run_sanity_checks  # noqa: E402


class DemoInitTests(unittest.TestCase):
    def test_fresh_demo_ledger_validates_and_full_migration_exports(self) -> None:
        for as_of in (date(2026, 6, 26), date(2028, 6, 26)):
            with self.subTest(as_of=as_of), tempfile.TemporaryDirectory() as tmp:
                target = Path(tmp).resolve() / "fresh-demo"
                result = init_demo(target, as_of=as_of)
                store_path = target / "ledger.sqlite"
                self.assertGreater(result.posted_entries, 250)
                self.assertEqual(result.queued_for_review, 3)
                self.assertEqual(validate(render_store_ledger(store_path)), [])
                self.assertEqual(LedgerStore(store_path).verify_audit_chain(), [])
                before = {path.relative_to(target).as_posix(): path.read_bytes()
                          for path in target.rglob("*") if path.is_file()}
                destination = target.parent / "demo.zip"
                exported = build_bundle(target, destination)
                self.assertEqual(exported["status"], "exported", exported)
                loaded = load_bundle(destination)
                self.assertEqual(validate_files(loaded["manifest"], loaded["files"])["status"], "validated")
                self.assertEqual(loaded["manifest"]["source_entity"]["cutover_date"], result.period_start.isoformat())
                self.assertEqual(loaded["manifest"]["ledger"]["tables"]["entries"]["rows"], result.posted_entries)
                self.assertEqual(set(loaded["files"]), set(before) - {".books.lock"})
                for name, data in loaded["files"].items():
                    if name != "ledger.sqlite":
                        self.assertEqual(data, before[name])
                self.assertEqual({path.relative_to(target).as_posix(): path.read_bytes()
                                  for path in target.rglob("*") if path.is_file()}, before)

    def test_init_demo_creates_sqlite_backed_company(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "northstar-demo"

            result = init_demo(target, as_of=date(2026, 6, 26))

            self.assertEqual(result.target, target.resolve())
            self.assertGreater(result.posted_entries, 250)
            self.assertEqual(result.queued_for_review, 3)
            self.assertEqual(result.period_start, date(2025, 1, 1))
            self.assertEqual(result.period_end, date(2026, 6, 26))
            self.assertTrue((target / "ledger.sqlite").exists())
            self.assertFalse((target / "books.beancount").exists())
            self.assertFalse((target / "chart-of-accounts.beancount").exists())
            self.assertTrue((target / "DEMO.md").exists())
            self.assertTrue((target / "ONBOARDING.md").exists())

            entity = load_entity(target)
            self.assertEqual(entity.name, DEMO_COMPANY_NAME)
            self.assertEqual(entity.business_type, "saas")
            self.assertEqual(entity.entity_config["cutover_date"], "2025-01-01")
            self.assertEqual(entity.entity_config["country"], "US")
            self.assertEqual(entity.entity_config["tax_jurisdiction"], "US")
            self.assertEqual(entity.entity_config["operating_currency"], "USD")
            self.assertEqual(entity.entity_config["indirect_tax"], {"registered": False, "type": None})

            counts = demo_store_counts(target)
            self.assertGreaterEqual(counts["entries"], result.posted_entries)
            self.assertEqual(counts["postings"], result.posted_entries * 2)
            self.assertGreater(counts["audit_events"], result.posted_entries)

            normalized = json.loads(
                (target / "ingestion" / "demo-normalized-transactions.json").read_text(
                    encoding="utf-8"
                )
            )
            dates = [txn["date"] for txn in normalized["transactions"]]
            self.assertTrue(any(txn_date.startswith("2025-") for txn_date in dates))
            self.assertTrue(any(txn_date.startswith("2026-") for txn_date in dates))
            self.assertLessEqual(max(dates), "2026-06-26")
            self.assertNotIn("2026-06-27", dates)

    def test_init_demo_writes_onboarding_answers(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "northstar-demo"
            result = init_demo(target, as_of=date(2026, 6, 26))

            text = (target / "ONBOARDING.md").read_text(encoding="utf-8")
            for question, answer in result.onboarding_answers:
                self.assertIn(question, text)
                self.assertIn(answer, text)
            self.assertIn("2025-01-01", text)
            self.assertIn("2026 year-to-date through 2026-06-26", text)

    def test_demo_sanity_checks_do_not_warn_for_missing_metadata(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "northstar-demo"
            init_demo(target, as_of=date(2026, 6, 26))

            result = run_sanity_checks(target, date(2025, 1, 1), date(2026, 6, 26))
            checks = {check.check: check for check in result.checks}

            self.assertEqual(checks["entity_metadata"].status, "pass")
            self.assertEqual(checks["currency_scope"].status, "pass")

    def test_init_demo_seeds_review_and_learned_context(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "northstar-demo"
            init_demo(target, as_of=date(2026, 6, 26))

            pending = json.loads(
                (target / "staging" / "pending-categorization.json").read_text(encoding="utf-8")
            )
            self.assertEqual(
                [item["id"] for item in pending],
                ["demo-review-001", "demo-review-002", "demo-review-003"],
            )
            self.assertTrue((target / "review-queue" / "demo-review-001.json").exists())
            self.assertTrue((target / "review-queue" / "demo-review-002.json").exists())
            self.assertTrue((target / "review-queue" / "demo-review-003.json").exists())

            learned = json.loads(
                (target / "learned-context" / "counterparties.json").read_text(encoding="utf-8")
            )
            self.assertIn("AWS", learned)
            self.assertEqual(learned["AWS"]["canonical_category"], "Expenses:Hosting")
            self.assertGreaterEqual(learned["AWS"]["confirmed_count"], 3)

    def test_cli_demo_init_refuses_existing_company_without_changes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "northstar-demo"
            init_entity(target, name="Example Consulting")
            before = {path.relative_to(target): path.read_bytes() for path in target.rglob("*") if path.is_file()}

            error = io.StringIO()
            with redirect_stdout(io.StringIO()), redirect_stderr(error):
                rc = main(["demo", "init", str(target), "--as-of", "2026-06-26"])

            self.assertEqual(rc, 1)
            self.assertIn("Choose a new folder", error.getvalue())
            after = {path.relative_to(target): path.read_bytes() for path in target.rglob("*") if path.is_file()}
            self.assertEqual(after, before)

    def test_demo_init_refuses_existing_directory_and_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp) / "empty-directory"
            directory.mkdir()
            file = Path(tmp) / "existing-file"
            file.write_text("leave me alone", encoding="utf-8")
            missing = directory / "missing"
            for target in (directory, file, missing / ".."):
                with self.subTest(target=target), self.assertRaisesRegex(FileExistsError, "Choose a new folder"):
                    init_demo(target)
            self.assertEqual(list(directory.iterdir()), [])
            self.assertEqual(file.read_text(encoding="utf-8"), "leave me alone")

    def test_demo_init_refuses_package_directory_before_creating_parents(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            package = Path(tmp)
            (package / "pyproject.toml").touch()
            (package / "src" / "bookkeeping").mkdir(parents=True)
            target = package / "new-parent" / "demo"
            with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                init_demo(target)
            self.assertFalse(target.parent.exists())

    def test_demo_init_refuses_dangling_symlink_without_creating_destination(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            destination = Path(tmp) / "missing-directory"
            link = Path(tmp) / "demo-link"
            try:
                link.symlink_to(destination, target_is_directory=True)
            except (NotImplementedError, OSError):
                self.skipTest("Directory symlinks are not available")
            with self.assertRaisesRegex(FileExistsError, "Choose a new folder"):
                init_demo(link)
            self.assertTrue(link.is_symlink())
            self.assertFalse(destination.exists())

    def test_cli_reports_partial_demo_after_seeding_errors(self) -> None:
        failures = (
            ("init_entity", ValueError("Invalid demo configuration")),
            ("import_transactions", OSError("No space left on device")),
        )
        for function, failure in failures:
            with self.subTest(function=function), tempfile.TemporaryDirectory() as tmp:
                target = Path(tmp).resolve() / "northstar-demo"
                stdout = io.StringIO()
                stderr = io.StringIO()
                with mock.patch(f"bookkeeping.demo.{function}", side_effect=failure):
                    with redirect_stdout(stdout), redirect_stderr(stderr):
                        self.assertEqual(main(["demo", "init", str(target), "--as-of", "2026-06-26"]), 1)
                self.assertEqual(stdout.getvalue(), "")
                self.assertIn(str(failure), stderr.getvalue())
                self.assertIn(f"The partial demo folder was left at '{target}'", stderr.getvalue())
                self.assertIn("move the partial folder before retrying", stderr.getvalue())
                self.assertTrue(target.is_dir())
                with self.assertRaises(FileExistsError):
                    init_demo(target, as_of=date(2026, 6, 26))
                target.rename(target.with_name("partial-demo"))
                self.assertGreater(init_demo(target, as_of=date(2026, 6, 26)).posted_entries, 0)

    def test_cli_registers_demo_init(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "new-parent" / "northstar-demo"

            rc = main(["demo", "init", str(target)])

            self.assertEqual(rc, 0)
            self.assertTrue((target / "ledger.sqlite").exists())

    def test_cli_demo_init_as_of_fixes_the_period(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "northstar-demo"

            rc = main(["demo", "init", str(target), "--as-of", "2026-12-04"])

            self.assertEqual(rc, 0)
            entity = json.loads((target / "entity.json").read_text(encoding="utf-8"))
            self.assertEqual(entity["cutover_date"], "2025-01-01")
            third = json.loads((target / "review-queue" / "demo-review-003.json").read_text(encoding="utf-8"))
            self.assertEqual(third["date"], "2026-03-19")

    def test_cli_demo_init_rejects_bad_as_of(self) -> None:
        for value in ("12/04/2026", "0001-01-01"):
            with self.subTest(value=value), tempfile.TemporaryDirectory() as tmp, \
                    self.assertRaises(SystemExit) as raised:
                main(["demo", "init", str(Path(tmp) / "northstar-demo"), "--as-of", value])
            self.assertEqual(raised.exception.code, 2)
            self.assertFalse((Path(tmp) / "northstar-demo").exists())

    def test_cli_demo_init_honors_pinned_date(self) -> None:
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(
            os.environ, {DEMO_AS_OF_ENV: "2026-06-26"}
        ):
            target = Path(tmp) / "northstar-demo"
            out = io.StringIO()
            with redirect_stdout(out):
                rc = main(["demo", "init", str(target)])

            self.assertEqual(rc, 0)
            self.assertIn("Demo period:         2025-01-01 through 2026-06-26", out.getvalue())
            pinned = init_demo(Path(tmp) / "same-day", as_of=date(2026, 6, 26))
            self.assertEqual(demo_store_counts(target), demo_store_counts(Path(tmp) / "same-day"))
            self.assertEqual(pinned.period_end, date(2026, 6, 26))

    def test_cli_demo_init_rejects_bad_pinned_date(self) -> None:
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(
            os.environ, {DEMO_AS_OF_ENV: "next tuesday"}
        ):
            target = Path(tmp) / "northstar-demo"
            err = io.StringIO()
            with redirect_stderr(err):
                rc = main(["demo", "init", str(target)])

            self.assertEqual(rc, 2)
            self.assertIn(DEMO_AS_OF_ENV, err.getvalue())
            self.assertFalse(target.exists())

    def test_demo_refuses_package_repo_path(self) -> None:
        target = ROOT / "demo-would-be-entity"
        self.assertEqual(main(["demo", "init", str(target)]), 1)


if __name__ == "__main__":
    unittest.main()
