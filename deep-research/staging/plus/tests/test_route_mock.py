"""deep research+ route tests: plus_route.PlusRoute with the real anthropic SDK (plus venv) against the mock Messages API
on 127.0.0.1 (no network, fake key inside staging). Run:
  staging/plus/.venv/bin/python -I -B staging/plus/tests/test_route_mock.py
"""
from __future__ import annotations

import json
import os
import sys
import threading
import time
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "tools"))
import helpers as H  # noqa: E402
import mock_anthropic as M  # noqa: E402
import plus_budget as pb  # noqa: E402
import plus_route as pr  # noqa: E402

LOGS: list[str] = []


class FakeIO:
    def __init__(self, streamed=True, gone_after=None):
        self.streamed, self.opened, self.chunks, self.ended, self.json, self.comments = streamed, False, [], False, None, 0
        self.gone_after = gone_after

    def open_stream(self):
        self.opened = True
        return True

    def comment(self, text):
        self.comments += 1
        return self.gone_after is None or self.comments <= self.gone_after

    def chunk(self, data):
        self.chunks.append(data)

    def end(self):
        self.ended = True

    def send_json(self, code, obj):
        self.json = (code, obj)

    def parsed(self):
        """What an OpenAI client assembles from the chunks: text, tool calls, finish, usage."""
        text, calls, finish, usage = "", {}, None, None
        for c in self.chunks:
            if c.strip() == b"data: [DONE]":
                continue
            e = json.loads(c[6:])
            if e.get("usage"):
                usage = e["usage"]
            for ch in e["choices"]:
                d = ch["delta"]
                text += d.get("content") or ""
                for tc in d.get("tool_calls") or []:
                    x = calls.setdefault(tc["index"], {"id": None, "name": None, "args": ""})
                    x["id"] = tc.get("id") or x["id"]
                    x["name"] = (tc.get("function") or {}).get("name") or x["name"]
                    x["args"] += (tc.get("function") or {}).get("arguments") or ""
                finish = ch.get("finish_reason") or finish
        return text, [calls[k] for k in sorted(calls)], finish, usage


class Base(unittest.TestCase):
    mock: M.MockAnthropic

    @classmethod
    def setUpClass(cls):
        cls.mock = M.MockAnthropic(H.FAKE_KEY)

    @classmethod
    def tearDownClass(cls):
        cls.mock.close()

    def setUp(self):
        self.mock.clear()
        self.d = H.tmpdir("route-")
        self.job = {"id": "20261111-120000-test-job", "question": H.QUESTION, "plus_model": "claude-opus-5-5",
                    "plus_run_cap_usd": 10.0}
        self.route = self.make()

    def make(self, base_url=None, run_cap=10.0, **over):
        cfgp = H.make_config(self.d, base_url=base_url or self.mock.url, **over)
        cfg = pb.load_config(cfgp)
        self.cfg = cfg
        job = dict(self.job, plus_run_cap_usd=run_cap)
        pb.write_run_state(cfg["run_state_file"], job, cfg)
        self.ctl = self.d / "control.json"
        self.ctl.write_text(json.dumps({"job": self.job["id"], "updated": time.time()}))
        return pr.PlusRoute(str(cfgp), str(self.ctl), log=LOGS.append)

    def go(self, req, cls="agent", io=None, route=None):
        route = route or self.route
        dec = route.decide(req, cls)
        if dec is None or dec.route != "claude":
            return dec, None, None, {}
        io = io or FakeIO(bool(req.get("stream")))
        rec = {"cls": cls}
        out = route.serve(io, req, rec, dec)
        return dec, out, io, rec

    def ledger_lines(self):
        led = pb.Ledger(self.cfg["ledger_dir"])
        return [l for l in led._read_lines(pb.month_key())]

    def stats(self):
        return pb.Ledger(self.cfg["ledger_dir"]).stats(self.job["id"])


def ldr_turn(text, calls):
    return {"role": "assistant", "content": text, "tool_calls": [H.call(c, n, a) for c, n, a in calls]}


