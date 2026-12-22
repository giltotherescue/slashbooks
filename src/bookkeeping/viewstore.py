"""Partitioned storage of a host view: a change set rewrites only the shards that it touches.

A host that keeps the books view (``changeset.empty_view`` shape) as one stored file rewrites the whole file for one
changed row. This module splits the view into small shard files, a fixed bucket of rows each, and tells a host which
shards one change set touches, so a single approve, Record, Undo or category answer writes a few small files and a
small manifest. The format is in ``docs/change-sets.md`` (section "Shard storage of a view"). The module has no
dependencies and does no accounting.

Host loop::

    files = viewstore.split_view(view)                          # first write, or after a full read
    plan = viewstore.plan_write(new_view, change_set, existing_paths=stored_paths)
    put(plan.writes); delete(plan.deletes)                      # plan.full is True when every shard is rewritten
    stored_paths = (set(stored_paths) | set(plan.writes)) - set(plan.deletes)   # refresh after every plan
    view = viewstore.load_view(read_all(stored_paths))          # replays to the same view, digest checked

The planner only computes file changes. The host owns publication of one coherent snapshot: it serializes writers for
a company, and it does a full read (``changeset.read_view``) and a full ``split_view`` when ``load_view`` refuses or a
partial publication is observed.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from typing import Any, Iterable, Mapping

from . import changeset

FORMAT_VERSION = 1
KIND = "books-view-shards"
MANIFEST = "manifest.json"

# Sections of the view and their shard bucket counts. ``int`` sections have integer row ids. The bucket counts are
# part of the format: a reader takes them from the manifest, and a different count is a new ``FORMAT_VERSION``.
SECTION_BUCKETS: dict[str, int] = {
    "entries": 64, "balance_assertions": 16, "audit_events": 64, "accounts": 8, "bank_rows": 64,
    "review_queue": 64, "pending": 32, "duplicates": 16, "store_pending": 16, "context_history": 32,
    "seen_ids": 32, "documents": 1, "learned_context": 32,
}
_INT_SECTIONS = frozenset({"entries", "balance_assertions", "audit_events"})


def _rows(view: Mapping[str, Any], section: str) -> dict[Any, Any]:
    staging = view["staging"]
    if section == "seen_ids":
        return {value: None for value in staging["seen_ids"]}
    if section in ("pending", "duplicates", "store_pending", "context_history"):
        return staging[section]
    return view[section]


def bucket(section: str, key: Any) -> int:
    """The bucket of a row: the first four bytes of SHA-256 of ``section``, a NUL byte and ``str(key)``, modulo the count."""
    digest = hashlib.sha256(f"{section}\0{key}".encode("utf-8")).digest()
    return int.from_bytes(digest[:4], "big") % SECTION_BUCKETS[section]


def shard_path(section: str, number: int) -> str:
    return f"{section}/{number:02x}.json"


def _dump(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _shard_text(section: str, rows: Mapping[Any, Any]) -> str:
    ordered = sorted(rows.items(), key=lambda pair: pair[0])
    return _dump({"section": section, "rows": [[key, value] for key, value in ordered]})


def _manifest_text(view: Mapping[str, Any], digest: str) -> str:
    return _dump({"kind": KIND, "format_version": FORMAT_VERSION, "revision": view["revision"],
                  "position": view["position"], "state_digest": digest, "buckets": SECTION_BUCKETS})


def _group(view: Mapping[str, Any], section: str) -> dict[int, dict[Any, Any]]:
    groups: dict[int, dict[Any, Any]] = {}
    for key, value in _rows(view, section).items():
        groups.setdefault(bucket(section, key), {})[key] = value
    return groups


def split_view(view: Mapping[str, Any], digest: str | None = None) -> dict[str, str]:
    """Every shard file of a view, by relative path. An empty shard has no file. ``digest`` defaults to ``view_digest``."""
    files = {MANIFEST: _manifest_text(view, digest or changeset.view_digest(view))}
    for section in SECTION_BUCKETS:
        for number, rows in _group(view, section).items():
            files[shard_path(section, number)] = _shard_text(section, rows)
    return files


def touched_shards(change_set: Mapping[str, Any]) -> set[str] | None:
    """The shard paths that a change set can change (the manifest is always written and is not listed).

    ``None`` means every shard: a reset, an account rename (it relabels posted rows) or an audit chain that moved back.
    """
    before, after = change_set["ledger"]["before"]["audit_event_id"], change_set["ledger"]["after"]["audit_event_id"]
    if change_set["reset"] or change_set["accounts"]["renamed"] or (
            before is not None and (after is None or after < before)):
        return None
    keys: dict[str, set[Any]] = {name: set() for name in SECTION_BUCKETS}
    keys["entries"].update(row["id"] for row in change_set["entries_added"])
    keys["balance_assertions"].update(row["id"] for row in change_set["balance_assertions_added"])
    keys["audit_events"].update(row["id"] for row in change_set["audit"]["events"])
    accounts = change_set["accounts"]
    keys["accounts"].update(row["name"] for row in (*accounts["opened"], *accounts["updated"]))
    keys["accounts"].update(accounts["removed"])
    keys["bank_rows"].update(row["source_id"] for row in change_set["bank_rows"])
    keys["review_queue"].update(row["id"] for row in change_set["review_queue"])
    keys["learned_context"].update(row["counterparty"] for row in change_set["learned_context"])
    keys["documents"].update(row["path"] for row in change_set["documents"])
    staging = change_set["staging"]
    for name, field_name in (("pending", "id"), ("duplicates", "source_id"), ("store_pending", "id"),
                             ("context_history", "source_id")):
        part = staging[name]
        keys[name].update(str(row[field_name]) for row in (*part["added"], *part["updated"]))
        keys[name].update(str(ident) for ident in part["removed"])
    keys["seen_ids"].update((*staging["seen_ids"]["added"], *staging["seen_ids"]["removed"]))
    return {shard_path(section, bucket(section, key)) for section, found in keys.items() for key in found}


@dataclass
class ShardPlan:
    """What a host stores after one change set: ``writes`` (path to text), ``deletes`` (paths), and ``full``."""

    writes: dict[str, str] = field(default_factory=dict)
    deletes: list[str] = field(default_factory=list)
    full: bool = False

    @property
    def bytes_written(self) -> int:
        return sum(len(text.encode("utf-8")) for text in self.writes.values())


def plan_write(view_after: Mapping[str, Any], change_set: Mapping[str, Any],
               existing_paths: Iterable[str] = ()) -> ShardPlan:
    """The files to write after ``change_set`` was applied (``view_after`` is the view that ``apply_change_set`` made).

    The manifest is always written. It takes the state digest from ``change_set['state']['after']``, so the host does
    not hash the whole view. A full plan lists in ``deletes`` every path of ``existing_paths`` that has no shard now.
    """
    digest = change_set["state"]["after"]
    touched = touched_shards(change_set)
    if touched is None:
        files = split_view(view_after, digest)
        return ShardPlan(files, sorted(set(existing_paths) - set(files)), full=True)
    plan = ShardPlan({MANIFEST: _manifest_text(view_after, digest)})
    wanted: dict[str, set[int]] = {}
    for path in touched:
        section, name = path[:-5].split("/")
        wanted.setdefault(section, set()).add(int(name, 16))
    for section, numbers in wanted.items():
        groups = _group(view_after, section)
        for number in sorted(numbers):
            path = shard_path(section, number)
            if number in groups:
                plan.writes[path] = _shard_text(section, groups[number])
            else:
                plan.deletes.append(path)
    return plan


def load_view(files: Mapping[str, str], *, verify: bool = True) -> dict[str, Any]:
    """Join shard files into a view. With ``verify`` the digest of the rows must equal the manifest digest."""
    if MANIFEST not in files:
        raise ValueError("The shard set has no manifest.")
    manifest = json.loads(files[MANIFEST])
    if manifest.get("kind") != KIND or manifest.get("format_version") != FORMAT_VERSION:
        raise ValueError("The shard set has a kind or format version that this reader does not know.")
    if manifest.get("buckets") != SECTION_BUCKETS:
        raise ValueError("The shard set has bucket counts that this reader does not know.")
    view = changeset.empty_view(manifest["revision"])
    view["position"] = manifest["position"]
    for path, text in files.items():
        if path == MANIFEST:
            continue
        document = json.loads(text)
        section = document["section"]
        if section not in SECTION_BUCKETS or not path.startswith(section + "/"):
            raise ValueError(f"The shard {path} is not in the folder of its section.")
        for key, value in document["rows"]:
            wanted = int if section in _INT_SECTIONS else str
            if type(key) is not wanted:
                raise ValueError(f"The shard {path} holds a row key of the wrong type: do a full read.")
            if bucket(section, key) != int(path.rsplit("/", 1)[1][:-5], 16):
                raise ValueError(f"The shard {path} holds a row of another bucket.")
            if section == "seen_ids":
                view["staging"]["seen_ids"].append(key)
            else:
                _rows(view, section)[key] = value
    view["staging"]["seen_ids"].sort()
    if verify and changeset.view_digest(view) != manifest["state_digest"]:
        raise ValueError("The rows of the shards do not match the manifest digest: do a full read.")
    return view
