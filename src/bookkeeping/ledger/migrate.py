from __future__ import annotations

"""Migration helpers for loading Beancount ledgers into the SQLite store."""

import argparse
import hashlib
import json
import os
import sqlite3
import sys
from contextlib import closing
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from ..brand import product_name
from ..currency import DEFAULT_CURRENCY, company_currency
from ..entity import load_entity
from ..source_ids import source_id_variants
from .model import ValidationError
from .store import LedgerStore, StoreCounts, default_store_path, replace_store_atomically
from .validator import parse_ledger, unreadable_lines, validate


@dataclass
class MigrationResult:
    success: bool
    store_path: Path
    dry_run: bool = False
    ledger_sha256: str = ""
    counts: StoreCounts = field(default_factory=StoreCounts)
    validation_errors: list[Any] = field(default_factory=list)
    error_message: str = ""
    skipped: bool = False
    store_exists: bool = False
    dropped_posted_sources: int = 0

    def __bool__(self) -> bool:
        return self.success


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _unreadable_store_message(dest: Path, error: sqlite3.DatabaseError) -> str:
    return (
        f"Existing store could not be read: {dest}. ({error}) Nothing was replaced. "
        "If access was interrupted, restore it and retry. If the store is damaged, stop any other process using "
        "the books, move the damaged store to a backup location with any SQLite sidecar files, then rerun "
        "migration. Records that exist only in the old store cannot be recovered from the Beancount file."
    )


def _other_currency_errors(parsed: dict[str, Any], currency: str) -> list[ValidationError]:
    """One error per account, entry or balance line that is not in the company currency.

    The ledger writer refuses such postings; the migration writes rows directly,
    so it must refuse them too, or reports would add two currencies together.
    """
    errors: list[ValidationError] = []
    for opened in parsed["opens"]:
        others = [code for code in opened.currencies if code != currency]
        if others:
            errors.append(ValidationError(0, f"Account '{opened.account}' is opened in {', '.join(others)}."))
    for entry in parsed["entries"]:
        others = sorted({p.currency for p in entry.postings if p.currency != currency})
        if others:
            errors.append(ValidationError(
                0, f"Transaction '{entry.narration}' on {entry.date} has amounts in {', '.join(others)}."))
    for balance in parsed["balances"]:
        if balance.currency != currency:
            errors.append(ValidationError(
                0, f"Balance line for '{balance.account}' on {balance.date} is in {balance.currency}."))
    return errors


