"""Work events: typed, countable records of what a books command changed.

A work event says what happened to the books in counts, with references to
the rows behind each count. The engine computes work events from the actual
change to company state: it takes a read-only snapshot before a command, a
second snapshot after it, and compares them. The request text and any model
narrative never contribute to a count.

The engine produces only books facts. Who did the work (``actor``), through
which surface (``via``), in which run (``run``), and when the host committed it
(``occurred_at``) are host facts. A hosting server adds them;
the engine never sets them. See ``docs/work-events.md`` and
``docs/work-event.schema.json``.

Counts, breakdown, accounts and subjects never contain money. The optional
``amounts`` field lists the amount and accounts that the engine recorded for
each suggestion, entry or reconciliation behind the event, as Decimal strings.
It is additive and is not part of the fingerprint.
"""
from __future__ import annotations

import argparse
import contextlib
import dataclasses
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal, InvalidOperation
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import sys
from typing import Any, Callable, Iterable, Iterator, Mapping, Sequence

from .source_ids import source_id_variants

SCHEMA_VERSION = 1

# Every kind in schema version 1, in display order.
KINDS: tuple[str, ...] = (
    "imported",
    "categorized",
    "recorded",
    "corrected",
    "matched_receipt",
    "reconciled",
    "flagged",
    "asked_question",
    "applied_answer",
    "published",
    "taught",
    "reopened",
)

# Kinds that this engine version produces. The other kinds are reserved for
# hosts (questions, answers, publication) or for later engine commands.
ENGINE_KINDS: tuple[str, ...] = (
    "imported",
    "categorized",
    "recorded",
    "corrected",
    "reconciled",
    "flagged",
)

# Required and optional count names per kind.
COUNT_KEYS: dict[str, tuple[tuple[str, ...], tuple[str, ...]]] = {
    "imported": (("transactions", "duplicates_skipped"), ()),
    "categorized": (("suggestions",), ()),
    "recorded": (("entries", "from_suggestions", "direct"), ()),
    "corrected": (("entries", "reversals", "withdrawn"), ()),
    "matched_receipt": (("documents",), ()),
    "reconciled": (("accounts", "clean", "open"), ()),
    "flagged": ((), ("duplicates", "transfer_exceptions", "held_emails")),
    "asked_question": (("questions",), ()),
    "applied_answer": (("answers", "entries"), ()),
    "published": (("months",), ()),
    "taught": (("instructions", "waiting_fixed"), ()),
    "reopened": (("months",), ()),
}

SUBJECT_TYPES = (
    "source", "entry", "suggestion", "evidence", "question",
    "reconciliation", "publication", "email",
)
ACTOR_TYPES = ("person", "agent", "automation", "rule", "import", "email", "system")
VIA_VALUES = (
    "web", "connected_agent", "developer_key", "hosted_automation",
    "routine", "stripe", "bank_sync", "company_email",
)
RUN_KINDS = ("automation_run", "agent_run", "agent_session", "routine_job", "stripe_sync", "web_day")
VISIBILITY_VALUES = ("everyone", "staff")
HOST_FIELDS = ("actor", "via", "run", "command_id", "occurred_at", "visibility", "subjects_key")

MAX_ACCOUNTS = 20
MAX_BREAKDOWN = 5
MAX_AMOUNT_ROWS = 200

# Fields of an ``amounts`` row. Money fields are Decimal strings.
AMOUNT_MONEY_FIELDS = ("amount", "ledger_balance", "source_balance", "discrepancy")
AMOUNT_ROW_FIELDS = ("type", "id", "source_id", "accounts", *AMOUNT_MONEY_FIELDS)
# Fields that are outside the fingerprint, so an existing event keeps its fingerprint.
_UNFINGERPRINTED = frozenset({"fingerprint", "amounts", "amounts_truncated"})
_MONEY = re.compile(r"-?[0-9]+(?:\.[0-9]+)?\Z")

# The ``import-source`` of an opening balance entry (``books statement record-opening``;
# ``statement_opening.IMPORT_SOURCE``). The entry is the account's balance on its first
# day, not a bank transaction, so no work event counts it or its reversal.
_OPENING_IMPORT_SOURCE = "statement-opening"

_OPEN_STATUSES = frozenset({"open", "reopened"})
_CLEAN_RECONCILIATION = frozenset({"clean", "resolved"})
_RECONCILIATION_FIELDS = (
    "account", "as_of", "status", "ledger_balance", "source_balance", "discrepancy",
    "source_integrity_residual", "source_opening_balance", "source_transaction_total",
    "source_snapshot_at", "source_through", "source_evidence_refs", "source_evidence_hashes", "proof_basis",
)


# ---------------------------------------------------------------------------
# Snapshots
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class EntryRow:
    """One ledger entry, reduced to the fields that work events use."""

    id: int
    date: str
    source_id: str
    paired_source_id: str
    meta: Mapping[str, str]
    accounts: tuple[str, ...]
    amounts: tuple[str, ...] = ()


@dataclass(frozen=True)
class Snapshot:
    """Read-only view of the company state that work events compare.

    ``entries`` holds only the entry rows with an ID above ``entries_after``.
    The other parts hold the complete current state. To add a new state source
    (for example statement coverage records), add a field here, read it in
    :func:`take_snapshot`, and add one builder in :func:`work_events`.
    """

    max_entry_id: int = 0
    entry_source_ids: frozenset[str] = frozenset()
    entries: tuple[EntryRow, ...] = ()
    pending: Mapping[str, dict] = field(default_factory=dict)
    queue: Mapping[str, dict] = field(default_factory=dict)
    reconciliations: Mapping[str, dict] = field(default_factory=dict)
    duplicates: Mapping[str, dict] = field(default_factory=dict)
    account_mappings: Mapping[str, Any] = field(default_factory=dict)
    csv_mappings: Mapping[str, Any] = field(default_factory=dict)
    reversed_source_ids: frozenset[str] = frozenset()


EMPTY_SNAPSHOT = Snapshot()


def _read_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, UnicodeError):
        return None


def _connect_read_only(path: Path) -> sqlite3.Connection | None:
    if not path.is_file():
        return None
    conn = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    return conn


