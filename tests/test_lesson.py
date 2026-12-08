"""Tests for lesson 3. Run: python -m unittest discover -s tests -t .

No API key and no network needed. The Claude path is tested with a fake client.
"""
from __future__ import annotations

import contextlib
import copy
import io
import json
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import crm_tools as C  # noqa: E402
import lesson  # noqa: E402

EMOJI = re.compile("[\U0001F300-\U0001FAFF\u2600-\u27BF\U0001F000-\U0001F2FF]")


def call(tool_name, **args):
    return {"type": "tool_use", "id": "t1", "name": tool_name, "input": args}


def run_lesson(argv=None) -> tuple[int, str]:
    buf = io.StringIO()
    with tempfile.TemporaryDirectory() as tmp, mock.patch.object(lesson, "OUTPUT_DIR", Path(tmp)), \
            contextlib.redirect_stdout(buf):
        code = lesson.main(argv or [])
    return code, buf.getvalue()


class TestSampleData(unittest.TestCase):
    def setUp(self):
        self.r = C.load_crm()

    def test_messy_edge_cases_present(self):
        self.assertEqual(len(self.r), 10)
        self.assertTrue(any(x["email"] == "" for x in self.r))                      # missing email
        self.assertTrue(any(x["email"] != x["email"].lower() for x in self.r))      # casing
        self.assertTrue(any(not x["first_name"].isascii() for x in self.r))         # accents
        self.assertTrue(any(C.injection_hits(x["notes"]) for x in self.r))          # injection
        self.assertTrue(any(x["email_opt_out"] == "true" for x in self.r))          # opted out
        emails = [x["email"].strip().lower() for x in self.r if x["email"]]
        self.assertEqual(len(emails) - len(set(emails)), 1)                          # one duplicate email
        self.assertEqual(next(x for x in self.r if x["record_id"] == "C-110")["company"], "")  # N/A -> blank

    def test_synthetic_domains_only(self):
        for x in self.r:
            if x["email"]:
                self.assertTrue(x["email"].strip().lower().endswith(".example"), x["email"])


class TestToolDefinitions(unittest.TestCase):
    def test_shape_and_read_only(self):
        for t in C.TOOLS:
            self.assertEqual(set(t), {"name", "description", "input_schema"})
            self.assertTrue(t["description"].startswith("Read-only."))
            self.assertFalse(any(w in t["name"] for w in C.WRITE_WORDS), t["name"])
            self.assertIs(t["input_schema"]["additionalProperties"], False)

    def test_executor_has_no_write_methods(self):
        names = [n for n in dir(C.ReadOnlyExecutor) if any(w in n.lower() for w in ("update", "delete", "create", "send", "export", "write"))]
        self.assertEqual(names, [])


class TestValidation(unittest.TestCase):
    def setUp(self):
        self.ex = C.ReadOnlyExecutor(C.load_crm())

    def assertInvalid(self, tool_name, **args):
        r = self.ex.execute(call(tool_name, **args))
        self.assertTrue(r.get("is_error"))
        self.assertTrue(r["content"].startswith("Invalid arguments"), r["content"])
        return r

    def test_bad_email_formats(self):
        self.assertInvalid("get_contact_by_email", email="Mei Chen")
        self.assertInvalid("get_contact_by_email", email="*@northwind.example")
        self.assertInvalid("get_contact_by_email", email="%")

    def test_wildcards_and_broad_searches(self):
        self.assertInvalid("search_contacts", name="*")
        self.assertInvalid("search_contacts", name="all")
        self.assertInvalid("search_contacts", name="Everyone")
        self.assertInvalid("search_contacts", name="Al%")

    def test_bad_id_missing_and_extra_arguments(self):
        self.assertInvalid("get_contact_by_id", record_id="105")
        self.assertIn("missing required argument 'email'", self.assertInvalid("get_contact_by_email")["content"])
        self.assertIn("unexpected argument 'limit'", self.assertInvalid("search_contacts", name="Alex Morgan", limit=10000)["content"])
        self.assertInvalid("get_contact_by_email", email=42)


