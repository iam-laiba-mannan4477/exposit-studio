# Code blocks (on screen, ch1, ch3, ch4)

Invented client and library names (`model`, `tools`, `store`, `reranker`): no real SDK, no keys, no URLs.
Max 12 lines each, dark theme, at least 30 px at 1080p. The line being spoken about is highlighted.

## Code 1: the agent loop (ch1)
Caption: "Ask the model, run the tool it asks for, repeat, with a limit."

```python
MAX_STEPS = 8

def run_agent(goal):
    history = [{"role": "user", "content": goal}]
    for step in range(MAX_STEPS):
        reply = model.ask(history, tools=TOOLS)
        history.append(reply.message)
        if not reply.tool_call:
            return reply.text          # done
        result = tools.run(reply.tool_call)
        history.append(result)         # observe
    return hand_to_human(history)
```

## Code 2: retrieval (ch3)
Caption: "Turn the question into numbers, find the closest chunks, keep the best four."

```python
def retrieve(question):
    vector = model.embed(question)
    matches = store.search(vector, limit=20)
    best = reranker.sort(question, matches)[:4]
    return [(m.text, m.source_url) for m in best]
```

## Code 3: the refund tool's schema (ch4)
Caption: "The form the model must fill in to ask for a refund."

```json
{
  "name": "issue_refund",
  "description": "Refund part or all of one order.",
  "parameters": {
    "type": "object",
    "properties": {
      "order_id": { "type": "string" },
      "amount":   { "type": "number", "minimum": 0.01 }
    },
    "required": ["order_id", "amount"]
  }
}
```

Note for the reviewer: code 3 is 12 lines; the brief asks for about 10.