def migrate_beancount_to_store(
    entity_path: Path | str,
    *,
    store_path: Path | str | None = None,
    dry_run: bool = False,
    force: bool = False,
) -> MigrationResult:
    """Load ``books.beancount`` into a canonical SQLite store.

    The source ledger is never modified.  Non-dry runs build a temporary store
    first, then atomically replace the destination.
    """
    entity_path = Path(entity_path)
    dest = Path(store_path) if store_path is not None else default_store_path(entity_path)
    books_path = entity_path / "books.beancount"
    if not books_path.exists():
        return MigrationResult(
            success=False,
            store_path=dest,
            dry_run=dry_run,
            error_message=f"Ledger file not found: {books_path}",
        )

    ledger_text = books_path.read_text(encoding="utf-8").removeprefix("\ufeff")
    unread = unreadable_lines(ledger_text)
    if unread:
        return MigrationResult(
            success=False,
            store_path=dest,
            dry_run=dry_run,
            validation_errors=unread,
            error_message=(
                f"Nothing was imported: {len(unread)} line(s) in {books_path.name} are in a form "
                f"{product_name()} cannot read. Fix or remove them, then run this again."
            ),
        )
    errors = validate(ledger_text) if ledger_text.strip() else []
    if errors:
        return MigrationResult(
            success=False,
            store_path=dest,
            dry_run=dry_run,
            validation_errors=errors,
            error_message=f"Ledger validation failed with {len(errors)} error(s).",
        )

    ledger_sha = _sha256_text(ledger_text)
    store_exists = dest.exists()
    if store_exists and not force and not dry_run:
        existing = LedgerStore(dest)
        try:
            if existing.get_meta("source_ledger_sha256") == ledger_sha:
                return MigrationResult(
                    success=True,
                    store_path=dest,
                    dry_run=dry_run,
                    ledger_sha256=ledger_sha,
                    counts=existing.counts(),
                    skipped=True,
                )
            return MigrationResult(
                success=False,
                store_path=dest,
                dry_run=dry_run,
                ledger_sha256=ledger_sha,
                error_message=f"Store already exists: {dest}. Re-run with --force to replace it.",
            )
        except sqlite3.DatabaseError as exc:
            return MigrationResult(
                success=False,
                store_path=dest,
                ledger_sha256=ledger_sha,
                error_message=_unreadable_store_message(dest, exc),
            )
        except Exception as exc:
            return MigrationResult(
                success=False,
                store_path=dest,
                dry_run=dry_run,
                ledger_sha256=ledger_sha,
                error_message=(
                    f"Existing store could not be inspected: {dest}. "
                    f"Nothing was replaced. ({exc})"
                ),
            )

    try:
        parsed = parse_ledger(ledger_text, apply_pushtags=True) if ledger_text.strip() else {
            "opens": [],
            "entries": [],
            "balances": [],
            "title": "Books",
        }
    except ValueError as exc:
        return MigrationResult(
            success=False,
            store_path=dest,
            dry_run=dry_run,
            ledger_sha256=ledger_sha,
            error_message=f"Nothing was imported: {exc}",
        )
    config: Any = {}
    currency = DEFAULT_CURRENCY
    config_path = entity_path / "entity.json"
    if config_path.exists():
        try:
            config = json.loads(config_path.read_text(encoding="utf-8"))
            currency = company_currency(config)
        except ValueError as exc:
            return MigrationResult(
                success=False,
                store_path=dest,
                dry_run=dry_run,
                ledger_sha256=ledger_sha,
                error_message=f"Nothing was imported: the company currency could not be read. {exc}",
            )
    other = _other_currency_errors(parsed, currency)
    if other:
        return MigrationResult(
            success=False,
            store_path=dest,
            dry_run=dry_run,
            ledger_sha256=ledger_sha,
            validation_errors=other,
            error_message=(
                f"Nothing was imported: this company keeps its books in {currency}, and {product_name()} does not "
                f"convert currencies. {len(other)} line(s) use another currency. For books in another "
                "currency, run books entity set-currency on this new company first."
            ),
        )
    counts = StoreCounts(
        accounts=len(parsed["opens"]),
        entries=len(parsed["entries"]),
        postings=sum(len(entry.postings) for entry in parsed["entries"]),
        balances=len(parsed["balances"]),
        audit_events=2,
    )
    if dry_run:
        current = False
        if store_exists and not force:
            try:
                current = LedgerStore(dest).get_meta("source_ledger_sha256") == ledger_sha
            except Exception:
                current = False
        return MigrationResult(
            skipped=current,
            success=True,
            store_path=dest,
            dry_run=True,
            ledger_sha256=ledger_sha,
            counts=counts,
            store_exists=store_exists,
        )

    sources = []
    original_primary_ids: set[str] = set()
    try:
        if dest.exists():
            with closing(sqlite3.connect(dest.resolve().as_uri() + "?mode=ro", uri=True)) as old:
                old.execute("BEGIN")
                if old.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='source_transactions'").fetchone():
                    sources = old.execute(
                        "SELECT id, payload_json, status, imported_at FROM source_transactions"
                    ).fetchall()
                    original_primary_ids = {
                        spelling for (source_id,) in old.execute(
                            "SELECT source_id FROM entries WHERE source_id IS NOT NULL AND source_id != ''"
                        ) for spelling in source_id_variants(source_id)
                    }
    except sqlite3.DatabaseError as exc:
        return MigrationResult(
            success=False,
            store_path=dest,
            ledger_sha256=ledger_sha,
            error_message=_unreadable_store_message(dest, exc),
        )

    entry_ids = {spelling for entry in parsed["entries"] if entry.source_id
                 for spelling in source_id_variants(entry.source_id)}
    paired_ids = {spelling for entry in parsed["entries"] for key, value in entry.meta
                  if key == "paired-source-id" and value for spelling in source_id_variants(value)}

    def keep_source(source_id: str, status: str) -> bool:
        if status != "posted":
            return True
        spellings = source_id_variants(source_id)
        represented_by_pair = spellings.isdisjoint(original_primary_ids) and not spellings.isdisjoint(paired_ids)
        return represented_by_pair or not spellings.isdisjoint(entry_ids)

    retained_sources = [row for row in sources if keep_source(row[0], row[2])]
    tmp = dest.with_suffix(dest.suffix + ".tmp")
    if tmp.exists():
        tmp.unlink()
    store = LedgerStore(tmp)
    try:
        store.initialize()
        with store.transaction() as conn:
            conn.executemany(
                "INSERT INTO source_transactions (id, payload_json, status, imported_at) VALUES (?, ?, ?, ?)",
                retained_sources,
            )
            if isinstance(config, dict) and config.get("currency"):
                # Keep the company currency that entity.json records; the new store replaces the old meta.
                # Set it before any row: an open line with no currency takes the book currency.
                store.set_meta("currency", currency, conn)
                store.set_meta("currency_source", str(config.get("currency_source") or "set"), conn)
            store.insert_opens(parsed["opens"], conn)
            store.insert_entries(parsed["entries"], conn)
            store.insert_balances(parsed["balances"], conn)
            store.set_meta("source_ledger_sha256", ledger_sha, conn)
            store.set_meta("title", str(parsed.get("title") or "Books"), conn)
            store.append_audit_event(
                "migration",
                {
                    "source": "books.beancount",
                    "ledger_sha256": ledger_sha,
                    "entries": len(parsed["entries"]),
                    "postings": counts.postings,
                },
                conn,
            )
            store.append_audit_event(
                "ledger-store-sealed",
                {
                    "session_id": "migration",
                    "entries": len(parsed["entries"]),
                    "source_ids": [entry.source_id or "" for entry in parsed["entries"]],
                    "store_sha256": store.content_digest(conn),
                },
                conn,
            )
        replace_store_atomically(tmp, dest)
    except Exception as exc:
        if tmp.exists():
            tmp.unlink()
        return MigrationResult(
            success=False,
            store_path=dest,
            dry_run=dry_run,
            ledger_sha256=ledger_sha,
            error_message=str(exc),
        )

    final_store = LedgerStore(dest)
    return MigrationResult(
        success=True,
        store_path=dest,
        dry_run=False,
        ledger_sha256=ledger_sha,
        counts=final_store.counts(),
        dropped_posted_sources=len(sources) - len(retained_sources),
    )