class TestHappyPath(Base):
    def test_lead_loop_replay_cache_wrapup(self):
        self.mock.push(content=M.tool_answer([("toolu_01", "web_search", {"query": "widget"}),
                                              ("toolu_02", "fetch_content", {"url": "https://example.test", "focus": "y"})],
                                             "Looking."))
        dec, out, io, rec = self.go(H.lead_req())
        self.assertEqual((dec.site, dec.route), ("lead_turn", "claude"))
        self.assertTrue(out.done)
        text, calls, finish, usage = io.parsed()
        self.assertEqual((text, finish), ("Looking.", "tool_calls"))
        self.assertEqual([(c["id"], c["name"]) for c in calls], [("toolu_01", "web_search"), ("toolu_02", "fetch_content")])
        self.assertEqual(json.loads(calls[1]["args"]), {"url": "https://example.test", "focus": "y"})
        self.assertTrue(io.ended and usage["prompt_tokens"] > 0)
        r0 = self.mock.requests[0]
        self.assertTrue(r0["key_ok"])
        self.assertIn(pr.BETA_BINDING, r0["betas"])
        self.assertTrue(r0["version"])
        b = r0["body"]
        self.assertTrue(b["stream"])
        for k in ("temperature", "top_p", "top_k", "min_p"):
            self.assertNotIn(k, b)
        self.assertEqual(b["thinking"]["type"], "adaptive")
        self.assertEqual(b["output_config"], {"effort": "medium"})
        self.assertEqual(b["cache_control"], {"type": "ephemeral"})
        # turn 2: LDR sends the answer back (no thinking) with both tool results -> the blocks go back verbatim
        hist = [ldr_turn("Looking.", [("toolu_01", "web_search", {"query": "widget"}),
                                      ("toolu_02", "fetch_content", {"url": "https://example.test", "focus": "y"})]),
                {"role": "tool", "tool_call_id": "toolu_01", "content": "[1] Widget (https://example.test)"},
                {"role": "tool", "tool_call_id": "toolu_02", "content": "[1] Published 2031."}]
        self.mock.push(content=M.tool_answer([("toolu_03", "research_subtopic", {"subtopics": ["a", "b"]})]))
        dec, out, io, rec = self.go(H.lead_req(hist))
        r1 = self.mock.requests[1]
        a1 = r1["body"]["messages"][1]["content"]
        self.assertEqual(a1[0]["type"], "thinking")
        self.assertTrue(a1[0]["signature"].startswith("mocksig|"))
        self.assertEqual(r1["input_transformations"], [])               # the API's history check: nothing dropped
        self.assertEqual([x["type"] for x in r1["body"]["messages"][2]["content"]], ["tool_result", "tool_result"])
        self.assertGreater(r1["usage"]["cache_read_input_tokens"], 0)  # the previous request's prefix is read
        self.assertEqual(rec["claude"]["replayed"], 1)
        # an LDR compaction rewrites the history: the kept turn's thinking is not sent (no drop, no 400)
        comp = [{"role": "user", "content": "[Research notes: earlier steps compacted] [1] widget 2031"}] + hist[:0] + [
            ldr_turn("", [("toolu_03", "research_subtopic", {"subtopics": ["a", "b"]})]),
            {"role": "tool", "tool_call_id": "toolu_03", "content": "findings a, b"}]
        self.mock.push(content=M.tool_answer([("toolu_04", "web_search", {"query": "more"})]))
        dec, out, io, rec = self.go(H.lead_req(comp))
        r2 = self.mock.requests[2]
        self.assertTrue(out.done)
        self.assertEqual(r2["input_transformations"], [])
        self.assertEqual([x["type"] for x in r2["body"]["messages"][1]["content"]], ["tool_use"])
        self.assertGreater(r2["usage"]["cache_read_input_tokens"], 0)  # the head (system + tools + task) is still read
        # the wrap-up: no tools from LDR -> the lead's tools again with tool_choice none; the same effort
        wrap = comp + [ldr_turn("", [("toolu_04", "web_search", {"query": "more"})]),
                       {"role": "tool", "tool_call_id": "toolu_04", "content": "[2] more"},
                       {"role": "user", "content": H.WRAP_UP_LEAD}]
        self.mock.push(text="Final answer: 2031 [1].")
        dec, out, io, rec = self.go(H.lead_req(wrap, tools=False, effort=None), cls="other")
        self.assertEqual(dec.site, "lead_wrapup")
        r3 = self.mock.requests[3]
        self.assertEqual(r3["body"]["tool_choice"], {"type": "none"})
        self.assertEqual(sorted(t["name"] for t in r3["body"]["tools"]), sorted(t["function"]["name"] for t in H.LEAD_TOOLS))
        self.assertEqual(r3["body"]["output_config"], {"effort": "medium"})
        self.assertEqual(r3["input_transformations"], [])
        self.assertEqual(io.parsed()[:3:2], ("Final answer: 2031 [1].", "stop"))
        lines = self.ledger_lines()
        self.assertEqual([l["event"] for l in lines], ["ok"] * 4)
        self.assertTrue(all(l["cost_usd"] > 0 and l["job"] == self.job["id"] for l in lines))
        self.assertEqual(sum(1 for l in lines if l["usage"]["cache_read_input_tokens"]), 3)

    def test_mock_history_check_drops_or_rejects(self):
        """Without the client-side check: the API (mock) drops stale blocks with drop_block, else a 400."""
        self.mock.push(content=M.tool_answer([("toolu_1", "web_search", {"query": "a"})]))
        self.go(H.lead_req())
        body = json.loads(json.dumps(self.mock.requests[0]["body"]))
        sig = "mocksig|" + "0" * 24 + "|-|1.1"                    # a block bound to another prefix
        body["messages"] += [{"role": "assistant", "content": [{"type": "thinking", "thinking": "", "signature": sig},
                                                               {"type": "tool_use", "id": "toolu_1", "name": "web_search",
                                                                "input": {"query": "a"}}]},
                             {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "toolu_1", "content": "r"}]}]
        err, trans = M.check_binding(json.loads(json.dumps(body)), True)
        self.assertIsNone(err)
        self.assertEqual(trans[0]["reason"], "prefix_binding_mismatch")
        body["thinking"] = {"type": "adaptive"}
        err, trans = M.check_binding(body, False)
        self.assertIn("bound to a different conversation", err["message"])

    def test_report_on_claude_checks_and_reading_local(self):
        self.mock.push(text="## Section\nText [1].")
        dec, out, io, rec = self.go(H.user_req(H.SECTION, "medium"), cls="report")
        self.assertEqual((dec.site, dec.route), ("report_section", "claude"))
        self.assertNotIn("cache_control", self.mock.requests[0]["body"])
        self.assertEqual(self.mock.requests[0]["body"]["max_tokens"], 60000)
        for text, site in ((H.VERIFY_JOINT, "verify_citation"), (H.CRITIC, "check_critic"), (H.EXTRACT, "extract"),
                           (H.COMPACT_SUB, "sub_compact")):
            d = self.route.decide(H.user_req(text, "xhigh"), "verify")
            self.assertEqual((d.site, d.route), (site, "local"))
        d = self.route.decide(H.sub_req(), "agent")
        self.assertEqual((d.site, d.route), ("sub_turn", "local"))
        self.route.decide(H.lead_req(), "agent")                      # the lead's task is now known
        d = self.route.decide(H.user_req(H.COMPACT_LEAD, "medium"), "compact")
        self.assertEqual((d.site, d.route), ("lead_compact", "claude"))
        self.assertEqual(len(self.mock.requests), 1)

    def test_non_streamed_request(self):
        self.mock.push(text="plain")
        req = H.user_req(H.OUTLINE)
        req["stream"] = False
        dec, out, io, rec = self.go(req, cls="report")
        code, obj = io.json
        self.assertEqual((code, obj["object"], obj["choices"][0]["message"]["content"], obj["choices"][0]["finish_reason"]),
                         (200, "chat.completion", "plain", "stop"))
        self.assertTrue(self.mock.requests[0]["body"]["stream"])        # Anthropic is always streamed

    def test_no_run_no_route(self):
        os.unlink(self.cfg["run_state_file"])
        self.route._checked = 0
        self.assertIsNone(self.route.decide(H.lead_req(), "agent"))
        r = self.make()
        self.ctl.write_text(json.dumps({"job": "another-job", "updated": time.time()}))
        self.assertIsNone(r.decide(H.lead_req(), "agent"))
        r = self.make()
        self.ctl.write_text(json.dumps({"job": self.job["id"], "updated": time.time() - 600}))   # the runner is gone
        self.assertIsNone(r.decide(H.lead_req(), "agent"))


