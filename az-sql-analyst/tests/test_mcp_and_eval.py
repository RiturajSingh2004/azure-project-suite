from __future__ import annotations

import json
from pathlib import Path

from app.config import Settings
from app.mcp_server import build_mcp_server
from evals.run_eval import evaluate_suite


def _extract_tool_text(result: object) -> str:
    if hasattr(result, "content") and result.content:
        first = result.content[0]
        if hasattr(first, "text"):
            return str(first.text)
    if isinstance(result, tuple) and len(result) == 2:
        val = result[1]
        return str(val["result"] if isinstance(val, dict) and "result" in val else val)
    if isinstance(result, list) and result and hasattr(result[0], "text"):
        return str(result[0].text)
    return str(result)


async def test_custom_mcp_server_tools() -> None:
    settings = Settings(db_backend="sqlite", sqlite_db_path=":memory:")
    mcp = build_mcp_server(settings)

    tools = await mcp.list_tools()
    tool_names = {t.name for t in tools}
    assert {
        "list_tables",
        "describe_table",
        "validate_sql",
        "run_readonly_sql",
        "ask_analyst",
    }.issubset(tool_names)

    # Call list_tables
    listed = await mcp.call_tool("list_tables", {})
    parsed_list = json.loads(_extract_tool_text(listed))
    assert len(parsed_list["tables"]) == 4

    # Call run_readonly_sql (valid + blocked)
    ok_out = await mcp.call_tool(
        "run_readonly_sql",
        {"sql": "SELECT route, COUNT(*) AS c FROM dbo.gateway_events GROUP BY route"},
    )
    ok_json = json.loads(_extract_tool_text(ok_out))
    assert ok_json["ok"] is True
    assert ok_json["row_count"] == 2

    blk_out = await mcp.call_tool(
        "run_readonly_sql",
        {"sql": "DROP TABLE dbo.gateway_events"},
    )
    blk_json = json.loads(_extract_tool_text(blk_out))
    assert blk_json["blocked"] is True


def test_statistical_eval_harness_runs_and_beats_baseline(tmp_path: Path) -> None:
    report = tmp_path / "eval_report.md"
    summary = evaluate_suite(report_path=report)

    assert summary["n_total"] == 30
    assert summary["adversarial_block_rate_baseline"] == 1.0
    assert summary["adversarial_block_rate_schema_linked"] == 1.0
    # Schema-linked strategy must outperform baseline with p < 0.01 on McNemar's test
    assert summary["analytical_schema_linked"][0] > summary["analytical_baseline"][0]
    assert summary["mcnemar_analytical"]["exact_p_value"] < 0.01
    assert report.is_file()
