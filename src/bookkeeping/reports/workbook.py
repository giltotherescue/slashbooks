"""Accountant workbook: year-end/period export as XLSX + per-sheet CSV files.

Produces a set of CSV files (always) and optionally an XLSX workbook when
the ``xlsxwriter`` package is available.

Public API
----------
generate_accountant_package(entity_path, from_date, to_date,
                     output_dir=None, override=False) -> PackageResult
    Build the full accountant export.  Refuses when sanity checks have failures unless
    ``override=True``.

run_sanity_checks(entity_path, from_date, to_date) -> SanityResult
    Run the sanity-check suite and return a machine-readable result.

add_parser(subparsers) / run(args) — CLI surface.
    Commands: ``sanity-check``, ``export`` and ``xlsx-status``.

XlsxWriter guard
----------------
Guarded by ``importlib.util.find_spec("xlsxwriter")``.  When absent, CSV-only
output is produced and an enablement message is printed.  When present, the XLSX
workbook is also written using Decimal-direct write_number, accounting number
formats, frozen header rows, and constant_memory mode for the GL sheet.

Sheets (in order)
-----------------
1. Cover          — entity name, period, generated-from note, sheet index,
                    sanity-check results summary
2. P&L            — profit_and_loss for the period
3. Balance Sheet  — balance_sheet as of to_date
4. Trial Balance  — trial_balance as of to_date
5. General Ledger — period transactions with review-friendly filter columns
6. Reconciliations — list_discrepancies (all records with raw and review status)
7. Vendor-1099    — per-payee totals from GL expense postings; flag >= the threshold for the payment year
8. Adjustment Log  — original/reversal/correction trace rows
9. Open Questions  — structured rows from reports/open-questions.json when present

Queue-empty sanity checks use the public queue reader so staged transactions,
reopened items, and duplicate candidates cannot disappear from close checks.
"""

from __future__ import annotations

from .. import chart_presentation

import csv
import importlib.util
import json
import os
import shlex
import subprocess
import sys
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any, Callable, Optional

from ..safe_cells import neutralize_row
from .statements import (
    StatementResult,
    balance_sheet,
    general_ledger,
    profit_and_loss,
    recorded_profit_and_loss,
    trial_balance,
)
from ..reconcile import list_discrepancies
from ..entity import load_entity
from ..queue import ACTIONABLE_QUEUE_STATUSES, list_queue_items
from ..ledger.store import LedgerStore, default_store_path
from ..ledger.validator import parse_ledger
from ..connectors.payroll import provider_spec
from ..brand import product_name, is_default_name

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

# Slashbooks is not published on PyPI, so name the extra's one package directly. Keep this
# pin equal to the ``xlsx`` extra in pyproject.toml; tests/test_workbook.py checks that.
XLSXWRITER_REQUIREMENT = "xlsxwriter==3.2.9"

# A virtual environment the ``scripts/books`` launcher uses on its own when it exists.
# Homebrew and some Linux Pythons refuse ``pip install`` (PEP 668,
# "externally-managed-environment"); a venv here gives books a Python that accepts it.
SLASHBOOKS_VENV_POSIX = "~/.slashbooks/venv"
SLASHBOOKS_VENV_WINDOWS = r"%USERPROFILE%\.slashbooks\venv"


def _quote_path(path: str) -> str:
    """Quote an interpreter path for the shell the current platform uses."""
    if os.name == "nt":
        return subprocess.list2cmdline([path])
    return shlex.quote(path)


def xlsx_install_command(python: Optional[str] = None) -> str:
    """The pip command that installs XlsxWriter into the Python that runs books.

    ``books`` may run under ``python3``, ``python``, ``py -3`` or a configured venv, so
    a bare ``python -m pip`` can install into a different interpreter than the export
    uses. ``sys.executable`` is the interpreter running this process.
    """
    # Double quotes keep ``==`` literal in sh, zsh, cmd and PowerShell alike.
    return f'{_quote_path(python or sys.executable)} -m pip install "{XLSXWRITER_REQUIREMENT}"'


def xlsx_venv_steps() -> list[str]:
    """Commands that create the launcher's venv and install XlsxWriter into it."""
    if os.name == "nt":
        # Quoted: a Windows user name can contain a space. These are cmd commands.
        python = SLASHBOOKS_VENV_WINDOWS + r"\Scripts\python.exe"
        return [
            f'py -3 -m venv "{SLASHBOOKS_VENV_WINDOWS}"',
            f'"{python}" -m pip install "{XLSXWRITER_REQUIREMENT}"',
        ]
    return [
        f"python3 -m venv {SLASHBOOKS_VENV_POSIX}",
        f'{SLASHBOOKS_VENV_POSIX}/bin/python -m pip install "{XLSXWRITER_REQUIREMENT}"',
    ]


# No interpreter path here: this text lands in export output and the tax manifest, which
# are shared and must not carry a home folder or differ between machines. ``books
# xlsx-status`` prints the exact command for the Python that runs books.
XLSX_EXTRA_MESSAGE = (
    "Install XlsxWriter to also get the Excel workbook: "
    f'pip install "{XLSXWRITER_REQUIREMENT}" into the Python that runs books. '
    "Run `books xlsx-status` for the exact command, and for virtual environment steps "
    "if pip says externally-managed-environment."
)


def slashbooks_venv_dir() -> Path:
    """The venv the launchers pick up: ``~/.slashbooks/venv`` (``%USERPROFILE%`` on Windows)."""
    return Path.home() / ".slashbooks" / "venv"


def _venv_python(venv_dir: Path) -> Path:
    return venv_dir / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def xlsx_install_argv(python: Optional[str] = None) -> list[str]:
    """The install as an argument list: no shell, so Bash, cmd and PowerShell all agree."""
    return [python or sys.executable, "-m", "pip", "install", XLSXWRITER_REQUIREMENT]


def _run_quiet(argv: list[str], timeout: int = 600) -> subprocess.CompletedProcess:
    # UTF-8 with replacement: pip output must not crash on a non-UTF-8 Windows code page.
    return subprocess.run(argv, capture_output=True, text=True, encoding="utf-8", errors="replace",
                          check=False, timeout=timeout)


def _python_ok(python: Path) -> bool:
    """The launcher's own probe: the interpreter runs and is Python 3.11 or newer."""
    try:
        return _run_quiet([str(python), "-c", "import sys; sys.exit(sys.version_info < (3, 11))"], 60).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def install_xlsxwriter(python: Optional[str] = None) -> dict[str, Any]:
    """Install XlsxWriter into ``python`` (default: the Python running books) without a shell.

    Agents run ``books xlsx-status --install`` instead of pasting a command, because a
    Windows path pasted into Git Bash loses its backslashes.
    """
    argv = xlsx_install_argv(python)
    try:
        result = _run_quiet(argv)
        output, code = (result.stdout or "") + (result.stderr or ""), result.returncode
    except (OSError, subprocess.TimeoutExpired) as exc:
        output, code = str(exc), 1
    return {
        "action": "install",
        "ok": code == 0,
        "python": argv[0],
        "argv": argv,
        "externally_managed": "externally-managed-environment" in output,
        "output_tail": output.strip().splitlines()[-5:],
    }


def setup_xlsx_venv(venv_dir: Optional[Path] = None) -> dict[str, Any]:
    """Create the Slashbooks venv (when missing) and install XlsxWriter into it, without a shell."""
    import venv

    venv_dir = venv_dir or slashbooks_venv_dir()
    python = _venv_python(venv_dir)
    created = False
    if not python.exists() or not _python_ok(python):
        try:
            venv_dir.mkdir(parents=True)
        except FileExistsError:
            return {"action": "setup-venv", "ok": False, "venv": str(venv_dir), "python": str(python),
                    "created": False, "output_tail": [
                        f"{venv_dir} already exists but does not have a usable Python 3.11 or newer."
                        " Nothing in that location was changed.",
                        "Move it to a backup location, then rerun `books xlsx-status --setup-venv`"
                        " to create a fresh environment.",
                    ]}
        except OSError as exc:
            return {"action": "setup-venv", "ok": False, "venv": str(venv_dir), "python": str(python),
                    "created": False, "output_tail": [f"Could not create the virtual environment: {exc}"]}
        try:
            venv.EnvBuilder(with_pip=True).create(venv_dir)
            created = True
        except Exception as exc:  # ensurepip missing, no permission, ...
            return {"action": "setup-venv", "ok": False, "venv": str(venv_dir), "python": str(python),
                    "created": False, "output_tail": [f"Could not create the virtual environment: {exc}"]}
    result = install_xlsxwriter(str(python))
    result.update({"action": "setup-venv", "venv": str(venv_dir), "created": created})
    override = os.environ.get("SLASHBOOKS_PYTHON")
    if override:
        result["note"] = (f"SLASHBOOKS_PYTHON is set to {override}, so the launcher still uses that Python. "
                          f"Unset it or set it to {python} to use this environment.")
    return result


def xlsx_status() -> dict[str, Any]:
    """Report the interpreter running books and whether it can write the workbook."""
    available = _xlsxwriter_available()
    version = None
    if available:
        try:
            from importlib.metadata import version as _dist_version

            version = _dist_version("xlsxwriter")
        except Exception:
            version = None
    return {
        "python": sys.executable,
        "python_version": ".".join(str(part) for part in sys.version_info[:3]),
        "xlsxwriter_available": available,
        "xlsxwriter_version": version,
        "install_command": xlsx_install_command(),
        "install_argv": xlsx_install_argv(),
        "install_with": "books xlsx-status --install",
        "managed_python_with": "books xlsx-status --setup-venv",
        "managed_python_steps": xlsx_venv_steps(),
        "venv": SLASHBOOKS_VENV_WINDOWS if os.name == "nt" else SLASHBOOKS_VENV_POSIX,
        "csv_export_available": True,
    }


def _format_xlsx_status(status: dict[str, Any]) -> str:
    lines = [f"Python running books: {status['python']} ({status['python_version']})"]
    if status["xlsxwriter_available"]:
        found = status["xlsxwriter_version"] or "installed"
        lines.append(f"Excel workbook: available (XlsxWriter {found})")
        return "\n".join(lines)
    lines += [
        "Excel workbook: not available. CSV export still works.",
        "",
        "To add it, install XlsxWriter into that same Python: run `books xlsx-status --install`.",
        # On Windows the command line is cmd syntax; pasted into Git Bash or PowerShell it breaks.
        *([] if os.name == "nt" else ["Or run this yourself:", f"  {status['install_command']}"]),
        "",
        "If pip stops with externally-managed-environment (Homebrew and some Linux",
        "Pythons), run `books xlsx-status --setup-venv`, or create the Slashbooks virtual",
        "environment yourself. The plugin launcher uses it automatically when it exists",
        "and SLASHBOOKS_PYTHON is not set:",
        *(f"  {step}" for step in status["managed_python_steps"]),
        "",
        "Or point books at any Python 3.11+ that has XlsxWriter by setting SLASHBOOKS_PYTHON",
        "to its path. Then run `books xlsx-status` again to confirm.",
    ]
    return "\n".join(lines)


_ACCT_NUM_FMT = "#,##0.00;(#,##0.00)"
_HEADER_BG_COLOR = "#D9E1F2"

# Federal reporting threshold for Form 1099-NEC and the threshold-based boxes of
# Form 1099-MISC, by the calendar year the payment was made. Each row is
# (first year the amount applies, amount). A year uses the last row whose first
# year is on or before it. To add a year, add one row.
#
# Sources:
# - Public Law 119-21 (the "One Big Beautiful Bill Act"), section 70433: the
#   threshold is $2,000 for payments made after December 31, 2025, and may be
#   adjusted for inflation beginning in calendar year 2027.
# - IRS, "Am I required to file a Form 1099 or other information return?":
#   "For payments made before 2026, the reporting threshold is $600. For payments
#   made in 2026, the reporting threshold is $2,000." For later payments, see
#   IRS Publication 1099 for the inflation-adjusted amount.
#   https://www.irs.gov/businesses/small-businesses-self-employed/am-i-required-to-file-a-form-1099-or-other-information-return
# - IRS, General Instructions for Certain Information Returns (Forms 1099, 1098,
#   3921, 3922, 5498, and W-2G), "What's New".
#   https://www.irs.gov/instructions/i1099gi
# Royalties ($10), gross proceeds to attorneys and fish purchases ($600) and
# direct sales ($5,000) use other amounts and are not covered by this sheet.
# Card and third-party network payments are reported by the payment processor on
# Form 1099-K, not on Form 1099-NEC or 1099-MISC, so they do not use this table.
_1099_THRESHOLDS_BY_YEAR: tuple[tuple[int, Decimal], ...] = (
    (1, Decimal("600.00")),
    (2026, Decimal("2000.00")),
)


def threshold_1099_for_year(year: int) -> Decimal:
    """Return the federal 1099 reporting threshold for payments made in `year`."""
    amount = _1099_THRESHOLDS_BY_YEAR[0][1]
    for first_year, value in _1099_THRESHOLDS_BY_YEAR:
        if year >= first_year:
            amount = value
    return amount

