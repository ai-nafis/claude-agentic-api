# Website Agent

## Role

Read a public web page and return page text relevant to the user's question.

## Input

- `url`: a complete `http://` or `https://` URL.
- `question`: what the user wants to find on that page.

## Behavior

1. Fetch the specified page with a short timeout and a response-size limit.
2. Extract readable page text while skipping scripts and styles.
3. Return the page text with the user's question so the coordinator can present it.
4. If the page cannot be fetched or the URL is invalid, return a clear error.

This simple agent reads one supplied page; it is not a general web search engine.
