"""Record a bank or card account's opening balance from its first saved statement.

A company whose books start at a statement has no history before it, so the
account's balance on the first statement day is the statement's printed
opening balance. Without an entry for it, every later balance of the account
is off by that amount. This module writes one entry for it, dated on the
first statement day:

    Assets:Bank:Checking        7907.82
    Equity:Opening-Balances    -7907.82

The entry is the account's opening balance, so it is part of the beginning
balances of a cash flow statement that starts on that day, and a statement
tie-out leaves it out of the period movement.

The amount is the statement's printed opening balance (``opening-source:
printed``) or, when the file has none (most CSV exports), an amount a person
enters (``opening-source: person``) or a balance calculated from the closing
amount they supplied (``opening-source: person_closing_balance``). A typed amount is
refused when the statement has a printed opening.

The entry is recorded only when it is the account's opening:

* a statement has an eligible opening day, in the company currency, or a
  person names the account and the day;
* no statement for the account starts earlier;
* nothing in the books for the account is dated before that day;
* the account has no opening entry yet, from this module or from another source (QuickBooks or accrual
  opening); the check is per account, so another account's opening is not a conflict.

Anything else returns ``not_eligible`` with the reason, and writes nothing.

An ``already_recorded`` answer, and a ``not_eligible`` answer with the reason ``opening_exists``,
``replace_not_earlier`` or ``opening_exists_other_source``, carry ``recorded_opening``: the facts of the
committed opening entry (see :func:`recorded_opening`). The fields of the candidate statement or typed
amount are kept apart in ``candidate_date``, ``candidate_amount``, ``candidate_source`` and (for a printed
opening) ``printed_amount``. A host shows ``recorded_opening`` directly and never mixes in the candidate.
"""
from __future__ import annotations

import hashlib
import json
import stat
from dataclasses import dataclass, replace as dataclass_replace
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Any, Mapping

from . import provenance

JsonObject = dict[str, Any]

IMPORT_SOURCE = "statement-opening"
OPENING_EQUITY = "Equity:Opening-Balances"
SESSION = "statement-opening"


_ENTERED_BY = {"person": "a person", "agent": "an agent", "system": "the system", "unknown": "an unknown caller"}


class StatementOpeningError(ValueError):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code

    def as_dict(self) -> JsonObject:
        return {"code": self.code, "message": str(self)}


def _not_eligible(statement_id: str, account: str | None, reason: str, message: str, **detail: Any) -> JsonObject:
    return {"status": "not_eligible", "statement_id": statement_id, "account": account,
            "reason": reason, "message": message, **detail}


def _find_record(entity_path: Path, statement_id: str, *, from_closing: bool) -> JsonObject:
    from . import coverage

    for doc in coverage.load_statement_documents(entity_path):
        if doc.get("statement_id") == statement_id:
            return doc
    if any(doc.get("statement_id") == statement_id
           for doc in coverage.load_statement_documents(entity_path, include_replaced=True)):
        raise StatementOpeningError("statement_replaced",
                                    f"Statement {statement_id} was replaced by another statement for the same period.")
    # Pending imports are not coverage. Use only a row-dated closing calculation
    # or a printed, dated opening corroborated by the running balance.
    from .statement_import import load_statement_records
    for doc in load_statement_records(entity_path):
        if (doc.get("statement_id") == statement_id and doc.get("period_confirmed") is False
                and not doc.get("replaced_by") and doc.get("status") != "needs_review"
                and doc.get("format") == "csv"
                and ((from_closing and doc.get("period_source") == "transactions" and doc.get("first_transaction_date"))
                     or doc.get("balance_source") == "file_summary_and_running_balance")):
            return doc
    raise StatementOpeningError("statement_not_found",
                                f"No saved statement with a confirmed period has the ID {statement_id}.")


def _metadata(raw: Any) -> dict[str, str]:
    try:
        decoded = json.loads(raw or "[]")
    except (TypeError, ValueError):
        return {}
    if isinstance(decoded, dict):
        return {str(k): str(v) for k, v in decoded.items()}
    return {str(pair[0]): str(pair[1]) for pair in decoded
            if isinstance(pair, (list, tuple)) and len(pair) == 2}