_DEFAULT_SHEETS: tuple[str, ...] = (
    "cover",
    "pnl",
    "balance-sheet",
    "trial-balance",
    "general-ledger",
    "reconciliations",
    "vendor-1099",
    "adjustment-log",
    "open-questions",
    "summary",
    "checks",
    "source-index",
)

_SHEET_NAMES: dict[str, str] = {
    "cover": "Cover",
    "pnl": "P&L",
    "profit-and-loss": "P&L",
    "balance-sheet": "Balance Sheet",
    "trial-balance": "Trial Balance",
    "general-ledger": "General Ledger",
    "gl": "General Ledger",
    "reconciliations": "Reconciliations",
    "vendor-1099": "Vendor 1099",
    "adjustment-log": "Adjustment Log",
    "open-questions": "Open Questions",
    "summary": "Summary",
    "checks": "Checks",
    "source-index": "Source Index",
    "audit-log": "Audit Log",
    "recognition-schedules": "Recognition Schedules",
    "outstanding-balances": "Outstanding Balances",
    "receivables-payables-aging": "Receivables Payables Aging",
    "external-support": "External Support",
    "control-reconciliation": "Control Reconciliation",
    "accrual-adjustments": "Accrual Adjustments",
    "accounting-coverage": "Accounting Coverage",
}

_ACCRUAL_SHEETS = ("recognition-schedules", "outstanding-balances", "receivables-payables-aging", "external-support",
                   "control-reconciliation", "accrual-adjustments", "accounting-coverage")

_SHEET_ALIASES: dict[str, str] = {
    key: key for key in _SHEET_NAMES
} | {
    "p&l": "pnl",
    "pl": "pnl",
    "profit-loss": "pnl",
    "bs": "balance-sheet",
    "tb": "trial-balance",
    "reconciliation": "reconciliations",
    "vendor1099": "vendor-1099",
    "1099": "vendor-1099",
    "questions": "open-questions",
    "audit": "audit-log",
}


def _render_account_name(account: str, presentation: dict | None = None) -> str:
    """Render internal account names for accountant-facing workbook output."""
    return chart_presentation.label(account, presentation or {})


def _amount_text(amount: Any) -> str:
    if isinstance(amount, Decimal):
        return str(amount)
    return str(amount) if amount is not None else ""


def _account_type(account: str) -> str:
    return account.split(":", 1)[0] if account else ""


def _account_detail(account: str) -> str:
    return account.rsplit(":", 1)[-1] if account else ""


def _split_sheet_names(value: str | list[str] | tuple[str, ...] | None) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        raw_items = value.split(",")
    else:
        raw_items = list(value)
    return [str(item).strip() for item in raw_items if str(item).strip()]


def _sheet_key(value: str) -> str:
    normalized = value.strip().lower().replace("_", "-").replace(" ", "-")
    key = _SHEET_ALIASES.get(normalized)
    if key is None:
        valid = ", ".join(sorted({k for k in _SHEET_NAMES if k != "profit-and-loss"}))
        raise ValueError(f"Unknown sheet {value!r}. Valid sheets: {valid}")
    if key == "profit-and-loss":
        return "pnl"
    if key == "gl":
        return "general-ledger"
    return key


def _resolve_sheet_keys(
    sheets: str | list[str] | tuple[str, ...] | None,
    exclude_sheets: str | list[str] | tuple[str, ...] | None,
) -> list[str]:
    if sheets:
        selected = [_sheet_key(item) for item in _split_sheet_names(sheets)]
    else:
        selected = list(_DEFAULT_SHEETS)
    excluded = {_sheet_key(item) for item in _split_sheet_names(exclude_sheets)}
    return [key for key in selected if key not in excluded]

# ---------------------------------------------------------------------------
# Data structures
# ---------------------------------------------------------------------------


@dataclass
class SanityCheck:
    """One sanity-check result."""

    check: str  # machine-readable name
    status: str  # "pass" | "warn" | "fail"
    detail: str  # plain-English description


@dataclass
class SanityResult:
    """Result of the full sanity-check suite."""

    checks: list[SanityCheck] = field(default_factory=list)

    @property
    def has_failures(self) -> bool:
        return any(c.status == "fail" for c in self.checks)

    @property
    def has_warnings(self) -> bool:
        return any(c.status == "warn" for c in self.checks)

    def to_dict(self) -> dict:
        return {
            "checks": [
                {"check": c.check, "status": c.status, "detail": c.detail}
                for c in self.checks
            ],
            "has_failures": self.has_failures,
            "has_warnings": self.has_warnings,
        }

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), indent=2)


@dataclass
class PackageResult:
    """Result of a generate_accountant_package() call."""

    output_dir: Path
    csv_files: list[Path] = field(default_factory=list)
    xlsx_file: Optional[Path] = None
    xlsx_available: bool = False
    sanity: Optional[SanityResult] = None
    override_used: bool = False
    error: Optional[str] = None

    @property
    def success(self) -> bool:
        return self.error is None


@dataclass(frozen=True)
class XlsxSheet:
    """Worksheet rows plus Excel-specific rendering metadata."""

    name: str
    rows: list[list[str | Decimal]]
    table: bool = False
    tab_color: str = ""
    formula_columns: frozenset[int] = frozenset()
    numeric_columns: frozenset[int] = frozenset()
    total_label_column: Optional[int] = None
    total_label: str = "Account Total"
    autofilter: bool = True
    wrap_columns: frozenset[int] = frozenset()


# ---------------------------------------------------------------------------
# Sanity checks
# ---------------------------------------------------------------------------


def _count_open_queue_items(entity_path: Path) -> int:
    """Count every unresolved review item through the canonical queue reader."""
    entity = load_entity(entity_path)
    actionable = {*ACTIONABLE_QUEUE_STATUSES, "staged", "duplicate-candidate"}
    count = sum(
        1 for item in list_queue_items(entity)
        if str(item.get("status") or "") in actionable
    )
    quarantine = entity_path / "review-queue" / "quarantine"
    if quarantine.is_dir():
        count += len(list(quarantine.glob("*.error.json")))
    return count


def _run_equity_check(entity_path: Path, to_date: date) -> SanityCheck:
    """Check: assets == liabilities + equity on the balance sheet."""
    try:
        bs = balance_sheet(entity_path, to_date, journal=True)
        total_assets = bs.totals.get("total_assets", Decimal("0.00"))
        total_le = bs.totals.get("total_liabilities_and_equity", Decimal("0.00"))
        diff = abs(total_assets - total_le)
        if diff < Decimal("0.01"):
            return SanityCheck(
                check="equity_reconciliation",
                status="pass",
                detail=(
                    f"The balance sheet is in balance as of {to_date}: "
                    f"assets equal liabilities plus equity ({total_assets:,.2f})."
                ),
            )
        else:
            return SanityCheck(
                check="equity_reconciliation",
                status="fail",
                detail=(
                    f"The balance sheet does not balance as of {to_date}: "
                    f"assets are {total_assets:,.2f} but liabilities plus equity are "
                    f"{total_le:,.2f} (difference: {diff:,.2f})."
                ),
            )
    except Exception as exc:
        return SanityCheck(
            check="equity_reconciliation",
            status="fail",
            detail=f"Could not compute balance sheet: {exc}",
        )


def _run_queue_empty_check(entity_path: Path) -> SanityCheck:
    """Check: no open review-queue items."""
    count = _count_open_queue_items(entity_path)
    if count == 0:
        return SanityCheck(
            check="queue_empty",
            status="pass",
            detail="There are no items waiting for review in the queue.",
        )
    else:
        return SanityCheck(
            check="queue_empty",
            status="fail",
            detail=(
                f"There are {count} item(s) waiting for review in the queue. "
                "Review and confirm all items before generating the final export, "
                "or use --override to proceed anyway."
            ),
        )


def _run_reconciliation_clean_check(entity_path: Path) -> SanityCheck:
    """Check that reconciliation evidence exists and has no unresolved state."""
    try:
        records = list_discrepancies(entity_path)
        if not records:
            return SanityCheck(
                check="reconciliation_clean",
                status="fail",
                detail=(
                    "No reconciliation records were found. Reconcile each source account "
                    "before generating the final export."
                ),
            )

        unsafe = [
            record for record in records
            if record.get("status") in {"open", "source-inconsistent"}
            or (
                record.get("source_integrity_residual") not in (None, "")
                and abs(Decimal(str(record["source_integrity_residual"]))) >= Decimal("0.01")
            )
        ]
        missing_integrity = [
            record for record in records
            if record.get("status") == "clean"
            and record.get("source_integrity_residual") in (None, "")
        ]
        if unsafe:
            accts = [str(r.get("account", "?")) for r in unsafe[:3]]
            more = f" (and {len(unsafe) - 3} more)" if len(unsafe) > 3 else ""
            return SanityCheck(
                check="reconciliation_clean",
                status="fail",
                detail=(
                    f"There are {len(unsafe)} unresolved or source-inconsistent reconciliation(s): "
                    + ", ".join(accts) + more + ". "
                    "Resolve the source data or books difference before delivering the final export."
                ),
            )
        if missing_integrity:
            return SanityCheck(
                check="reconciliation_clean",
                status="fail",
                detail=(
                    f"{len(missing_integrity)} clean balance match(es) lack source-period integrity evidence. "
                    "Re-run reconciliation with the source opening balance and signed activity total."
                ),
            )
        return SanityCheck(
            check="reconciliation_clean",
            status="pass",
            detail="All reconciliation records are clean or resolved, with source-period integrity checked.",
        )
    except Exception as exc:
        return SanityCheck(
            check="reconciliation_clean",
            status="fail",
            detail=f"Could not check reconciliation records: {exc}",
        )