def _load_ledger(
    path: Path, entries_after: int | None, strict: bool = False,
) -> tuple[int, frozenset[str], tuple[EntryRow, ...], frozenset[str]]:
    """Read the ledger. A store without the tables is empty. With ``strict`` any other database error (a locked store, a
    disk error) is raised, so that a capture never takes an unreadable ledger for one without entries."""
    conn = _connect_read_only(path)
    if conn is None:
        return 0, frozenset(), (), frozenset()
    try:
        try:
            max_id = int(conn.execute("SELECT COALESCE(MAX(id), 0) FROM entries").fetchone()[0])
            source_ids = frozenset(
                str(row[0]) for row in conn.execute(
                    "SELECT source_id FROM entries WHERE source_id IS NOT NULL AND source_id != ''"
                )
            )
        except sqlite3.DatabaseError as exc:
            if strict and "no such table" not in str(exc):
                raise
            return 0, frozenset(), (), frozenset()
        reversed_ids = _load_reversed_sources(conn)
        if entries_after is None:
            return max_id, source_ids, (), reversed_ids
        return max_id, source_ids, _load_entries(conn, entries_after), reversed_ids
    finally:
        conn.close()


def _load_reversed_sources(conn: sqlite3.Connection) -> frozenset[str]:
    reversed_ids = set()
    for (raw,) in conn.execute(
        """SELECT metadata_json FROM entries WHERE instr(metadata_json, '"reverses"') > 0""",
    ):
        try:
            target = dict(json.loads(raw or "[]")).get("reverses")
            if target:
                reversed_ids.update(source_id_variants(target))
        except (ValueError, TypeError):
            continue
    return frozenset(reversed_ids)


def _read_reversed_sources(path: Path) -> frozenset[str]:
    conn = _connect_read_only(path)
    if conn is None:
        return frozenset()
    try:
        return _load_reversed_sources(conn)
    finally:
        conn.close()


def _load_new_entries(path: Path, entries_after: int) -> tuple[EntryRow, ...]:
    """The entry rows with an ID above ``entries_after``. The cost depends on the new rows only."""
    conn = _connect_read_only(path)
    if conn is None:
        return ()
    try:
        return _load_entries(conn, entries_after)  # An error passes up: no event is ever left out silently.
    finally:
        conn.close()


def _load_entries(conn: sqlite3.Connection, entries_after: int) -> tuple[EntryRow, ...]:
    rows = conn.execute(
        "SELECT id, date, source_id, metadata_json FROM entries WHERE id > ? ORDER BY id",
        (entries_after,),
    ).fetchall()
    posting_accounts: dict[int, list[str]] = {}
    posting_amounts: dict[int, list[str]] = {}
    for posting in conn.execute(
        "SELECT entry_id, account, amount FROM postings WHERE entry_id > ? ORDER BY entry_id, id",
        (entries_after,),
    ):
        posting_accounts.setdefault(int(posting[0]), []).append(str(posting[1]))
        posting_amounts.setdefault(int(posting[0]), []).append(str(posting[2]))
    entries: list[EntryRow] = []
    for row in rows:
        try:
            meta = {str(k): str(v) for k, v in json.loads(row["metadata_json"] or "[]")}
        except (ValueError, TypeError):
            meta = {}
        accounts = tuple(posting_accounts.get(int(row["id"]), ()))
        entries.append(EntryRow(
            id=int(row["id"]),
            date=str(row["date"] or ""),
            source_id=str(row["source_id"] or ""),
            paired_source_id=meta.get("paired-source-id", ""),
            meta=meta,
            accounts=accounts,
            amounts=tuple(posting_amounts.get(int(row["id"]), ())),
        ))
    return tuple(entries)


def _queue_item(raw: Any) -> dict | None:
    if not isinstance(raw, dict) or not raw.get("source_id"):
        return None
    raw_sources = raw.get("source_ids")
    if isinstance(raw_sources, list) and raw_sources:
        sources = tuple(str(value) for value in raw_sources if value)
    else:
        sources = (str(raw["source_id"]),)
    proposal_type = str(raw.get("proposal_type") or "category")
    if proposal_type == "transfer-pair":
        accounts = [str(value) for value in raw.get("transfer_accounts") or [] if value]
    elif isinstance(raw.get("split_postings"), list):
        accounts = [str(posting.get("account")) for posting in raw["split_postings"]
                    if isinstance(posting, dict) and posting.get("account")]
    else:
        accounts = [str(raw.get("confirmed_category") or raw.get("proposed_category") or "")]
    proposed_category = str(raw.get("proposed_category") or "")
    if proposal_type == "split" and len(set(accounts)) == 1:
        # A split proposal with one category is a plain categorization.
        proposed_category = accounts[0]
    return {
        "id": str(raw["source_id"]),
        "amount": str(raw.get("amount") or ""),
        "accounts": [value for value in accounts if value],
        "status": str(raw.get("status") or ""),
        "proposal_type": proposal_type,
        "proposed_category": proposed_category,
        "confirmed_category": str(raw.get("confirmed_category") or ""),
        "date": str(raw.get("date") or "")[:10],
        "sources": sources,
        "signature": json.dumps(
            [raw.get("proposal_type"), raw.get("proposed_category"), raw.get("split_postings"),
             list(sources), raw.get("related_entity")],
            sort_keys=True, default=str,
        ),
    }


def _load_queue(directory: Path) -> dict[str, dict]:
    items: dict[str, dict] = {}
    if not directory.is_dir():
        return items
    # Files first, archives second: a move writes the archive before it removes a file, so an item that leaves its file
    # during this read is found in the archive. An item file is newer than an archive entry of the same name.
    named: dict[str, Any] = {}
    for path in sorted(directory.glob("*.json")):
        raw = _read_json(path)
        if raw is not None or path.exists():
            named[path.name] = raw
    for path in sorted((directory / "archive").glob("*.json")):
        document = _read_json(path)
        entries = document.get("items") if isinstance(document, dict) else None
        for name, raw in (entries.items() if isinstance(entries, dict) else ()):
            named.setdefault(name, raw)
    for _, raw in sorted(named.items()):  # the order of the file names, as for item files alone
        item = _queue_item(raw)
        if item is not None:
            items[item["id"]] = item
    return items


def _load_list(path: Path) -> list[dict]:
    data = _read_json(path)
    return [item for item in data if isinstance(item, dict)] if isinstance(data, list) else []


def _in_window(value: str, window: tuple[str, str] | None) -> bool:
    if window is None:
        return True
    day = str(value or "")[:10]
    return bool(day) and window[0] <= day <= window[1]


