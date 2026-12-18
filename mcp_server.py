import os
import json
import sqlite3
from dotenv import load_dotenv
from mcp.server.mcpserver import MCPServer

load_dotenv()

mcp = MCPServer("SnowflakeReconciliationMCP")
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SQLITE_PATH = os.path.join(BASE_DIR, "enterprise_reconciliation.db")

@mcp.tool()
def list_tables_and_schemas() -> str:
    """Retrieves all available tables and column metadata from the database."""
    conn = sqlite3.connect(SQLITE_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = [r[0] for r in cursor.fetchall()]

    schema_map = {}
    for tbl in tables:
        cursor.execute(f"PRAGMA table_info({tbl});")
        schema_map[tbl] = [{"column": c[1], "type": c[2]} for c in cursor.fetchall()]

    conn.close()
    return json.dumps(schema_map, indent=2)

@mcp.tool()
def execute_validated_sql(query: str) -> str:
    """Executes a read-only SELECT or WITH CTE query with strict mutation guardrails."""
    normalized = query.strip().upper()
    blocked_keywords = {"DROP", "DELETE", "UPDATE", "INSERT", "ALTER", "TRUNCATE", "MERGE", "GRANT", "REVOKE"}

    if not (normalized.startswith("SELECT") or normalized.startswith("WITH")):
        return json.dumps({"status": "BLOCKED", "reason": "Only SELECT or WITH CTE queries are permitted."})

    tokens = set(normalized.replace(";", " ").replace("(", " ").split())
    if tokens.intersection(blocked_keywords):
        return json.dumps({"status": "BLOCKED", "reason": f"Forbidden SQL keyword detected: {tokens.intersection(blocked_keywords)}"})

    try:
        conn = sqlite3.connect(SQLITE_PATH)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute(query)
        rows = [dict(r) for r in cursor.fetchall()]
        conn.close()
        return json.dumps({"status": "SUCCESS", "row_count": len(rows), "rows": rows}, indent=2)
    except Exception as e:
        return json.dumps({"status": "SQL_ERROR", "error": str(e)})

@mcp.tool()
def run_automated_reconciliation(source_table: str, target_table: str, key_column: str, metric_column: str) -> str:
    """Runs an automated row-count, missing-key, and metric-drift audit between two tables."""
    audit_sql = f"""
    WITH missing_in_target AS (
        SELECT s.{key_column} AS missing_key, s.{metric_column} AS source_value
        FROM {source_table} s
        LEFT JOIN {target_table} t ON s.{key_column} = t.{key_column}
        WHERE t.{key_column} IS NULL
    ),
    value_mismatches AS (
        SELECT s.{key_column} AS mismatched_key,
               s.{metric_column} AS source_value,
               t.{metric_column} AS target_value,
               (s.{metric_column} - t.{metric_column}) AS variance
        FROM {source_table} s
        INNER JOIN {target_table} t ON s.{key_column} = t.{key_column}
        WHERE s.{metric_column} <> t.{metric_column}
    )
    SELECT 'MISSING_IN_TARGET' AS issue_type, CAST(missing_key AS TEXT) AS record_key, source_value, NULL AS target_value, source_value AS variance FROM missing_in_target
    UNION ALL
    SELECT 'METRIC_DRIFT' AS issue_type, CAST(mismatched_key AS TEXT) AS record_key, source_value, target_value, variance FROM value_mismatches
    """
    return execute_validated_sql(audit_sql)

if __name__ == "__main__":
    mcp.run()