def add_parser(subparsers: Any) -> None:
    ledger_parser = subparsers.add_parser("ledger", help="Manage the canonical ledger store")
    ledger_sub = ledger_parser.add_subparsers(dest="ledger_command", required=True)

    migrate = ledger_sub.add_parser("migrate", help="Load books.beancount into ledger.sqlite")
    migrate.add_argument("--entity", required=True, type=Path)
    migrate.add_argument("--store", type=Path, default=None)
    migrate.add_argument("--dry-run", action="store_true")
    migrate.add_argument("--force", action="store_true")

    marked = ledger_sub.add_parser(
        "mark-migrated",
        help="Record that the books in this store came from another store (the bank connection proof trusts "
             "only rows that arrive after this point)")
    marked.add_argument("--entity", required=True, type=Path)

    snapshot = ledger_sub.add_parser("snapshot", help="Render a Beancount snapshot from ledger.sqlite")
    snapshot.add_argument("--entity", required=True, type=Path)
    snapshot.add_argument("--store", type=Path, default=None)
    snapshot.add_argument("--output", required=True, type=Path)
    from . import corrections, reclassify
    corrections.add_parser(ledger_sub)
    reclassify.add_parser(ledger_sub)


def run(args: argparse.Namespace) -> int:
    if args.ledger_command in {"reverse", "correct", "reclassify-bank", "split-equity"}:
        from . import corrections
        return corrections.run(args)
    if args.ledger_command == "reclassify":
        from . import reclassify
        return reclassify.run(args)
    if args.ledger_command == "migrate":
        entity = load_entity(args.entity)
        result = migrate_beancount_to_store(
            entity.path,
            store_path=args.store,
            dry_run=args.dry_run,
            force=args.force,
        )
        if not result:
            print(result.error_message)
            for error in result.validation_errors[:10]:
                print(f"  {error.message if getattr(error, 'line', None) == 0 else error}")
            if len(result.validation_errors) > 10:
                print(f"  ... and {len(result.validation_errors) - 10} more")
            return 1
        action = "Checked" if result.dry_run else "Migrated"
        if result.skipped and not result.dry_run:
            action = "Already current"
        print(f"{action}: {result.store_path}")
        print(f"  accounts: {result.counts.accounts}")
        print(f"  entries:  {result.counts.entries}")
        print(f"  postings: {result.counts.postings}")
        print(f"  balances: {result.counts.balances}")
        if result.dry_run and result.skipped:
            print("  note: these books already hold this file. A real run changes nothing.")
        elif result.dry_run and result.store_exists and not args.force:
            print("  note: books already exist here. A real run needs --force and a readable existing store.")
        if result.dropped_posted_sources:
            print(f"  warning: Dropped {result.dropped_posted_sources} posted source row(s) with no entry in the rebuild.")
        return 0

    if args.ledger_command == "mark-migrated":
        return _run_mark_migrated(args)

    if args.ledger_command == "snapshot":
        from .projections import render_store_ledger

        try:
            entity = load_entity(args.entity)
            store_path = args.store or default_store_path(entity.path)
            text = render_store_ledger(store_path)
            args.output.parent.mkdir(parents=True, exist_ok=True)
            tmp_output = args.output.with_name(args.output.name + ".tmp")
            with tmp_output.open("w", encoding="utf-8") as handle:
                handle.write(text)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(tmp_output, args.output)
        except Exception as exc:
            print(f"Could not write snapshot: {exc}", file=sys.stderr)
            return 1
        print(f"Snapshot written: {args.output}")
        return 0

    print(f"Unknown ledger command: {args.ledger_command}")
    return 2