def load_reconciliations(path: Path, window: tuple[str, str] | None = None) -> dict[str, dict[str, Any]]:
    """The reconciliation records of a file, reduced to the fields that work events compare, by record ID."""
    records: dict[str, dict[str, Any]] = {}
    for record in _load_list(path):
        record_id = str(record.get("record_id") or f"{record.get('account')}@{record.get('as_of')}")
        if _in_window(str(record.get("as_of") or ""), window):
            records[record_id] = {name: record.get(name) for name in _RECONCILIATION_FIELDS}
    return records


def _duplicate_rows(items: Iterable[Mapping[str, Any]],
                    window: tuple[str, str] | None = None) -> dict[str, dict[str, str]]:
    return {
        str(item.get("source_id")): {
            "status": str(item.get("status") or ""),
            "date": str(item.get("date") or "")[:10],
            "account": str(item.get("account") or ""),
        }
        for item in items
        if item.get("source_id") and _in_window(str(item.get("date") or ""), window)
    }


def take_snapshot(
    entity_path: Path | str,
    *,
    entries_after: int | None = None,
    window: tuple[str, str] | None = None,
    strict: bool = False,
) -> Snapshot:
    """Read the company state without writing or creating any file.

    With ``strict`` a ledger that cannot be read raises (see ``_load_ledger``).

    ``entries_after`` selects the entry rows to load (``None`` loads none).
    ``window`` limits every part to rows dated inside ``(from, to)``; it exists
    for the derived summary of ``books work``.
    """
    root = Path(entity_path)
    if not root.is_dir():
        return EMPTY_SNAPSHOT
    config = _read_json(root / "entity.json")
    config = config if isinstance(config, dict) else {}
    max_id, source_ids, entries, reversed_ids = _load_ledger(root / "ledger.sqlite", entries_after, strict)
    pending = {
        str(txn.get("id")): txn
        for txn in _load_list(root / "staging" / "pending-categorization.json")
        if txn.get("id") and _in_window(str(txn.get("date") or ""), window)
    }
    queue = {
        key: item for key, item in _load_queue(root / "review-queue").items()
        if _in_window(item["date"], window)
    }
    reconciliations = load_reconciliations(root / "reports" / "reconciliation.json", window)
    duplicates = _duplicate_rows(_load_list(root / "staging" / "duplicate-candidates.json"), window)
    if window is not None:
        entries = tuple(entry for entry in entries if _in_window(entry.date, window))
    mappings = config.get("bank_account_mappings")
    csv_mappings = config.get("csv_account_mappings")
    return Snapshot(
        max_entry_id=max_id,
        entry_source_ids=source_ids,
        reversed_source_ids=reversed_ids,
        entries=entries,
        pending=pending,
        queue=queue,
        reconciliations=reconciliations,
        duplicates=duplicates,
        account_mappings=mappings if isinstance(mappings, dict) else {},
        csv_mappings=csv_mappings if isinstance(csv_mappings, dict) else {},
    )


# ---------------------------------------------------------------------------
# Event construction
# ---------------------------------------------------------------------------


def _fingerprint(event: Mapping[str, Any]) -> str:
    body = {key: value for key, value in event.items() if key not in _UNFINGERPRINTED}
    return hashlib.sha256(
        json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def _period(dates: Iterable[str]) -> dict[str, str] | None:
    days = sorted(day[:10] for day in dates if _valid_day(day[:10] if day else ""))
    return {"from": days[0], "to": days[-1]} if days else None


def _valid_day(value: str) -> bool:
    try:
        date.fromisoformat(value)
    except (TypeError, ValueError):
        return False
    return len(value) == 10


def _accounts(values: Iterable[str]) -> list[str]:
    return sorted({value for value in values if value})[:MAX_ACCOUNTS]


def _breakdown(labels: Iterable[str]) -> list[dict[str, Any]]:
    totals: dict[str, int] = {}
    for label in labels:
        if label:
            totals[label] = totals.get(label, 0) + 1
    ordered = sorted(totals.items(), key=lambda pair: (-pair[1], pair[0]))
    return [{"label": label, "count": count} for label, count in ordered[:MAX_BREAKDOWN]]


def _subjects(values: Iterable[dict[str, str]]) -> list[dict[str, str]]:
    unique = {json.dumps(value, sort_keys=True): value for value in values}
    return sorted(unique.values(), key=lambda value: (value["type"], value["id"], value.get("source_id", "")))


def _money(value: Any, *, absolute: bool = False) -> str | None:
    """Return a Decimal string with at least two decimal places, or None when unreadable."""
    try:
        amount = Decimal(str(value).strip())
        if not amount.is_finite():
            return None
        if absolute:
            amount = abs(amount)
        cents = amount.quantize(Decimal("0.01"))
    except (InvalidOperation, ValueError, ArithmeticError):
        return None
    return f"{(cents if cents == amount else amount):f}"


def _accounts_in_order(values: Iterable[str]) -> list[str]:
    seen: dict[str, None] = {}
    for value in values:
        if value:
            seen.setdefault(value, None)
    return list(seen)[:MAX_ACCOUNTS]


def _reconciliation_amount_row(record_id: str, record: Mapping[str, Any]) -> dict[str, Any]:
    """Balances are signed as the reconciliation recorded them."""
    row: dict[str, Any] = {"type": "reconciliation", "id": record_id,
                           "accounts": _accounts_in_order([str(record.get("account") or "")])}
    for name in ("ledger_balance", "source_balance", "discrepancy"):
        text = _money(record.get(name)) if record.get(name) not in (None, "") else None
        if text is not None:
            row[name] = text
    return row


def _is_single_source_entry(entry: EntryRow) -> bool:
    """True for an entry that records one bank or card row: two postings, or a reviewed split.

    An accrual journal or another multi-line entry has no single amount, so its row
    keeps the accounts and leaves out ``amount``.
    """
    if any(key.startswith("accrual") for key in entry.meta):
        return False
    return len(entry.accounts) == 2 or entry.meta.get("review-workflow") == "split"


def _entry_amount_row(entry: EntryRow) -> dict[str, Any]:
    row: dict[str, Any] = {**_entry_subject(entry), "accounts": _accounts_in_order(entry.accounts)}
    if entry.amounts and _is_single_source_entry(entry):
        # The size of the movement is the funding (first) posting, without a sign.
        text = _money(entry.amounts[0], absolute=True)
        if text is not None:
            row["amount"] = text
    return row


def _item_amount_row(item: Mapping[str, Any]) -> dict[str, Any]:
    row: dict[str, Any] = {"type": "suggestion", "id": item["id"], "accounts": _accounts_in_order(item["accounts"])}
    text = _money(item.get("amount"), absolute=True) if item.get("amount") else None
    if text is not None:
        row["amount"] = text
    return row


def _event(kind: str, counts: dict[str, int], *, dates: Iterable[str], accounts: Iterable[str],
           labels: Iterable[str], subjects: Iterable[dict[str, str]], derived: bool,
           amounts: Iterable[dict[str, Any]] | None = None) -> dict[str, Any]:
    event: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "kind": kind,
        "period": _period(dates),
        "accounts": _accounts(accounts),
        "counts": counts,
        "breakdown": _breakdown(labels),
        "subjects": _subjects(subjects),
    }
    if derived:
        event["derived"] = True
    event["fingerprint"] = _fingerprint(event)
    if amounts is not None:
        rows = sorted(amounts, key=lambda row: (row["type"], row["id"], row.get("source_id", "")))
        if rows:
            event["amounts"] = rows[:MAX_AMOUNT_ROWS]
            if len(rows) > MAX_AMOUNT_ROWS:
                event["amounts_truncated"] = True
    return event