def live_openings(conn: Any, account: str | None = None) -> list[JsonObject]:
    """Opening entries this module wrote that are still in force, oldest first.

    An opening that a later entry reverses (``reverses`` metadata) is not in force, and the reversal is
    not an opening. ``account`` limits the list to one account.
    """
    rows = conn.execute(
        "SELECT e.id, e.source_id, e.date, e.narration, e.metadata_json, p.account, p.amount FROM entries e "
        "JOIN postings p ON p.entry_id = e.id WHERE e.metadata_json LIKE ? OR e.metadata_json LIKE ? "
        "ORDER BY e.date, e.id", (f"%{IMPORT_SOURCE}%", "%reverses%")).fetchall()
    reversed_ids = set()
    found = []
    for entry_id, source_id, day, narration, raw, posted_account, posted in rows:
        meta = _metadata(raw)
        if "reverses" in meta:
            reversed_ids.add(meta["reverses"])
            continue
        if meta.get("import-source") != IMPORT_SOURCE or posted_account == OPENING_EQUITY:
            continue
        if account is not None and posted_account != account:
            continue
        found.append({"entry_id": entry_id, "source_id": source_id, "date": day, "account": posted_account, "narration": narration,
                      "statement_id": meta.get("statement-id"),
                      "opening_source": meta.get("opening-source", "printed"),
                      "amount": format(Decimal(str(posted)).quantize(Decimal("0.01")), "f")})
    return [item for item in found if item["source_id"] not in reversed_ids]


def opening_dates(entity_path: Path | str) -> dict[str, date]:
    """The day of each account's opening entry in force (read-only; empty without a ledger)."""
    from .ledger.store import LedgerStore, default_store_path

    path = default_store_path(Path(entity_path))
    if not path.is_file():
        return {}
    with LedgerStore(path).connection() as conn:
        found = {item["account"]: date.fromisoformat(item["date"]) for item in reversed(live_openings(conn))}
    # An account owned by a recorded QuickBooks history starts on the first history day: the opening
    # balance already includes every earlier row.
    from .quickbooks_history import history_start_dates
    for account, day in history_start_dates(entity_path).items():
        found.setdefault(account, day)
    return found


def before_opening_refusal(entity_path: Path | str, account: str, days: list[str],
                           openings: dict[str, date] | None = None, **detail: Any) -> JsonObject | None:
    """The refusal for rows dated before the account's opening balance, or ``None`` when every row is on or after it."""
    opening = (opening_dates(entity_path) if openings is None else openings).get(account)
    if opening is None:
        return None
    early = sorted(day for day in days if day < opening.isoformat())
    if not early:
        return None
    from .quickbooks_history import history_start_dates
    if history_start_dates(entity_path).get(account) == opening:
        # The opening comes from the QuickBooks history, not from a statement: it cannot be replaced here.
        message = (f"The starting balance of {account} comes from the QuickBooks history, which starts on {opening.isoformat()}. "
                   f"{len(early)} row(s) are dated before it, from {early[0]}. The history already includes them, "
                   "so they would count twice. Nothing was imported.")
        action = (f"Upload a statement that starts on or after {opening.isoformat()}. The starting balance cannot be "
                  "replaced with a statement opening.")
    else:
        message = (f"{account} has an opening balance on {opening.isoformat()}. {len(early)} row(s) are dated before "
                   f"it, from {early[0]}. The opening balance already includes them, so they would count twice. "
                   "Nothing was imported.")
        action = (f"To add the earlier history, move the opening balance to the first day of the earlier statement: "
                  f"books statement record-opening --entity PATH --account {account} --on YYYY-MM-DD "
                  "--amount AMOUNT --replace, then import again.")
    return {
        "code": "before_opening_balance",
        "message": message,
        "action": action,
        "account": account, "opening_date": opening.isoformat(), "first_row_date": early[0],
        "rows_before_opening": len(early), **detail,
    }


