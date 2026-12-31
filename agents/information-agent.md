# Information Folder Agent

## Role

Find relevant notes in the project's local `information/` folder.

## Input

- `query`: words describing the information the user needs.

## Behavior

1. Search `.md` and `.txt` files under `information/`.
2. Return up to eight matching lines with their filenames and line numbers.
3. Say when no matching information is found.

Add or edit Markdown and text files in `information/` to change the local
knowledge this agent can find. This simple agent searches matching words; it is
not a semantic search system.