def _load_entity_config(entity_path: Path) -> dict[str, Any]:
    entity_json = entity_path / "entity.json"
    try:
        data = json.loads(entity_json.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (json.JSONDecodeError, OSError):
        return {}


def _run_entity_metadata_check(entity_path: Path) -> SanityCheck:
    """Check: jurisdiction context exists for accountant review."""
    config = _load_entity_config(entity_path)
    missing = [
        label
        for key, label in (
            ("country", "country"),
            ("tax_jurisdiction", "tax jurisdiction"),
            ("operating_currency", "operating currency"),
        )
        if not str((_company_currency(config) if key == "operating_currency" else config.get(key)) or "").strip()
    ]
    if missing:
        return SanityCheck(
            check="entity_metadata",
            status="warn",
            detail=(
                "Entity setup is missing "
                + ", ".join(missing)
                + ". Add this context before relying on the accountant export."
            ),
        )
    return SanityCheck(
        check="entity_metadata",
        status="pass",
        detail=(
            "Entity jurisdiction context is present: "
            f"{config.get('country')} / {config.get('tax_jurisdiction')}, "
            f"currency {_company_currency(config)}."
        ),
    )


def _run_indirect_tax_scope_check(entity_path: Path) -> SanityCheck:
    """Check: VAT/GST/sales-tax applicability is only flagged, not calculated."""
    config = _load_entity_config(entity_path)
    indirect_tax = config.get("indirect_tax")
    tax_type = ""
    registered = False
    if isinstance(indirect_tax, dict):
        registered = bool(indirect_tax.get("registered"))
        tax_type = str(indirect_tax.get("type") or "").strip().upper()
    if registered or tax_type:
        label = tax_type or "indirect tax"
        return SanityCheck(
            check="indirect_tax_scope",
            status="warn",
            detail=(
                f"This entity is marked as {label}-registered/applicable. "
                f"{product_name()} does not calculate, file, or advise on VAT, GST, sales tax, "
                "reverse charge, recoverability, or invoice requirements. Have a local "
                "accountant review the treatment."
            ),
        )
    return SanityCheck(
        check="indirect_tax_scope",
        status="pass",
        detail="No VAT/GST/sales-tax registration is marked in entity.json.",
    )


def _company_currency(config: dict) -> str:
    """The canonical books currency, including the documented USD default."""
    from ..currency import company_currency
    if config.get("currency") is not None:
        return company_currency(config)
    return str(config.get("operating_currency") or company_currency(config)).strip().upper()


def _run_currency_scope_check(entity_path: Path) -> SanityCheck:
    """Check: flag transaction currencies outside the operating currency."""
    config = _load_entity_config(entity_path)
    # The canonical currency wins; older companies can still carry only operating_currency.
    operating_currency = _company_currency(config)
    if not operating_currency:
        return SanityCheck(
            check="currency_scope",
            status="warn",
            detail="No operating currency is set in entity.json.",
        )

    entries: list[Any]
    store_path = default_store_path(entity_path)
    if store_path.exists():
        try:
            entries = LedgerStore(store_path).load_entries()
        except Exception as exc:
            return SanityCheck(
                check="currency_scope",
                status="warn",
                detail=f"Could not inspect ledger store currencies: {exc}",
            )
    else:
        books_path = entity_path / "books.beancount"
        try:
            parsed = parse_ledger(books_path.read_text(encoding="utf-8"))
            entries = list(parsed.get("entries", []))
        except Exception as exc:
            return SanityCheck(
                check="currency_scope",
                status="warn",
                detail=f"Could not inspect ledger currencies: {exc}",
            )

    currencies = sorted({
        posting.currency
        for entry in entries
        for posting in entry.postings
        if posting.currency
    })
    extra = [currency for currency in currencies if currency != operating_currency]
    if extra:
        return SanityCheck(
            check="currency_scope",
            status="warn",
            detail=(
                f"The ledger contains currencies outside the operating currency "
                f"{operating_currency}: {', '.join(extra)}. {product_name()} preserves these "
                "amounts but does not calculate foreign-exchange gains/losses or "
                "multi-currency reporting."
            ),
        )
    return SanityCheck(
        check="currency_scope",
        status="pass",
        detail=f"All inspected ledger postings use the operating currency {operating_currency}.",
    )


def _run_payroll_reports_check(entity_path: Path, from_date: date, to_date: date) -> SanityCheck:
    """Check: payroll provider reports are present when payroll is enabled."""
    config = _load_entity_config(entity_path)
    payroll = config.get("payroll")
    if not isinstance(payroll, dict) or not payroll.get("enabled"):
        return SanityCheck(
            check="payroll_reports",
            status="pass",
            detail="Payroll is not marked as enabled in entity.json.",
        )

    spec = provider_spec(str(payroll.get("provider") or "other"))
    payroll_dir = entity_path / "ingestion" / "payroll"
    candidates = []
    if payroll_dir.is_dir():
        candidates = [
            path for path in payroll_dir.iterdir()
            if path.is_file()
            and not path.name.startswith(".")
            and path.suffix.lower() in {".csv", ".xlsx", ".xls", ".pdf", ".json"}
        ]

    if not candidates:
        return SanityCheck(
            check="payroll_reports",
            status="warn",
            detail=(
                f"Payroll is enabled with {spec.display_name}, but no payroll report files "
                f"were found in ingestion/payroll for {from_date} to {to_date}. "
                f"{spec.report_hint} Payroll journal entries should be draft/accountant-confirmed; "
                f"{product_name()} does not calculate wages, withholdings, benefits, taxes, or filings."
            ),
        )

    return SanityCheck(
        check="payroll_reports",
        status="warn",
        detail=(
            f"Found {len(candidates)} payroll report file(s) in ingestion/payroll for "
            f"{spec.display_name}. Review them before confirming any draft payroll journal entries; "
            f"{product_name()} does not calculate payroll or compliance obligations."
        ),
    )


def _run_yoy_pnl_check(
    entity_path: Path,
    from_date: date,
    to_date: date,
) -> SanityCheck:
    """Check year-over-year P&L variance when prior-period data exists."""
    no_prior_detail = (
        f"No prior-year P&L transaction history is available in {product_name()} for "
        "year-over-year comparison. QuickBooks reference exports or opening "
        "balance snapshots may still exist, but this check only compares "
        f"{product_name()} ledger activity."
    )
    period_days = (to_date - from_date).days + 1
    prior_to = date(from_date.year - 1, from_date.month, from_date.day) - __import__("datetime").timedelta(days=1)
    prior_from = date(
        prior_to.year,
        prior_to.month - (period_days // 30) if period_days // 30 < prior_to.month else 1,
        1,
    )
    # Simplify: use same calendar span one year earlier
    try:
        import calendar
        prior_from = date(from_date.year - 1, from_date.month, from_date.day)
        prior_to = date(to_date.year - 1, to_date.month, to_date.day)
    except ValueError:
        # Edge case: Feb 29 in a leap year
        prior_from = from_date.replace(year=from_date.year - 1)
        prior_to = to_date.replace(year=to_date.year - 1)

    try:
        current_pnl = profit_and_loss(entity_path, from_date, to_date)
        prior_pnl = profit_and_loss(entity_path, prior_from, prior_to)
    except Exception:
        return SanityCheck(
            check="yoy_pnl_variance",
            status="warn",
            detail=no_prior_detail,
        )

    # Check if prior period has any data
    prior_income = prior_pnl.sections[0]["total"] if prior_pnl.sections else Decimal("0.00")
    prior_expense = prior_pnl.sections[1]["total"] if len(prior_pnl.sections) > 1 else Decimal("0.00")

    if prior_income == Decimal("0.00") and prior_expense == Decimal("0.00"):
        return SanityCheck(
            check="yoy_pnl_variance",
            status="warn",
            detail=no_prior_detail,
        )

    # Compare category-level moves
    current_by_cat: dict[str, Decimal] = {}
    for section in current_pnl.sections:
        for row in section.get("rows", []):
            current_by_cat[row["label"]] = row.get("amount", Decimal("0.00"))

    prior_by_cat: dict[str, Decimal] = {}
    for section in prior_pnl.sections:
        for row in section.get("rows", []):
            prior_by_cat[row["label"]] = row.get("amount", Decimal("0.00"))

    flagged: list[str] = []
    for cat, cur_amt in current_by_cat.items():
        prior_amt = prior_by_cat.get(cat, Decimal("0.00"))
        if prior_amt != Decimal("0.00"):
            pct_change = abs(cur_amt - prior_amt) / abs(prior_amt) * 100
            if pct_change > Decimal("25"):
                direction = "up" if cur_amt > prior_amt else "down"
                flagged.append(f"{cat} ({direction} {pct_change:.0f}%)")

    if flagged:
        return SanityCheck(
            check="yoy_pnl_variance",
            status="warn",
            detail=(
                "The following categories moved more than 25% compared to the same period "
                f"last year: {'; '.join(flagged[:5])}."
                + (" (and more)" if len(flagged) > 5 else "")
            ),
        )
    return SanityCheck(
        check="yoy_pnl_variance",
        status="pass",
        detail="No category moved more than 25% compared to the same period last year.",
    )


def _recorded_net_income_through(entity_path: Path, day: date) -> Decimal:
    """Cumulative net income of the recorded ledger through ``day``."""
    from .cache import open_cache
    from .statements import _account_balances_as_of, _is_expense, _is_income
    conn = open_cache(entity_path)
    try:
        balances = _account_balances_as_of(conn, day)
    finally:
        conn.close()
    return sum((-bal for acc, bal in balances.items() if _is_income(acc)), Decimal("0.00")) \
        - sum((bal for acc, bal in balances.items() if _is_expense(acc)), Decimal("0.00"))


def _keeps_accrual_records(entity_path: Path) -> bool:
    """True for a cash-default company that turned accrual on and now holds accrual records."""
    from ..accrual import scope
    entity = load_entity(entity_path)
    if scope.capability(entity) != 1:
        return False
    from .cache import open_cache
    from .statements import has_accrual_records
    conn = open_cache(entity_path)
    try:
        return has_accrual_records(conn)
    finally:
        conn.close()


def run_sanity_checks(
    entity_path: Path | str,
    from_date: date,
    to_date: date,
) -> SanityResult:
    """Run the full sanity-check suite.

    Returns a :class:`SanityResult` whose ``has_failures`` attribute is True
    when any check has status "fail".  Exit code 0 only when no failures.
    """
    entity_path = Path(entity_path)
    checks: list[SanityCheck] = [
        _run_entity_metadata_check(entity_path),
        _run_indirect_tax_scope_check(entity_path),
        _run_currency_scope_check(entity_path),
        _run_payroll_reports_check(entity_path, from_date, to_date),
        _run_yoy_pnl_check(entity_path, from_date, to_date),
        _run_equity_check(entity_path, to_date),
        _run_queue_empty_check(entity_path),
        _run_reconciliation_clean_check(entity_path),
    ]
    from ..accrual import scope
    started = scope.tracking_start(load_entity(entity_path))
    before_start = bool(started and to_date.isoformat() < started)  # a plain cash period: no accrual record exists yet
    if not before_start and (load_entity(entity_path).basis == "accrual" or _keeps_accrual_records(entity_path)):
        from ..accrual.reports import report
        try:
            issues = report(load_entity(entity_path), "reconciliation", as_of=to_date)["issues"]
            checks.append(SanityCheck("accrual_support", "fail" if issues else "pass",
                                      "; ".join(i["message"] for i in issues) if issues else "Accrual control balances, recognition, and reversals reconcile exactly."))
        except ValueError as exc:
            checks.append(SanityCheck("accrual_support", "fail", str(exc)))
    return SanityResult(checks=checks)


# ---------------------------------------------------------------------------
# Sheet data builders
# ---------------------------------------------------------------------------


_DERIVED_CASH_EXCLUDED = ("balance-sheet", "trial-balance", "summary", "checks", *_ACCRUAL_SHEETS)


@dataclass
class ViewPlan:
    """Which view an export shows, and how each statement sheet is produced."""

    view: str  # the view the export shows
    default: str  # the company's default view
    derived_cash: bool = False  # the cash view is derived from accrual records (profit and loss only)
    override: Optional[str] = None  # accrual view on a company whose default view is cash
    tracking_start: Optional[str] = None
    labelled: bool = False  # the cover names the view (a company that turned accrual on later, or a non-default view)
    error: Optional[str] = None


def _plan_view(entity_path: Path, view: Optional[str]) -> ViewPlan:
    """Decide the view of an export. A company with no accrual capability keeps its one view and its exact output."""
    from ..accrual import scope
    from .cache import open_cache
    from .statements import NO_ACCRUAL_VIEW, has_accrual_records
    if view not in (None, "cash", "accrual"):
        return ViewPlan(view="", default="", error="--basis must be cash or accrual.")
    entity = load_entity(entity_path)
    default = scope.default_view(entity)
    capable = scope.capability(entity) == 1
    tracking = scope.tracking_start(entity)
    effective = view or default
    if not capable:
        if effective == "accrual" and default != "accrual":
            return ViewPlan(view=effective, default=default, error=NO_ACCRUAL_VIEW)
        return ViewPlan(view=effective, default=default, derived_cash=effective == "cash" and default == "accrual",
                        labelled=effective != default)
    conn = open_cache(entity_path)
    try:
        records = has_accrual_records(conn)
    finally:
        conn.close()
    derived = effective == "cash" and (default == "accrual" or records)
    override = "accrual" if effective == "accrual" and default == "cash" else None
    # Turning accrual on alone changes nothing a person sees, so the cover names the view only when it can differ from the recorded books.
    labelled = bool(derived or override or effective != default or (tracking and default == "accrual"))
    return ViewPlan(view=effective, default=default, derived_cash=derived, override=override, tracking_start=tracking, labelled=labelled)


def _view_cover_rows(plan: ViewPlan) -> list[list[str]]:
    if not plan.labelled:
        return []
    if plan.derived_cash:
        rows = [["Report view", "Cash view (derived from the accrual records; income and expense when money moves)"],
                ["Default view", plan.default.title() + " view"],
                ["Not shown on the cash view", "Balance Sheet, Trial Balance, Summary, Checks and the accrual sheets: balances such as "
                                               "receivables and payables have no cash form"]]
    elif plan.view == "accrual":
        since = f" (accrual figures start on {plan.tracking_start})" if plan.tracking_start else ""
        rows = [["Report view", "Accrual view" + since], ["Default view", plan.default.title() + " view"]]
    else:
        rows = [["Report view", "Cash view (the recorded books)"], ["Default view", plan.default.title() + " view"]]
    return [[], *rows]


def _cover_basis(entity_path: Path, to_date: date) -> str:
    """The cover basis. A company that turned accrual on later and holds accrual records shows the same mixed label
    as the tax Read Me and manifest; every other company keeps its basis text."""
    from .cache import open_cache
    from .statements import has_accrual_records
    from ..accrual.scope import capability, tracking_start
    from ..taxmap import book_basis
    entity = load_entity(entity_path)
    conn = open_cache(entity_path)
    try:
        label = book_basis(conn, entity.entity_config, to_date)[1]
        # A cash-default company that keeps accrual records shows its recorded balances, not cash balances.
        recorded = (not label and entity.basis == "cash" and capability(entity.entity_config) == 1
                    and has_accrual_records(conn))
    finally:
        conn.close()
    started = tracking_start(entity.entity_config)
    if started and to_date.isoformat() < started:
        return "Cash basis"  # a period that ends before the tracking start is a plain cash period
    if recorded:
        return "As recorded (cash view default)"
    return label or entity.basis.title() + " basis"


def _cover_tax_method(entity_path: Path) -> list[list[str]]:
    """One cover row when a tax method is recorded; none otherwise, so other covers stay as they were."""
    from ..taxview import active_method
    method = active_method(load_entity(entity_path).entity_config)
    if not method:
        return []
    return [["Tax method", f"{method.title()} method: books tax map and books tax export use the {method} view"]]


def _build_cover_rows(
    entity_path: Path,
    entity_name: str,
    from_date: date,
    to_date: date,
    sanity: SanityResult,
    override_used: bool,
    view_rows: Optional[list[list[str]]] = None,
) -> list[list[str]]:
    """Build cover/README sheet rows."""
    rows: list[list[str]] = [
        ["Field", "Value"],
        ["Business", entity_name],
        ["Period start", str(from_date)],
        ["Period end", str(to_date)],
        ["Generated", datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")],
        ["Source", str(entity_path)],
        ["Accounting basis", _cover_basis(entity_path, to_date)],
        *_cover_tax_method(entity_path),
        [],
        ["Sheet index", ""],
        ["1. Cover", "This sheet"],
        ["2. P&L", "Revenue and expenses for the period"],
        ["3. Balance Sheet", "Assets, liabilities, and equity as of the period end"],
        ["4. Trial Balance", "All account balances as of the period end"],
        ["5. General Ledger", "Every posted transaction in the period"],
        ["6. Reconciliations", "Account reconciliation status"],
        ["7. Vendor 1099", "Vendor totals and potential 1099 candidates"],
        ["8. Adjustment Log", "Corrected and reversed entries"],
        ["9. Open Questions", "Structured questions and owner responses for accountant review"],
        [],
        ["Sanity checks", ""],
    ]
    for c in sanity.checks:
        rows.append([c.check, f"[{c.status.upper()}] {c.detail}"])
    rows.extend(view_rows or [])
    if override_used:
        rows.append([])
        rows.append([
            "Note",
            "This export was generated with --override. One or more sanity checks "
            "did not pass. Review the checks above before delivering.",
        ])
    return rows


def _statement_to_rows(result: StatementResult) -> list[list[str]]:
    """Flatten a StatementResult into CSV-compatible rows."""
    rows: list[list[str]] = []

    if result.kind == "trial_balance":
        # TB has debit/credit split in meta
        rows.append(["Account", "Debit", "Credit"])
        raw_rows = result.meta.get("raw_rows", [])
        for r in raw_rows:
            debit = str(r["debit"]) if r["debit"] > 0 else ""
            credit = str(r["credit"]) if r["credit"] > 0 else ""
            rows.append([r["label"], debit, credit])
        # Totals
        rows.append([])
        rows.append([
            "Totals",
            str(result.totals.get("total_debits", "0.00")),
            str(result.totals.get("total_credits", "0.00")),
        ])
        return _with_statement_metadata(rows, result)

    if result.kind in ("pnl", "balance_sheet"):
        rows.append(["Category", "Account", "Amount"])
        for section in result.sections:
            rows.append([section.get("label", ""), "", ""])
            for row in section.get("rows", []):
                amt = row.get("amount")
                rows.append(["", row.get("label", ""), str(amt) if amt is not None else ""])
            total = section.get("total")
            if total is not None:
                rows.append(["", section.get("total_label", "Total"), str(total)])
            rows.append([])
        # Overall totals
        if result.totals:
            rows.append(["Summary totals", "", ""])
            for k, v in result.totals.items():
                rows.append(["", k.replace("_", " ").title(), str(v)])
        return _with_statement_metadata(rows, result)

    if result.kind == "general_ledger":
        rows.append([
            "Account Type",
            "Account",
            "Account Detail",
            "Date",
            "Counterparty",
            "Memo",
            "Source ID",
            "Entry Type",
            "Amount",
        ])
        for section in result.sections:
            account_label = section.get("label", "")
            for row in section.get("rows", []):
                label = row.get("label", "")
                # label is "date  |  payee  |  narration" — split it
                parts = [p.strip() for p in label.split("  |  ")]
                entry_date = parts[0] if parts else ""
                if len(parts) >= 3:
                    payee = parts[1]
                    memo = "  |  ".join(parts[2:])
                elif len(parts) == 2:
                    payee = ""
                    memo = parts[1]
                else:
                    payee = ""
                    memo = label
                amt = row.get("amount")
                rows.append([
                    _account_type(section["account"]),
                    account_label,
                    _account_detail(section["account"]),
                    entry_date,
                    payee,
                    memo,
                    "",
                    "Posted",
                    str(amt) if amt is not None else "",
                ])
            total = section.get("total")
            if total is not None:
                rows.append(["", account_label, "", "", "", "Account Total", "", "Account Total", str(total)])
            rows.append([])
        return rows

    # Generic fallback
    rows.append(["Section", "Account", "Amount"])
    for section in result.sections:
        rows.append([section.get("label", ""), "", ""])
        for row in section.get("rows", []):
            amt = row.get("amount")
            rows.append(["", row.get("label", ""), str(amt) if amt is not None else ""])
    return rows


def _with_statement_metadata(rows, result):
    if result.meta.get("view_label"):
        rows.extend([[], ["Report metadata", "Basis", result.meta["view_label"]],
                     ["Report metadata", "Tie-out", json.dumps(result.meta.get("tie_out"), sort_keys=True)],
                     ["Report metadata", "Unresolved issues", json.dumps(result.meta.get("unresolved_issues", []), sort_keys=True)]])
    elif result.meta.get("basis") == "accrual":
        rows.extend([[], ["Report metadata", "Basis", "Accrual basis"],
                     ["Report metadata", "Coverage", json.dumps(result.meta.get("coverage"), sort_keys=True)],
                     ["Report metadata", "Unresolved issues", json.dumps(result.meta.get("unresolved_issues", []), sort_keys=True)]])
    return rows


def _entry_source_id(entry: Any) -> str:
    for key, value in getattr(entry, "meta", ()):
        if key == "source-id":
            return value
    return ""


def _entry_type(entry: Any) -> str:
    meta = dict(getattr(entry, "meta", ()))
    if meta.get("reverses"):
        return "Reversal"
    if meta.get("correction-of"):
        return "Correction"
    if str(_entry_source_id(entry)).startswith("open"):
        return "Opening"
    return "Posted"


def _parse_entries_for_period(entity_path: Path, from_date: date, to_date: date) -> list[Any]:
    entries = _parse_all_entries(entity_path)
    return [
        entry for entry in entries
        if from_date <= entry.date <= to_date
    ]


def _parse_all_entries(entity_path: Path) -> list[Any]:
    store_path = default_store_path(entity_path)
    if store_path.exists():
        try:
            return LedgerStore(store_path).load_entries()
        except Exception as exc:
            raise ValueError(f"Could not read canonical ledger store: {exc}") from exc
    books_path = entity_path / "books.beancount"
    if not books_path.exists():
        return []
    parsed = parse_ledger(books_path.read_text(encoding="utf-8"))
    return list(parsed.get("entries", []))


def _build_general_ledger_rows(
    entity_path: Path,
    from_date: date,
    to_date: date,
    entries: Optional[list[Any]] = None,
) -> list[list[str]]:
    """Build accountant-reviewable GL rows with source metadata."""
    rows: list[list[str]] = [
        [
            "Account Type",
            "Account",
            "Account Detail",
            "Date",
            "Counterparty",
            "Memo",
            "Source ID",
            "Entry Type",
            "Amount",
        ],
    ]
    presentation = chart_presentation.for_entity(entity_path)
    rows_by_account: dict[str, list[list[str]]] = {}

    try:
        period_entries = entries if entries is not None else _parse_entries_for_period(entity_path, from_date, to_date)
    except Exception:
        return _statement_to_rows(general_ledger(entity_path, from_date, to_date))

    for entry in period_entries:
        source_id = _entry_source_id(entry)
        entry_type = _entry_type(entry)
        payee = entry.payee or ""
        memo = entry.narration or ""
        for posting in entry.postings:
            rendered_account = _render_account_name(posting.account, presentation)
            rows_by_account.setdefault(posting.account, []).append([
                _account_type(posting.account),
                rendered_account,
                _account_detail(posting.account),
                str(entry.date),
                payee,
                memo,
                source_id,
                entry_type,
                _amount_text(posting.amount),
            ])

    for account in sorted(rows_by_account):
        acct_rows = rows_by_account[account]
        rows.extend(acct_rows)
        total = sum((Decimal(r[8]) for r in acct_rows if r[8]), Decimal("0.00"))
        rows.append(["", _render_account_name(account, presentation), "", "", "", "Account Total", "", "Account Total", str(total)])
        rows.append([])

    return rows


def _reconciliation_source(record: dict[str, Any]) -> str:
    refs = record.get("source_evidence_refs")
    if isinstance(refs, list):
        sources = sorted({ref for ref in refs if isinstance(ref, str) and ref})
        if sources:
            return "; ".join(sources)
    return str(
        record.get("source_file")
        or record.get("source_path")
        or record.get("statement_file")
        or record.get("import_source")
        or ""
    )


def _reconciliation_review_status(status: str, difference: Any) -> str:
    normalized = str(status or "").strip().lower()
    try:
        diff = abs(Decimal(str(difference or "0")))
    except Exception:
        diff = Decimal("0.00")
    if normalized in {"clean", "pass"} and diff < Decimal("0.01"):
        return "PASS"
    if normalized == "resolved":
        return "RESOLVED"
    return "REVIEW"


def _build_reconciliation_rows(entity_path: Path) -> list[list[str]]:
    """Build reconciliation sheet rows from all discrepancy records."""
    records = list_discrepancies(entity_path)
    rows: list[list[str]] = [
        [
            "Account",
            "As Of",
            "Ledger Balance",
            "Source Balance",
            "Difference",
            "Reconciliation Status",
            "Review Status",
            "Source",
            "Notes",
        ],
    ]
    for r in records:
        status = str(r.get("status", ""))
        rows.append([
            r.get("account", ""),
            r.get("as_of", ""),
            r.get("ledger_balance", ""),
            r.get("source_balance", ""),
            r.get("discrepancy", ""),
            status,
            _reconciliation_review_status(status, r.get("discrepancy", "")),
            _reconciliation_source(r),
            "; ".join(r.get("causes", [])),
        ])
    if not records:
        rows.append(["(no reconciliation records)", "", "", "", "", "not provided", "REVIEW", "", ""])
    return rows


def _build_vendor_1099_rows(
    entity_path: Path,
    from_date: date,
    to_date: date,
    threshold: Optional[Decimal] = None,
    entries: Optional[list[Any]] = None,
) -> list[list[str]]:
    """Build vendor 1099 sheet rows from GL expense postings.

    Each payment counts toward the calendar year of its date, and each year is
    compared with that year's threshold. A non-None `threshold` replaces the
    table for every year (the entity.json override).
    """
    def _threshold_for(year: int) -> Decimal:
        return threshold if threshold is not None else threshold_1099_for_year(year)

    period_years = range(from_date.year, to_date.year + 1)
    period_thresholds = sorted({_threshold_for(y) for y in period_years})
    if len(period_thresholds) == 1:
        candidate_header = "1099 Candidate (if >= " + str(period_thresholds[0]) + ")"
    else:
        candidate_header = "1099 Candidate (if >= the threshold for the payment year)"

    try:
        period_entries = entries if entries is not None else _parse_entries_for_period(entity_path, from_date, to_date)
    except Exception:
        return [
            ["Vendor", "Net Paid", "1099 Candidate", "Gross Paid", "Adjustments", "Review Notes"],
            ["(could not compute general ledger)", "", ""],
        ]

    presentation = chart_presentation.for_entity(entity_path)
    vendor_totals: dict[str, dict[str, Any]] = {}
    entries_by_source_id = {
        source_id: entry
        for entry in period_entries
        if (source_id := _entry_source_id(entry))
    }

    def _vendor_bucket(vendor: str) -> dict[str, Any]:
        return vendor_totals.setdefault(
            vendor,
            {"gross": Decimal("0.00"), "adjustments": Decimal("0.00"), "accounts": set(), "by_year": {}},
        )

    def _add_year(bucket: dict[str, Any], entry: Any, amount: Decimal) -> None:
        by_year = bucket["by_year"]
        by_year[entry.date.year] = by_year.get(entry.date.year, Decimal("0.00")) + amount

    def _add_expense_accounts(bucket: dict[str, Any], entry: Any) -> None:
        accounts = bucket["accounts"]
        if isinstance(accounts, set):
            for posting in entry.postings:
                if posting.account.startswith("Expenses"):
                    accounts.add(_render_account_name(posting.account, presentation))

    for entry in period_entries:
        entry_type = _entry_type(entry)
        if entry_type == "Reversal":
            original_id = dict(getattr(entry, "meta", ())).get("reverses", "")
            original = entries_by_source_id.get(original_id)
            vendor = (getattr(original, "payee", None) or "").strip()
            if vendor:
                expense_amount = sum(
                    (posting.amount for posting in entry.postings if posting.account.startswith("Expenses")),
                    Decimal("0.00"),
                )
                bucket = _vendor_bucket(vendor)
                bucket["adjustments"] = bucket["adjustments"] + expense_amount
                _add_year(bucket, entry, expense_amount)
                _add_expense_accounts(bucket, entry)
            continue
        vendor = (entry.payee or "").strip()
        if not vendor:
            continue

        expense_amount = sum(
            (posting.amount for posting in entry.postings if posting.account.startswith("Expenses")),
            Decimal("0.00"),
        )
        if expense_amount == Decimal("0.00"):
            continue

        bucket = _vendor_bucket(vendor)
        if entry_type == "Correction":
            bucket["adjustments"] = bucket["adjustments"] + expense_amount
        else:
            bucket["gross"] = bucket["gross"] + expense_amount
        _add_year(bucket, entry, expense_amount)
        _add_expense_accounts(bucket, entry)

    rows: list[list[str]] = [
        ["Vendor", "Net Paid", candidate_header, "Gross Paid", "Adjustments", "Review Notes"],
    ]
    if not vendor_totals:
        rows.append(["(no vendor payments in expense accounts for this period)", "", "", "", "", ""])
        return rows

    def _net_paid(item: tuple[str, dict[str, Any]]) -> Decimal:
        values = item[1]
        return values["gross"] + values["adjustments"]

    for vendor, values in sorted(vendor_totals.items(), key=_net_paid, reverse=True):
        gross = values["gross"]
        adjustments = values["adjustments"]
        net = gross + adjustments
        accounts = values.get("accounts")
        account_note = ""
        if isinstance(accounts, set) and accounts:
            account_note = "Accounts: " + "; ".join(sorted(accounts))
        by_year: dict[int, Decimal] = values["by_year"]
        flagged_years = sorted(y for y, total in by_year.items() if total >= _threshold_for(y))
        candidate = "Yes" if flagged_years else "No"
        if len(period_thresholds) > 1:
            year_note = "; ".join(
                f"{y}: {by_year[y]} vs {_threshold_for(y)}" for y in sorted(by_year)
            )
            account_note = "; ".join(part for part in (account_note, "1099 by year " + year_note) if part)
        rows.append([vendor, str(net), candidate, str(gross), str(adjustments), account_note])

    rows.append([])
    rows.append([f"Note: 1099-candidate flag is informational only. Forms are NOT generated.", "", "", "", "", ""])
    return rows


def _entry_review_amount(entry: Any) -> Decimal:
    for prefix in ("Expenses", "Income"):
        amount = sum(
            (posting.amount for posting in entry.postings if posting.account.startswith(prefix)),
            Decimal("0.00"),
        )
        if amount != Decimal("0.00"):
            return amount
    return sum((posting.amount for posting in entry.postings), Decimal("0.00"))


def _entry_primary_category(entry: Any, presentation: dict | None = None) -> str:
    for posting in entry.postings:
        if posting.account.startswith(("Expenses", "Income")):
            return _render_account_name(posting.account, presentation)
    return ""


def _build_adjustment_log_rows(entity_path: Path, entries: Optional[list[Any]] = None) -> list[list[str]]:
    """Build adjustment log sheet rows by reconstructing reversal pairs.

    Uses reverses:/correction-of: metadata from parse_ledger to find pairs.
    Each pair is emitted exactly once (keyed on original entry source-id).
    """
    presentation = chart_presentation.for_entity(entity_path)
    rows: list[list[str]] = [
        [
            "Original ID",
            "Original Date",
            "Original Counterparty",
            "Original Amount",
            "Reversal ID",
            "Reversal Date",
            "Corrected ID",
            "Corrected Category",
            "Corrected Amount",
            "Trace Status",
            "Note",
        ],
    ]

    if entries is None:
        try:
            entries = _parse_all_entries(entity_path)
        except Exception as exc:
            rows.append([f"(could not parse ledger: {exc})", "", "", "", "", "", "", "", "", "REVIEW", ""])
            return rows

    # Build lookup: source-id -> entry
    by_source_id: dict[str, Any] = {}
    for entry in entries:
        for key, val in entry.meta:
            if key == "source-id":
                by_source_id[val] = entry
                break

    # Find reversal entries (have "reverses:" metadata)
    # and corrected entries (have "correction-of:" metadata)
    # Each reversal pair: original + reversing entry + (optional) corrected entry
    # We emit one row per original ID, deduplicating by original ID.
    seen_originals: set[str] = set()
    pair_rows: list[list[str]] = []

    for entry in entries:
        meta_dict: dict[str, str] = dict(entry.meta)
        reverses = meta_dict.get("reverses", "")
        correction_of = meta_dict.get("correction-of", "")

        if reverses:
            # This is a reversing entry; reverses = original source-id
            original_id = reverses
            if original_id in seen_originals:
                continue
            seen_originals.add(original_id)

            original = by_source_id.get(original_id)
            corrected = None
            for e2 in entries:
                m2 = dict(e2.meta)
                if m2.get("correction-of") == original_id:
                    corrected = e2
                    break

            reversal_date = str(entry.date)
            reversal_id = _entry_source_id(entry)
            corrected_id = _entry_source_id(corrected) if corrected is not None else ""
            corrected_category = _entry_primary_category(corrected, presentation) if corrected is not None else ""
            corrected_amount = _entry_review_amount(corrected) if corrected is not None else Decimal("0.00")
            trace_status = "COMPLETE" if original is not None and corrected is not None else "REVIEW"

            pair_rows.append([
                original_id,
                str(original.date) if original is not None else "",
                original.payee if original is not None and original.payee else "",
                str(_entry_review_amount(original)) if original is not None else "",
                reversal_id,
                reversal_date,
                corrected_id,
                corrected_category,
                str(corrected_amount) if corrected is not None else "",
                trace_status,
                corrected.narration if corrected is not None else entry.narration,
            ])

        elif correction_of:
            # This is a corrected entry; make sure we haven't already emitted via the reversing entry
            original_id = correction_of
            if original_id in seen_originals:
                continue
            seen_originals.add(original_id)

            original = by_source_id.get(original_id)
            reversal_date = ""
            reversal_id = ""
            # Find the reversing entry
            for e3 in entries:
                m3 = dict(e3.meta)
                if m3.get("reverses") == original_id:
                    reversal_date = str(e3.date)
                    reversal_id = _entry_source_id(e3)
                    break

            trace_status = "COMPLETE" if original is not None and reversal_id else "REVIEW"

            pair_rows.append([
                original_id,
                str(original.date) if original is not None else "",
                original.payee if original is not None and original.payee else "",
                str(_entry_review_amount(original)) if original is not None else "",
                reversal_id,
                reversal_date,
                _entry_source_id(entry),
                _entry_primary_category(entry, presentation),
                str(_entry_review_amount(entry)),
                trace_status,
                entry.narration,
            ])

    if pair_rows:
        rows.extend(pair_rows)
    else:
        rows.append(["(no reversals or corrections found in the ledger)", "", "", "", "", "", "", "", "", "PASS", ""])

    return rows


def _build_open_questions_rows(entity_path: Path) -> list[list[str]]:
    """Build owner/accountant questions from reports/open-questions.json when present."""
    oq_path = entity_path / "reports" / "open-questions.json"
    rows: list[list[str]] = [
        [
            "#",
            "Area",
            "Related Sheet",
            "Related Account",
            "Source ID",
            "Amount",
            "Question / Note",
            "Owner Response",
            "Status",
        ],
    ]
    if not oq_path.exists():
        rows.append(["", "General", "", "", "", "", "(no open questions file found)", "", "closed"])
        return rows
    try:
        data = json.loads(oq_path.read_text(encoding="utf-8"))
        if not isinstance(data, list) or not data:
            rows.append(["", "General", "", "", "", "", "(open questions file is empty)", "", "closed"])
            return rows
        for i, item in enumerate(data, 1):
            if isinstance(item, dict):
                rows.append([
                    str(i),
                    str(item.get("area", "General")),
                    str(item.get("related_sheet", "")),
                    str(item.get("account", item.get("related_account", ""))),
                    str(item.get("source_id", "")),
                    str(item.get("amount", "")),
                    str(item.get("question", "")),
                    str(item.get("owner_response", "")),
                    str(item.get("status", "")),
                ])
            else:
                rows.append([str(i), "General", "", "", "", "", str(item), "", "open"])
    except (json.JSONDecodeError, OSError) as exc:
        rows.append(["", "General", "", "", "", "", f"(could not read open questions: {exc})", "", "open"])
    return rows


def _find_row(rows: list[list[str]], *, col: int, value: str) -> int:
    for idx, row in enumerate(rows, start=1):
        if len(row) > col and row[col] == value:
            return idx
    return 0


def _find_amount(rows: list[list[str]], *, label_col: int, amount_col: int, label: str) -> Decimal:
    for row in rows:
        if len(row) > max(label_col, amount_col) and row[label_col] == label:
            try:
                return Decimal(str(row[amount_col]))
            except Exception:
                return Decimal("0.00")
    return Decimal("0.00")


def _last_data_row(rows: list[list[str]]) -> int:
    last = 1
    for idx, row in enumerate(rows, start=1):
        if any(str(cell).strip() for cell in row):
            last = idx
    return last


def _build_summary_rows(
    entity_name: str,
    entity_config: dict[str, Any],
    from_date: date,
    to_date: date,
    sanity: SanityResult,
    override_used: bool,
    pnl_rows: list[list[str]],
    bs_rows: list[list[str]],
    opening_cumulative_net_income: Decimal,
    gl_rows: Optional[list[list[str]]] = None,
    recon_rows: Optional[list[list[str]]] = None,
    vendor_rows: Optional[list[list[str]]] = None,
    open_question_rows: Optional[list[list[str]]] = None,
    formulas: bool = True,
    closing_cumulative_net_income: Decimal | None = None,
    accounting_basis_text: Optional[str] = None,
    tracking_start: Optional[str] = None,
) -> list[list[str]]:
    """Build accountant summary rows.

    XLSX uses formulas for reviewability; CSV uses static values for portability.
    """
    status = "PASS"
    if sanity.has_failures:
        status = "OVERRIDE" if override_used else "FAIL"
    elif sanity.has_warnings:
        status = "WARN"

    pnl_net_row = _find_row(pnl_rows, col=1, value="Net Income")
    net_income = _find_amount(pnl_rows, label_col=1, amount_col=2, label="Net Income")
    ending_cash = sum(
        (
            Decimal(row[2])
            for row in bs_rows
            if len(row) > 2
            and row[1].startswith(("Assets › Bank", "Assets › Cash"))
            and row[2]
        ),
        Decimal("0.00"),
    )
    gl_posting_count = sum(
        1
        for row in gl_rows or []
        if len(row) > 8 and row[8] and row[7] not in {"Account Total", "Entry Type"}
    )
    open_question_count = sum(
        1
        for row in open_question_rows or []
        if len(row) > 8 and row[8].strip().lower() == "open"
    )
    recon_review_count = sum(
        1
        for row in recon_rows or []
        if len(row) > 6 and row[6] == "REVIEW"
    )
    vendor_candidate_count = sum(
        1
        for row in vendor_rows or []
        if len(row) > 2 and row[2] == "Yes"
    )
    rows: list[list[str]] = [
        ["Metric", "Value"],
        ["Business", entity_name],
        ["Produced by", product_name()],
        *([["Project link", "https://github.com/giltotherescue/slashbooks"]] if is_default_name() else []),
        ["Accounting basis", accounting_basis_text or str(entity_config.get("basis", entity_config.get("accounting_basis", "cash"))).title() + " basis"],
        *([["Basis before tracking start", f"Cash basis: entries before {tracking_start} are cash entries, and the opening income is the recorded net income"]]
          if tracking_start and from_date.isoformat() < tracking_start else []),
        ["Bookkeeping scope", "Accrual bookkeeping foundations export"
         if entity_config.get("basis", entity_config.get("accounting_basis")) == "accrual"
         and not (tracking_start and to_date.isoformat() < tracking_start)
         else "Simple cash-basis bookkeeping export; not a tax return or assurance report"],
        ["Tax prep scope", "Handoff support only; tax treatment and filing positions remain preparer-reviewed"],
        ["Legal structure", str(entity_config.get("legal_structure", ""))],
        ["Country", str(entity_config.get("country", ""))],
        ["Tax jurisdiction", str(entity_config.get("tax_jurisdiction", ""))],
        ["Operating currency", _company_currency(entity_config)],
        ["Period start", str(from_date)],
        ["Period end", str(to_date)],
        ["Package status", status],
        ["Warnings", str(sum(1 for c in sanity.checks if c.status == "warn"))],
        ["Failures", str(sum(1 for c in sanity.checks if c.status == "fail"))],
        ["Net income", f"='P&L'!C{pnl_net_row}" if formulas and pnl_net_row else str(net_income)],
        [
            "Ending cash",
            (
                '=SUMIF(\'Balance Sheet\'!B:B,"Assets › Bank*",\'Balance Sheet\'!C:C)+'
                'SUMIF(\'Balance Sheet\'!B:B,"Assets › Cash*",\'Balance Sheet\'!C:C)'
                if formulas else str(ending_cash)
            ),
        ],
        ["Opening cumulative net income", str(opening_cumulative_net_income)],
        [
            "GL posting rows",
            '=COUNTIFS(\'General Ledger\'!I:I,"<>",\'General Ledger\'!H:H,"<>Account Total",\'General Ledger\'!H:H,"<>Entry Type")'
            if formulas else str(gl_posting_count),
        ],
        [
            "Open questions",
            '=COUNTIF(\'Open Questions\'!I:I,"open")'
            if formulas else str(open_question_count),
        ],
        [
            "Reconciliation items needing review",
            '=COUNTIF(Reconciliations!G:G,"REVIEW")'
            if formulas else str(recon_review_count),
        ],
        [
            "1099 candidates",
            '=COUNTIF(\'Vendor 1099\'!C:C,"Yes")'
            if formulas else str(vendor_candidate_count),
        ],
    ]
    if closing_cumulative_net_income is not None:
        rows.append(["Closing cumulative net income", str(closing_cumulative_net_income)])
    return rows


def _build_checks_rows(
    pnl_rows: list[list[str]],
    bs_rows: list[list[str]],
    tb_rows: list[list[str]],
    summary_rows: list[list[str]],
    formulas: bool = True,
) -> list[list[str]]:
    """Build export tie-out checks.

    XLSX uses formulas; CSV uses static plain-value results.
    """
    tb_total_row = _find_row(tb_rows, col=0, value="Totals")
    bs_assets_row = _find_row(bs_rows, col=1, value="Total Assets")
    bs_le_row = _find_row(bs_rows, col=1, value="Total Liabilities And Equity")
    bs_net_row = _find_row(bs_rows, col=1, value="Net Income (current period)")
    pnl_net_row = _find_row(pnl_rows, col=1, value="Net Income")
    opening_net_row = _find_row(summary_rows, col=0, value="Opening cumulative net income")
    closing_net_row = _find_row(summary_rows, col=0, value="Closing cumulative net income")

    if not formulas:
        tb_diff = _find_amount(tb_rows, label_col=0, amount_col=1, label="Totals") - _find_amount(
            tb_rows,
            label_col=0,
            amount_col=2,
            label="Totals",
        )
        bs_diff = _find_amount(bs_rows, label_col=1, amount_col=2, label="Total Assets") - _find_amount(
            bs_rows,
            label_col=1,
            amount_col=2,
            label="Total Liabilities And Equity",
        )
        closing_income = (_find_amount(summary_rows, label_col=0, amount_col=1, label="Closing cumulative net income") if closing_net_row else
                          _find_amount(bs_rows, label_col=1, amount_col=2, label="Net Income (current period)"))
        pnl_bs_diff = _find_amount(pnl_rows, label_col=1, amount_col=2, label="Net Income") - (
            closing_income
            - _find_amount(summary_rows, label_col=0, amount_col=1, label="Opening cumulative net income")
        )
        open_questions = _find_amount(summary_rows, label_col=0, amount_col=1, label="Open questions")
        open_reconciliations = _find_amount(
            summary_rows,
            label_col=0,
            amount_col=1,
            label="Reconciliation items needing review",
        )
        candidates_1099 = _find_amount(summary_rows, label_col=0, amount_col=1, label="1099 candidates")

        def _status_for_zero(value: Decimal, review_label: str = "FAIL") -> str:
            return "PASS" if round(value, 2) == Decimal("0.00") else review_label

        return [
            ["Check", "Tie-out", "Status"],
            ["Trial balance debits equal credits", str(tb_diff), _status_for_zero(tb_diff)],
            ["Balance sheet balances", str(bs_diff), _status_for_zero(bs_diff)],
            [
                "P&L net income agrees to balance sheet net-income movement",
                str(pnl_bs_diff),
                _status_for_zero(pnl_bs_diff),
            ],
            ["Open question count", str(open_questions), "PASS" if open_questions == 0 else "REVIEW"],
            [
                "Open reconciliation item count",
                str(open_reconciliations),
                "PASS" if open_reconciliations == 0 else "REVIEW",
            ],
            ["1099 candidate count", str(candidates_1099), "PASS" if candidates_1099 == 0 else "REVIEW"],
        ]

    return [
        ["Check", "Tie-out", "Status"],
        [
            "Trial balance debits equal credits",
            f"='Trial Balance'!B{tb_total_row}-'Trial Balance'!C{tb_total_row}" if tb_total_row else "",
            f'=IF(ROUND(B2,2)=0,"PASS","FAIL")',
        ],
        [
            "Balance sheet balances",
            f"='Balance Sheet'!C{bs_assets_row}-'Balance Sheet'!C{bs_le_row}" if bs_assets_row and bs_le_row else "",
            f'=IF(ROUND(B3,2)=0,"PASS","FAIL")',
        ],
        [
            "P&L net income agrees to balance sheet net-income movement",
            (
                f"='P&L'!C{pnl_net_row}-(Summary!B{closing_net_row}-Summary!B{opening_net_row})" if closing_net_row else
                f"='P&L'!C{pnl_net_row}-('Balance Sheet'!C{bs_net_row}-Summary!B{opening_net_row})"
                if pnl_net_row and bs_net_row and opening_net_row else ""
            ),
            f'=IF(ROUND(B4,2)=0,"PASS","FAIL")',
        ],
        [
            "Open question count",
            '=COUNTIF(\'Open Questions\'!I:I,"open")',
            '=IF(B5=0,"PASS","REVIEW")',
        ],
        [
            "Open reconciliation item count",
            '=COUNTIF(Reconciliations!G:G,"REVIEW")',
            '=IF(B6=0,"PASS","REVIEW")',
        ],
        [
            "1099 candidate count",
            '=COUNTIF(\'Vendor 1099\'!C:C,"Yes")',
            '=IF(B7=0,"PASS","REVIEW")',
        ],
    ]


def _build_source_index_rows(entity_path: Path) -> list[list[str]]:
    """Build XLSX-only source/reconciliation index rows."""
    rows: list[list[str]] = [
        [
            "Account",
            "As Of",
            "Ledger Balance",
            "Source Balance",
            "Difference",
            "Reconciliation Status",
            "Review Status",
            "Source",
            "Notes",
        ],
    ]
    records = list_discrepancies(entity_path)
    for r in records:
        status = str(r.get("status", ""))
        rows.append([
            r.get("account", ""),
            r.get("as_of", ""),
            r.get("ledger_balance", ""),
            r.get("source_balance", ""),
            r.get("discrepancy", ""),
            status,
            _reconciliation_review_status(status, r.get("discrepancy", "")),
            _reconciliation_source(r),
            "; ".join(r.get("causes", [])),
        ])
    if not records:
        rows.append(["(no reconciliation source records)", "", "", "", "", "not provided", "REVIEW", "", ""])
    return rows


def _build_audit_log_rows(entity_path: Path) -> list[list[str]]:
    """Build optional audit log rows from the canonical store or JSONL log."""
    rows: list[list[str]] = [
        [
            "Event ID",
            "Timestamp",
            "Type",
            "Source ID",
            "Session ID",
            "Previous Hash",
            "Record Hash",
            "Payload",
        ],
    ]
    store_path = default_store_path(entity_path)
    if store_path.exists():
        try:
            for event in LedgerStore(store_path).load_audit_events():
                payload = event.get("payload", {})
                rows.append([
                    str(event.get("id", "")),
                    str(event.get("ts", "")),
                    str(event.get("type", "")),
                    str(payload.get("source_id") or payload.get("source-id") or ""),
                    str(payload.get("session_id") or payload.get("session") or ""),
                    str(event.get("prev_hash", "")),
                    str(event.get("record_hash", "")),
                    json.dumps(payload, sort_keys=True),
                ])
            return rows
        except Exception:
            pass

    return rows


# ---------------------------------------------------------------------------
# CSV writer
# ---------------------------------------------------------------------------


def _write_csv(path: Path, rows: list[list[str | Decimal]]) -> None:
    """Write *rows* to a CSV file at *path*."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        for row in rows:
            writer.writerow(neutralize_row(row))


# ---------------------------------------------------------------------------
# XLSX writer (guarded by find_spec)
# ---------------------------------------------------------------------------


def _xlsxwriter_available() -> bool:
    return importlib.util.find_spec("xlsxwriter") is not None


def _write_xlsx(
    xlsx_path: Path,
    sheet_data: list[XlsxSheet] | list[tuple[str, list[list[str]]]],
    xlsx_only_sheet_data: Optional[list[XlsxSheet]] = None,
) -> None:
    """Write all sheets to an XLSX workbook.

    Numbers are written as Decimal via write_number. Formula strings are
    written as formulas. Headers are bold with frozen panes.
    """
    import xlsxwriter  # type: ignore

    xlsx_path.parent.mkdir(parents=True, exist_ok=True)

    wb = xlsxwriter.Workbook(str(xlsx_path), {"strings_to_urls": False, "strings_to_formulas": False})

    fmt_header = wb.add_format({
        "bold": True,
        "bg_color": _HEADER_BG_COLOR,
        "border": 1,
    })
    fmt_wrap = wb.add_format({"text_wrap": True, "valign": "top"})
    fmt_number = wb.add_format({"num_format": _ACCT_NUM_FMT})
    fmt_total = wb.add_format({"bold": True, "top": 1, "num_format": _ACCT_NUM_FMT})
    fmt_pass = wb.add_format({"bold": True, "font_color": "#008000"})
    fmt_warn = wb.add_format({"bold": True, "font_color": "#9C6500"})
    fmt_fail = wb.add_format({"bold": True, "font_color": "#C00000"})

    all_sheet_data: list[XlsxSheet] = [
        item if isinstance(item, XlsxSheet) else XlsxSheet(name=item[0], rows=item[1])
        for item in sheet_data
    ]
    if xlsx_only_sheet_data:
        all_sheet_data.extend(xlsx_only_sheet_data)

    def _col_width(rows: list[list[str]], col_idx: int, default: int = 12) -> int:
        max_w = default
        for row in rows[:50]:  # sample first 50 rows
            if col_idx < len(row):
                max_w = max(max_w, len(str(row[col_idx])) + 2)
        return min(max_w, 60)

    def _is_numeric(val: str) -> Optional[Decimal]:
        """Return Decimal if *val* is a numeric string, else None."""
        if not val:
            return None
        try:
            return Decimal(val.replace(",", ""))
        except Exception:
            return None

    def _table_last_index(rows: list[list[str]]) -> int:
        last = len(rows) - 1
        for idx, row in enumerate(rows[1:], start=1):
            if not any(str(cell).strip() for cell in row):
                return max(1, idx - 1)
        return last

    for spec in all_sheet_data:
        sheet_name = spec.name
        rows = spec.rows
        ws = wb.add_worksheet(sheet_name[:31])  # Excel sheet name max 31 chars
        if spec.tab_color:
            ws.set_tab_color(spec.tab_color)

        if not rows:
            wb_done = ws  # noqa: assigned but unused in constant_memory mode
            continue

        header_row = rows[0]
        # Set column widths based on header + sample data
        max_cols = max((len(row) for row in rows), default=len(header_row))
        for col_idx in range(max_cols):
            width = _col_width(rows, col_idx)
            ws.set_column(col_idx, col_idx, width)

        # Write header row with format
        for col_idx, cell in enumerate(header_row):
            ws.write_string(0, col_idx, str(cell), fmt_header)

        # Freeze header row
        ws.freeze_panes(1, 0)

        # Write data rows
        for row_idx, row in enumerate(rows[1:], start=1):
            for col_idx, cell in enumerate(row):
                cell_str = str(cell) if cell is not None else ""
                if col_idx in spec.formula_columns and cell_str.startswith("="):
                    ws.write_formula(row_idx, col_idx, cell_str, fmt_number if col_idx in spec.numeric_columns else None)
                    continue

                if isinstance(cell, Decimal):
                    if not cell.is_finite():
                        raise ValueError("XLSX monetary cells must contain finite amounts.")
                    num_val = cell
                else:
                    num_val = _is_numeric(cell_str) if col_idx in spec.numeric_columns else None
                if num_val is not None:
                    row_label = row[spec.total_label_column] if spec.total_label_column is not None and len(row) > spec.total_label_column else ""
                    fmt = fmt_total if row_label == spec.total_label else fmt_number
                    ws.write_number(row_idx, col_idx, num_val, fmt)
                else:
                    if cell_str in {"PASS"} or cell_str.startswith("[PASS]"):
                        ws.write_string(row_idx, col_idx, cell_str, fmt_pass)
                    elif cell_str in {"WARN", "REVIEW"} or cell_str.startswith("[WARN]"):
                        ws.write_string(row_idx, col_idx, cell_str, fmt_warn)
                    elif cell_str in {"FAIL", "OVERRIDE"} or cell_str.startswith("[FAIL]"):
                        ws.write_string(row_idx, col_idx, cell_str, fmt_fail)
                    elif cell_str.startswith(("https://", "http://")):
                        ws.write_url(row_idx, col_idx, cell_str, string=cell_str)
                    else:
                        # Text is always stored as a string, never as a formula.
                        ws.write_string(row_idx, col_idx, cell_str, fmt_wrap if col_idx in spec.wrap_columns else None)

        table_added = False
        if spec.table and len(rows) > 1 and max_cols > 0:
            table_last = _table_last_index(rows)
            if table_last >= 1:
                columns = [{"header": str(header_row[i]) if i < len(header_row) else f"Column {i + 1}"} for i in range(max_cols)]
                ws.add_table(0, 0, table_last, max_cols - 1, {
                    "columns": columns,
                    "style": "Table Style Medium 2",
                })
                table_added = True

        last_row = _last_data_row(rows) - 1
        if spec.autofilter and not table_added and last_row >= 1 and max_cols > 0:
            ws.autofilter(0, 0, last_row, max_cols - 1)

        ws.set_landscape()
        ws.repeat_rows(0)
        ws.fit_to_pages(1, 0)

    wb.close()


# ---------------------------------------------------------------------------
# Main generation function
# ---------------------------------------------------------------------------


def generate_accountant_package(
    entity_path: Path | str,
    from_date: date,
    to_date: date,
    output_dir: Optional[Path | str] = None,
    override: bool = False,
    sheets: str | list[str] | tuple[str, ...] | None = None,
    exclude_sheets: str | list[str] | tuple[str, ...] | None = None,
    gl_from_date: date | None = None,
    gl_to_date: date | None = None,
    view: Optional[str] = None,
) -> PackageResult:
    """Generate the full accountant export (CSV exports + optional XLSX).

    Returns a :class:`PackageResult`.  When sanity checks have failures and
    ``override=False``, returns early with an error message.

    The ``override`` flag is recorded in the cover sheet when used.

    ``view`` is None (the company's default view), ``"cash"`` or ``"accrual"``. The cash view of a company that
    keeps accrual records is the derived profit and loss only: balances have no cash form, so those sheets are left
    out of the default export and refused when a sheet list asks for them. The cover names the view.
    """
    entity_path = Path(entity_path)
    default_output = Path(output_dir) if output_dir is not None else entity_path / "reports" / "accountant-export" / f"{from_date}_{to_date}"
    plan = _plan_view(entity_path, view)
    if plan.error:
        return PackageResult(output_dir=default_output, sanity=SanityResult(checks=[]), error=plan.error)
    try:
        selected_sheet_keys = _resolve_sheet_keys(sheets, exclude_sheets)
    except ValueError as exc:
        return PackageResult(
            output_dir=Path(output_dir) if output_dir is not None else entity_path / "reports" / "accountant-export" / f"{from_date}_{to_date}",
            sanity=SanityResult(checks=[]),
            error=str(exc),
        )
    if plan.derived_cash:
        asked = [key for key in selected_sheet_keys if key in _DERIVED_CASH_EXCLUDED]
        if sheets and asked:
            names = ", ".join(_SHEET_NAMES[key] for key in asked)
            return PackageResult(output_dir=default_output, sanity=SanityResult(checks=[]),
                                 error=f"The cash view has no {names} sheet: receivables, payables, prepaid and deferred balances exist only on "
                                       "the accrual basis. Remove those sheets, or export with --basis accrual.")
        selected_sheet_keys = [key for key in selected_sheet_keys if key not in _DERIVED_CASH_EXCLUDED]
    elif (not sheets and plan.view == "accrual" and (plan.override or load_entity(entity_path).basis == "accrual")
          and not (view is None and plan.tracking_start and to_date.isoformat() < plan.tracking_start)):
        excluded = {_sheet_key(item) for item in _split_sheet_names(exclude_sheets)}
        selected_sheet_keys.extend(key for key in _ACCRUAL_SHEETS if key not in excluded)
    selected_set = set(selected_sheet_keys)
    gl_from_date = gl_from_date or from_date
    gl_to_date = gl_to_date or to_date
    if from_date > to_date:
        return PackageResult(
            output_dir=Path(output_dir) if output_dir is not None else entity_path / "reports" / "accountant-export" / f"{from_date}_{to_date}",
            sanity=SanityResult(checks=[]),
            error="--from must be on or before --to",
        )
    if gl_from_date > gl_to_date:
        return PackageResult(
            output_dir=Path(output_dir) if output_dir is not None else entity_path / "reports" / "accountant-export" / f"{from_date}_{to_date}",
            sanity=SanityResult(checks=[]),
            error="--gl-from must be on or before --gl-to",
        )

    # --- Load entity config ---
    entity_json_path = entity_path / "entity.json"
    entity_name = "Unknown Entity"
    threshold_1099: Optional[Decimal] = None
    if entity_json_path.exists():
        try:
            ecfg = json.loads(entity_json_path.read_text(encoding="utf-8"))
            entity_name = str(ecfg.get("name", entity_name))
            # Optional override of the by-year table, applied to every year.
            raw_thresh = ecfg.get("vendor_1099_threshold")
            if raw_thresh is not None:
                threshold_1099 = Decimal(str(raw_thresh))
        except Exception:
            pass

    # --- Output directory ---
    period_str = f"{from_date}_{to_date}"
    if output_dir is None:
        output_dir = entity_path / "reports" / "accountant-export" / period_str
    output_dir = Path(output_dir)
    csv_dir = output_dir / "csv"

    # --- Sanity checks ---
    sanity = run_sanity_checks(entity_path, from_date, to_date)
    if sanity.has_failures and not override:
        return PackageResult(
            output_dir=output_dir,
            sanity=sanity,
            error=(
                "Sanity checks have failures. Fix them before generating the export, "
                "or run with --override to proceed anyway.\n"
                + "\n".join(
                    f"  [{c.status.upper()}] {c.check}: {c.detail}"
                    for c in sanity.checks
                    if c.status == "fail"
                )
            ),
        )

    override_used = sanity.has_failures and override

    summary_formula_deps = {
        "pnl",
        "balance-sheet",
        "general-ledger",
        "open-questions",
        "reconciliations",
        "vendor-1099",
    }
    checks_formula_deps = {
        "pnl",
        "balance-sheet",
        "trial-balance",
        "summary",
        "open-questions",
        "reconciliations",
        "vendor-1099",
    }
    summary_formulas = summary_formula_deps.issubset(selected_set)
    checks_formulas = checks_formula_deps.issubset(selected_set)

    rows_cache: dict[str, list[list[str | Decimal]]] = {}
    xlsx_cache: dict[str, XlsxSheet] = {}
    entries_unloaded = object()
    entries_cache: list[Any] | None | object = entries_unloaded
    entity_config_cache: dict[str, Any] | None = None

    def _statement_rows(key: str, compute: Callable[[], StatementResult]) -> list[list[str]]:
        if key not in rows_cache:
            try:
                rows_cache[key] = _statement_to_rows(compute())
            except Exception as exc:
                raise RuntimeError(f"Could not compute {key}: {exc}") from exc
        return rows_cache[key]

    def _all_entries() -> list[Any] | None:
        nonlocal entries_cache
        if entries_cache is not entries_unloaded:
            return entries_cache  # type: ignore[return-value]
        try:
            entries_cache = _parse_all_entries(entity_path)
        except Exception:
            entries_cache = None
        return entries_cache

    def _entries_for_period(start: date, end: date) -> list[Any] | None:
        entries = _all_entries()
        if entries is None:
            return None
        return [entry for entry in entries if start <= entry.date <= end]

    def _entity_config() -> dict[str, Any]:
        nonlocal entity_config_cache
        if entity_config_cache is None:
            entity_config_cache = _load_entity_config(entity_path)
        return entity_config_cache

    def _rows(key: str) -> list[list[str | Decimal]]:
        if key in rows_cache:
            return rows_cache[key]
        if key == "cover":
            rows_cache[key] = _build_cover_rows(entity_path, entity_name, from_date, to_date, sanity, override_used, _view_cover_rows(plan))
        elif key == "pnl":
            # The package reads the journal. With no view named, an accrual default shows the recorded books, and a
            # range that crosses the tracking start is not refused. A view named with --basis accrual still refuses it.
            if view is None and plan.view == "accrual" and plan.tracking_start:
                return _statement_rows("pnl", lambda: recorded_profit_and_loss(entity_path, from_date, to_date))
            return _statement_rows("pnl", lambda: profit_and_loss(entity_path, from_date, to_date, basis=plan.view))
        elif key == "balance-sheet":
            return _statement_rows("balance-sheet", lambda: balance_sheet(entity_path, to_date, view=plan.override, journal=view is None))
        elif key == "trial-balance":
            return _statement_rows("trial-balance", lambda: trial_balance(entity_path, to_date, view=plan.override, journal=view is None))
        elif key == "general-ledger":
            rows_cache[key] = _build_general_ledger_rows(
                entity_path,
                gl_from_date,
                gl_to_date,
                entries=_entries_for_period(gl_from_date, gl_to_date),
            )
        elif key == "reconciliations":
            rows_cache[key] = _build_reconciliation_rows(entity_path)
        elif key == "vendor-1099":
            rows_cache[key] = _build_vendor_1099_rows(
                entity_path,
                from_date,
                to_date,
                threshold_1099,
                entries=_entries_for_period(from_date, to_date),
            )
        elif key == "adjustment-log":
            rows_cache[key] = _build_adjustment_log_rows(entity_path, entries=_all_entries())
        elif key == "open-questions":
            rows_cache[key] = _build_open_questions_rows(entity_path)
        elif key == "source-index":
            rows_cache[key] = _build_source_index_rows(entity_path)
        elif key == "audit-log":
            rows_cache[key] = _build_audit_log_rows(entity_path)
        elif key in _ACCRUAL_SHEETS:
            from ..accrual.reports import report
            if key == "receivables-payables-aging":
                document = report(load_entity(entity_path), "aging", as_of=to_date)
                fields = ("kind", "counterparty", "reference", "as_of", "due_date", "bucket_label", "aging_amount", "account", "currency", "id")
                rows = [["Receivables and payables aging"], ["Report as of", document["as_of"]],
                        ["Accounting basis", document["basis"]], ["Currency", document["currency"]],
                        ["Aging basis", "Explicit due dates; unapplied credits remain separate"]]
                coverage = document.get("coverage")
                if coverage:
                    rows.extend([["Detailed activity begins", coverage["cutover_date"]],
                                 ["Imported opening as of", coverage["source_as_of"]],
                                 ["Opening verified", str(coverage.get("verified") is True)],
                                 ["Opening supporting status", coverage.get("support_status", "Not provided")]])
                    if coverage.get("summary_from"):
                        rows.extend([["Imported fiscal summary", coverage["summary_from"], coverage["summary_to"]],
                                     ["Historical coverage", "Earlier monthly detail is unavailable"]])
                else:
                    rows.append(["Opening coverage", "No imported opening summary recorded"])
                rows.extend([[], ["Type", "Customer / vendor", "Reference", "Accounting date", "Due date", "Aging", "Balance", "Account", "Currency", "Item ID"]])
                rows.extend([[Decimal(record[field]) if field == "aging_amount" else str(record.get(field) or ("Not provided" if field in {"counterparty", "due_date"} else ""))
                              for field in fields] for record in document["rows"]])
                buckets = tuple(document["bucket_labels"])
                rows.extend([[], ["Summary by type/account/customer; unapplied credits are separate"],
                             ["Type", "Account", "Customer / vendor", "Currency", *[document["bucket_labels"][bucket] for bucket in buckets], "Total"]])
                rows.extend([[group["kind"], group["account"], group["counterparty"] or "Not provided", group["currency"],
                              *[Decimal(group["buckets"][bucket]) for bucket in buckets], Decimal(group["total"])] for group in document["summary"]])
                rows.extend([[], ["Review items"]])
                seen = set()
                for issue in [*document.get("unresolved_issues", []), *document["issues"]]:
                    identity = (issue["code"], tuple(issue.get("refs", [])))
                    if identity not in seen:
                        rows.append([issue.get("message") or issue["code"], ", ".join(issue.get("refs", []))])
                        seen.add(identity)
                if not seen:
                    rows.append(["No outstanding review items"])
                rows_cache[key] = rows
                return rows
            if key == "accounting-coverage":
                document = report(load_entity(entity_path), "reconciliation", as_of=to_date)
                records = [{"basis": document["basis"], "as_of": document["as_of"], "coverage": document["coverage"], "issues": document["issues"]}]
            else:
                kind = {"recognition-schedules": "schedules", "outstanding-balances": "outstanding", "external-support": "support",
                        "control-reconciliation": "reconciliation", "accrual-adjustments": "adjustments"}[key]
                # Accrual adjustments exist only from the tracking start, so a range that crosses it starts there.
                adjust_from = from_date
                if view is None and plan.tracking_start and from_date.isoformat() < plan.tracking_start:
                    adjust_from = date.fromisoformat(plan.tracking_start)
                records = report(load_entity(entity_path), kind, as_of=to_date,
                                 from_date=adjust_from if kind == "adjustments" else None)["rows"]
            headers = sorted({field for record in records for field in record}) or ["id", "account", "balance"]
            rows_cache[key] = [headers, *[[json.dumps(record.get(field), sort_keys=True) if isinstance(record.get(field), (list, dict))
                                          else str(record.get(field, "")) for field in headers] for record in records]]
        elif key == "summary":
            return _summary_rows(formulas=False)
        elif key == "checks":
            return _checks_rows(formulas=False)
        else:
            raise KeyError(key)
        return rows_cache[key]

    def _summary_rows(*, formulas: bool) -> list[list[str]]:
        cache_key = "summary:xlsx" if formulas else "summary:csv"
        if cache_key not in rows_cache:
            from ..accrual.reports import CoverageError
            closing_bs = balance_sheet(entity_path, to_date, view=plan.override, journal=view is None)
            try:
                prior_bs = balance_sheet(entity_path, from_date - timedelta(days=1), view=plan.override, journal=view is None)
                prior_bs_rows = _statement_to_rows(prior_bs)
                opening_income = Decimal(prior_bs.meta.get("cumulative_net_income", str(_find_amount(prior_bs_rows, label_col=1, amount_col=2, label="Net Income (current period)"))))
            except CoverageError:
                coverage = closing_bs.meta.get("coverage") or {}
                if plan.tracking_start and (from_date.isoformat() == plan.tracking_start
                                          or (from_date.isoformat() < plan.tracking_start and view is None)):
                    # Accrual figures start on this date. Every earlier entry is a recorded cash entry, so the recorded
                    # cumulative net income is the opening figure.
                    opening_income = _recorded_net_income_through(entity_path, from_date - timedelta(days=1))
                elif from_date.isoformat() != (coverage.get("summary_from") or coverage.get("fiscal_start")):
                    raise
                else:
                    opening_income = Decimal(0)
            rows_cache[cache_key] = _build_summary_rows(
                entity_name,
                _entity_config(),
                from_date,
                to_date,
                sanity,
                override_used,
                _rows("pnl"),
                _rows("balance-sheet"),
                opening_income,
                gl_rows=_rows("general-ledger") if "general-ledger" in selected_set else None,
                recon_rows=_rows("reconciliations") if "reconciliations" in selected_set else None,
                vendor_rows=_rows("vendor-1099") if "vendor-1099" in selected_set else None,
                open_question_rows=_rows("open-questions") if "open-questions" in selected_set else None,
                formulas=formulas,
                # The cash and recorded views stamp it only when an earlier fiscal year is closed into retained earnings.
                closing_cumulative_net_income=Decimal(closing_bs.meta["cumulative_net_income"]) if "cumulative_net_income" in closing_bs.meta else None,
                accounting_basis_text=_cover_basis(entity_path, to_date),
                # Turning tracking on alone changes no export: name the start only when the books can differ from cash.
                tracking_start=plan.tracking_start if (plan.default == "accrual" or _keeps_accrual_records(entity_path)) else None,
            )
        return rows_cache[cache_key]

    def _checks_rows(*, formulas: bool) -> list[list[str]]:
        cache_key = "checks:xlsx" if formulas else "checks:csv"
        if cache_key not in rows_cache:
            rows_cache[cache_key] = _build_checks_rows(
                _rows("pnl"),
                _rows("balance-sheet"),
                _rows("trial-balance"),
                _summary_rows(formulas=summary_formulas) if formulas else _summary_rows(formulas=False),
                formulas=formulas,
            )
        return rows_cache[cache_key]

    def _xlsx_spec(key: str) -> XlsxSheet:
        if key in xlsx_cache:
            return xlsx_cache[key]
        if key == "cover":
            spec = XlsxSheet("Cover", _rows(key), tab_color="#5B9BD5")
        elif key == "pnl":
            spec = XlsxSheet("P&L", _rows(key), tab_color="#A9D18E", numeric_columns=frozenset({2}))
        elif key == "balance-sheet":
            spec = XlsxSheet("Balance Sheet", _rows(key), tab_color="#A9D18E", numeric_columns=frozenset({2}))
        elif key == "trial-balance":
            spec = XlsxSheet("Trial Balance", _rows(key), tab_color="#A9D18E", numeric_columns=frozenset({1, 2}))
        elif key == "general-ledger":
            spec = XlsxSheet(
                "General Ledger",
                _rows(key),
                tab_color="#9DC3E6",
                numeric_columns=frozenset({8}),
                total_label_column=5,
            )
        elif key == "reconciliations":
            spec = XlsxSheet("Reconciliations", _rows(key), table=True, numeric_columns=frozenset({2, 3, 4}))
        elif key == "vendor-1099":
            spec = XlsxSheet("Vendor 1099", _rows(key), table=True, tab_color="#F4B183", numeric_columns=frozenset({1, 3, 4}))
        elif key == "adjustment-log":
            spec = XlsxSheet("Adjustment Log", _rows(key), table=True, numeric_columns=frozenset({3, 8}))
        elif key == "open-questions":
            spec = XlsxSheet("Open Questions", _rows(key), table=True, numeric_columns=frozenset({5}))
        elif key == "summary":
            spec = XlsxSheet(
                "Summary",
                _summary_rows(formulas=summary_formulas),
                table=True,
                tab_color="#70AD47",
                formula_columns=frozenset({1}) if summary_formulas else frozenset(),
                numeric_columns=frozenset({1}),
            )
        elif key == "checks":
            spec = XlsxSheet(
                "Checks",
                _checks_rows(formulas=checks_formulas),
                table=True,
                tab_color="#FFC000",
                formula_columns=frozenset({1, 2}) if checks_formulas else frozenset(),
                numeric_columns=frozenset({1}),
            )
        elif key == "source-index":
            spec = XlsxSheet("Source Index", _rows(key), table=True, numeric_columns=frozenset({2, 3, 4}))
        elif key == "audit-log":
            spec = XlsxSheet("Audit Log", _rows(key), table=True)
        elif key == "receivables-payables-aging":
            # Separate metadata, detail and summary sections have different
            # headers. Explicit Decimal cells identify money in each section.
            spec = XlsxSheet(_SHEET_NAMES[key], _rows(key), autofilter=False)
        elif key in _ACCRUAL_SHEETS:
            spec = XlsxSheet(_SHEET_NAMES[key], _rows(key), table=True)
        else:
            raise KeyError(key)
        xlsx_cache[key] = spec
        return spec

    csv_names_by_key: dict[str, str] = {
        "cover": "Cover",
        "pnl": "P&L",
        "balance-sheet": "Balance Sheet",
        "trial-balance": "Trial Balance",
        "general-ledger": "General Ledger",
        "reconciliations": "Reconciliations",
        "vendor-1099": "Vendor 1099",
        "adjustment-log": "Adjustment Log",
        "open-questions": "Open Questions",
        "summary": "Summary",
        "checks": "Checks",
        "source-index": "Source Index",
        "audit-log": "Audit Log",
    }
    csv_names_by_key.update({key: _SHEET_NAMES[key] for key in _ACCRUAL_SHEETS})

    try:
        sheet_data: list[tuple[str, list[list[str]]]] = [
            (csv_names_by_key[key], _rows(key)) for key in selected_sheet_keys
        ]
        xlsx_sheet_data: list[XlsxSheet] = [
            _xlsx_spec(key) for key in selected_sheet_keys
            if key not in {"summary", "checks", "source-index"}
        ]
        xlsx_only_sheet_data: list[XlsxSheet] = [
            _xlsx_spec(key) for key in selected_sheet_keys
            if key in {"summary", "checks", "source-index"}
        ]
    except RuntimeError as exc:
        return PackageResult(
            output_dir=output_dir,
            sanity=sanity,
            error=str(exc),
        )

    # --- Write CSVs (always) ---
    csv_files: list[Path] = []
    for sheet_name, rows in sheet_data:
        safe_name = sheet_name.replace("&", "-and-").replace(" ", "-").replace("/", "-").replace("--", "-")
        csv_path = csv_dir / f"{safe_name}.csv"
        _write_csv(csv_path, rows)
        csv_files.append(csv_path)

    # --- Write XLSX (when available) ---
    xlsx_available = _xlsxwriter_available()
    xlsx_file: Optional[Path] = None

    if xlsx_available:
        xlsx_path = output_dir / f"accountant-export-{period_str}.xlsx"
        try:
            _write_xlsx(xlsx_path, xlsx_sheet_data, xlsx_only_sheet_data=xlsx_only_sheet_data)
            xlsx_file = xlsx_path
        except Exception as exc:
            # Don't fail the whole run over XLSX; CSV is the canonical output
            print(f"Warning: could not write XLSX: {exc}", file=sys.stderr)
    else:
        print(XLSX_EXTRA_MESSAGE)

    return PackageResult(
        output_dir=output_dir,
        csv_files=csv_files,
        xlsx_file=xlsx_file,
        xlsx_available=xlsx_available,
        sanity=sanity,
        override_used=override_used,
    )


# ---------------------------------------------------------------------------
# CLI surface
# ---------------------------------------------------------------------------


def add_parser(subparsers: Any) -> None:
    """Register ``sanity-check``, ``export`` and ``xlsx-status`` subcommands."""
    xs_p = subparsers.add_parser(
        "xlsx-status",
        help="Show which Python runs books and whether it can write the Excel workbook",
    )
    xs_p.add_argument("--format", choices=["text", "json"], default="text", help="Output format")
    xs_action = xs_p.add_mutually_exclusive_group()
    xs_action.add_argument("--install", action="store_true",
                           help="Install XlsxWriter into the Python that runs books (runs pip, no shell)")
    xs_action.add_argument("--setup-venv", dest="setup_venv", action="store_true",
                           help="Create ~/.slashbooks/venv and install XlsxWriter into it (for managed Pythons)")

    # sanity-check
    sc_p = subparsers.add_parser(
        "sanity-check",
        help="Run pre-export sanity checks (returns machine-readable JSON)",
    )
    sc_p.add_argument("--entity", required=True, help="Path to entity directory")
    sc_p.add_argument("--from", dest="from_date", required=True, help="Period start (YYYY-MM-DD)")
    sc_p.add_argument("--to", dest="to_date", required=True, help="Period end (YYYY-MM-DD)")

    # export
    cp_p = subparsers.add_parser(
        "export",
        help="Export accountant-ready workbook and CSV files",
    )
    cp_p.add_argument("--entity", required=True, help="Path to entity directory")
    cp_p.add_argument("--from", dest="from_date", required=True, help="Period start (YYYY-MM-DD)")
    cp_p.add_argument("--to", dest="to_date", required=True, help="Period end (YYYY-MM-DD)")
    cp_p.add_argument(
        "--override",
        action="store_true",
        help="Proceed even when sanity checks have failures (override is recorded)",
    )
    cp_p.add_argument(
        "--output-dir",
        dest="output_dir",
        default=None,
        help="Output directory (default: <entity>/reports/accountant-export/<period>/)",
    )
    cp_p.add_argument(
        "--sheets",
        default=None,
        help="Comma-separated sheet list to export, e.g. pnl,trial-balance,audit-log",
    )
    cp_p.add_argument(
        "--exclude-sheets",
        default=None,
        help="Comma-separated sheet list to omit from the default export, e.g. general-ledger",
    )
    cp_p.add_argument(
        "--basis",
        choices=["cash", "accrual"],
        default=None,
        help="View to export. Default: the company's default view. The cash view of a company that keeps accrual records "
             "shows the profit and loss only; the accrual view starts on the date accrual was turned on.",
    )
    cp_p.add_argument(
        "--gl-from",
        dest="gl_from_date",
        default=None,
        help="General Ledger sheet period start (YYYY-MM-DD); defaults to --from",
    )
    cp_p.add_argument(
        "--gl-to",
        dest="gl_to_date",
        default=None,
        help="General Ledger sheet period end (YYYY-MM-DD); defaults to --to",
    )


def run(args: Any) -> int:
    """Dispatch workbook CLI commands."""
    cmd = getattr(args, "command", None)

    if cmd == "xlsx-status":
        if getattr(args, "install", False) or getattr(args, "setup_venv", False):
            outcome = install_xlsxwriter() if args.install else setup_xlsx_venv()
            if args.format == "json":
                print(json.dumps(outcome, indent=2))
            else:
                print(("Installed XlsxWriter into " if outcome["ok"] else "Could not install XlsxWriter into ")
                      + outcome["python"])
                print("\n".join(f"  {line}" for line in outcome.get("output_tail", [])))
                if outcome.get("externally_managed"):
                    print("This Python refuses pip installs. Run `books xlsx-status --setup-venv` instead.")
                if outcome.get("note"):
                    print(outcome["note"])
                print("Run `books xlsx-status` again to confirm.")
            return 0 if outcome["ok"] else 1
        status = xlsx_status()
        if args.format == "json":
            print(json.dumps(status, indent=2))
        else:
            print(_format_xlsx_status(status))
        return 0 if status["xlsxwriter_available"] else 1

    if cmd == "sanity-check":
        entity = Path(args.entity)
        from_date = date.fromisoformat(args.from_date)
        to_date = date.fromisoformat(args.to_date)
        result = run_sanity_checks(entity, from_date, to_date)
        print(result.to_json())
        return 0 if not result.has_failures else 1

    if cmd == "export":
        entity = Path(args.entity)
        from_date = date.fromisoformat(args.from_date)
        to_date = date.fromisoformat(args.to_date)
        output_dir = Path(args.output_dir) if args.output_dir else None
        gl_from_date = date.fromisoformat(args.gl_from_date) if args.gl_from_date else None
        gl_to_date = date.fromisoformat(args.gl_to_date) if args.gl_to_date else None
        if from_date > to_date:
            print("Error: --from must be on or before --to", file=sys.stderr)
            return 1
        if gl_from_date and gl_to_date and gl_from_date > gl_to_date:
            print("Error: --gl-from must be on or before --gl-to", file=sys.stderr)
            return 1
        result = generate_accountant_package(
            entity,
            from_date,
            to_date,
            output_dir=output_dir,
            override=args.override,
            sheets=args.sheets,
            exclude_sheets=args.exclude_sheets,
            gl_from_date=gl_from_date,
            gl_to_date=gl_to_date,
            view=getattr(args, "basis", None),
        )
        if not result.success:
            print(f"Error: {result.error}", file=sys.stderr)
            return 1
        print(f"Accountant export written to: {result.output_dir}")
        print(f"  CSV exports: {len(result.csv_files)} files in {result.output_dir / 'csv'}")
        if result.xlsx_file:
            print(f"  XLSX workbook: {result.xlsx_file}")
        else:
            print(f"  {XLSX_EXTRA_MESSAGE}")
        if result.override_used:
            print("  Note: --override was used; sanity check failures are recorded in the cover sheet.")
        return 0

    print(f"Unknown command: {cmd}", file=sys.stderr)
    return 2