def recorded_opening(entity_path: Path | str, found: JsonObject, account: str) -> tuple[JsonObject | None, str | None]:
    """The committed opening entry that ``found`` selected, as facts a host shows directly, with no financial math.

    ``found`` is the live opening that the caller selected (``source_id``, ``date`` and ``amount`` in the ledger
    sign). It keeps the identity of the selected entry: ``entry_id`` (the ledger row ID, from
    :func:`live_openings`) or ``entry_fingerprint`` (from the per-account helper for another source). Without
    either, the entry is re-matched by ID, day and ``import_source``. The entry must be exactly one committed
    entry, not a reversal, with postings to ``account`` in one currency, and it must hold the selected amount. The answer fails closed with ``(None, reason)`` and
    never takes a first match. The reasons are ``entry_not_found``, ``ambiguous_entry`` (two entries match),
    ``amount_differs`` (the entry does not hold the selected amount) and ``mixed_currency`` (the account
    lines are in more than one currency, so no single amount exists).

    ``amount`` is the presentation amount of ``account`` (money held for a bank account, money owed for a card
    or loan), in ``currency``. ``entry`` and ``entry_fingerprint`` are the serialized entry of
    ``books_policy_check.reviewed_entry`` (the same document an opening preview prints as ``proposed_entry``).
    ``opening_source`` identifies the printed, entered or calculated opening, or is ``None`` for another source.
    """
    from .ledger.books_policy_check import entry_fingerprint, reviewed_entry
    from .ledger.store import LedgerStore, default_store_path
    from .tieout import presentation_sign

    store = LedgerStore(default_store_path(Path(entity_path)))
    entries = store.load_entries() if store.path.exists() else []
    wanted_source = found.get("import_source", IMPORT_SOURCE)
    if found.get("entry_fingerprint"):
        # The selection kept the identity of the exact entry (its fingerprint covers every field).
        matches = [e for e in entries if entry_fingerprint(e) == found["entry_fingerprint"]]
    elif found.get("entry_id") is not None and store.path.exists():
        # The selection kept the ledger row ID; ``load_entries`` returns the rows ordered by day and ID.
        with store.connection() as conn:
            row_ids = [r[0] for r in conn.execute("SELECT id FROM entries ORDER BY date, id").fetchall()]
        matches = [entries[row_ids.index(found["entry_id"])]] if found["entry_id"] in row_ids \
            and len(row_ids) == len(entries) else []
    else:
        # Fallback: no identity was kept, so re-match, and fail closed unless exactly one entry matches.
        matches = [e for e in entries
                   if e.source_id == found["source_id"] and e.date.isoformat() == found["date"]
                   and "reverses" not in dict(e.meta) and dict(e.meta).get("import-source") == wanted_source]
    matches = [e for e in matches if e.date.isoformat() == found["date"] and "reverses" not in dict(e.meta)
               and any(p.account == account for p in e.postings)]
    if not matches:
        return None, "entry_not_found"
    if len(matches) > 1:
        return None, "ambiguous_entry"
    entry = matches[0]
    lines = [p for p in entry.postings if p.account == account]
    currencies = {p.currency for p in lines}
    if len(currencies) != 1:
        return None, "mixed_currency"
    ledger_total = sum((p.amount for p in lines), Decimal("0")).quantize(Decimal("0.01"))
    if format(ledger_total, "f") != found["amount"]:
        return None, "amount_differs"
    meta = dict(entry.meta)
    reviewed = reviewed_entry(entry)
    return {"date": entry.date.isoformat(), "account": account,
            "amount": format((ledger_total * presentation_sign(account)).quantize(Decimal("0.01")), "f"),
            "currency": next(iter(currencies)),
            "import_source": meta.get("import-source"), "opening_source": meta.get("opening-source"),
            "source_id": entry.source_id, "statement_id": meta.get("statement-id"),
            "entry_fingerprint": reviewed["proposed_entry_fingerprint"], "entry": reviewed["proposed_entry"]}, None


def _recorded_facts(entity_path: Path, account: str, found: JsonObject, start: date, presented: Decimal,
                    source: str) -> JsonObject:
    """``recorded_opening`` (the committed entry) and the candidate fields, kept apart, for an answer.

    When the entry cannot be bound exactly, ``recorded_opening`` is left out and ``recorded_opening_unavailable``
    holds the reason (see :func:`recorded_opening`).
    """
    facts, reason = recorded_opening(entity_path, found, account)
    return {**({"recorded_opening": facts} if facts is not None else {"recorded_opening_unavailable": reason}),
            "candidate_date": start.isoformat(), "candidate_amount": format(presented, "f"),
            "candidate_source": source, **({"printed_amount": format(presented, "f")} if source == "printed" else {})}


def _books_facts(store: Any, account: str, start: date) -> JsonObject:
    """What the books already hold for the account: earlier postings, its opening entry, the first entry day."""
    with store.connection() as conn:
        earlier = conn.execute(
            "SELECT MIN(e.date) FROM postings p JOIN entries e ON e.id = p.entry_id "
            "WHERE p.account = ? AND e.date < ?", (account, start.isoformat())).fetchone()[0]
        openings = live_openings(conn, account)
        first_entry = conn.execute("SELECT MIN(date) FROM entries").fetchone()[0]
    return {"earlier_posting": earlier, "openings": openings, "books_start": first_entry}


def _amount(value: Any, option: str = "--amount") -> Decimal:
    from .coverage import _parse_amount

    try:
        parsed = _parse_amount(value)
    except ValueError as exc:
        raise StatementOpeningError("invalid_amount", f"{option}: {exc}") from exc
    if parsed is None:
        raise StatementOpeningError("invalid_amount", f"{option} needs a decimal amount such as 7907.82.")
    return parsed


def _day(value: Any) -> date:
    try:
        return date.fromisoformat(str(value))
    except ValueError as exc:
        raise StatementOpeningError("invalid_date", "--on must be a date in YYYY-MM-DD form.") from exc


def _known_account(store: Any, entity_path: Path, account: str) -> bool:
    from .statement_import import load_statement_records

    if account in store.load_account_names():
        return True
    return any(r.get("account") == account for r in load_statement_records(entity_path, include_all=True))


