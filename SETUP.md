# Setup

## 1. Get the code and make a virtual environment

```bash
git clone https://github.com/rubianaseem/ai-foundations-for-gtm-03-tools-function-calling.git
cd ai-foundations-for-gtm-03-tools-function-calling
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Python 3.10 or newer. `requirements.txt` installs nothing; the core lesson uses only the standard library. A virtual environment is a private folder of Python packages so this project does not touch the rest of your machine.

## 2. Run the sample lesson

```bash
python lesson.py            # about 5 minutes to read; add --pause to stop between steps
python -m unittest discover -s tests -t .
```

No API key is needed. The model is a scripted simulation and the output says so. The only file written is `output/lesson3_tool_audit.csv` on your machine.

## 3. Optional: real Claude in step 11

```bash
pip install -r requirements-optional.txt
export ANTHROPIC_API_KEY=your-key-here     # never commit a key
python lesson.py --claude
```

This makes billed API calls: one per model turn, up to `MAX_STEPS` (4) per question, for 11 questions. The default model is `claude-haiku-4-5`; set `ANTHROPIC_MODEL` to change it after checking Anthropic's current model list. Claude receives the same `TOOLS` list and every call it makes goes through the same `ReadOnlyExecutor`. `.env.example` lists the variables, but the code reads real environment variables only. The Claude path is tested only with a scripted fake client; I have not run it live for this lesson.

## 4. Pointing it at a real CRM (described, not done here)

This repo has no HubSpot or Salesforce client on purpose. If you build one, keep it read-only at every layer:

**HubSpot.** HubSpot's docs say legacy private apps can no longer be created as of 26 October 2026, so new integrations use an app on the current developer platform. Request only read scopes, for example `crm.objects.contacts.read` (and `crm.objects.companies.read` if you need companies). Do not add `crm.objects.contacts.write`, which HubSpot describes as "Create, delete, and make changes to contacts". Keep the token in an environment variable or a secrets manager, never in the repo. See HubSpot's [scopes reference](https://developers.hubspot.com/docs/apps/developer-platform/build-apps/authentication/scopes).

**Salesforce.** Use a dedicated integration user whose profile or permission set has Read (not Edit or Delete) on Contact, Lead and Account, and field-level security that hides fields like birthdate and mobile phone. Ask your Salesforce admin; menu names vary by org.

**In the code.** Replace the three `_get_contact_by_email`, `_get_contact_by_id` and `_search_contacts` methods with API GET calls. Keep everything else: the allowlist, `validate`, `extra_checks`, `minimise` and the audit log. Map real 429 responses to the same `is_error` tool result, and respect the `Retry-After` header. Do not commit real contact data to a public repo.

To use your own CSV instead, run `python lesson.py --csv path/to/contacts.csv` with the same column headers as `data/sample_crm_contacts.csv`. The scripted scenarios reference the sample record ids, so their answers will not match your data; use `--claude` for your own rows.

## 5. Extending it with an AI coding tool

Open the folder in Cursor, Claude Code, Codex CLI or Grok and ask in plain words, for example: "Add a read-only tool `get_company_by_domain` with a domain pattern in its input schema, add it to the allowlist, and add tests for not found and duplicates." Then run the tests yourself. Keep the rules: read-only allowlist, validate in code, minimal fields, notes are untrusted, a cap on steps, no CRM writes.

## Troubleshooting

- **`python: command not found`**: use `python3`.
- **`ANTHROPIC_API_KEY is not set`**: export it in the same terminal, or run without `--claude`.
- **`No module named anthropic`**: run `pip install -r requirements-optional.txt` inside the venv.
- **`AttributeError: ... has no attribute '_your_tool'`**: you added a tool definition without a matching `_your_tool` method in `ReadOnlyExecutor`.
- **Accented names look garbled in a Windows terminal**: set `PYTHONUTF8=1`.
- **Tests fail after you edit `SCRIPT` or the CSV**: the tests check exact counts (11 questions, 10 answered, 1 capped, 28 model calls, 19 tool calls, 2 invalid, 3 refused, 1 tool error, 0 writes). Update both or revert.
