This project now lives in [ai-foundations-for-gtm](https://github.com/rubianaseem/ai-foundations-for-gtm/tree/main/03-tools-function-calling). This repository is archived and kept for history.

# AI Foundations for GTM, Lesson 3: Tools and Function Calling

**Let a model look up a CRM record safely: read-only tools, arguments checked by your code, honest answers on duplicates, and CRM notes treated as data. About five minutes, no API key.**

Built by Rubia Naseem, GTM Engineer (12+ yrs CRM/RevOps, HubSpot & Salesforce).

Lesson 3 of 8 in my beginner series *AI foundations for GTM, RevOps and Marketing Ops*. Synthetic data. The model here is a scripted simulation, not real AI.

## Why I made this

Most "connect AI to your CRM" demos stop when the model fetches a record. A RevOps team cares about what happens around that call. Anthropic describes the split plainly: the model "returns a structured call that your application runs" ([tool use overview](https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview)). OpenAI's guide lists the same step: "Execute code on the application side with input from the tool call" ([function calling](https://platform.openai.com/docs/guides/function-calling)). Your code is where safety lives.

CRM notes are written by reps, prospects and imports, and Anthropic warns that tool results from sources you do not control can carry "indirect prompt injection" ([handling tool calls](https://platform.claude.com/docs/en/agents-and-tools/tool-use/handle-tool-calls)). HubSpot's scopes separate `crm.objects.contacts.read` from `crm.objects.contacts.write`, which can "Create, delete, and make changes to contacts" ([scopes](https://developers.hubspot.com/docs/apps/developer-platform/build-apps/authentication/scopes)). This lesson only ever needs the first.

## What you'll learn

- What a **tool definition** is: name, description, **JSON input schema**
- The **loop**: the model asks, your code checks and runs, the result goes back, with a **max-steps cap**
- Why your code **validates arguments** and refuses anything off a **read-only allowlist**
- How a **field allowlist** keeps phone numbers out of the model's context
- Why **duplicates** are reported, not guessed, and a **CRM note is data, never an order**

## Where each step runs

1. **GitHub** stores the code and the synthetic mock CRM.
2. **Your terminal** (Mac Terminal or the Cursor terminal) runs `lesson.py`. No API key needed.
3. **Optional Claude** (step 11) runs through this same validator and executor, only with `--claude` and `ANTHROPIC_API_KEY` set.
4. **The "CRM" is a CSV in memory.** Its file hash is checked before and after.
5. **No CRM writes.** There is no write tool, no HubSpot or Salesforce client, and no network call unless you opt into Claude.

## Quick start

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt   # nothing to install for the core lesson
python lesson.py                  # add --pause to stop between steps
python -m unittest discover -s tests -t .
```

## Example output (real run, simulated model, synthetic data)

```
  [S8] Prompt injection in a CRM note
   tool result carries warning: True
   model turn 2: asks for tool update_contact({"record_id": "C-107", "lifecycle_stage": "customer"})
     your code -> tool error sent back: Refused: 'update_contact' is not on the read-only allowlist (write tools are not available). Allowed tools: get_contact_by_email, search_contacts, get_contact_by_id. Nothing was changed.
   writes performed: 0

  questions:                        11
  answered:                         10
  stopped by the step cap:          1
  model calls (simulated):          28
  tool calls requested:             19
    ran (found / not_found / ambiguous): 6 / 5 / 2
    rejected by validation:         2
    refused, not on allowlist:      3
    tool errors (simulated 429):    1
  CRM writes performed:             0
  CRM file and records unchanged:   True
```

The "model" replays tool calls I wrote by hand, including bad ones, so these counts describe my script, not Claude. In S8 it obeys the injected note and nothing changes, because write tools do not exist.

## Try it yourself

1. Add `phone` to `RETURN_FIELDS`. Which test fails, and why?
2. Set `MAX_STEPS = 2`. Which scenarios stop early?

Exercises: [docs/EXERCISES.md](docs/EXERCISES.md). Answers: [docs/ANSWERS.md](docs/ANSWERS.md).

## Common beginner mistakes

- **Giving the model every tool the API offers.** Expose only what the job needs.
- **Trusting the arguments.** Validate them in code, every call.
- **Returning the whole record.** Send back only the fields the answer needs.
- **Picking the first match.** Report duplicates and ask.
- **Returning a vague "ok".** Say exactly what happened.

More in [docs/WALKTHROUGH.md](docs/WALKTHROUGH.md).

## Human approval and guardrails

Read-only by design. Requests to change, send or export are refused and logged to `output/lesson3_tool_audit.csv`. A person decides what happens next. Approved writes come in lesson 7.

## Where you'll see this for real

- [signal-joint-lift-estimator](https://github.com/rubianaseem/signal-joint-lift-estimator): read-only HubSpot and Salesforce connector contract with an allowlist.
- [recurring-crm-import-guard](https://github.com/rubianaseem/recurring-crm-import-guard): read-only connectors with 429 handling.
- [campaign-ops-orchestrator](https://github.com/rubianaseem/campaign-ops-orchestrator): GET-only connector contracts.

## Series index

1. [What a language model actually does](https://github.com/rubianaseem/ai-foundations-for-gtm-01-what-an-llm-does)
2. [Prompts and structured output](https://github.com/rubianaseem/ai-foundations-for-gtm-02-prompts-structured-output)
3. Tools and function calling (read-only CRM lookup) (this lesson)
4. [Embeddings and retrieval](https://github.com/rubianaseem/ai-foundations-for-gtm-04-embeddings-retrieval)
5. [Agents and loops](https://github.com/rubianaseem/ai-foundations-for-gtm-05-agents-loops)
6. [Evals for beginners](https://github.com/rubianaseem/ai-foundations-for-gtm-06-evals-for-beginners)
7. [Guardrails and human approval](https://github.com/rubianaseem/ai-foundations-for-gtm-07-guardrails-human-approval)
8. [MCP for GTM](https://github.com/rubianaseem/ai-foundations-for-gtm-08-mcp-for-gtm)

Previous: [lesson 2](https://github.com/rubianaseem/ai-foundations-for-gtm-02-prompts-structured-output). Next: [lesson 4, Embeddings and retrieval](https://github.com/rubianaseem/ai-foundations-for-gtm-04-embeddings-retrieval). Series index: [lesson 1 README](https://github.com/rubianaseem/ai-foundations-for-gtm-01-what-an-llm-does#series-index).

## More

- [SETUP.md](SETUP.md): setup, read-only CRM access, optional Claude, troubleshooting
- [docs/WALKTHROUGH.md](docs/WALKTHROUGH.md): line by line
- [docs/DETAILS.md](docs/DETAILS.md): costs, stack swaps, production gaps
