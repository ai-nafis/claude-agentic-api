# Website and local-information agents

This project demonstrates two ways to coordinate the same two tasks:

- A **Website Agent** reads a user-provided public webpage.
- An **Information Agent** searches Markdown and text files in `information/`.

The Python coordinator and Claude Code agents are independent implementations.
Use either one; they do not call or configure each other. Both use Claude to
proactively choose the appropriate source based on the user's request.

## Setup

Create a project virtual environment and install the Anthropic SDK. This avoids
conflicts with globally installed Python packages:

```sh
python3 -m venv .venv
source .venv/bin/activate
.venv/bin/python -m pip install -r requirements.txt
export ANTHROPIC_API_KEY="your-api-key"
```

In VS Code, select `.venv` as the Python interpreter before running the Python
coordinator.

Always run the Python coordinator with `.venv/bin/python` (or activate `.venv`
first). Do not use the global Anaconda `python`: its HTTP transport packages
may be incompatible and can produce `Decompressor.decompress()` errors when
Claude's API response is read. The `.venv` install uses the versions declared
in `requirements.txt`.

## Python coordinator

Run the simple coordinator from the project root:

```sh
.venv/bin/python src/coordinator.py
```

Enter a request when prompted. Claude chooses between two tools: the Website
Agent fetches a supplied public URL, and the Information Agent searches `.md`
and `.txt` notes in `information/`. Add your own notes to that folder; an
example renewable-energy note is included. The website agent reads one page—it
is not a general search engine. This Python implementation needs
`ANTHROPIC_API_KEY`; its behavior is defined in `src/coordinator.py`.

## Claude Code coordinator and subagents

The `.claude/agents/` folder contains Claude Code agent definitions. To start
Claude Code with the coordinator as the main agent, run this from the project
root:

```sh
claude --agent coordinator
```

Then ask it to research a URL or search the local information folder. The
coordinator delegates to one of these subagents:

- [Coordinator](.claude/agents/coordinator.md)
- [Website Agent](.claude/agents/website-agent.md)
- [Information Agent](.claude/agents/information-agent.md)

Claude Code reads these Markdown files as agent definitions. They are separate
from the Python implementation and do not modify or replace it.