class TestFallbacks(Base):
    def assert_fallback(self, out, reason):
        self.assertFalse(out.done)
        self.assertEqual(out.reason, reason)

    def test_refusal_on_lead_is_sticky_for_the_lead_only(self):
        self.mock.push(content=[{"type": "thinking", "thinking": ""}, {"type": "text", "text": "partial"}],
                       stop_reason="refusal", stop_details={"type": "refusal", "category": "cyber", "explanation": "x"})
        dec, out, io, rec = self.go(H.lead_req())
        self.assert_fallback(out, "refusal")
        self.assertEqual(rec["claude"]["refusal_category"], "cyber")
        d = self.route.decide(H.lead_req(lead_history_one()), "agent")
        self.assertEqual((d.route, d.reason), ("local", "refusal"))
        d = self.route.decide(H.lead_req(tools=False), "other")       # its wrap-up too: one model for the lead
        self.assertEqual((d.site, d.route), ("lead_wrapup", "local"))
        self.mock.push(text="## Section")
        dec, out, io, rec = self.go(H.user_req(H.SECTION), cls="report")
        self.assertTrue(out.done)                                      # the report still goes to Claude
        self.assertEqual(self.stats()["fallbacks"], {"refusal": 3})
        self.assertEqual(self.stats()["sticky"], {"run": None, "lead": "refusal"})
        self.assertEqual(self.ledger_lines()[0]["event"], "refusal")

    def test_refusal_on_report_is_one_call(self):
        self.mock.push(stop_reason="refusal")
        self.assert_fallback(self.go(H.user_req(H.SECTION), cls="report")[1], "refusal")
        self.mock.push(text="ok")
        self.assertTrue(self.go(H.user_req(H.SECTION), cls="report")[1].done)
        self.assertTrue(self.go(H.lead_req())[1].done)

    def test_auth_and_billing_keep_the_whole_run_local(self):
        for status, etype, reason in ((403, "permission_error", "permission error (403)"),
                                      (402, "billing_error", "billing error (402)")):
            self.setUp()
            self.mock.push(status=status, err_type=etype)
            self.assert_fallback(self.go(H.lead_req())[1], reason)
            d = self.route.decide(H.user_req(H.SECTION), "report")
            self.assertEqual((d.route, d.reason), ("local", reason))
        self.setUp()
        (self.d / "anthropic.key").write_text(H.fake_anthropic_key("api03-WRONG-key-for-the-mock-000000000000") + "\n")
        self.assert_fallback(self.go(H.user_req(H.OUTLINE), cls="report")[1], "auth error (401)")
        self.assertEqual(self.stats()["sticky"]["run"], "auth error (401)")
        self.assertEqual(self.route.decide(H.lead_req(), "agent").reason, "auth error (401)")

    def test_429_500_529_after_retries(self):
        for status, etype, reason in ((429, "rate_limit_error", "rate limit (429)"), (500, "api_error", "server error (5xx)"),
                                      (529, "overloaded_error", "overloaded (529)")):
            self.setUp()
            self.route = self.make(retries=2)
            self.mock.push(status=status, err_type=etype, repeat=3, headers={"retry-after": "3600"})
            t0 = time.time()
            self.assert_fallback(self.go(H.user_req(H.SECTION), cls="report")[1], reason)
            self.assertLess(time.time() - t0, 5)                            # retry-after 3600 s capped
            self.assertEqual([r["retry_count"] for r in self.mock.requests], ["0", "1", "2"])
            self.assertEqual(self.ledger_lines()[0]["cost_usd"], 0.0)       # an error answer is not billed
            self.assertIsNone(self.stats()["sticky"]["run"])
        # one 429 then success: the SDK's retry makes it
        self.setUp()
        self.route = self.make(retries=2)
        self.mock.push(status=429, err_type="rate_limit_error", headers={"retry-after": "0"})
        self.mock.push(text="fine")
        self.assertTrue(self.go(H.user_req(H.SECTION), cls="report")[1].done)

    def test_error_inside_the_stream(self):
        self.mock.push(content=M.tool_answer([("t1", "web_search", {"query": "q"})], "x"), error_mid="overloaded_error")
        dec, out, io, rec = self.go(H.lead_req())
        self.assert_fallback(out, "overloaded (529)")
        line = self.ledger_lines()[0]
        self.assertTrue(line["estimated"])                                   # output unknown: charged at max_tokens
        self.assertGreaterEqual(line["cost_usd"], 32000 * 20 / 1e6)
        self.assertEqual(self.stats()["sticky"]["lead"], "overloaded (529)")

    def test_timeouts(self):
        self.route = self.make(read_timeout_s=1)
        self.mock.push(stall_s=3, text="late")
        self.assert_fallback(self.go(H.user_req(H.SECTION), cls="report")[1], "timeout")
        self.route = self.make(call_deadline_s=1.5, read_timeout_s=30)
        self.mock.push(stall_s=4, text="late")
        t0 = time.time()
        self.assert_fallback(self.go(H.user_req(H.OPENING), cls="report")[1], "timeout")
        self.assertLess(time.time() - t0, 3.8)
        self.assertTrue(all(l["estimated"] for l in self.ledger_lines()))    # they may have run: worst case booked

    def test_connection_refused(self):
        self.route = self.make(base_url=f"http://127.0.0.1:{H.free_port()}")
        self.assert_fallback(self.go(H.user_req(H.SECTION), cls="report")[1], "connection error")
        self.assertEqual(self.ledger_lines()[0]["cost_usd"], 0.0)

    def test_run_cap_month_cap_and_lowering(self):
        self.route = self.make(run_cap=0.05)
        self.assert_fallback(self.go(H.lead_req())[1], "run cap")
        self.assertEqual(self.mock.requests, [])                             # nothing was sent
        self.assertEqual(self.route.decide(H.user_req(H.SECTION), "report").reason, "run cap")
        # month cap: other runs already spent $49.90 this month
        self.setUp()
        led = pb.Ledger(self.cfg["ledger_dir"])
        r = led.reserve("older-job", "lead_turn", "m", 0, 0, 1, 1, 100, 100)
        led.settle(r["ok"], {"job": "older-job", "event": "ok", "cost_usd": 49.90})
        self.assert_fallback(self.go(H.user_req(H.SECTION), cls="report")[1], "month cap")
        self.assertEqual(self.stats()["sticky"]["run"], "month cap")
        # max_tokens lowered to fit the run's rest
        self.setUp()
        self.route = self.make(run_cap=0.60)
        self.mock.push(text="short")
        dec, out, io, rec = self.go(H.user_req(H.SECTION), cls="report")
        self.assertTrue(out.done)
        mt = self.mock.requests[0]["body"]["max_tokens"]
        self.assertTrue(8000 <= mt < 60000, mt)
        self.assertTrue(rec["claude"]["lowered"])
        self.assertLessEqual(rec["claude"]["reserved_usd"], 0.60)

    def test_key_missing_or_empty_and_sdk_too_old(self):
        os.unlink(self.d / "anthropic.key")
        self.assert_fallback(self.go(H.lead_req())[1], "no API key")
        self.assertEqual(self.stats()["sticky"]["run"], "no API key")
        self.setUp()
        (self.d / "anthropic.key").write_text("")
        self.assert_fallback(self.go(H.lead_req())[1], "no API key")
        self.setUp()
        self.route = self.make(min_sdk="99.0.0")
        d = self.route.decide(H.lead_req(), "agent")
        self.assertEqual((d.route, d.reason), ("local", "SDK unavailable"))

    def test_sticky_survives_a_proxy_restart(self):
        self.mock.push(stop_reason="refusal")
        self.go(H.lead_req())
        again = pr.PlusRoute(self.cfg["_path"], str(self.ctl), log=LOGS.append)
        self.assertEqual(again.decide(H.lead_req(), "agent").reason, "refusal")

    def test_client_gone_and_max_tokens_without_answer(self):
        self.mock.push(stall_s=2.5, text="late")
        self.route = self.make(read_timeout_s=30, keepalive_s=0.5)
        io = FakeIO(True, gone_after=0)
        dec, out, io, rec = self.go(H.user_req(H.SECTION), cls="report", io=io)
        self.assertTrue(out.done and out.gone)
        self.assertEqual(self.ledger_lines()[-1]["event"], "client_gone")
        self.setUp()
        self.mock.push(content=[{"type": "thinking", "thinking": ""}], stop_reason="max_tokens")
        self.assertEqual(self.go(H.lead_req())[1].reason, "max_tokens without an answer")
        self.mock.push(content=[{"type": "thinking", "thinking": ""}, {"type": "text", "text": "cut"}],
                       stop_reason="max_tokens")
        dec, out, io, rec = self.go(H.user_req(H.SECTION), cls="report")
        self.assertTrue(out.done)
        self.assertEqual(io.parsed()[2], "length")                          # a cut text answer: as Strata does

    def test_concurrent_calls_never_pass_the_cap(self):
        self.route = self.make(run_cap=1.20, inflight_wait_s=0.5)
        for _ in range(8):
            self.mock.push(text="x", delay_s=0.3)
        res = []

        def one():
            res.append(self.go(H.user_req(H.SECTION), cls="report")[1])
        ts = [threading.Thread(target=one) for _ in range(6)]
        [t.start() for t in ts]
        [t.join() for t in ts]
        total = sum(l["cost_usd"] for l in self.ledger_lines())
        self.assertLessEqual(total, 1.20)
        self.assertTrue(any(o.done for o in res))
        self.assertTrue(all(l["reserved_usd"] <= 1.20 for l in self.ledger_lines()))