def _entry_category(entry: EntryRow) -> str:
    # A split is an entry with more than one category. An entry from the split
    # workflow with one category line (a host can send every plain categorize
    # that way) is labeled with that category.
    if entry.meta.get("review-workflow") == "transfer-pair":
        return "Internal transfer"
    others = sorted(set(entry.accounts[1:]))
    if len(others) == 1:
        return others[0]
    return "Split transaction" if others else ""


def _entry_subject(entry: EntryRow) -> dict[str, str]:
    subject = {"type": "entry", "id": str(entry.id)}
    if entry.source_id:
        subject["source_id"] = entry.source_id
    return subject


def _source_account(snapshot: Snapshot, txn: Mapping[str, Any]) -> str:
    from .ledger.importer import _ledger_account_for_txn

    try:
        return _ledger_account_for_txn(dict(txn), dict(snapshot.account_mappings), dict(snapshot.csv_mappings))
    except (ValueError, TypeError):
        return ""


def work_events(
    before: Snapshot,
    after: Snapshot,
    *,
    derived: bool = False,
    observations: Mapping[str, int] | None = None,
    known: Callable[[str], bool] | None = None,
) -> list[dict[str, Any]]:
    """Return the work events for the change from *before* to *after*.

    The result is deterministic: the same two snapshots always give the same
    events, in the same order, with the same fingerprints. An unchanged state
    gives an empty list.

    ``known`` tells whether a source ID was in the books before the change (a ledger entry or a pending
    transaction). By default it is computed from *before*. The incremental capture passes a function that asks the
    saved index, so that *before* and *after* hold only the rows that the command changed.
    """
    observations = observations or {}

    # Review queue transitions.
    newly: dict[str, list[dict]] = {"confirmed": [], "corrected": [], "withdrawn": []}
    suggested: list[dict] = []
    for item_id, item in sorted(after.queue.items()):
        prior = before.queue.get(item_id)
        status = item["status"]
        if status in newly and (prior is None or prior["status"] != status):
            newly[status].append(item)
        if status in _OPEN_STATUSES and (
            prior is None or prior["status"] not in _OPEN_STATUSES or prior["signature"] != item["signature"]
        ):
            suggested.append(item)
    confirmed_sources = {source for item in newly["confirmed"] for source in item["sources"]}
    corrected_sources = {source for item in newly["corrected"] for source in item["sources"]}

    # New ledger entries, each classified exactly once.
    recorded_suggested: list[EntryRow] = []
    recorded_direct: list[EntryRow] = []
    corrections: list[EntryRow] = []
    reversals: list[EntryRow] = []
    for entry in after.entries:
        if entry.id <= before.max_entry_id or entry.meta.get("import-source") == _OPENING_IMPORT_SOURCE:
            continue
        entry_sources = {entry.source_id, entry.paired_source_id} - {""}
        if "reverses" in entry.meta:
            reversals.append(entry)
        # A replacement after an earlier Undo is a fresh recording. A real
        # correction reverses the live entry in this command, not a prior one.
        elif (("correction-of" in entry.meta
               and source_id_variants(entry.meta["correction-of"]).isdisjoint(before.reversed_source_ids))
              or entry_sources & corrected_sources):
            corrections.append(entry)
        elif entry_sources & confirmed_sources:
            recorded_suggested.append(entry)
        else:
            recorded_direct.append(entry)

    events: list[dict[str, Any]] = []

    # imported: sources that arrived in the books state during this change.
    if known is None:
        known_ids = set(before.entry_source_ids) | set(before.pending)
        known = known_ids.__contains__
    arrived: dict[str, tuple[str, str]] = {}
    for source_id, txn in after.pending.items():
        if not known(source_id):
            arrived[source_id] = (str(txn.get("date") or "")[:10], _source_account(after, txn))
    # Queue corrections post a staged source; ledger corrections (correction-of)
    # post a replacement of an entry that already existed, which is no import.
    arrivals = [entry for entry in recorded_direct + recorded_suggested + corrections
                if "correction-of" not in entry.meta]
    for entry in sorted(arrivals, key=lambda row: row.id):
        for source_id in (entry.source_id, entry.paired_source_id):
            if source_id and not known(source_id):
                arrived[source_id] = (entry.date, entry.accounts[0] if entry.accounts else "")
    if arrived:
        events.append(_event(
            "imported",
            {"transactions": len(arrived), "duplicates_skipped": int(observations.get("duplicates_skipped", 0))},
            dates=(value[0] for value in arrived.values()),
            accounts=(value[1] for value in arrived.values()),
            labels=(value[1] for value in arrived.values()),
            subjects=({"type": "source", "id": source_id} for source_id in arrived),
            derived=derived,
        ))

    # categorized: suggestions that are new or changed and wait for review.
    if suggested:
        events.append(_event(
            "categorized",
            {"suggestions": len(suggested)},
            dates=(item["date"] for item in suggested),
            accounts=(),
            labels=(item["proposed_category"] or item["proposal_type"] for item in suggested),
            subjects=({"type": "suggestion", "id": item["id"]} for item in suggested),
            derived=derived,
            amounts=[_item_amount_row(item) for item in suggested],
        ))

    # recorded: new entries that are not corrections.
    recorded = recorded_suggested + recorded_direct
    if recorded:
        recorded.sort(key=lambda entry: entry.id)
        events.append(_event(
            "recorded",
            {"entries": len(recorded), "from_suggestions": len(recorded_suggested),
             "direct": len(recorded_direct)},
            dates=(entry.date for entry in recorded),
            accounts=(entry.accounts[0] for entry in recorded if entry.accounts),
            labels=(_entry_category(entry) for entry in recorded),
            subjects=(_entry_subject(entry) for entry in recorded),
            derived=derived,
            amounts=[_entry_amount_row(entry) for entry in recorded],
        ))

    # corrected: replacement entries, reversals, and withdrawn suggestions.
    if corrections or reversals or newly["withdrawn"]:
        changed = corrections + reversals
        events.append(_event(
            "corrected",
            {"entries": len(corrections), "reversals": len(reversals), "withdrawn": len(newly["withdrawn"])},
            dates=[entry.date for entry in changed] + [item["date"] for item in newly["withdrawn"]],
            accounts=(entry.accounts[0] for entry in changed if entry.accounts),
            labels=(_entry_category(entry) for entry in corrections),
            subjects=[_entry_subject(entry) for entry in changed]
            + [{"type": "suggestion", "id": item["id"]} for item in newly["withdrawn"]],
            derived=derived,
            amounts=[_entry_amount_row(entry) for entry in changed]
            + [_item_amount_row(item) for item in newly["withdrawn"]],
        ))

    # reconciled: reconciliation records that are new or changed in substance.
    reconciled = [
        (record_id, record) for record_id, record in sorted(after.reconciliations.items())
        if before.reconciliations.get(record_id) != record
    ]
    if reconciled:
        events.append(_event(
            "reconciled",
            {
                "accounts": len({str(record.get("account") or "") for _, record in reconciled}),
                "clean": sum(1 for _, record in reconciled if record.get("status") in _CLEAN_RECONCILIATION),
                "open": sum(1 for _, record in reconciled if record.get("status") not in _CLEAN_RECONCILIATION),
            },
            dates=(str(record.get("as_of") or "") for _, record in reconciled),
            accounts=(str(record.get("account") or "") for _, record in reconciled),
            labels=(str(record.get("account") or "") for _, record in reconciled),
            subjects=({"type": "reconciliation", "id": record_id} for record_id, _ in reconciled),
            derived=derived,
            amounts=[_reconciliation_amount_row(record_id, record) for record_id, record in reconciled],
        ))

    # flagged: new possible duplicates that wait for a decision.
    flagged = [
        (source_id, item) for source_id, item in sorted(after.duplicates.items())
        if item["status"] == "duplicate-candidate"
        and (before.duplicates.get(source_id) or {}).get("status") != "duplicate-candidate"
    ]
    if flagged:
        events.append(_event(
            "flagged",
            {"duplicates": len(flagged)},
            dates=(item["date"] for _, item in flagged),
            accounts=(item["account"] for _, item in flagged),
            labels=(item["account"] for _, item in flagged),
            subjects=({"type": "source", "id": source_id} for source_id, _ in flagged),
            derived=derived,
        ))
    return events