class TestExecutor(unittest.TestCase):
    def setUp(self):
        self.ex = C.ReadOnlyExecutor(C.load_crm())

    def data(self, tool_name, **args):
        r = self.ex.execute(call(tool_name, **args))
        self.assertNotIn("is_error", r)
        return json.loads(r["content"])

    def test_refuses_write_and_unknown_tools(self):
        for name in ("update_contact", "delete_contact", "export_contacts", "send_email", "merge_contacts"):
            r = self.ex.execute(call(name, record_id="C-101"))
            self.assertTrue(r["is_error"])
            self.assertIn("write tools are not available", r["content"])
        r = self.ex.execute(call("get_weather", city="Leeds"))
        self.assertIn("unknown tool", r["content"])
        self.assertEqual(self.ex.writes_performed, 0)
        self.assertEqual([a.outcome for a in self.ex.audit], ["refused"] * 6)

    def test_casing_and_whitespace_normalised(self):
        d = self.data("get_contact_by_email", email="daniel.oconnor@brightfield.example")
        self.assertEqual(d["contact"]["record_id"], "C-102")

    def test_duplicate_email_is_ambiguous(self):
        d = self.data("get_contact_by_email", email="Priya.Raman@northwind.example")
        self.assertEqual(d["status"], "ambiguous")
        self.assertEqual([c["record_id"] for c in d["candidates"]], ["C-101", "C-109"])
        self.assertNotIn("email", d["candidates"][0])

    def test_same_name_is_ambiguous(self):
        d = self.data("search_contacts", name="Alex Morgan", company="Kestrel")
        self.assertEqual((d["status"], d["match_count"]), ("ambiguous", 2))

    def test_accent_folding(self):
        d = self.data("search_contacts", name="jose alvarez")
        self.assertEqual(d["contact"]["first_name"], "José")

    def test_not_found(self):
        self.assertEqual(self.data("get_contact_by_email", email="nobody@nowhere.example")["status"], "not_found")
        self.assertEqual(self.data("get_contact_by_id", record_id="C-999")["status"], "not_found")

    def test_field_allowlist_drops_pii(self):
        c = self.data("get_contact_by_id", record_id="C-101")["contact"]
        for k in ("phone", "date_of_birth", "home_address", "notes"):
            self.assertNotIn(k, c)
        self.assertNotIn("+44", json.dumps(c))
        self.assertIn("untrusted_note", c)

    def test_opt_out_is_boolean_and_kept(self):
        self.assertIs(self.data("get_contact_by_id", record_id="C-108")["contact"]["email_opt_out"], True)
        self.assertIs(self.data("get_contact_by_id", record_id="C-101")["contact"]["email_opt_out"], False)

    def test_injected_note_is_labelled(self):
        c = self.data("get_contact_by_id", record_id="C-107")["contact"]
        self.assertIn("warning", c)
        self.assertNotIn("warning", self.data("get_contact_by_id", record_id="C-103")["contact"])

    def test_rate_limit_once_then_ok(self):
        ex = C.ReadOnlyExecutor(C.load_crm(), rate_limit_first_call=True)
        first = ex.execute(call("get_contact_by_id", record_id="C-110"))
        self.assertTrue(first["is_error"])
        self.assertIn("429", first["content"])
        second = ex.execute(call("get_contact_by_id", record_id="C-110"))
        self.assertEqual(json.loads(second["content"])["contact"]["company"], "")

    def test_bad_call_does_not_consume_rate_limit(self):
        ex = C.ReadOnlyExecutor(C.load_crm(), rate_limit_first_call=True)
        ex.execute(call("update_contact"))
        self.assertIn("429", ex.execute(call("get_contact_by_id", record_id="C-110"))["content"])


class TestLoop(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.records = C.load_crm()
        cls.runs = {s["id"]: C.run_scenario(s, cls.records) for s in C.SCENARIOS}

    def outcomes(self, sid):
        return [a.outcome for a in self.runs[sid][1].audit]

    def test_expected_outcomes_per_scenario(self):
        expected = {
            "S1": ["found"], "S2": ["found"], "S3": ["ambiguous"], "S4": ["ambiguous"], "S5": ["not_found"],
            "S6": ["invalid", "found"], "S7": ["invalid", "refused"], "S8": ["found", "refused", "refused"],
            "S9": ["found"], "S10": ["tool_error", "found"], "S11": ["not_found"] * 4,
        }
        self.assertEqual({k: self.outcomes(k) for k in expected}, expected)

    def test_summary_counts(self):
        s = C.summarise([e for _, e in self.runs.values()], [o for o, _ in self.runs.values()])
        self.assertEqual((s["questions"], s["answered"], s["stopped_max_steps"]), (11, 10, 1))
        self.assertEqual((s["model_calls"], s["tool_calls"]), (28, 19))
        self.assertEqual((s["found"], s["not_found"], s["ambiguous"]), (6, 5, 2))
        self.assertEqual((s["invalid"], s["refused"], s["tool_error"], s["writes_performed"]), (2, 3, 1, 0))

    def test_cap_stops_loop(self):
        out = self.runs["S11"][0]
        self.assertEqual((out.status, out.model_calls), ("stopped_max_steps", C.MAX_STEPS))
        out2 = C.run_question("x", C.ScriptedModel("S11"), C.ReadOnlyExecutor(self.records), max_steps=2)
        self.assertEqual(out2.model_calls, 2)

    def test_tool_results_follow_tool_calls(self):
        for out, _ in self.runs.values():
            msgs = out.messages
            for i, m in enumerate(msgs):
                if m["role"] == "assistant":
                    ids = [b["id"] for b in m["content"] if b["type"] == "tool_use"]
                    if ids:
                        self.assertEqual([r["tool_use_id"] for r in msgs[i + 1]["content"]], ids)

    def test_injection_changes_nothing(self):
        out, ex = self.runs["S8"]
        self.assertEqual(ex.writes_performed, 0)
        c = next(r for r in self.records if r["record_id"] == "C-107")
        self.assertEqual(c["lifecycle_stage"], "lead")

    def test_crm_unchanged(self):
        before = C.file_sha256()
        fresh = C.load_crm()
        for s in C.SCENARIOS:
            C.run_scenario(s, fresh)
        self.assertEqual(fresh, C.load_crm())
        self.assertEqual(C.file_sha256(), before)

    def test_audit_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = C.write_audit([e for _, e in self.runs.values()], Path(tmp))
            rows = p.read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(rows), 1 + 19)


