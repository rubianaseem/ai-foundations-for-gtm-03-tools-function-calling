# Details

## API cost assumptions

The default run makes no API calls and costs nothing. Only `python lesson.py --claude` calls Anthropic.

I have no access to anyone's billing account, so these are assumptions, not measurements:

- Measured from this repo: the system prompt is 542 characters, the three tool definitions are 1,169 characters as JSON, and one contact tool result is 315 to 682 characters. At an assumed 4 characters per token that is about 430 tokens for prompt plus tools, and up to about 170 tokens per tool result.
- Anthropic's tool use overview ([platform.claude.com/docs/en/agents-and-tools/tool-use/overview](https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview), checked 8 Dec 2026) lists a tool use system prompt of 496 tokens for Claude Haiku 4.5 with `tool_choice` auto, added to every request that has tools.
- So a first call is roughly 950 input tokens and later calls grow with each tool call and result; assume about 1,100 input tokens per call on average and under 100 output tokens (`max_tokens=600` caps it).
- Anthropic's pricing page ([platform.claude.com/docs/en/about-claude/pricing](https://platform.claude.com/docs/en/about-claude/pricing), checked 8 Dec 2026) lists Claude Haiku 4.5 at $1 per million input tokens and $5 per million output tokens.
- One call: about 1,100 x $1/1,000,000 + 100 x $5/1,000,000 = about $0.0016.
- If real Claude used the same 28 model calls as the simulated run (an assumption; real behaviour will differ), the whole run is about 28 x $0.0016, roughly 4.5 US cents. The step cap is what bounds the worst case: at most 11 x 4 = 44 calls.
- Prices and tokenizers change. Check the pages before relying on this.

Tools add a fixed overhead to every call, so a tool loop costs more per question than a single prompt. That is one reason to keep the tool list short.

## Stack-swap table

| This lesson uses | Swap for | What changes |
|---|---|---|
| Scripted simulation | Claude via `--claude`, or another provider wrapped as `model(system, messages, tools) -> blocks` | Real tool choices; same executor |
| Anthropic message format (`tool_use`, `tool_result`, `is_error`) | OpenAI function calling (`function_call` and `function_call_output` items with a `call_id`) | Different field names, same loop |
| Hand-written `validate()` | `jsonschema` library, or provider strict tool modes | Fuller schema support; keep your own allowlist and extra checks anyway |
| CSV in memory | HubSpot CRM API with read scopes only, Salesforce REST with a read-only integration user | GET calls in the three `_tool` methods; see SETUP.md |
| Your own loop | An SDK tool runner, or an MCP server (lesson 8) | Less code; the allowlist and field minimisation must still live somewhere you control |
| `output/lesson3_tool_audit.csv` | Your logging or SIEM tool | Keep arguments, outcome and refusals; avoid logging full records |

## Customise for your stack

- **Your fields:** edit `RETURN_FIELDS` for what answers need, and keep sensitive fields out. Add a test that names the fields you promised never to return.
- **Your id formats:** HubSpot record ids are numeric and Salesforce ids are 15 or 18 characters; change the `record_id` pattern to match.
- **Your search rules:** `MAX_RESULTS`, `BROAD_SEARCH_WORDS` and the minimum name length in the schema.
- **Your cap:** `MAX_STEPS`. Four is a teaching default.
- **Your placeholders:** add values like "TBD" to `EMPTY_MARKERS`.

## Honest production gaps

- The default model is a script. It shows how the executor behaves when a model misbehaves. It says nothing about how often a real model asks for a write tool or obeys an injected note, and the counts in this repo (28 model calls, 19 tool calls, 3 refused, 2 invalid) describe my script, not Claude.
- The Claude path is tested only with a fake client. I have not run it live for this lesson.
- The validator is a small subset of JSON Schema.
- The injection scanner is a short pattern list; exercise 4 shows it missing a rephrased note. The real protection here is that no write tool exists.
- Name search is exact-token matching after removing accents. It does not handle nicknames ("Alex" and "Alexander"), typos or transliteration.
- The rate limit is simulated once per scenario. There are no real timeouts, retries with backoff, or `Retry-After` handling; my flagship [recurring-crm-import-guard](https://github.com/rubianaseem/recurring-crm-import-guard) shows that part.
- The final answer is the model's own text. This lesson does not check that the answer matches the tool results; grounding checks came in lesson 1, and evals come in lesson 6.
- Ten synthetic rows. Real portals bring volume, pagination, associations and permissions not covered here.