# ---------------------------------------------------------------------------
# Capture around one command
# ---------------------------------------------------------------------------


# One dictionary for each capture that is active, so that a capture inside another capture does not hide facts from it.
_observations: ContextVar[tuple[dict[str, int], ...]] = ContextVar("work_observations", default=())


def observe_import(duplicates_skipped: int) -> None:
    """Record engine import facts that leave no state change (no-op outside a capture)."""
    for current in _observations.get():
        current["duplicates_skipped"] = current.get("duplicates_skipped", 0) + int(duplicates_skipped)


@dataclass
class WorkCapture:
    """Result holder for :func:`capture`; ``events`` is set when the block exits.

    ``path`` says how the events were found: ``incremental`` (from the rows that the command changed),
    ``saved`` (the new state read in full and compared with the saved copy of the old state, after the incremental
    read failed), or ``full`` (two full snapshots).
    """

    entity_path: Path | None
    events: list[dict[str, Any]] = field(default_factory=list)
    path: str = "none"
    complete: bool = True
    reason: str | None = None


@contextmanager
def capture(entity_path: Path | str | None, *, incremental: bool = True) -> Iterator[WorkCapture]:
    """Compute the work events for the command that runs inside the block.

    A host wraps one engine command::

        with work.capture(entity_dir) as receipt:
            code = cli.main(argv)
        result["work"] = receipt.events

    The events are computed also when the command fails, because a failed
    command can still change state (for example a partial import). The host
    decides whether it commits them. With ``entity_path=None`` the result is
    always an empty list.

    By default the capture reads the rows that the command changed, plus the indexed reversal history from before
    the command. It does not need to read the whole ledger.
    It uses the capture of ``bookkeeping.change_capture`` (a saved copy of the small tables in
    ``.change-capture.sqlite``, a log of the rows that the command writes, and file signatures), and it shares the
    run with a change set capture of the same command. If that is not possible (the folder cannot hold the index,
    a file cannot be read) it reads the books in full before and after the command. ``incremental=False`` forces that
    full comparison. Both ways give the same events.
    """
    holder = WorkCapture(Path(entity_path) if entity_path is not None else None)
    if holder.entity_path is None:
        yield holder
        return
    root = holder.entity_path
    run = None
    before: Snapshot | None = None
    # One writer at a time: the capture holds the company write lock from before its first read to after its last one.
    # The lock is re-entrant, so the command inside takes it again, and a change set capture inside or outside shares it.
    lock = contextlib.ExitStack()
    if incremental and root.is_dir():
        from .changeset import company_write_lock
        if not lock.enter_context(company_write_lock(root)):
            incremental = False  # The folder cannot be locked (read only): read in full.
    if incremental and root.is_dir():
        try:
            from . import change_capture
            run = change_capture.start(root)
        except Exception:  # noqa: BLE001 - a part that the strict reader refuses is read in full below
            run = None
    before_error: Exception | None = None
    reversed_ids: frozenset[str] = frozenset()
    try:
        if run is None:
            before = take_snapshot(root, strict=True)
        else:
            reversed_ids = _read_reversed_sources(root / "ledger.sqlite")
    except Exception as exc:  # noqa: BLE001 - the command still runs; the receipt says that it is incomplete
        before_error = exc
    observations: dict[str, int] = {}
    token = _observations.set((*_observations.get(), observations))
    try:
        yield holder
    finally:
        _observations.reset(token)
        try:
            try:
                if before_error is not None:
                    raise before_error
                if run is not None:
                    holder.events, holder.path = _finish_incremental(run, root, observations, reversed_ids)
                else:
                    assert before is not None
                    after = take_snapshot(root, entries_after=before.max_entry_id, strict=True)
                    holder.events = work_events(before, after, observations=observations)
                    holder.path = "full"
            except Exception as exc:  # noqa: BLE001 - any error after the command, in any path
                holder.events, holder.path, holder.complete = [], "failed", False
                holder.reason = "state_unreadable" if isinstance(exc, (OSError, ValueError, sqlite3.Error)) else "finalize_failed"
                raise  # A host also sees the error; the receipt (and ``--work-out``) say that it is incomplete.
        finally:
            try:
                if run is not None:
                    run.close()
            finally:
                lock.close()