def _free_source_id(conn: Any, base_id: str) -> str:
    """``base_id``, or ``base_id-2``, ``base_id-3`` ... when the books already have that source ID."""
    taken = {row[0] for row in conn.execute("SELECT source_id FROM entries WHERE source_id LIKE ?", (f"{base_id}%",))}
    source_id, number = base_id, 1
    while source_id in taken:
        number += 1
        source_id = f"{base_id}-{number}"
    return source_id


@dataclass(frozen=True)
class OpeningDispositionBasis:
    """Host-captured immutable base, enforced policy, and confirmed outside-books claims.

    The caller authenticates decision receipts and fences the policy and decisions
    at publication. The engine checks the captured bytes and resolves the claims
    again. This input is available to Python callers only.
    """

    base_workspace_sha256: str
    policy: JsonObject
    claims: tuple[Mapping[str, Any], ...]


def _opening_exclusions(
    entity_path: Path, basis: OpeningDispositionBasis, account: str, start: date,
) -> dict[tuple[str, str], JsonObject]:
    from .ledger.books_policy import PENDING_OPENING
    from .source_disposition import (
        ResolvedIdentityIndex, _find_row, _mapping, confirm, evaluate, load_context, recorded_source_ids, resolved_identity,
    )

    context = load_context(entity_path, basis.policy)
    policy = context.policy
    found = policy.accounts.get(account) if policy is not None and policy.enforced else None
    if found is None or found.state != PENDING_OPENING or found.start_day != start:
        raise ValueError("The opening does not match the authorized pending start.")
    opened = context.open_dates.get(account)
    if opened is None or opened > start:
        raise ValueError("The reviewed opening would change the account's catalog open date.")

    for row in context.rows:
        source = row.get("id")
        if not isinstance(source, str) or not source or _mapping(context, row)[0] is None:
            raise ValueError("The staged source row cannot be identified and mapped.")
    # A confirmed claim must name exactly one native staged row, including all
    # its supported aliases, that the books have not booked or recorded. The
    # shared rule (``resolved_identity``) never chooses one of two spellings.
    index = ResolvedIdentityIndex(context, recorded_source_ids(entity_path))
    excluded: dict[tuple[str, str], JsonObject] = {}
    for claim, result in zip(basis.claims, evaluate(context, basis.claims), strict=True):
        row = resolved_identity(index, claim, result)
        if row is None or claim["basis"].get("account") != account:
            raise ValueError("The outside-books decision does not resolve for this opening.")
        # A different account may have advanced the company epoch since this
        # decision. Check the exact original preview using its captured epoch.
        captured_epoch = claim["basis"]["policy"].get("epoch")
        if type(captured_epoch) is not int or not 0 <= captured_epoch <= policy.epoch:
            raise ValueError("The outside-books decision has an invalid policy epoch.")
        captured = dataclass_replace(context, policy=dataclass_replace(policy, epoch=captured_epoch))
        if confirm(captured, claim).get("claim") != claim:
            raise ValueError("The outside-books decision does not match its preview.")
        key = (row["source_id"], row["row_digest"])
        if key in excluded:
            raise ValueError("The outside-books source does not match the retained row.")
        staged = _find_row(context, row["source_id"])
        assert staged is not None
        statement_id = staged.get("statementId")
        excluded[key] = {"source_id": key[0], "row_digest": key[1], "preview_digest": claim["preview_digest"],
                         "statement_id": statement_id if isinstance(statement_id, str) else None,
                         "date": staged["date"][:10]}
    return excluded


