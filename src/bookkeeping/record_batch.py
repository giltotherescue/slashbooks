"""One-call catch-up recording: transfer pairs and category decisions with per-row outcomes.

``record_batch`` reuses the queue's own proposal and confirmation paths (``propose`` building blocks,
``_confirm_many``, ``confirm_transfer``), so every accounting rule, ask-first check, self-approval check, open-date
check and refusal code is the one a single ``queue propose`` / ``queue confirm`` applies. This module only decides the
order, isolates each row so one refusal never stops the others, and reports what happened to each row.

Outcomes: ``recorded`` (posted, or already posted by an earlier identical run: ``replayed``), ``held`` (a person must
decide: above the ask-first amount, or the standing policy asks for review) and ``refused`` (with a stable ``code``).
Re-running the same input writes nothing twice.
"""

from __future__ import annotations

from typing import Any, Optional

from . import queue as q
from .entity import Entity

SCHEMA_VERSION = 1
RECORDED, REFUSED, HELD = "recorded", "refused", "held"
OPEN = ("open", "reopened")

# Message fragments of the plain ValueErrors the queue raises, mapped to stable codes.
_MESSAGE_CODES = (
    ("not in the pending-categorization", "source_not_staged"),
    ("must still be staged", "source_not_staged"),
    ("is not an account in the account catalog", "unknown_category"),
    ("equal and opposite", "transfer_amounts_mismatch"),
    ("different ledger accounts", "transfer_same_account"),
    ("two distinct source IDs", "transfer_needs_two_sources"),
    ("already has a category proposal", "conflicting_proposal"),
    ("already confirmed", "already_recorded"),
    ("A person told", "taught_category_conflict"),
    ("already posted", "already_posted"),
    ("changed since", "source_changed"),
)


def classify(exc: BaseException) -> tuple[str, str]:
    """Return ``(status, code)`` for a refusal raised by a queue path."""
    from .automation_policy import PreparationDenied
    from .ledger.open_dates import AccountNotOpenError, OpenDateChangeError

    if isinstance(exc, q.AskFirstError):
        return HELD, q.ASK_FIRST_REASON
    if isinstance(exc, PreparationDenied):
        return HELD, "requires_review"
    if isinstance(exc, q.QueueControlError):
        return REFUSED, exc.code
    if isinstance(exc, (AccountNotOpenError, OpenDateChangeError)):
        return REFUSED, getattr(exc, "code", "account_not_open")
    text = str(exc)
    for fragment, code in _MESSAGE_CODES:
        if fragment in text:
            return REFUSED, code
    return REFUSED, "not_recordable"


def _outcome(kind: str, status: str, *, source_ids: list[str], code: Optional[str] = None, message: str = "",
             replayed: bool = False, item_id: Optional[str] = None, category: Optional[str] = None,
             item_open: bool = False) -> dict:
    out: dict[str, Any] = {"kind": kind, "source_ids": source_ids, "status": status}
    if kind == "category":
        out["source_id"] = source_ids[0]
        out["category"] = category
    out["code"] = code
    out["item_id"] = item_id
    out["replayed"] = replayed
    if message:
        out["message"] = message[:300]
    if item_open:
        out["item_open"] = True  # A proposal waits in the queue for a person.
    return out


def _fail(kind: str, exc: BaseException, **kw: Any) -> dict:
    status, code = classify(exc)
    return _outcome(kind, status, code=code, message=str(exc), **kw)


def _read_item(entity: Entity, item_id: str) -> Optional[dict]:
    try:
        return q.read_queue_item(entity, item_id)
    except FileNotFoundError:
        return None


def _validate_input(document: Any) -> tuple[list[dict], list[dict], str, bool]:
    if not isinstance(document, dict):
        raise ValueError("The batch must be a JSON object.")
    if document.get("schema_version", SCHEMA_VERSION) != SCHEMA_VERSION:
        raise ValueError(f"Unsupported schema_version; expected {SCHEMA_VERSION}.")
    unknown = set(document) - {"schema_version", "session_id", "learn", "transfers", "categories"}
    if unknown:
        raise ValueError(f"Unknown batch field(s): {sorted(unknown)}.")
    transfers = document.get("transfers") or []
    categories = document.get("categories") or []
    if not isinstance(transfers, list) or not isinstance(categories, list):
        raise ValueError("'transfers' and 'categories' must be lists.")
    for pair in transfers:
        ids = pair.get("source_ids") if isinstance(pair, dict) else None
        if not isinstance(ids, list) or not all(isinstance(i, str) and i for i in ids):
            raise ValueError("Each transfer needs a 'source_ids' list of strings.")
    for decision in categories:
        ids = decision.get("source_ids") if isinstance(decision, dict) else None
        if (not isinstance(ids, list) or not ids or not all(isinstance(i, str) and i for i in ids)
                or not isinstance(decision.get("category"), str) or not decision["category"]):
            raise ValueError("Each category decision needs a 'category' and a non-empty 'source_ids' list.")
    session_id = document.get("session_id") or "record-batch"
    if not isinstance(session_id, str):
        raise ValueError("'session_id' must be a string.")
    return transfers, categories, session_id, bool(document.get("learn", True))