class TestSecrets(Base):
    def test_env_ignored_and_key_never_written(self):
        os.environ["ANTHROPIC_API_KEY"] = H.fake_anthropic_key("api03-ENVKEY-must-not-be-used-0000000000")
        os.environ["ANTHROPIC_BASE_URL"] = "http://127.0.0.1:9"
        r = self.make()
        self.assertFalse(any(k.startswith("ANTHROPIC") for k in os.environ))
        self.mock.push(text="ok")
        dec, out, io, rec = self.go(H.user_req(H.SECTION), cls="report", route=r)
        self.assertTrue(out.done and self.mock.requests[0]["key_ok"])
        (self.d / "anthropic.key").write_text(H.fake_anthropic_key("api03-WRONG-key-for-the-mock-000000000000") + "\n")
        self.go(H.user_req(H.SECTION), cls="report", route=self.make())
        blob = "\n".join(LOGS) + json.dumps(rec, default=str)
        for p in self.d.rglob("*"):
            if p.is_file() and p.name != "anthropic.key":
                blob += p.read_text(errors="replace")
        self.assertNotIn(H.FAKE_KEY, blob)
        self.assertNotIn("WRONG-key", blob)
        self.assertNotIn("ENVKEY", blob)


def lead_history_one():
    return [ldr_turn("", [("toolu_Z", "web_search", {"query": "a"})]), {"role": "tool", "tool_call_id": "toolu_Z", "content": "r"}]


if __name__ == "__main__":
    unittest.main(verbosity=1)