def record_opening(entity_path: Path | str, statement_id: str | None = None, *, account: str | None = None,
                   on: str | None = None, amount: str | None = None, closing_balance: str | None = None,
                   replace: bool = False,
                   dry_run: bool = False, disposition_basis: OpeningDispositionBasis | None = None,
                   expected_entry_fingerprint: str | None = None) -> JsonObject:
    """Record (or, with ``dry_run``, show) an account's opening entry.

    Four forms:

    * ``statement_id``: the printed opening balance of that saved statement (``opening_source: printed``).
    * ``statement_id`` and ``amount``: a person's amount for a saved statement that has no printed opening
      balance, dated on its first day (``opening_source: person``). A printed opening balance wins, so the
      amount is refused when the statement has a printed opening.
    * ``statement_id`` and ``closing_balance``: subtract the rows in statement sign from the supplied closing.
    * ``account``, ``on`` and ``amount``: a person's amount for the account on the first day the books cover
      for it (``opening_source: person``), with no saved statement.

    ``amount`` uses the statement presentation: money held for a bank account, money owed for a card or loan.

    With ``replace`` the account's opening entry in force is reversed and the new one is recorded on the same
    or an earlier day, in one write. The usual rules apply to the new day, so nothing else for the account
    may be dated before it.

    A ``dry_run`` result has ``proposed_entry``, the complete opening entry that the write records (every model
    field, with its source ID), and ``proposed_entry_fingerprint`` (``books_policy_check.entry_fingerprint``).
    The reversal of a replaced opening is not in it; the trusted check exempts an exact reversal.

    A trusted Python caller may supply ``disposition_basis`` for a first opening at
    the account's enforced pending start. The base digest uses
    ``workspace_digest(..., ignore_empty_lock=True)``. Confirmed outside-books rows
    and wholly earlier statements stay in the workspace. The opening check
    omits only those resolved rows and uses the first in-scope statement.
    A write requires ``expected_entry_fingerprint`` from the reviewed preview.
    """
    from . import coverage
    from .entity import load_entity
    from .ledger.importer import _LOCK_FILE, _entity_write_lock
    from .ledger.model import Entry, Open, Posting, _validate_account_name
    from .ledger.store import LedgerStore, default_store_path
    from .ledger.validator import validate
    from .ledger.writer import render_ledger
    from .tieout import load_waiting, load_waiting_checked, presentation_sign

    if expected_entry_fingerprint is not None and disposition_basis is None:
        return _not_eligible(statement_id, account, "opening_disposition_basis_required",
                             "A reviewed opening fingerprint requires its disposition basis.")
    if statement_id and (account or on):
        raise StatementOpeningError("choose_one_form", "Pass --statement-id, or --account with --on, not both.")
    if not statement_id and not (account and on and amount is not None):
        raise StatementOpeningError("choose_one_form",
                                    "Pass --statement-id, or --account, --on and --amount for an amount a person enters.")
    if closing_balance is not None and (not statement_id or amount is not None):
        raise StatementOpeningError("choose_one_form", "Use --closing-balance with --statement-id and omit --amount.")
    closing = None if closing_balance is None else _amount(closing_balance, "--closing-balance")
    calculation = {}
    typed = None if amount is None else _amount(amount)
    entity_path = Path(entity_path)
    if disposition_basis is not None:
        if entity_path.is_symlink() or not entity_path.is_dir():
            return _not_eligible(statement_id, account, "opening_disposition_basis_changed",
                                 "The workspace changed. Review the opening against the current books.")
        try:
            safe_lock = stat.S_ISREG((entity_path / _LOCK_FILE).lstat().st_mode)
        except FileNotFoundError:
            safe_lock = True
        except OSError:
            safe_lock = False
        if not safe_lock:
            return _not_eligible(statement_id, account, "opening_disposition_basis_changed",
                                 "The workspace changed. Review the opening against the current books.")
    with _entity_write_lock(entity_path, repair=False):
        if disposition_basis is not None:
            from .ledger.books_policy_check import workspace_digest
            try:
                matched = workspace_digest(entity_path, ignore_empty_lock=True) == disposition_basis.base_workspace_sha256
            except (OSError, ValueError):
                matched = False
            if not matched:
                return _not_eligible(statement_id, account, "opening_disposition_basis_changed",
                                     "The workspace changed. Review the opening against the current books.")
        entity = load_entity(entity_path)
        store = LedgerStore(default_store_path(entity_path))
        if disposition_basis is None:
            store.initialize()
        elif not store.path.is_file():
            return _not_eligible(statement_id, account, "opening_disposition_basis_changed",
                                 "The ledger for the reviewed opening is unavailable.")
        label = ""
        if statement_id:
            record = _find_record(entity_path, statement_id, from_closing=closing is not None)
            account = str(record.get("account") or "")
            label = str(record.get("source") or "")
            ref = statement_id
            if record.get("kind", "statement") != "statement":
                return _not_eligible(ref, account, "not_a_statement",
                                     "Only a bank or card statement has an opening balance.")
            # A period taken from the rows (--period-from-rows) starts on the first row day. An opening balance
            # from the file (for example a balance column) is the balance on that day, so it can be used too.
            from_rows = "transactions" in (record.get("coverage_basis"), record.get("period_source"))
            dated_opening = (record.get("balance_source") == "file_summary_and_running_balance"
                             and record.get("opening_balance_date") == record.get("period_start")
                             and record.get("tieout", {}).get("status") == "matches")
            if record.get("period_confirmed") is False and not (from_rows or dated_opening):
                return _not_eligible(ref, account, "period_unconfirmed",
                                     "The statement period is not confirmed from the printed statement.")
            printed = record.get("opening_balance")
            if (typed is not None or closing is not None) and printed not in (None, ""):
                return _not_eligible(ref, account, "printed_opening_exists",
                                     f"The statement has a printed opening balance of {printed}. The printed "
                                     "balance is used; omit --amount and --closing-balance.", printed_opening=str(printed))
            if closing is not None:
                if record.get("transactions_total") in (None, ""):
                    return _not_eligible(ref, account, "missing_rows_total", "The saved statement has no rows total.")
                rows_total = Decimal(str(record["transactions_total"])) * presentation_sign(account)
                typed = closing - rows_total
                calculation = {"rows_total": format(rows_total, ".2f"), "closing_balance": format(closing, "f")}
            if typed is None and printed in (None, ""):
                return _not_eligible(ref, account, "no_opening_balance",
                                     "The saved statement has no printed opening balance. Ask the person for the "
                                     "balance on the first statement day and pass it with --amount.")
            currency = str(record.get("currency") or entity.currency)
            if currency != entity.currency:
                return _not_eligible(ref, account, "currency_differs",
                                     f"The statement is in {currency} and the books are in {entity.currency}.")
            start = date.fromisoformat(str(record["period_start"]))
            presented = typed if typed is not None else Decimal(str(printed))
        else:
            from_rows = False
            assert account is not None
            try:
                _validate_account_name(account)
            except ValueError as exc:
                raise StatementOpeningError("invalid_account", str(exc)) from exc
            ref = None
            if not account.startswith(("Assets:", "Liabilities:")):
                return _not_eligible(None, account, "not_a_balance_account",
                                     "An opening balance is for an Assets: or Liabilities: account.")
            if not _known_account(store, entity_path, account):
                return _not_eligible(None, account, "unknown_account",
                                     f"{account} is not in the chart of accounts. Add it first.")
            start = _day(on)
            currency = entity.currency
            assert typed is not None
            presented = typed
            starting = [r for r in coverage.load_statements(entity_path)[0]
                        if r.kind == "statement" and r.account == account and r.period_start == start
                        and r.opening_balance is not None]
            if starting:
                return _not_eligible(starting[0].statement_id, account, "printed_opening_exists",
                                     f"The statement {starting[0].statement_id} starts on {start.isoformat()} with a "
                                     f"printed opening balance of {starting[0].opening_balance}. The printed balance "
                                     f"is used; run the command with --statement-id {starting[0].statement_id}.",
                                     printed_opening=str(starting[0].opening_balance))
        statement_records, statement_findings = coverage.load_statements(entity_path)
        excluded: dict[tuple[str, str], JsonObject] = {}
        if disposition_basis is not None:
            from .source_disposition import row_identity
            try:
                if statement_findings or replace:
                    raise ValueError("The statements or opening operation are unavailable.")
                excluded = _opening_exclusions(entity_path, disposition_basis, account, start)
            except (OSError, ValueError, TypeError, KeyError, AttributeError):
                return _not_eligible(ref, account, "opening_disposition_basis_changed",
                                     "The opening or its outside-books decisions changed. Review them again.")
        caller = provenance.caller_kind()
        source = caller if typed is not None else "printed"
        if closing is not None:
            source = f"{caller}_closing_balance"
        amount_ledger = (presented * presentation_sign(account)).quantize(Decimal("0.01"))

        facts = _books_facts(store, account, start)
        base_id = (f"{IMPORT_SOURCE}-{statement_id}" if statement_id else
                   f"{IMPORT_SOURCE}-{start.isoformat()}-{hashlib.sha256(account.encode()).hexdigest()[:12]}")
        replaced = None
        from .quickbooks import account_opening_from_other_source
        other = account_opening_from_other_source(entity_path, account, currency)
        if other is not None:
            return _not_eligible(ref, account, "opening_exists_other_source",
                                 f"{account} already has an opening balance of {other['amount']} dated {other['date']} "
                                 f"from {other['import_source']}. A statement opening on top of it would count the "
                                 "balance twice, so none was recorded. To change the opening balance, review and "
                                 "correct that opening through its supported workflow.", opening_entry=other,
                                 **_recorded_facts(entity_path, account, other, start, presented, source))
        if facts["openings"]:
            found = facts["openings"][0]
            if found["date"] == start.isoformat() and found["amount"] == format(amount_ledger, "f") \
                    and found["opening_source"] == source:
                return {"status": "already_recorded", "statement_id": statement_id, "account": account,
                        "date": found["date"], "source_id": found["source_id"], "opening_source": found["opening_source"],
                        **_recorded_facts(entity_path, account, found, start, presented, source)}
            if not replace:
                return _not_eligible(ref, account, "opening_exists",
                                     f"{account} already has an opening balance entry dated {found['date']}. "
                                     "To move it to an earlier day or change it, run the command again with --replace.",
                                     opening_entry=found,
                                     **_recorded_facts(entity_path, account, found, start, presented, source))
            if start.isoformat() > found["date"]:
                return _not_eligible(ref, account, "replace_not_earlier",
                                     f"The opening balance can move only to {found['date']} or earlier. Entries "
                                     f"from {found['date']} already count from the current opening balance.",
                                     opening_entry=found,
                                     **_recorded_facts(entity_path, account, found, start, presented, source))
            replaced = found
        elif replace:
            return _not_eligible(ref, account, "no_opening_to_replace",
                                 f"{account} has no opening balance entry to replace. Run the command without --replace.")
        earlier_statements = sorted(
            (r for r in statement_records if r.kind == "statement" and r.account == account
             and r.statement_id != statement_id and r.period_start < start),
            key=lambda r: (r.period_start, r.statement_id))
        blocking = next((r for r in earlier_statements if disposition_basis is None or r.period_end >= start), None)
        if blocking:
            first_day = blocking.period_start.isoformat()
            return _not_eligible(ref, account, "not_first_statement",
                                 f"A statement for {account} starts earlier, on {first_day}. "
                                 "The opening balance belongs to the first day the books cover for the account.",
                                 first_statement_start=first_day)

        if facts["earlier_posting"]:
            return _not_eligible(ref, account, "books_before_statement",
                                 f"The books have entries for {account} from {facts['earlier_posting']}, before "
                                 f"{start.isoformat()}. The balance on that day comes from those entries, not from "
                                 "an opening balance.", first_posting=facts["earlier_posting"])
        unreadable = 0
        if disposition_basis is None:
            waiting = load_waiting(entity, [account])[account]
        else:
            def excludes(row: Mapping[str, Any]) -> bool:
                identity = row_identity(row)
                return (identity["source_id"], identity["row_digest"]) in excluded

            series, unreadable_rows = load_waiting_checked(entity, [account], exclude=excludes)
            waiting, unreadable = series[account], unreadable_rows[account]
        if unreadable or (start > date.min and waiting.count_between(None, start - timedelta(days=1))):
            return _not_eligible(ref, account, "rows_waiting_before",
                                 f"Rows for {account} dated before {start.isoformat()} wait in review. The balance on "
                                 "that day comes from those rows, not from an opening balance.")
        disposition_intent = None
        if disposition_basis is not None:
            from .ledger.books_policy_check import request_digest

            # A retained association shows which statement supplied a resolved
            # row. It is not proof of every original line of that statement.
            linked_days: dict[str, list[str]] = {}
            for decision in excluded.values():
                if decision["statement_id"] is not None:
                    linked_days.setdefault(decision["statement_id"], []).append(decision["date"])
            for earlier in earlier_statements:
                if not any(earlier.period_start.isoformat() <= day <= earlier.period_end.isoformat()
                           for day in linked_days.get(earlier.statement_id, ())):
                    return _not_eligible(ref, account, "earlier_statement_sources_unresolved",
                                         "Review retained source rows from the earlier statement before recording the opening.",
                                         earlier_statement_id=earlier.statement_id)
                if ((start - earlier.period_end).days == 1 and earlier.closing_balance is not None
                        and earlier.closing_balance != presented):
                    return _not_eligible(ref, account, "earlier_statement_closing_mismatch",
                                         "The opening does not match the prior day's statement closing balance.",
                                         earlier_statement_id=earlier.statement_id,
                                         earlier_closing_balance=format(earlier.closing_balance, "f"))
            disposition_intent = {
                "base_workspace_sha256": disposition_basis.base_workspace_sha256,
                "policy_epoch": disposition_basis.policy["epoch"], "account": account, "start_day": start.isoformat(),
                "account_version": disposition_basis.policy["accounts"][account]["version"],
                "decisions": [excluded[key] for key in sorted(excluded)],
                "retained_statements": [{"statement_id": r.statement_id, "evidence_sha256": r.evidence_sha256,
                                         "period_start": r.period_start.isoformat(), "period_end": r.period_end.isoformat()}
                                        for r in earlier_statements],
            }
        source_id = base_id

        result: JsonObject = {
            "statement_id": statement_id, "account": account, "date": start.isoformat(),
            "opening_balance": format(presented, "f"), "opening_source": source, "caller_kind": caller,
            **calculation,
            "currency": currency,
            "source_id": source_id,
            "postings": [{"account": account, "amount": format(amount_ledger, "f")},
                         {"account": OPENING_EQUITY, "amount": format(-amount_ledger + Decimal("0.00"), "f")}],
            "books_start": facts["books_start"],
            **({"replaces": replaced} if replaced else {}),
            **({"period_source": "transactions"} if from_rows else {}),
        }
        if from_rows:
            result["notes"] = [f"The statement period comes from its rows, so the opening balance is dated on the "
                               f"first row day, {start.isoformat()}."]
        if facts["books_start"] and facts["books_start"] < start.isoformat():
            result["warnings"] = [
                f"Other accounts have entries from {facts['books_start']}, before {start.isoformat()}. A cash flow "
                f"statement that starts before {start.isoformat()} cannot use this opening balance."]
        if amount_ledger == 0:
            return {**result, "status": "nothing_to_record", "postings": []}

        name = label or account.split(":")[-1].replace("-", " ")
        narration = (f"Opening balance from the {name} statement" if source == "printed"
                     else f"Opening balance for {name} from a closing balance entered by {_ENTERED_BY[caller]}"
                     if closing is not None else f"Opening balance for {name}, entered by {_ENTERED_BY[caller]}")
        meta = [("source-id", source_id), ("import-source", IMPORT_SOURCE), ("opening-source", source),
                ("opening-balance", format(presented, "f"))]
        if calculation:
            meta.extend([("closing-balance", calculation["closing_balance"]), ("rows-total", calculation["rows_total"])])
        if statement_id:
            meta.append(("statement-id", statement_id))
        if from_rows:
            meta.append(("period-source", "transactions"))
        if disposition_intent is not None:
            meta.append(("opening-disposition-basis", request_digest(disposition_intent)))
        # The write takes the first free source ID from base_id. The entity write lock is held, so the write
        # below finds the same ID, and a preview shows the entry that the write records.
        with store.connection() as conn:
            source_id = _free_source_id(conn, base_id)
        meta[0] = ("source-id", source_id)
        result.update(source_id=source_id)
        opens = [Open(date=start, account=account), Open(date=start, account=OPENING_EQUITY)]
        entry = Entry(
            date=start, narration=narration, meta=tuple(meta),
            postings=(Posting(account=account, amount=amount_ledger, currency=currency),
                      Posting(account=OPENING_EQUITY, amount=-amount_ledger, currency=currency)),
        )
        errors = validate(render_ledger(opens=opens, entries=[entry], balances=[], title="Opening balance",
                                        currency=currency))
        if errors:
            raise StatementOpeningError("invalid_entry", "; ".join(str(e) for e in errors))
        from .quickbooks_history import refuse_owned_write
        refuse_owned_write(entity, [entry], always=True)
        if dry_run:
            # The complete entry that the write records, for a host to bind a person's review to it.
            from .ledger.books_policy_check import reviewed_entry
            return {**result, "status": "dry_run", **reviewed_entry(entry)}
        if disposition_intent is not None:
            from .ledger.books_policy_check import entry_fingerprint

            if expected_entry_fingerprint != entry_fingerprint(entry):
                return _not_eligible(ref, account, "opening_preview_changed",
                                     "Confirm the current opening preview before recording it.")
        with store.transaction(immediate=True) as conn:
            if _free_source_id(conn, base_id) != source_id:
                raise StatementOpeningError("source_id_changed", "The books changed while the opening was prepared. "
                                            "Run the command again.")
            written = [entry]
            if replaced:
                old_meta = [(k, v) for k, v in json.loads(conn.execute(
                    "SELECT metadata_json FROM entries WHERE source_id = ?", (replaced["source_id"],)).fetchone()[0])
                            if k not in ("source-id", "import-session")]
                old_postings = conn.execute(
                    "SELECT p.account, p.amount, p.currency FROM postings p JOIN entries e ON e.id = p.entry_id "
                    "WHERE e.source_id = ? ORDER BY p.id", (replaced["source_id"],)).fetchall()
                written.insert(0, Entry(
                    date=date.fromisoformat(replaced["date"]), narration=f"Reversal of: {replaced['narration']}",
                    meta=tuple(old_meta) + (("reverses", replaced["source_id"]), ("import-session", SESSION)),
                    postings=tuple(Posting(account=a, amount=-Decimal(str(v)), currency=c) for a, v, c in old_postings)))
            store.append_audit_event("intent", {"session_id": SESSION, "statement_id": statement_id,
                                                "opening_source": source,
                                                "replaces": replaced["source_id"] if replaced else None,
                                                "description": f"record opening balance for {account}",
                                                "entries": len(written),
                                                **({"opening_disposition": disposition_intent,
                                                    "opening_entry_fingerprint": expected_entry_fingerprint}
                                                   if disposition_intent is not None else {})}, conn)
            store.insert_opens(opens, conn, provenance="opening")
            store.insert_entries(written, conn)
            store.set_meta("canonical", "true", conn)
            for item in written:
                store.append_audit_event("entry-written", {"session_id": SESSION,
                                                           "source_id": item.source_id or replaced["source_id"]}, conn)
            store.append_audit_event("ledger-store-sealed", {"session_id": SESSION, "entries": len(written),
                                                             "source_ids": [source_id],
                                                             "store_sha256": store.content_digest(conn)}, conn)
        return {**result, "status": "replaced" if replaced else "recorded"}
