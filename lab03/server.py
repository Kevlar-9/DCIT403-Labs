"""MCP tools for the sample community-pharmacy inventory."""

import csv
import os
import tempfile
from datetime import date
from pathlib import Path

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("pharmacy-stock")
DATA = Path(os.environ.get(
    "PHARMACY_STOCK_CSV",
    str(Path(__file__).resolve().parent / "data" / "pharmacy_stock.csv"),
))
FIELDS = ["item", "strength", "form", "quantity", "unit_price_ghs", "expiry_date"]


def load() -> list[dict[str, str]]:
    """Load all inventory rows from the configured CSV file."""
    with DATA.open(newline="", encoding="utf-8") as stock_file:
        return list(csv.DictReader(stock_file))


def _save(rows: list[dict[str, str]]) -> None:
    """Atomically replace the inventory CSV after a successful sale."""
    temporary_path = None
    try:
        with tempfile.NamedTemporaryFile(
            "w", newline="", encoding="utf-8", dir=DATA.parent, delete=False
        ) as stock_file:
            temporary_path = Path(stock_file.name)
            writer = csv.DictWriter(stock_file, fieldnames=FIELDS)
            writer.writeheader()
            writer.writerows(rows)
        os.replace(temporary_path, DATA)
    except Exception:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)
        raise


@mcp.tool()
def check_stock(item: str, strength: str = "") -> list[dict[str, str]]:
    """Return inventory rows whose item name contains item and, if supplied, whose strength contains strength."""
    rows = [row for row in load() if item.casefold() in row["item"].casefold()]
    if strength:
        rows = [
            row for row in rows
            if strength.casefold() in row["strength"].casefold()
        ]
    return rows


@mcp.tool()
def search_items(query: str) -> list[dict[str, str]]:
    """Search item names, strengths, and forms for the supplied text."""
    term = query.casefold().strip()
    if not term:
        return []
    return [
        row for row in load()
        if any(term in row[field].casefold() for field in ("item", "strength", "form"))
    ]


@mcp.tool()
def list_expiring(days: int) -> list[dict[str, str]]:
    """List stock rows expiring from today through the next days days, inclusive."""
    if days < 0:
        raise ValueError("days must be zero or greater")
    today = date.today()
    expiring = []
    for row in load():
        expiry = date.fromisoformat(row["expiry_date"])
        if today <= expiry <= today.fromordinal(today.toordinal() + days):
            expiring.append(row)
    return expiring


@mcp.tool()
def record_sale(item: str, strength: str, qty: int) -> dict[str, str | bool | int]:
    """Record a sale of qty packs of the exact item and strength, only when qty is positive and sufficient stock is available."""
    if isinstance(qty, bool) or not isinstance(qty, int) or qty <= 0:
        return {"success": False, "message": "Sale refused: quantity must be a positive whole number."}

    rows = load()
    matches = [
        row for row in rows
        if row["item"].casefold() == item.casefold()
        and row["strength"].casefold() == strength.casefold()
    ]
    if not matches:
        return {"success": False, "message": f"Sale refused: no exact stock record found for {item} {strength}."}
    if len(matches) > 1:
        return {"success": False, "message": f"Sale refused: multiple stock records match {item} {strength}; please clarify."}

    row = matches[0]
    available = int(row["quantity"])
    if qty > available:
        return {
            "success": False,
            "message": f"Sale refused: only {available} pack(s) of {item} {strength} are in stock; requested {qty}.",
        }

    row["quantity"] = str(available - qty)
    _save(rows)
    return {
        "success": True,
        "message": f"Sale recorded: {qty} pack(s) of {item} {strength}.",
        "remaining": available - qty,
    }


if __name__ == "__main__":
    mcp.run()
