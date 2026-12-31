# claude-agentic-api

Python example of a Claude API client with two model-selectable tools:

- `calculator` accepts an arithmetic `expression` and returns its result.
- `web_search` accepts a `query` and returns mock search results.

Each tool is registered in `src/client.py` with a name, description, and
JSON Schema `input_schema`. `ClaudeAgenticClient.run()` sends the schemas to
Claude, executes requested tools, and returns their results for Claude to use.

## Run the Python example

Create a project virtual environment and install the dependencies. This avoids
using an older or conflicting Anthropic/HTTP transport installation from a
global Anaconda environment:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
export ANTHROPIC_API_KEY="your-api-key"
.venv/bin/python src/client.py
```

In VS Code, select `.venv` as the Python interpreter before running the file.
The client defaults to `claude-sonnet-5-6`; set `CLAUDE_MODEL` to use another
model available to your API account. The web search handler is a stub and does
not make network requests.

## Coordinator and subagents (hub-and-spoke example)

Run the simple coordinator from the project root:

```sh
.venv/bin/python src/coordinator.py
```

Enter a request when prompted. Claude chooses between two tools: the Website
Agent fetches a supplied public URL, and the Information Agent searches `.md`
and `.txt` notes in `information/`. Add your own notes to that folder; an
example renewable-energy note is included. The website agent reads one page—it
is not a general search engine. This example needs `ANTHROPIC_API_KEY`. See
`src/coordinator.py` for the implementation. The Markdown role definitions are:

- [Coordinator Agent](agents/coordinator.md)
- [Website Agent](agents/website-agent.md)
- [Information Folder Agent](agents/information-agent.md)

The Markdown files describe the agents; their executable behavior is in
`src/coordinator.py`.
