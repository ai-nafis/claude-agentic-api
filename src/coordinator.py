"""Claude coordinator with a website reader and local-information agent."""

from __future__ import annotations

import os
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen

from anthropic import Anthropic


SYSTEM_PROMPT = """You are a proactive research coordinator. For every request,
infer which source is appropriate and call exactly one matching subagent tool;
do not wait for the user to name or request an agent. If required information
is missing, ask a brief clarifying question instead of guessing.

Call website_agent when the user provides a URL or asks about a specific public
webpage. Pass the URL and the user's question. If they ask about a specific page
but give no URL, ask them for it.

Call information_agent when the request concerns project notes or local
information. For a general research question with no URL or source specified,
start by checking the local information folder. Do not invent results or claim
that local notes are a web search."""

TOOLS = [
    {
        "name": "website_agent",
        "description": "Use proactively when the user provides a URL or asks about a specific public webpage. Read the page and find information relevant to their question; the user does not need to name this agent.",
        "input_schema": {
            "type": "object",
            "properties": {
                "url": {"type": "string", "description": "The page URL to read."},
                "question": {"type": "string", "description": "What to find on the page."},
            },
            "required": ["url", "question"],
        },
    },
    {
        "name": "information_agent",
        "description": "Use proactively for questions about project notes or local information. For general research without a URL, check the local information folder first; the user does not need to name this agent.",
        "input_schema": {
            "type": "object",
            "properties": {"query": {"type": "string"}},
            "required": ["query"],
        },
    },
]


class _PageText(HTMLParser):
    """Collect visible text from a web page, skipping script and style blocks."""

    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []
        self.skip_depth = 0

    def handle_starttag(self, tag: str, _attrs: list[tuple[str, str | None]]) -> None:
        del _attrs
        if tag in {"script", "style"}:
            self.skip_depth += 1

    def handle_endtag(self, tag: str) -> None:
        if tag in {"script", "style"} and self.skip_depth:
            self.skip_depth -= 1

    def handle_data(self, data: str) -> None:
        if not self.skip_depth and data.strip():
            self.parts.append(data.strip())


class WebsiteSubagent:
    def run(self, url: str, question: str) -> str:
        parsed = urlparse(url)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            return "Please provide a complete http:// or https:// page URL."

        request = Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; ResearchAgent/1.0)"})
        try:
            with urlopen(request, timeout=10) as response:
                html = response.read(500_000).decode("utf-8", errors="replace")
        except (OSError, URLError, ValueError) as error:
            return f"Could not read website: {error}"

        parser = _PageText()
        parser.feed(html)
        page_text = " ".join(parser.parts)[:4000]
        if not page_text:
            return f"No readable page text found at {url}."
        return f"Page: {url}\nQuestion: {question}\nPage text: {page_text}"


class InformationSubagent:
    def __init__(self, folder: Path | None = None) -> None:
        self.folder = folder or Path(__file__).resolve().parent.parent / "information"

    def run(self, query: str) -> str:
        terms = set(re.findall(r"[a-z0-9]+", query.lower()))
        matches: list[str] = []
        for path in sorted(self.folder.rglob("*")):
            if path.suffix.lower() not in {".md", ".txt"}:
                continue
            try:
                for line_number, line in enumerate(path.read_text().splitlines(), 1):
                    if terms.intersection(re.findall(r"[a-z0-9]+", line.lower())):
                        matches.append(f"{path.name}:{line_number}: {line.strip()}")
            except OSError:
                continue

        if not matches:
            return f"No matching information found for: {query}"
        return "\n".join(matches[:8])


class Coordinator:
    def __init__(self, api_key: str | None = None) -> None:
        self.client = Anthropic(api_key=api_key or os.environ.get("ANTHROPIC_API_KEY"))
        self.model = os.environ.get("CLAUDE_MODEL", "claude-sonnet-5-6")
        self.agents = {
            "website_agent": WebsiteSubagent(),
            "information_agent": InformationSubagent(),
        }

    def run(self, query: str) -> str:
        query = query.strip()
        if not query:
            raise ValueError("Please enter a query.")

        response = self.client.messages.create(
            model=self.model,
            max_tokens=128,
            system=SYSTEM_PROMPT,
            tools=TOOLS,
            tool_choice={"type": "auto"},
            messages=[{"role": "user", "content": query}],
        )
        calls = [block for block in response.content if block.type == "tool_use"]
        if not calls:
            return "".join(
                block.text for block in response.content if block.type == "text"
            ) or "Please clarify what information you need."
        if len(calls) != 1:
            raise RuntimeError("Expected Claude to select exactly one subagent.")

        call = calls[0]
        agent = self.agents.get(call.name)
        if agent is None:
            raise RuntimeError(f"Claude selected an unknown subagent: {call.name}")
        return agent.run(**call.input)


if __name__ == "__main__":
    print(Coordinator().run(input("What information should I find? ")))
