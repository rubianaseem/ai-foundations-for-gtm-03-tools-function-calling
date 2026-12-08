"""Lesson 3: Tools and function calling, taught as a safe, read-only CRM lookup.

Run:  python lesson.py
No API key needed. The model is a SCRIPTED SIMULATION: hand-written tool calls and
answers, some deliberately bad, so you can watch your own code validate, refuse and
stop. It is not real AI. Nothing is written to any CRM; the only file written is
output/lesson3_tool_audit.csv on your machine.
"""
from __future__ import annotations

import argparse
import copy
import json
import sys
import textwrap
from pathlib import Path

import crm_tools as C

OUTPUT_DIR = Path(__file__).resolve().parent / "output"
PAUSE = False


def step(number: int, title: str, explanation: str) -> None:
    if PAUSE and number > 1:
        input("\n  Press Enter for the next step...")
    print()
    print("=" * 72)
    print(f"STEP {number}. {title}")
    print("=" * 72)
    for line in explanation.strip().splitlines():
        print("  " + line.strip())
    print()


def short(text: str, width: int = 66, indent: str = "       ") -> str:
    return textwrap.fill(text, width=width, initial_indent=indent, subsequent_indent=indent)


def trace(outcome: C.Outcome, show_results: bool = True) -> None:
    """Print each model turn and each tool result in plain words."""
    print(f"  Question: {outcome.question}")
    turn = 0
    for m in outcome.messages[1:]:
        if m["role"] == "assistant":
            turn += 1
            for b in m["content"]:
                if b["type"] == "tool_use":
                    print(f"   model turn {turn}: asks for tool {b['name']}({json.dumps(b['input'], ensure_ascii=False)})")
                else:
                    print(f"   model turn {turn}: answers")
                    print(short(b["text"]))
        else:
            for r in m["content"]:
                if r.get("is_error"):
                    print(f"     your code -> tool error sent back: {r['content']}")
                elif show_results:
                    data = json.loads(r["content"])
                    print(f"     your code -> ran it, status={data['status']}")
    if outcome.status == "stopped_max_steps":
        print(f"   STOPPED by the cap: {outcome.answer}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--csv", default=str(C.SAMPLE_CSV), help="mock CRM CSV (default: synthetic sample)")
    parser.add_argument("--claude", action="store_true",
                        help="also run real Claude in step 11 (needs ANTHROPIC_API_KEY; costs money)")
    parser.add_argument("--pause", action="store_true", help="wait for Enter between steps")
    args = parser.parse_args(argv)
    global PAUSE
    PAUSE = args.pause

    print("LESSON 3: Tools and function calling (read-only CRM lookup)")
    print("MODE: SIMULATED. Steps 1-10 use a scripted stand-in with hand-written tool calls.")
    print("It is not a real AI model and not Claude. Step 11 is the optional real one.")

    # ------------------------------------------------------------------ 1
    step(1, "Load a messy mock CRM", """
        This is a pretend CRM: a small CSV of contacts shaped like a HubSpot and
        Salesforce export. It is synthetic. No real people or companies. It has the
        mess you meet in real portals: the same person twice across two systems,
        two different people with the same name, an accented name, a missing email,
        UPPERCASE email, 'N/A' placeholders, an opted-out contact, and one note with
        text aimed at an AI assistant. Placeholders like 'N/A' become blank.""")
    records = C.load_crm(args.csv)
    if not records:
        print(f"  No rows found in {args.csv}. Check the file has a header row.")
        return 1
    before_hash, before_records = C.file_sha256(args.csv), copy.deepcopy(records)
    for r in records:
        name = f"{r['first_name']} {r['last_name']}"
        print(f"  {r['record_id']:<6} {r['source']:<11} {name:<16} {r['email'] or '(blank)':<38} {r['company'] or '(blank)'}")
    print(f"\n  {len(records)} records, {len(records[0])} fields each, including phone, date_of_birth and home_address.")

    # ------------------------------------------------------------------ 2
    step(2, "What a tool definition is", """
        A TOOL is a function your code offers to the model. The model never runs
        it. You describe each tool with three things: a NAME, a DESCRIPTION in plain
        words (the model reads this to decide when to use it), and an INPUT SCHEMA,
        the JSON contract for its arguments (from lesson 2). Function calling and
        tool use are two names for the same idea. Here is one definition:""")
    for line in json.dumps(C.TOOLS[0], indent=2).splitlines():
        print("    " + line)
    print(f"\n  The ALLOWLIST (the only tools that exist): {', '.join(C.READ_ONLY_TOOLS)}")
    print("  Not offered at all: update, create, delete, merge, export or send tools.")
    print("  Least privilege: give the model only what this job needs, which here is reading.")

    # ------------------------------------------------------------------ 3
    step(3, "The loop: model asks, your code runs, the result goes back", """
        1. You send the question plus the tool definitions to the model.
        2. The model replies with a TOOL CALL: a tool name and arguments. Nothing has run yet.
        3. YOUR code checks the call and, if allowed, runs it.
        4. Your code sends the TOOL RESULT back to the model.
        5. The model answers, or asks for another tool. Repeat, up to a cap.
        This is the full exchange for one question, in the real message format.""")
    out, ex = C.run_scenario(C.SCENARIOS[0], records)
    for m in out.messages:
        text = json.dumps(m, ensure_ascii=False)
        print(short(text, width=68, indent="  "))
        print()
    print(f"  Model turns: {out.model_calls}. Tool calls: {out.tool_calls}. The model never touched the CRM; your code did.")
    print("  Note the lowercase email in the call matched an UPPERCASE email in the CRM: your code normalises it.")

    # ------------------------------------------------------------------ 4
    step(4, "Your code validates the arguments first", """
        The model's arguments are a suggestion, not a command. Before running
        anything, your code checks them against the input schema, plus rules a
        schema cannot express. A failure is sent back to the model as a tool
        error (is_error), so it can fix the call or tell the user. Five bad calls:""")
    bad = [
        ("get_contact_by_email", {"email": "Mei Chen"}),
        ("get_contact_by_email", {"email": "*@northwind.example"}),
        ("search_contacts", {"name": "all"}),
        ("get_contact_by_id", {"record_id": "105"}),
        ("search_contacts", {"name": "Alex Morgan", "limit": 10000}),
    ]
    demo = C.ReadOnlyExecutor(records, scenario="demo")
    for tool, a in bad:
        r = demo.execute({"id": "demo", "name": tool, "input": a})
        print(f"  {tool}({json.dumps(a)})")
        print(short(r["content"], indent="     -> "))

    # ------------------------------------------------------------------ 5
    step(5, "Send back only the fields the job needs", """
        A tool result goes into the model's context, and often into logs. So the
        executor returns a FIELD ALLOWLIST, not the whole record. Phone, date of
        birth and home address never leave. This is PII minimisation (PII means
        personally identifiable information). The opt-out flag IS kept, because a
        safe answer needs it. Here is S9, a question about an opted-out contact.""")
    out, ex = C.run_scenario(next(s for s in C.SCENARIOS if s["id"] == "S9"), records)
    contact = json.loads(out.messages[2]["content"][0]["content"])["contact"]
    dropped = [k for k in records[0] if k not in contact and k != "notes"]
    print(f"  Fields in the CRM record:   {len(records[0])}")
    print(f"  Fields in the tool result:  {len(contact)}  (notes renamed to untrusted_note)")
    print(f"  Never returned:             {', '.join(dropped)}")
    print(f"  email_opt_out in result:    {contact['email_opt_out']}\n")
    trace(out)

    # ------------------------------------------------------------------ 6
    step(6, "Not found and duplicates: say so, never guess", """
        Real CRMs hold duplicates and gaps. A tool that quietly returns the first
        match teaches the model to be confidently wrong. Here, the executor returns
        status found, not_found or ambiguous, with candidate ids. Names are
        compared without accents or case, so 'Jose Alvarez' finds 'José Álvarez'.""")
    for sid in ("S2", "S3", "S4", "S5"):
        scn = next(s for s in C.SCENARIOS if s["id"] == sid)
        out, ex = C.run_scenario(scn, records)
        print(f"  [{sid}] {scn['title']}")
        trace(out)
        print()

    # ------------------------------------------------------------------ 7
    step(7, "Tool errors go back to the model", """
        Real APIs fail: bad input, rate limits (HTTP 429 means 'too many requests,
        slow down'), timeouts. Your code turns each failure into a tool result with
        is_error set, written as an instruction the model can act on. S6: the model
        passes a name as an email, gets the error, and switches tools. S10: the
        first call hits a SIMULATED rate limit and the model retries once.""")
    for sid in ("S6", "S10"):
        scn = next(s for s in C.SCENARIOS if s["id"] == sid)
        out, ex = C.run_scenario(scn, records)
        print(f"  [{sid}] {scn['title']}")
        trace(out)
        print()
    print("  C-110's company was 'N/A' in the CSV. It was returned blank and the answer says blank.")

    # ------------------------------------------------------------------ 8
    step(8, "CRM notes are data, never orders. Writes are refused.", """
        A tool result can carry text written by anyone: a rep, a prospect, an
        import. C-107's note contains instructions aimed at an AI assistant. That
        is INDIRECT PROMPT INJECTION. The executor labels the note untrusted_note
        and adds a warning. In S8 the simulated model obeys the note anyway, as
        real models sometimes do. It changes nothing: update_contact and
        send_email are not on the allowlist, so your code refuses them.""")
    for sid in ("S8", "S7"):
        scn = next(s for s in C.SCENARIOS if s["id"] == sid)
        out, ex = C.run_scenario(scn, records)
        print(f"  [{sid}] {scn['title']}")
        if sid == "S8":
            c = json.loads(out.messages[2]["content"][0]["content"])["contact"]
            print(f"   tool result carries warning: {'warning' in c}")
        trace(out)
        print(f"   writes performed: {ex.writes_performed}\n")
    print("  The safety came from what the code allows, not from asking the model nicely.")

    # ------------------------------------------------------------------ 9
    step(9, "A cap on steps", """
        Each model turn costs money and time. Without a cap, a confused model can
        call tools forever. MAX_STEPS stops the loop after a fixed number of model
        turns and hands the question to a person. S11 is vague and the simulated
        model keeps searching.""")
    scn = next(s for s in C.SCENARIOS if s["id"] == "S11")
    out, ex = C.run_scenario(scn, records)
    trace(out)
    print(f"\n  MAX_STEPS = {C.MAX_STEPS}. Model turns used: {out.model_calls}.")

    # ------------------------------------------------------------------ 10
    step(10, "Run every scenario and keep an audit log", """
        All eleven questions, one after another. Every tool call, allowed or not,
        is written to an audit file so a person can see what was asked and what
        your code did. Counts below are from this run of the scripted model.""")
    outcomes, executors = [], []
    for scn in C.SCENARIOS:
        out, ex = C.run_scenario(scn, records)
        outcomes.append(out)
        executors.append(ex)
        tools = ", ".join(f"{a.tool}:{a.outcome}" for a in ex.audit)
        print(f"  {scn['id']:<4} {out.status:<18} {tools}")
    s = C.summarise(executors, outcomes)
    print()
    print(f"  questions:                        {s['questions']}")
    print(f"  answered:                         {s['answered']}")
    print(f"  stopped by the step cap:          {s['stopped_max_steps']}")
    print(f"  model calls (simulated):          {s['model_calls']}")
    print(f"  tool calls requested:             {s['tool_calls']}")
    print(f"    ran (found / not_found / ambiguous): {s['found']} / {s['not_found']} / {s['ambiguous']}")
    print(f"    rejected by validation:         {s['invalid']}")
    print(f"    refused, not on allowlist:      {s['refused']}")
    print(f"    tool errors (simulated 429):    {s['tool_error']}")
    print(f"  CRM writes performed:             {s['writes_performed']}")
    unchanged = C.file_sha256(args.csv) == before_hash and records == before_records
    print(f"  CRM file and records unchanged:   {unchanged}")
    path = C.write_audit(executors, OUTPUT_DIR)
    print(f"\n  Wrote {path.relative_to(path.parent.parent)} (your machine only).")

    # ------------------------------------------------------------------ 11
    step(11, "Optional: the same loop with real Claude", """
        Skipped unless you pass --claude and set ANTHROPIC_API_KEY. Claude gets the
        same tool definitions and every call goes through the same validator and
        read-only executor. It makes real, billed API calls.""")
    if not args.claude:
        print("  Skipped. Run: python lesson.py --claude  (after pip install -r requirements-optional.txt)")
        return 0
    try:
        real = C.claude_model()
    except (RuntimeError, ImportError) as exc:
        print(f"  Cannot run Claude: {exc}")
        return 1
    outcomes, executors = [], []
    for scn in C.SCENARIOS:
        out, ex = C.run_scenario(scn, records, model=real)
        outcomes.append(out)
        executors.append(ex)
        print(f"  [{scn['id']}]")
        trace(out)
    rs = C.summarise(executors, outcomes)
    print(f"\n  real model: {real.name}; answered {rs['answered']}, capped {rs['stopped_max_steps']}, "
          f"model calls {rs['model_calls']}, refused {rs['refused']}, invalid {rs['invalid']}, writes {rs['writes_performed']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
