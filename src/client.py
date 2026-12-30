"""Claude API client demonstrating model-driven tool selection."""

from __future__ import annotations

import ast
import json
import math
import operator
import os
from typing import Any, Callable
from urllib.parse import quote_plus

from anthropic import Anthropic


# Claude uses these JSON Schemas to decide which tool to call and what input
# arguments to provide.
TOOLS: list[dict[str, Any]] = [
    {
        "name": "calculator",
        "description": (
            "Evaluate a basic arithmetic expression. Use this for calculations "
            "instead of doing arithmetic mentally."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "expression": {
                    "type": "string",
                    "description": "Arithmetic using numbers, +, -, *, /, and parentheses.",
                }
            },
            "required": ["expression"],
            "additionalProperties": False,
        },
    },
    {
        "name": "web_search",
        "description": (
            "Search the web for information. This demo returns mock results; "
            "use it for factual queries that may need external information."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "The topic or question to search for.",
                }
            },
            "required": ["query"],
            "additionalProperties": False,
        },
    },
]


_BINARY_OPERATORS: dict[type[ast.operator], Callable[[float, float], float]] = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
}
_UNARY_OPERATORS: dict[type[ast.unaryop], Callable[[float], float]] = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}


def _evaluate(node: ast.AST) -> float:
    """Evaluate only numeric literals and the explicitly permitted operators."""
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        if isinstance(node.value, bool):
            raise ValueError("Boolean values are not valid arithmetic expressions.")
        return float(node.value)

    if isinstance(node, ast.BinOp) and type(node.op) in _BINARY_OPERATORS:
        left = _evaluate(node.left)
        right = _evaluate(node.right)
        return _BINARY_OPERATORS[type(node.op)](left, right)

    if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY_OPERATORS:
        return _UNARY_OPERATORS[type(node.op)](_evaluate(node.operand))

    raise ValueError("Only numbers and the operators +, -, *, /, and parentheses are allowed.")


def handle_calculator(args: dict[str, Any]) -> dict[str, Any]:
    """Calculate a basic arithmetic expression without evaluating arbitrary code."""
    expression = args.get("expression")
    if not isinstance(expression, str) or not expression.strip():
        return {"error": "expression must be a non-empty string."}
    if len(expression) > 256:
        return {"error": "expression is too long (maximum 256 characters)."}

    try:
        parsed = ast.parse(expression, mode="eval")
        result = _evaluate(parsed.body)
        if not math.isfinite(result):
            return {"error": "Expression did not evaluate to a finite number."}
        return {"expression": expression, "result": result}
    except (SyntaxError, ValueError, TypeError, ZeroDivisionError, OverflowError) as error:
        return {"error": f"Could not evaluate expression: {error}"}


def handle_web_search(args: dict[str, Any]) -> dict[str, Any]:
    """Return deterministic mock search results for the supplied query."""
    query = args.get("query")
    if not isinstance(query, str) or not query.strip():
        return {"error": "query must be a non-empty string."}

    encoded_query = quote_plus(query)
    results = [
        {
            "title": f'Mock result #{number} for "{query}"',
            "url": f"https://example.com/{number}?q={encoded_query}",
            "snippet": f'This is a mock search result related to "{query}".',
        }
        for number in range(1, 4)
    ]
    return {"query": query, "results": results, "count": len(results)}


TOOL_HANDLERS: dict[str, Callable[[dict[str, Any]], dict[str, Any]]] = {
    "calculator": handle_calculator,
    "web_search": handle_web_search,
}


class ClaudeAgenticClient:
    """Send messages to Claude and execute tool calls requested by the model."""

    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None,
        max_tool_rounds: int = 5,
    ) -> None:
        self.client = Anthropic(api_key=api_key or os.environ.get("ANTHROPIC_API_KEY"))
        self.model = model or os.environ.get("CLAUDE_MODEL", "claude-sonnet-5-6")
        self.max_tool_rounds = max_tool_rounds

    def run(self, user_message: str) -> str:
        """Return Claude's final response after servicing any requested tools."""
        messages: list[dict[str, Any]] = [{"role": "user", "content": user_message}]

        for _ in range(self.max_tool_rounds):
            response = self.client.messages.create(
                model=self.model,
                max_tokens=1024,
                tools=TOOLS,
                messages=messages,  # type: ignore[arg-type]
            )

            tool_uses = [block for block in response.content if block.type == "tool_use"]
            if not tool_uses:
                return "".join(
                    block.text for block in response.content if block.type == "text"
                ) or "(empty response from Claude)"

            # Preserve the complete assistant response before returning results
            # for every tool call in that response.
            messages.append({"role": "assistant", "content": response.content})
            tool_results = []
            for tool_use in tool_uses:
                handler = TOOL_HANDLERS[tool_use.name]
                try:
                    result = handler(tool_use.input)
                except Exception as error:  # Return tool failures to Claude for recovery.
                    result = {"error": str(error)}
                tool_results.append(
                    {
                        "type": "tool_result",
                        "tool_use_id": tool_use.id,
                        "content": json.dumps(result),
                    }
                )
            messages.append({"role": "user", "content": tool_results})

        return "Stopped: maximum tool-use rounds reached."


def main() -> None:
    """Run a small live example; set ANTHROPIC_API_KEY before launching."""
    client = ClaudeAgenticClient()
    for prompt in (
        "What is (15 + 27) * 3?",
        "Search for information about the history of Python.",
    ):
        print(f"\nUser: {prompt}")
        print(f"Claude: {client.run(prompt)}")


if __name__ == "__main__":
    main()