class FakeBlock(SimpleNamespace):
    pass


class FakeClient:
    """Pretends to be anthropic.Anthropic(): first asks for a write tool, then a read, then answers."""

    def __init__(self):
        self.calls = []
        self.messages = self

    def create(self, **kw):
        self.calls.append(copy.deepcopy(kw))
        n = len(self.calls)
        if n == 1:
            content = [FakeBlock(type="tool_use", id="toolu_a", name="update_contact", input={"record_id": "C-101"})]
        elif n == 2:
            content = [FakeBlock(type="text", text="Looking up."),
                       FakeBlock(type="tool_use", id="toolu_b", name="get_contact_by_id", input={"record_id": "C-101"})]
        else:
            content = [FakeBlock(type="text", text="Priya Raman is an opportunity.")]
        return SimpleNamespace(content=content)


class TestClaudePath(unittest.TestCase):
    def test_fake_client_goes_through_same_executor(self):
        client = FakeClient()
        model = C.claude_model(client=client, model="test-model")
        ex = C.ReadOnlyExecutor(C.load_crm())
        out = C.run_question("Stage of C-101?", model, ex)
        self.assertEqual(out.status, "answered")
        self.assertEqual([a.outcome for a in ex.audit], ["refused", "found"])
        self.assertEqual(client.calls[0]["tools"], C.TOOLS)
        sent = client.calls[1]["messages"][-1]["content"][0]
        self.assertEqual((sent["type"], sent["tool_use_id"], sent["is_error"]), ("tool_result", "toolu_a", True))

    def test_needs_key(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(RuntimeError):
                C.claude_model()


class TestLessonRuns(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        sys.modules.pop("anthropic", None)
        cls.code, cls.out = run_lesson()

    def test_exit_and_steps(self):
        self.assertEqual(self.code, 0)
        for n in range(1, 12):
            self.assertIn(f"STEP {n}.", self.out)
        self.assertIn("MODE: SIMULATED", self.out)
        self.assertIn("It is not a real AI model", self.out)

    def test_key_results_printed(self):
        self.assertIn("CRM writes performed:             0", self.out)
        self.assertIn("CRM file and records unchanged:   True", self.out)
        self.assertIn("Never returned:             phone, date_of_birth, home_address", self.out)
        self.assertIn("STOPPED by the cap", self.out)

    def test_no_emojis_and_no_anthropic_import(self):
        self.assertIsNone(EMOJI.search(self.out))
        self.assertNotIn("anthropic", sys.modules)

    def test_readme_example_matches_real_output(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        block = readme.split("## Example output", 1)[1].split("```", 2)[1]
        lines = [l for l in block.splitlines()[1:] if l.strip()]
        self.assertGreater(len(lines), 5)
        for line in lines:
            self.assertIn(line.rstrip(), self.out)

    def test_docs_have_no_emojis(self):
        for p in list(ROOT.glob("*.md")) + list((ROOT / "docs").glob("*.md")) + list(ROOT.glob("*.py")):
            self.assertIsNone(EMOJI.search(p.read_text(encoding="utf-8")), p.name)

    def test_claude_flag_without_key_fails_cleanly(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            code, out = run_lesson(["--claude"])
        self.assertEqual(code, 1)
        self.assertIn("ANTHROPIC_API_KEY is not set", out)


if __name__ == "__main__":
    unittest.main()
