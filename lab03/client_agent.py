"""LiteLLM function-calling agent that discovers pharmacy tools over MCP."""

import argparse
import asyncio
import json
import os
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from litellm import acompletion
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

LAB_DIR = Path(__file__).resolve().parent
load_dotenv(LAB_DIR.parent / ".env")
MODEL = os.getenv("LLM_MODEL", "groq/openai/gpt-oss-20b")
MAX_ROUNDS = 6
SALE_INTENT = re.compile(
    r"\b(?:sell|selling|record(?:ing)?\s+(?:a\s+)?sale|purchase|buy)\b",
    re.IGNORECASE,
)
SYSTEM_PROMPT = """You are a helpful community pharmacy stock assistant.
Always call an available tool before answering a stock, expiry, price, or sale
question. Use check_stock to find item prices, and calculate the requested pack
total from unit_price_ghs. Use record_sale for every sale request; do not
substitute a stock lookup for the sale. Never claim a sale succeeded unless
record_sale confirms success. Never oversell. Prices are in Ghana cedis (GHS).
Keep answers concise and use only tool results."""
REACT_SYSTEM_PROMPT = """You are a ReAct-style pharmacy stock assistant. For each
question, call an available tool to gather evidence, then answer from its
observation. Use check_stock to find item prices and calculate pack totals.
Use record_sale for every sale request; do not substitute a stock lookup.
Never claim a sale succeeded unless record_sale confirms success. Never
oversell. Prices are in GHS. Keep answers concise; do not reveal private
chain-of-thought."""
LOG_PATH = Path(os.getenv("PHARMACY_TOOL_LOG", str(LAB_DIR / "evidence" / "tool_calls.jsonl")))


def _tool_schemas(tools: list[Any]) -> list[dict[str, Any]]:
    return [
        {
            "type": "function",
            "function": {
                "name": tool.name,
                "description": tool.description,
                "parameters": tool.inputSchema,
            },
        }
        for tool in tools
    ]


def _tool_result_text(result: Any) -> str:
    content = []
    for part in result.content:
        text = getattr(part, "text", None)
        content.append(
            text if text is not None
            else json.dumps(part.model_dump(mode="json"), ensure_ascii=False)
        )
    text = "\n".join(content)
    return f"Tool reported an error: {text}" if result.isError else text


def _append_tool_log(
    question: str,
    name: str,
    arguments: dict[str, Any],
    summary: str,
    duration_ms: float,
) -> None:
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    entry = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "question": question,
        "tool": name,
        "arguments": arguments,
        "result_summary": summary[:240],
        "duration_ms": round(duration_ms, 2),
    }
    with LOG_PATH.open("a", encoding="utf-8") as log_file:
        log_file.write(json.dumps(entry, ensure_ascii=False) + "\n")


def write_react_trace(
    path: Path,
    question: str,
    trace: list[dict[str, Any]],
    answer: str,
) -> None:
    lines = [
        "Lab 3 ReAct agent using MCP",
        f"Question: {question}",
        "Tool list: discovered from the pharmacy-stock MCP server with list_tools().",
    ]
    for step, entry in enumerate(trace, 1):
        lines.extend([
            f"Action {step}: {entry['tool']}({json.dumps(entry['arguments'], ensure_ascii=False)})",
            f"Observation {step}: {entry['observation']}",
        ])
    lines.extend([
        f"Final answer: {answer}",
        "Change from the Lab 2 text protocol: the prompt directs the agent to select discovered MCP tools; the parser handles native JSON tool calls and sends observations as tool-role messages instead of parsing textual Action/Observation markers.",
    ])
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


async def run_question(
    question: str,
    *,
    react: bool = False,
    trace: list[dict[str, Any]] | None = None,
) -> str:
    """Answer one question using tools discovered from the MCP server."""
    stock_path = os.environ.get("PHARMACY_STOCK_CSV")
    sale_request = SALE_INTENT.search(question) is not None
    params = StdioServerParameters(
        command=sys.executable,
        args=["server.py"],
        env={"PHARMACY_STOCK_CSV": stock_path} if stock_path else None,
        cwd=str(LAB_DIR),
    )
    async with stdio_client(params) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            tools = (await session.list_tools()).tools
            schemas = _tool_schemas(tools)
            messages = [
                {"role": "system", "content": REACT_SYSTEM_PROMPT if react else SYSTEM_PROMPT},
                {"role": "user", "content": question},
            ]

            for _ in range(MAX_ROUNDS):
                available_schemas = schemas
                if sale_request:
                    available_schemas = [
                        schema for schema in schemas
                        if schema["function"]["name"] == "record_sale"
                    ]
                    if not available_schemas:
                        raise RuntimeError("The MCP server did not expose the required record_sale tool.")
                else:
                    available_schemas = [
                        schema for schema in schemas
                        if schema["function"]["name"] != "record_sale"
                    ]
                response = await acompletion(
                    model=MODEL,
                    messages=messages,
                    tools=available_schemas,
                    temperature=0,
                )
                message = response.choices[0].message
                if not message.tool_calls:
                    if sale_request:
                        raise RuntimeError("The model did not call record_sale for a sale request.")
                    return message.content or ""
                if sale_request and (
                    len(message.tool_calls) != 1
                    or message.tool_calls[0].function.name != "record_sale"
                ):
                    raise RuntimeError("A sale request must produce exactly one record_sale tool call.")

                messages.append(message.model_dump())
                for tool_call in message.tool_calls:
                    name = tool_call.function.name
                    arguments = json.loads(tool_call.function.arguments or "{}")
                    started = time.perf_counter()
                    try:
                        result = await session.call_tool(name, arguments)
                        result_text = _tool_result_text(result)
                    except Exception as error:
                        result_text = json.dumps({"error": str(error)}, ensure_ascii=False)
                        _append_tool_log(
                            question,
                            name,
                            arguments,
                            result_text,
                            (time.perf_counter() - started) * 1000,
                        )
                        if trace is not None:
                            trace.append({
                                "tool": name,
                                "arguments": arguments,
                                "observation": result_text,
                            })
                        raise

                    _append_tool_log(
                        question,
                        name,
                        arguments,
                        result_text,
                        (time.perf_counter() - started) * 1000,
                    )
                    if trace is not None:
                        trace.append({
                            "tool": name,
                            "arguments": arguments,
                            "observation": result_text,
                        })
                    messages.append({
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": result_text,
                    })
                    if sale_request:
                        sale_result = json.loads(result_text)
                        answer = sale_result.get("message", result_text)
                        if sale_result.get("success"):
                            answer += f" Remaining stock: {sale_result['remaining']} packs."
                        return answer

    raise RuntimeError(f"Agent exceeded {MAX_ROUNDS} model turns without a final answer.")


async def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--question", help="Ask one question, then exit.")
    parser.add_argument("--react", action="store_true", help="Use the ReAct-style prompt.")
    parser.add_argument("--trace-file", type=Path, help="Write a ReAct trace to this file.")
    args = parser.parse_args()

    if args.question:
        trace: list[dict[str, Any]] = []
        answer = await run_question(
            args.question,
            react=args.react or args.trace_file is not None,
            trace=trace if args.trace_file is not None else None,
        )
        if args.trace_file is not None:
            write_react_trace(args.trace_file, args.question, trace, answer)
        else:
            print(answer)
        return

    print("Pharmacy stock assistant. Type 'quit' to exit.")
    while True:
        question = input("\nYou: ").strip()
        if question.casefold() in {"quit", "exit"}:
            return
        if question:
            print(f"Assistant: {await run_question(question, react=args.react)}")


if __name__ == "__main__":
    asyncio.run(main())
