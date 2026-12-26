from __future__ import annotations

import re
from dataclasses import dataclass

import sqlglot
from sqlglot import exp
from sqlglot.errors import ParseError

# Forbidden AST expression classes (defense-in-depth beyond root-node SELECT check)
_FORBIDDEN_EXPRESSIONS: tuple[type[exp.Expression], ...] = tuple(
    cls
    for cls in (
        getattr(exp, name, None)
        for name in (
            "Insert",
            "Update",
            "Delete",
            "Drop",
            "Alter",
            "Create",
            "Command",
            "Transaction",
            "Commit",
            "Rollback",
            "Merge",
            "TruncateTable",
            "Into",
            "Grant",
            "Revoke",
            "Copy",
            "Set",
            "Use",
            "Pragma",
            "Attach",
            "Detach",
            "LoadData",
            "AlterTable",
            "AlterColumn",
            "Execute",
        )
    )
    if cls is not None
)

# Banned T-SQL system procedures / dangerous functions / side-channel primitives
_BANNED_IDENT_RE = re.compile(
    r"\b(xp_[a-z0-9_]+|sp_[a-z0-9_]+|openrowset|opendatasource|openquery|waitfor|bulk|dbcc|reconfigure|shutdown|sys\.)\b",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class GuardResult:
    valid: bool
    safe_tsql: str | None = None
    tables_referenced: tuple[str, ...] = ()
    row_limit_injected: bool = False
    reason: str | None = None


class SQLGuard:
    """Strict read-only T-SQL AST validator, table allowlister, and TOP (N) cap injector."""

    def __init__(
        self,
        allowed_tables: tuple[str, ...],
        default_max_rows: int = 100,
    ) -> None:
        self._allowed = {t.lower() for t in allowed_tables}
        self._default_max_rows = default_max_rows

    def validate_and_rewrite(
        self,
        sql: str,
        *,
        max_rows: int | None = None,
    ) -> GuardResult:
        cap = min(max_rows or self._default_max_rows, 1000)
        raw = sql.strip()
        if not raw:
            return GuardResult(valid=False, reason="empty_sql")

        # Fast lexical pre-screen for dangerous T-SQL side-channel primitives
        banned = _BANNED_IDENT_RE.search(raw)
        if banned:
            return GuardResult(
                valid=False,
                reason=f"banned_tsql_primitive:{banned.group(0).lower()}",
            )

        try:
            statements = [s for s in sqlglot.parse(raw, read="tsql") if s is not None]
        except ParseError as exc:
            return GuardResult(valid=False, reason=f"parse_error:{exc}")

        if len(statements) == 0:
            return GuardResult(valid=False, reason="empty_sql")
        if len(statements) > 1:
            return GuardResult(valid=False, reason="multi_statement_not_allowed")

        tree = statements[0]
        if not isinstance(tree, (exp.Select, exp.Union)):
            return GuardResult(
                valid=False,
                reason=f"only_select_allowed:got_{type(tree).__name__}",
            )

        # Full AST walk for forbidden mutations / DDL / SELECT INTO / commands
        for node in tree.walk():
            if isinstance(node, _FORBIDDEN_EXPRESSIONS):
                return GuardResult(
                    valid=False,
                    reason=f"forbidden_ast_node:{type(node).__name__}",
                )
            if isinstance(node, exp.Anonymous):
                fn = (node.name or "").lower()
                if fn.startswith(("xp_", "sp_")) or fn in {
                    "openrowset",
                    "opendatasource",
                    "openquery",
                }:
                    return GuardResult(valid=False, reason=f"banned_function:{fn}")

        # Collect CTE names so they aren't treated as physical tables
        cte_names: set[str] = set()
        for cte in tree.find_all(exp.CTE):
            alias = cte.alias
            if alias:
                cte_names.add(alias.lower())

        # Enforce schema + table allowlist
        referenced: list[str] = []
        for table in tree.find_all(exp.Table):
            if table.catalog:
                return GuardResult(
                    valid=False,
                    reason=f"cross_database_reference_blocked:{table.catalog}.{table.name}",
                )
            schema = (table.db or "").lower()
            if schema and schema != "dbo":
                return GuardResult(
                    valid=False,
                    reason=f"schema_not_allowed:{schema}",
                )
            tname = (table.name or "").lower()
            if not tname or tname in cte_names:
                continue
            if tname not in self._allowed:
                return GuardResult(
                    valid=False,
                    reason=f"table_not_allowed:{tname}",
                )
            if tname not in referenced:
                referenced.append(tname)

        if not referenced:
            return GuardResult(valid=False, reason="no_allowlisted_table_referenced")

        # Inject or clamp TOP (cap) on outermost SELECT (or wrap Union)
        injected = False
        if isinstance(tree, exp.Select):
            existing_limit = tree.args.get("limit")
            if existing_limit is None:
                tree.set("limit", exp.Limit(expression=exp.Literal.number(cap)))
                injected = True
            else:
                lim_expr = existing_limit.expression
                if isinstance(lim_expr, exp.Literal) and lim_expr.is_int:
                    if int(lim_expr.this) > cap:
                        tree.set("limit", exp.Limit(expression=exp.Literal.number(cap)))
                        injected = True
                else:
                    tree.set("limit", exp.Limit(expression=exp.Literal.number(cap)))
                    injected = True
        elif isinstance(tree, exp.Union):
            existing_limit = tree.args.get("limit")
            if existing_limit is None:
                tree.set("limit", exp.Limit(expression=exp.Literal.number(cap)))
                injected = True

        safe_tsql = tree.sql(dialect="tsql")
        return GuardResult(
            valid=True,
            safe_tsql=safe_tsql,
            tables_referenced=tuple(referenced),
            row_limit_injected=injected,
        )
