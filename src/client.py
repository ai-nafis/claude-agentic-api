"""A small Claude client with a calculator and mock web-search tool."""

import ast
import json
import os
from typing import Any

from anthropic import Anthropic


TOOLS = [
    {
        "name": "calculator",
        "description": "Calculate a basic arithmetic expression.",
        "input_schema": {
            "type": "object",
            "properties": {"expression": {"type": "string"}},
            "required": ["expression"],
        },
    },
    {
        "name": "web_search",
        "description": "Search the web (returns mock results in this example).",
        "input_schema": {
            "type": "object",
            "properties": {"query": {"type": "string"}},
            "required": ["query"],
        },
    },
]


def _calculate(node: ast.AST) -> float:
    """Evaluate only basic arithmetic, not arbitrary Python code."""
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp):
        left, right = _calculate(node.left), _calculate(node.right)
        if isinstance(node.op, ast.Add):
            return left + right
        if isinstance(node.op, ast.Sub):
            return left - right
        if isinstance(node.op, ast.Mult):
            return left * right
        if isinstance(node.op, ast.Div):
            return left / right
    if isinstance(node, ast.UnaryOp):
        value = _calculate(node.operand)
        if isinstance(node.op, ast.UAdd):
            return value
        if isinstance(node.op, ast.USub):
            return -value
    raise ValueError("Use numbers and +, -, *, /, or parentheses only.")


def calculator(args: dict[str, Any]) -> dict[str, Any]:
    expression = args.get("expression", "")
    try:
        result = _calculate(ast.parse(expression, mode="eval").body)
        return {"expression": expression, "result": result}
    except (SyntaxError, ValueError, TypeError, ZeroDivisionError) as error:
        return {"error": str(error)}


def web_search(args: dict[str, Any]) -> dict[str, Any]:
    query = args.get("query", "")
    return {
        "query": query,
        "results": [
            {"title": f'Mock result for "{query}"', "url": "https://example.com"}
        ],
    }


HANDLERS = {"calculator": calculator, "web_search": web_search}


class ClaudeAgenticClient:
    def __init__(self, api_key: str | None = None) -> None:
        self.client = Anthropic(api_key=api_key or os.environ.get("ANTHROPIC_API_KEY"))
        self.model = os.environ.get("CLAUDE_MODEL", "claude-sonnet-5-6")

    def run(self, prompt: str) -> str:
        messages: list[dict[str, Any]] = [{"role": "user", "content": prompt}]

        for _ in range(5):
            response = self.client.messages.create(
                model=self.model, max_tokens=1024, tools=TOOLS, messages=messages
            )
            text = "".join(
                block.text for block in response.content if block.type == "text"
            )

            if response.stop_reason in {"end_turn", "stop_sequence", "refusal"}:
                return text or "(empty response)"
            if response.stop_reason == "max_tokens":
                return text + "\n[Response may be incomplete: max_tokens reached.]"
            if response.stop_reason != "tool_use":
                raise RuntimeError(f"Unexpected stop reason: {response.stop_reason}")

            calls = [block for block in response.content if block.type == "tool_use"]
            messages.append({"role": "assistant", "content": response.content})
            results = []
            for call in calls:
                handler = HANDLERS.get(call.name)
                result = handler(call.input) if handler else {"error": "Unknown tool"}
                results.append(
                    {
                        "type": "tool_result",
                        "tool_use_id": call.id,
                        "content": json.dumps(result),
                    }
                )
            messages.append({"role": "user", "content": results})

        return "Stopped after 5 tool-use rounds."


if __name__ == "__main__":
    client = ClaudeAgenticClient()
    print(client.run("What is (15 + 27) * 3?"))