def _work_queue(rows: Mapping[str, Any]) -> dict[str, dict]:
    items = {}
    for raw in rows.values():
        item = _queue_item(raw)
        if item is not None:
            items[item["id"]] = item
    return items


def _truthy_id(rows: Mapping[str, Any]) -> dict[str, dict]:
    return {str(key): row for key, row in rows.items() if isinstance(row, dict) and row.get("id")}


def _finish_incremental(
    run: Any, root: Path, observations: Mapping[str, int], reversed_ids: frozenset[str],
) -> tuple[list[dict[str, Any]], str]:
    found: dict[str, list[dict[str, Any]]] = {}

    def probe(state: Any) -> None:
        found["events"] = _events_from_probe(state, root, observations, reversed_ids)

    try:
        run.finish(False, None, None, probe=probe)
    except Exception:  # noqa: BLE001
        if "events" in found:
            return found["events"], "incremental"  # The events do not depend on the part that failed.
        if run.committed:
            raise
        return _events_from_saved(run, root, observations, reversed_ids), "saved"
    return found["events"], "incremental"


def _events_from_probe(
    state: Any, root: Path, observations: Mapping[str, int], reversed_ids: frozenset[str],
) -> list[dict[str, Any]]:
    index, old_side, new_side = state.index, state.before, state.after
    max_id = int(state.position["max_entry_id"])
    entries = _load_new_entries(root / "ledger.sqlite", max_id)
    old_pending, new_pending = _truthy_id(old_side.pending), _truthy_id(new_side.pending)
    candidates = {source for entry in entries for source in (entry.source_id, entry.paired_source_id) if source}
    candidates |= {key for key in new_pending if key not in old_pending}
    in_ledger = index.sources_present(candidates)  # The ledger before the command: the index changes it later.
    memo: dict[str, bool] = {}

    def pending_before(source_id: str) -> bool:
        if source_id in old_pending:
            return True
        if source_id in new_pending:
            return False
        # A row that the command did not touch is the same in the index (which already holds the new rows).
        return bool(index.lookup("pending", [source_id]).get(source_id))

    def known(source_id: str) -> bool:
        if source_id not in memo:
            memo[source_id] = source_id in in_ledger or pending_before(source_id)
        return memo[source_id]

    old_recon, new_recon = state.extras.get("recon", ({}, {}))
    config = _read_json(root / "entity.json") if new_pending else None
    config = config if isinstance(config, dict) else {}
    mappings, csv_mappings = config.get("bank_account_mappings"), config.get("csv_account_mappings")
    before = Snapshot(
        max_entry_id=max_id, pending=old_pending, queue=_work_queue(old_side.queue),
        reconciliations=old_recon, duplicates=_duplicate_rows(old_side.duplicates.values()),
        reversed_source_ids=reversed_ids,
    )
    after = Snapshot(
        entries=entries, pending=new_pending, queue=_work_queue(new_side.queue),
        reconciliations=new_recon, duplicates=_duplicate_rows(new_side.duplicates.values()),
        account_mappings=mappings if isinstance(mappings, dict) else {},
        csv_mappings=csv_mappings if isinstance(csv_mappings, dict) else {},
    )
    return work_events(before, after, observations=observations, known=known)


def _events_from_saved(
    run: Any, root: Path, observations: Mapping[str, int], reversed_ids: frozenset[str],
) -> list[dict[str, Any]]:
    """The incremental read failed: compare the saved copy of the old state with a full read of the new state."""
    index = run.saved_index()
    try:
        saved = Snapshot(
            max_entry_id=int(run.position["max_entry_id"]),
            entry_source_ids=index.all_sources(),
            reversed_source_ids=reversed_ids,
            pending=_truthy_id(index.section("pending")),
            queue=_work_queue(index.section("queue")),
            reconciliations=index.section("recon"),
            duplicates=_duplicate_rows(index.section("duplicates").values()),
        )
    finally:
        index.close()
    # The new entries are read strictly: the lenient snapshot reader would turn a locked ledger into "no entries".
    ledger = root / "ledger.sqlite"
    entries = _load_new_entries(ledger, saved.max_entry_id)
    after = dataclasses.replace(take_snapshot(root, strict=True), entries=entries)
    return work_events(saved, after, observations=observations)


def entity_path_from_args(args: argparse.Namespace) -> Path | None:
    """Return the company directory that a parsed command writes, if any."""
    for name in ("entity", "entity_path"):
        value = getattr(args, name, None)
        if value:
            return Path(value)
    if getattr(args, "command", None) in {"entity", "demo"} and getattr(args, "path", None):
        return Path(args.path)
    return None