@q._locked_queue_mutation
def record_batch(entity: Entity, document: Any) -> dict:
    """Apply every eligible transfer pair and category decision; report one outcome per pair or row."""
    transfers, categories, session_id, learn = _validate_input(document)
    outcomes: list[dict] = []
    claimed: set[str] = set()
    # Staged legs of transfer pairs that are proposed and still open: a category decision must not take one.
    pair_legs: set[str] = set()
    for open_item in q.list_queue_items(entity):
        if open_item.get("status") in q.ACTIONABLE_QUEUE_STATUSES and open_item.get("proposal_type") == "transfer-pair":
            for leg in open_item.get("source_ids") or []:
                pair_legs |= q.source_id_variants(leg)

    def spellings(ids: list[str]) -> list[frozenset[str]]:
        return [q.source_id_variants(i) for i in ids]

    def duplicate(kind: str, ids: list[str], category: Optional[str] = None) -> Optional[dict]:
        # ``cat-1`` and ``banksync:cat-1`` name one bank row: every spelling counts as the same source.
        groups = spellings(ids)
        flat = [v for g in groups for v in g]
        if len(set(flat)) != len(flat) or claimed & set(flat):
            return _outcome(kind, REFUSED, source_ids=ids, category=category, code="duplicate_source",
                            message="A source row may appear in only one decision of a batch.")
        claimed.update(flat)
        return None

    def needs_recovery(ids: list[str]) -> bool:
        """True when an earlier run may have committed the ledger write but not the staging and queue cleanup."""
        return any(q._get_pending_txn(entity, i) is None for i in ids) or bool(q._posted_source_ids(entity, ids))

    # -- transfers: one proposal and one confirmation each (a pair is its own ledger write) -------------------------
    for pair in transfers:
        ids = list(pair["source_ids"])
        reasoning = str(pair.get("reasoning") or "Transfer pair recorded by catch-up.")
        if (dup := duplicate("transfer", ids)):
            outcomes.append(dup)
            continue
        item_id = q._transfer_item_id(ids) if len(ids) == 2 and ids[0] != ids[1] else None
        existing = _read_item(entity, item_id) if item_id else None
        if existing and existing.get("status") == "confirmed":
            outcomes.append(_outcome("transfer", RECORDED, source_ids=ids, item_id=item_id, replayed=True))
            continue
        if existing and existing.get("status") in OPEN and needs_recovery(ids):
            # An earlier run stopped after the ledger commit: finish from the open proposal and its receipt.
            try:
                q.confirm_transfer(entity, item_id, session_id)
                outcomes.append(_outcome("transfer", RECORDED, source_ids=ids, item_id=item_id, replayed=True))
            except Exception as exc:  # noqa: BLE001
                outcomes.append(_fail("transfer", exc, source_ids=ids, item_id=item_id, item_open=True))
            continue
        try:
            sources = q._proposal_sources(entity, "match_transfer", ids)
            *_, amount, _a, _b = q._transfer_details(entity, ids, sources)
            if q.amount_is_above_ask_first(entity, abs(amount)):
                raise q.AskFirstError("This amount is above the ask-first limit. A person must make this decision.")
        except Exception as exc:  # noqa: BLE001 - every refusal becomes a row outcome
            outcomes.append(_fail("transfer", exc, source_ids=ids, item_id=item_id))
            continue
        try:
            item = q._propose_transfer_unlocked(entity, ids, reasoning)
        except Exception as exc:  # noqa: BLE001
            outcomes.append(_fail("transfer", exc, source_ids=ids, item_id=item_id))
            continue
        try:
            q.confirm_transfer(entity, item["source_id"], session_id)
            outcomes.append(_outcome("transfer", RECORDED, source_ids=ids, item_id=item["source_id"]))
        except Exception as exc:  # noqa: BLE001
            outcomes.append(_fail("transfer", exc, source_ids=ids, item_id=item["source_id"], item_open=True))

    # -- categories: validate and propose every row, then confirm all eligible rows in one ledger write ----------
    pending: list[tuple[int, dict, str]] = []  # (outcome index, proposal item, category)
    for decision in categories:
        category = decision["category"]
        reasoning = str(decision.get("reasoning") or "Category recorded by catch-up.")
        for source_id in decision["source_ids"]:
            ids = [source_id]
            if (dup := duplicate("category", ids, category)):
                outcomes.append(dup)
                continue
            existing = _read_item(entity, source_id)
            if existing and existing.get("status") == "confirmed" and existing.get("proposal_type") in (None, "category"):
                if existing.get("confirmed_category") == category:
                    outcomes.append(_outcome("category", RECORDED, source_ids=ids, category=category,
                                             item_id=source_id, replayed=True))
                else:
                    outcomes.append(_outcome(
                        "category", REFUSED, source_ids=ids, category=category, item_id=source_id,
                        code="already_recorded_other_category",
                        message=f"Already recorded as {existing.get('confirmed_category')}; use queue correct."))
                continue
            if (existing and existing.get("status") in OPEN
                    and existing.get("proposal_type") in (None, "category")
                    and existing.get("proposed_category") == category and needs_recovery(ids)):
                try:
                    q.confirm(entity, source_id, session_id, learn=learn)
                    outcomes.append(_outcome("category", RECORDED, source_ids=ids, category=category,
                                             item_id=source_id, replayed=True))
                except Exception as exc:  # noqa: BLE001
                    outcomes.append(_fail("category", exc, source_ids=ids, category=category,
                                          item_id=source_id, item_open=True))
                continue
            if q.source_id_variants(source_id) & pair_legs:
                outcomes.append(_outcome(
                    "category", REFUSED, source_ids=ids, category=category, item_id=source_id,
                    code="conflicting_proposal",
                    message="This row is one side of an open transfer proposal; resolve the pair first."))
                continue
            try:
                txn, = q._proposal_sources(entity, "categorize", ids)
                if q.amount_is_above_ask_first(entity, q.amount_for_txn(txn)):
                    raise q.AskFirstError("This amount is above the ask-first limit. A person must make this decision.")
                q.check_taught(entity, ids, category)
                if existing and existing.get("status") in q.ACTIONABLE_QUEUE_STATUSES and (
                        existing.get("proposal_type") not in (None, "category")):
                    raise ValueError(f"Source '{source_id}' already has a category proposal; resolve it first.")
                item = q._category_proposal_item(entity, txn, category, reasoning, "")
                q._refuse_item_before_open(entity, item)
                q._forbid_self_approval(item)
                q._save_item(entity, item)
            except Exception as exc:  # noqa: BLE001
                outcomes.append(_fail("category", exc, source_ids=ids, category=category, item_id=source_id))
                continue
            outcomes.append(_outcome("category", RECORDED, source_ids=ids, category=category, item_id=source_id))
            pending.append((len(outcomes) - 1, item, category))

    if pending:
        posted = q._posted_source_ids(entity, [str(item["source_id"]) for _, item, _ in pending])
        batch = [(i, item) for i, item, _ in pending if str(item["source_id"]) not in posted]
        for i, item, category in pending:
            if str(item["source_id"]) in posted:
                outcomes[i] = _fail("category", ValueError("Source is already posted in the books."),
                                    source_ids=[str(item["source_id"])], category=category,
                                    item_id=str(item["source_id"]), item_open=True)
        if batch:
            try:
                q._confirm_many(entity, [item for _, item in batch], session_id, learn=learn)
            except Exception:  # noqa: BLE001 - one bad row must not sink the rest: retry row by row (nothing was written)
                for i, item in batch:
                    try:
                        q.confirm(entity, str(item["source_id"]), session_id, learn=learn)
                    except Exception as exc:  # noqa: BLE001
                        outcomes[i] = _fail("category", exc, source_ids=[str(item["source_id"])],
                                            category=outcomes[i]["category"], item_id=str(item["source_id"]),
                                            item_open=True)

    counts = {status: sum(1 for o in outcomes if o["status"] == status) for status in (RECORDED, REFUSED, HELD)}
    counts["replayed"] = sum(1 for o in outcomes if o["replayed"])
    counts["rows"] = len(outcomes)
    return {"schema_version": SCHEMA_VERSION, "kind": "record_batch", "session_id": session_id,
            "counts": counts, "outcomes": outcomes}
