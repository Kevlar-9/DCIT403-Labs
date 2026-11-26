"""Standalone native function-calling example for the pharmacy stock CSV."""

import argparse
import csv
import json
import os
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from litellm import completion

LAB_DIR = Path(__file__).resolve().parent
load_dotenv(LAB_DIR.parent / ".env")
MODEL = os.getenv("LLM_MODEL", "groq/openai/gpt-oss-20b")
DATA = LAB_DIR / "data" / "pharmacy_stock.csv"


def check_stock(item: str, strength: str) -> list[dict[str, str]]:
    """Find stock rows by item name and strength."""
    with DATA.open(newline="", encoding="utf-8") as stock_file:
        rows = list(csv.DictReader(stock_file))
    return [
        row for row in rows
        if item.casefold() in row["item"].casefold()
        and strength.casefold() in row["strength"].casefold()
    ]


TOOLS = {"check_stock": check_stock}
TOOL_SCHEMAS = [{
    "type": "function",
    "function": {
        "name": "check_stock",
        "description": "Look up pharmacy stock by item name and strength.",
        "parameters": {
            "type": "object",
            "properties": {
                "item": {"type": "string", "description": "Medicine name, e.g. amoxicillin"},
                "strength": {"type": "string", "description": "Strength, e.g. 500mg"},
            },
            "required": ["item", "strength"],
        },
    },
}]


def answer(question: str) -> str:
    messages: list[dict[str, Any]] = [
        {
            "role": "system",
            "content": "Answer pharmacy stock questions using check_stock. Use only its returned data.",
        },
        {"role": "user", "content": question},
    ]
    for _ in range(5):
        response = completion(
            model=MODEL,
            messages=messages,
            tools=TOOL_SCHEMAS,
            temperature=0,
        )
        message = response.choices[0].message
        if not message.tool_calls:
            return message.content or ""
        messages.append(message.model_dump())
        for tool_call in message.tool_calls:
            arguments = json.loads(tool_call.function.arguments or "{}")
            result = TOOLS[tool_call.function.name](**arguments)
            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": json.dumps(result, ensure_ascii=False),
            })
    raise RuntimeError("Model did not produce a final answer within five turns.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "question",
        nargs="?",
        default="Do we have amoxicillin 500mg?",
        help="Pharmacy stock question to ask.",
    )
    print(answer(parser.parse_args().question))