def write_document(path: Path, events: Sequence[Mapping[str, Any]], *, complete: bool = True,
                   reason: str | None = None) -> None:
    """Write the machine-readable work document for ``--work-out``.

    An incomplete capture writes ``"complete": false`` and a ``reason``, with no events. A complete document has
    neither field, so it is the same as before.
    """
    document: dict[str, Any] = {"schema_version": SCHEMA_VERSION, "work": list(events)}
    if not complete:
        document.update({"complete": False, "reason": reason or "finalize_failed"})
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(document, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    tmp.replace(path)


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------


def _is_count(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def _is_text(value: Any, maximum: int = 500) -> bool:
    return isinstance(value, str) and 0 < len(value) <= maximum


def validate_event(event: Any, *, engine: bool = False) -> list[str]:
    """Return schema errors for one work event; an empty list means valid.

    This dependency-free validator mirrors ``docs/work-event.schema.json``.
    With ``engine=True`` it also rejects host fields, because the engine must
    never set them.
    """
    errors: list[str] = []
    if not isinstance(event, dict):
        return ["event must be an object"]
    allowed = {"schema_version", "kind", "period", "accounts", "counts", "breakdown",
               "subjects", "fingerprint", "derived", "amounts", "amounts_truncated", *HOST_FIELDS}
    for key in sorted(set(event) - allowed):
        errors.append(f"unknown field: {key}")
    for key in ("schema_version", "kind", "period", "accounts", "counts", "breakdown", "subjects"):
        if key not in event:
            errors.append(f"missing field: {key}")
    if event.get("schema_version") != SCHEMA_VERSION:
        errors.append("schema_version must be 1")
    kind = event.get("kind")
    if kind not in KINDS:
        errors.append(f"unknown kind: {kind!r}")
    period = event.get("period")
    if period is not None:
        if (not isinstance(period, dict) or set(period) != {"from", "to"}
                or not all(_valid_day(str(period.get(k) or "")) for k in ("from", "to"))
                or period["from"] > period["to"]):
            errors.append("period must be null or {from, to} ISO dates with from <= to")
    accounts = event.get("accounts")
    if (not isinstance(accounts, list) or len(accounts) > MAX_ACCOUNTS
            or not all(_is_text(value) for value in accounts) or len(set(accounts or [])) != len(accounts or [])):
        errors.append(f"accounts must be at most {MAX_ACCOUNTS} unique account names")
    counts = event.get("counts")
    if not isinstance(counts, dict):
        errors.append("counts must be an object")
    elif kind in COUNT_KEYS:
        required, optional = COUNT_KEYS[kind]
        for key in required:
            if key not in counts:
                errors.append(f"counts.{key} is required for {kind}")
        for key, value in counts.items():
            if key not in required and key not in optional:
                errors.append(f"counts.{key} is not a {kind} count")
            elif not _is_count(value):
                errors.append(f"counts.{key} must be a non-negative integer")
        if not required and not counts:
            errors.append(f"counts must name at least one {kind} count")
    breakdown = event.get("breakdown")
    if (not isinstance(breakdown, list) or len(breakdown) > MAX_BREAKDOWN or not all(
            isinstance(row, dict) and set(row) == {"label", "count"}
            and _is_text(row.get("label")) and _is_count(row.get("count")) for row in breakdown)):
        errors.append(f"breakdown must be at most {MAX_BREAKDOWN} {{label, count}} rows")
    subjects = event.get("subjects")
    if not isinstance(subjects, list) or not all(
            isinstance(row, dict) and row.get("type") in SUBJECT_TYPES and _is_text(row.get("id"), 1000)
            and set(row) <= {"type", "id", "source_id"}
            and ("source_id" not in row or _is_text(row["source_id"], 1000))
            for row in subjects):
        errors.append("subjects must be {type, id, source_id?} references")
    errors.extend(_validate_amounts(event))
    fingerprint = event.get("fingerprint")
    if fingerprint is not None and not (isinstance(fingerprint, str) and len(fingerprint) == 64
                                        and all(c in "0123456789abcdef" for c in fingerprint)):
        errors.append("fingerprint must be a SHA-256 hex digest")
    if "derived" in event and event["derived"] is not True:
        errors.append("derived must be true when present")
    if engine:
        for key in HOST_FIELDS:
            if key in event:
                errors.append(f"{key} is a host field; the engine must not set it")
        if fingerprint is None:
            errors.append("engine events must carry a fingerprint")
        elif fingerprint != _fingerprint(event):
            errors.append("fingerprint does not match the event content")
    errors.extend(_validate_host_fields(event))
    return errors


def _validate_amounts(event: Mapping[str, Any]) -> list[str]:
    errors: list[str] = []
    rows = event.get("amounts")
    if "amounts" in event:
        if not isinstance(rows, list) or not 1 <= len(rows) <= MAX_AMOUNT_ROWS:
            return [f"amounts must be 1 to {MAX_AMOUNT_ROWS} rows"]
        for row in rows:
            ok = (
                isinstance(row, dict) and set(row) <= set(AMOUNT_ROW_FIELDS)
                and row.get("type") in SUBJECT_TYPES and _is_text(row.get("id"), 1000)
                and ("source_id" not in row or _is_text(row["source_id"], 1000))
                and isinstance(row.get("accounts"), list) and len(row["accounts"]) <= MAX_ACCOUNTS
                and all(_is_text(value) for value in row["accounts"])
                and all(isinstance(row[name], str) and _MONEY.fullmatch(row[name])
                        for name in AMOUNT_MONEY_FIELDS if name in row)
            )
            if not ok:
                errors.append("amounts rows must be {type, id, source_id?, accounts, amount?} with Decimal strings")
                break
    if "amounts_truncated" in event and (event["amounts_truncated"] is not True or "amounts" not in event):
        errors.append("amounts_truncated must be true and needs amounts")
    return errors


def _validate_host_fields(event: Mapping[str, Any]) -> list[str]:
    errors: list[str] = []
    actor = event.get("actor")
    if "actor" in event and not (isinstance(actor, dict) and set(actor) == {"type", "name"}
                                 and actor.get("type") in ACTOR_TYPES and _is_text(actor.get("name"), 200)):
        errors.append("actor must be {type, name}")
    if "via" in event and event["via"] not in VIA_VALUES:
        errors.append("via is not a known surface")
    run = event.get("run")
    if "run" in event and run is not None and not (
            isinstance(run, dict) and set(run) == {"kind", "id"} and run.get("kind") in RUN_KINDS
            and _is_text(run.get("id"), 200)):
        errors.append("run must be null or {kind, id}")
    if "command_id" in event and event["command_id"] is not None and not _is_text(event["command_id"], 200):
        errors.append("command_id must be null or a string")
    if "occurred_at" in event and not (_is_text(event["occurred_at"], 40) and event["occurred_at"].endswith("Z")):
        errors.append("occurred_at must be an ISO UTC timestamp")
    if "visibility" in event and event["visibility"] not in VISIBILITY_VALUES:
        errors.append("visibility must be everyone or staff")
    if "subjects_key" in event and not _is_text(event["subjects_key"], 500):
        errors.append("subjects_key must be a string")
    return errors


# ---------------------------------------------------------------------------
# Summary and the ``books work`` command
# ---------------------------------------------------------------------------


def summarize(events: Iterable[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """Merge events into one line per kind: counts add, money never appears."""
    merged: dict[str, dict[str, Any]] = {}
    for event in events:
        kind = str(event.get("kind"))
        line = merged.setdefault(kind, {"kind": kind, "counts": {}, "labels": {}, "accounts": set(), "dates": []})
        for key, value in (event.get("counts") or {}).items():
            line["counts"][key] = line["counts"].get(key, 0) + int(value)
        for row in event.get("breakdown") or []:
            line["labels"][row["label"]] = line["labels"].get(row["label"], 0) + int(row["count"])
        line["accounts"].update(event.get("accounts") or [])
        period = event.get("period")
        if period:
            line["dates"].extend([period["from"], period["to"]])
    lines = []
    for kind in [k for k in KINDS if k in merged] + sorted(set(merged) - set(KINDS)):
        line = merged[kind]
        ordered = sorted(line["labels"].items(), key=lambda pair: (-pair[1], pair[0]))[:MAX_BREAKDOWN]
        summary = {
            "kind": kind,
            "counts": dict(sorted(line["counts"].items())),
            "breakdown": [{"label": label, "count": count} for label, count in ordered],
            "accounts": sorted(line["accounts"])[:MAX_ACCOUNTS],
            "period": _period(line["dates"]),
        }
        summary["text"] = describe(summary)
        lines.append(summary)
    return lines


def _plural(count: int, singular: str, plural: str | None = None) -> str:
    return f"{count} {singular if count == 1 else (plural or singular + 's')}"


def describe(line: Mapping[str, Any]) -> str:
    """Return one plain sentence for a summary line (local text output only)."""
    kind = line["kind"]
    counts = line.get("counts") or {}
    period = line.get("period") or {}
    if kind == "imported":
        text = f"Imported {_plural(counts.get('transactions', 0), 'transaction')}."
        if counts.get("duplicates_skipped"):
            text += f" Skipped {_plural(counts['duplicates_skipped'], 'duplicate')}."
        return text
    if kind == "categorized":
        return f"Suggested categories for {_plural(counts.get('suggestions', 0), 'transaction')}."
    if kind == "recorded":
        text = f"Recorded {_plural(counts.get('entries', 0), 'entry', 'entries')}."
        if counts.get("from_suggestions"):
            text += f" {counts['from_suggestions']} came from approved suggestions."
        return text
    if kind == "corrected":
        parts = []
        if counts.get("entries"):
            parts.append(f"corrected {_plural(counts['entries'], 'entry', 'entries')}")
        if counts.get("reversals"):
            parts.append(f"reversed {_plural(counts['reversals'], 'entry', 'entries')}")
        if counts.get("withdrawn"):
            parts.append(f"withdrew {_plural(counts['withdrawn'], 'suggestion')}")
        text = "; ".join(parts) or "made no corrections"
        return text[0].upper() + text[1:] + "."
    if kind == "reconciled":
        text = f"Reconciled {_plural(counts.get('accounts', 0), 'account')}"
        if period.get("to"):
            text += f" through {period['to']}"
        text += "."
        if counts.get("open"):
            text += f" {_plural(counts['open'], 'reconciliation')} still {'needs' if counts['open'] == 1 else 'need'} review."
        return text
    if kind == "flagged":
        parts = [
            _plural(value, label)
            for key, label in (("duplicates", "possible duplicate"), ("transfer_exceptions", "transfer exception"),
                               ("held_emails", "held email"))
            if (value := counts.get(key))
        ]
        return "Flagged " + (", ".join(parts) or "nothing") + " for review."
    return f"{kind.replace('_', ' ').capitalize()}: " + ", ".join(f"{k} {v}" for k, v in sorted(counts.items())) + "."


def add_parser(subparsers: Any) -> None:
    parser = subparsers.add_parser(
        "work",
        help="Summarize the books work in a period (counts only; derived from the current books)",
    )
    parser.add_argument("--entity", required=True, help="Path to entity directory")
    parser.add_argument("--from", dest="from_date", default=None, help="First books date (YYYY-MM-DD)")
    parser.add_argument("--to", dest="to_date", default=None, help="Last books date (YYYY-MM-DD)")
    parser.add_argument("--format", choices=["text", "json"], default="text", dest="fmt")


def derived_events(entity_path: Path | str, from_date: str | None = None,
                   to_date: str | None = None) -> list[dict[str, Any]]:
    """Return derived events for the books dated inside the window.

    The engine does not keep a per-command work history. This view compares the
    current books with empty books, limited to rows dated inside the window,
    so its period is the books date, not the time of the work. Each event has
    ``derived: true``. Derived events carry no ``amounts``, so the output of
    ``books work`` does not change; only the events of a captured command do.
    """
    window = None
    if from_date or to_date:
        window = (from_date or "0001-01-01", to_date or "9999-12-31")
    after = take_snapshot(entity_path, entries_after=0, window=window)
    events = work_events(EMPTY_SNAPSHOT, after, derived=True)
    return [{key: value for key, value in event.items() if key not in ("amounts", "amounts_truncated")}
            for event in events]


def run(args: argparse.Namespace) -> int:
    for value in (args.from_date, args.to_date):
        if value is not None and not _valid_day(value):
            print("Error: dates must use YYYY-MM-DD.", file=sys.stderr)
            return 1
    if args.from_date and args.to_date and args.from_date > args.to_date:
        print("Error: --from must not be after --to.", file=sys.stderr)
        return 1
    if not (Path(args.entity) / "entity.json").is_file():
        print(f"Error: No entity.json found at '{args.entity}'.", file=sys.stderr)
        return 1
    events = derived_events(args.entity, args.from_date, args.to_date)
    lines = summarize(events)
    if args.fmt == "json":
        print(json.dumps({
            "schema_version": SCHEMA_VERSION,
            "derived": True,
            "period": {"from": args.from_date, "to": args.to_date},
            "summary": lines,
            "work": events,
        }, indent=2, sort_keys=True))
        return 0
    if not lines:
        print("No books work found for this period.")
        return 0
    for line in lines:
        print(line["text"])
    return 0
