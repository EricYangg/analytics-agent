"""Describe the warehouse in plain text, so the model knows what it can query."""
import duckdb

from src.tools import DB_PATH

# Business meaning that column names alone do not tell you.
NOTES = """
Notes:
- One row per order in fct_orders. One row per order line in fct_order_lines.
- Net revenue = sum(subtotal_amount) on fct_orders: after discounts, before tax.
- refund_amount includes tax. Never subtract it from net revenue.
- order_date is the local Toronto date. Use it for anything about days, months or years.
- Guest orders have a null customer_id.
- dim_customers.lifetime_orders is 0 for customers who never ordered.
- Data covers 2024-01-01 to 2026-10-31. There is no marketing, cost or inventory data.
""".strip()


def schema_text(db_path: str = DB_PATH) -> str:
    with duckdb.connect(db_path, read_only=True) as con:
        rows = con.execute(
            "select table_name, column_name, data_type from information_schema.columns "
            "order by table_name, ordinal_position"
        ).fetchall()

    tables: dict[str, list[str]] = {}
    for table, column, dtype in rows:
        tables.setdefault(table, []).append(f"{column} {dtype}")

    lines = [f"{table}({', '.join(cols)})" for table, cols in tables.items()]
    return "Tables (DuckDB SQL):\n" + "\n".join(lines) + "\n\n" + NOTES