def mark_store_migrated(entity_path: Path | str) -> int:
    """Append a ``store-migrated`` audit event and return its ``max_entry_id``, the newest entry now in the store.

    A host runs this once on every store that it filled from another store (a restored snapshot or bundle). Nothing
    in a snapshot proves where its rows came from, so the proof from the bank connection (``books balance prove``)
    trusts a row only when it arrived after the newest boundary. The event changes no ledger table and needs no seal.
    """
    from .importer import _entity_write_lock
    from ..source_ids import MIGRATED_EVENT

    path = default_store_path(Path(entity_path))
    if not path.is_file():
        raise ValueError(f"No ledger store at {path}.")
    store = LedgerStore(path)
    with _entity_write_lock(Path(entity_path)):
        with store.transaction(immediate=True) as conn:
            newest = int(conn.execute("SELECT COALESCE(MAX(id), 0) FROM entries").fetchone()[0])
            store.append_audit_event(MIGRATED_EVENT, {"max_entry_id": newest}, conn)
    return newest


def _run_mark_migrated(args: argparse.Namespace) -> int:
    try:
        entity = load_entity(args.entity)
        newest = mark_store_migrated(entity.path)
    except Exception as exc:
        print(f"Could not record the migration: {exc}", file=sys.stderr)
        return 1
    print(f"Recorded: entries up to ID {newest} came from another store; none counts as delivered by the bank connection.")
    return 0
