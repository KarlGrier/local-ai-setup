"""Unit tests for deep research+ (no network, no key, no services): run with the plus venv's Python:
  staging/plus/.venv/bin/python -I -B staging/plus/tests/test_unit.py
"""
from __future__ import annotations

import copy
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
import plus_budget as pb  # noqa: E402
import plus_route as pr  # noqa: E402


def cfg_for(**over) -> dict:
    d = H.tmpdir("unit-")
    return pb.load_config(H.make_config(d, **over))


def lead_history_1():
    return [{"role": "assistant", "content": "Searching first.",
             "tool_calls": [H.call("toolu_A1", "web_search", {"query": "widget 2031"}),
                            H.call("toolu_A2", "fetch_content", {"url": "https://example.test/w", "focus": "year"})]},
            {"role": "tool", "tool_call_id": "toolu_A1", "content": "[1] Widget standard (https://example.test/w)"},
            {"role": "tool", "tool_call_id": "toolu_A2", "content": "[1] Title: Widget\nPublished 2031."}]


class TestSites(unittest.TestCase):
    def s(self, req, **kw):
        return pr.site_of(req, **kw)[0]

    def test_lead_and_sub(self):
        self.assertEqual(self.s(H.lead_req()), "lead_turn")
        self.assertEqual(self.s(H.sub_req()), "sub_turn")
        # research_subtopic marks the lead even with an unknown system prompt; a subagent prompt wins over it
        r = H.lead_req()
        r["messages"][0]["content"] = "Some other system prompt"
        self.assertEqual(self.s(r), "lead_turn")
        r = H.sub_req()
        r["tools"] = H.LEAD_TOOLS
        self.assertEqual(self.s(r), "sub_turn")
        r = H.sub_req()
        r["messages"][0]["content"] = "Unknown agent"
        self.assertEqual(self.s(r), "agent_other")

    def test_wrapups_by_marker_and_conv(self):
        hist = lead_history_1() + [{"role": "user", "content": H.WRAP_UP_LEAD}]
        self.assertEqual(self.s(H.lead_req(hist, tools=False, effort=None)), "lead_wrapup")
        self.assertEqual(self.s(H.sub_req(tools=False)), "sub_wrapup")
        # without the markers, the conversation id of a known lead / sub conversation decides
        r = H.lead_req(hist, tools=False)
        r["messages"][0]["content"] = "Some other system prompt"
        self.assertEqual(self.s(r), "other")
        self.assertEqual(self.s(r, lead_convs={pr.conv_id(r)}), "lead_wrapup")
        self.assertEqual(self.s(r, sub_convs={pr.conv_id(r)}), "sub_wrapup")

    def test_conv_id_matches_the_proxy(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("sp_orig", str(H.PLUS / "orig" / "strata-proxy.py"))
        sp = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(sp)
        for r in (H.lead_req(lead_history_1()), H.sub_req(), H.user_req("x")):
            self.assertEqual(pr.conv_id(r), sp.conv_id(r))

    def test_one_shot_sites(self):
        cases = [(H.EXTRACT, "extract"), (H.OUTLINE, "report_outline"), (H.SECTION, "report_section"),
                 (H.OPENING, "report_opening"), (H.R + " Something new.", "report_other"),
                 (H.VERIFY_JOINT, "verify_citation"), (H.VERIFY_SRC, "verify_citation"), (H.CRITIC, "check_critic"),
                 (H.CONSIST, "check_consist"), (H.CONSIST_FOCUS, "check_consist"), (H.SETUP, "check_setup"),
                 (H.ARITH, "check_arith"), (H.ENGINE, "engine_dirs"), (H.VERSION, "check_version"),
                 (H.NOTYET_F, "check_notyet"), (H.NOTYET_J, "check_notyet"), (H.VERIFY2, "check_verify2"),
                 (H.TRIED_MAP, "tried_list"), (H.TRIED_MERGE, "tried_list"), (H.V + " A new check.", "verify_other"),
                 (H.SYNTH, "lead_synth"), ("Prefix.\nUsing the previous knowledge and new sources, answer", "lead_synth"),
                 ("Analyze these sources for factual consistency:\n...", "verify_other"), ("hello", "other")]
        for text, want in cases:
            self.assertEqual(self.s(H.user_req(text)), want, text[:60])

    def test_compaction_lead_vs_sub(self):
        self.assertEqual(self.s(H.user_req(H.COMPACT_LEAD)), "sub_compact")          # lead task not known yet
        self.assertEqual(self.s(H.user_req(H.COMPACT_LEAD), lead_tasks={H.QUESTION}), "lead_compact")
        self.assertEqual(self.s(H.user_req(H.COMPACT_LEAD), question=H.QUESTION), "lead_compact")
        self.assertEqual(self.s(H.user_req(H.COMPACT_SUB), lead_tasks={H.QUESTION}, question=H.QUESTION), "sub_compact")

    def test_defaults_route_lead_and_report_only(self):
        cfg = cfg_for()
        to = {k: v["to"] for k, v in cfg["sites"].items()}
        self.assertEqual(sorted(k for k, v in to.items() if v == "claude"),
                         ["lead_compact", "lead_synth", "lead_turn", "lead_wrapup", "report_opening", "report_other",
                          "report_outline", "report_section"])
        self.assertEqual(cfg["run_cap_usd"], 10.0)
        self.assertEqual(cfg["month_cap_usd"], 50.0)
        self.assertEqual(cfg["cache_ttl"], "5m")
        self.assertEqual(pb.parts_text(pb.parts_label(cfg), "claude-opus-5-5"),
                         "lead + report on claude-opus-5-5; checks + reading on local Qwen")


class TestTranslate(unittest.TestCase):
    def setUp(self):
        self.cfg = cfg_for()
        self.tr = pr.Translator(self.cfg, "claude-opus-5-5")

    def test_basic_lead_turn(self):
        req = H.lead_req(lead_history_1(), strata_owner="research", chat_template_kwargs={"x": 1}, seed=3,
                         presence_penalty=0.1, repetition_penalty=1.1)
        p = self.tr.translate(req, "lead_turn")
        P = p.params
        for k in ("temperature", "top_p", "top_k", "min_p", "seed", "presence_penalty", "repetition_penalty",
                  "strata_owner", "chat_template_kwargs"):
            self.assertNotIn(k, P)
            self.assertIn(k, p.dropped)
        self.assertEqual(P["model"], "claude-opus-5-5")
        self.assertEqual(P["system"][0]["text"], H.LEAD_SYS)
        self.assertEqual([t["name"] for t in P["tools"]], sorted(t["function"]["name"] for t in H.LEAD_TOOLS))
        self.assertEqual(P["tools"][0]["input_schema"]["type"], "object")
        m = P["messages"]
        self.assertEqual([x["role"] for x in m], ["user", "assistant", "user"])
        self.assertEqual(m[1]["content"][0], {"type": "text", "text": "Searching first."})
        self.assertEqual([b["type"] for b in m[1]["content"]], ["text", "tool_use", "tool_use"])
        self.assertEqual(m[1]["content"][1]["input"], {"query": "widget 2031"})
        # two tool messages -> ONE user message of tool_result blocks, in order
        self.assertEqual([(b["type"], b["tool_use_id"]) for b in m[2]["content"]],
                         [("tool_result", "toolu_A1"), ("tool_result", "toolu_A2")])
        self.assertEqual(P["thinking"], {"type": "adaptive", "block_binding": {"prefix_mismatch_behavior": "drop_block"}})
        self.assertEqual(P["betas"], [pr.BETA_BINDING])
        self.assertEqual(P["output_config"], {"effort": "medium"})
        self.assertEqual(P["max_tokens"], 32000)                 # the lead's minimum (room for thinking)
        self.assertNotIn("tool_choice", P)

    def test_effort_mapping(self):
        e = lambda req, site="report_section", lead=None: self.tr.effort_for(req, site, lead)[0]  # noqa: E731
        self.assertEqual(e(H.user_req("x", "xhigh")), "xhigh")
        self.assertEqual(e(H.user_req("x", "minimal")), "low")
        self.assertEqual(e(H.user_req("x", "max")), "max")
        self.assertEqual(e(H.user_req("x")), "medium")                        # Opus default, set explicitly
        r = H.user_req("x")
        r["chat_template_kwargs"] = {"enable_thinking": False}               # the mode file's "off"
        self.assertEqual(e(r), "low")
        self.assertEqual(e(H.user_req("x"), "lead_wrapup", "high"), "high")   # the wrap-up keeps the lead's effort
        cfg = cfg_for(sites={"report_section": {"to": "claude", "effort": "low"}})
        self.assertEqual(pr.Translator(cfg, "m").effort_for(H.user_req("x", "xhigh"), "report_section")[0], "low")

    def test_tool_choice_mapping(self):
        for tc, want, note in (("required", None, True), ({"type": "function", "function": {"name": "web_search"}}, None, True),
                               ("none", {"type": "none"}, False), ("auto", None, False)):
            p = self.tr.translate(H.lead_req(tool_choice=tc), "lead_turn")
            self.assertEqual(p.params.get("tool_choice"), want, tc)
            self.assertEqual("forced_tool_choice_sent_as_auto" in p.notes, note)
        p = self.tr.translate(H.lead_req(parallel_tool_calls=False), "lead_turn")
        self.assertEqual(p.params["tool_choice"], {"type": "auto", "disable_parallel_tool_use": True})

    def test_max_tokens_cap_and_errors(self):
        p = self.tr.translate(H.user_req(H.SECTION, max_tokens=100000), "report_section")
        self.assertEqual(p.params["max_tokens"], 64000)
        p = self.tr.translate(H.user_req(H.SECTION, max_tokens=4096), "report_section")
        self.assertEqual(p.params["max_tokens"], 4096)
        with self.assertRaises(pr.TranslateError):
            self.tr.translate({"messages": [{"role": "user", "content": "x"}, {"role": "assistant", "content": "y"}]}, "other")
        p = self.tr.translate({"messages": [{"role": "assistant", "content": "y"}, {"role": "user", "content": "x"}]}, "other")
        self.assertEqual(p.params["messages"][0]["role"], "user")

    def test_wrapup_reattaches_tools_with_tool_choice_none(self):
        self.tr.translate(H.lead_req(lead_history_1()), "lead_turn")
        hist = lead_history_1() + [{"role": "user", "content": H.WRAP_UP_LEAD}]
        p = self.tr.translate(H.lead_req(hist, tools=False, effort=None), "lead_wrapup")
        self.assertEqual([t["name"] for t in p.params["tools"]], sorted(t["function"]["name"] for t in H.LEAD_TOOLS))
        self.assertEqual(p.params["tool_choice"], {"type": "none"})
        self.assertIn("tools_reattached", p.notes)
        # the wrap-up's last user message holds the tool results AND the wrap-up text, results first
        self.assertEqual([b["type"] for b in p.params["messages"][-1]["content"]], ["tool_result", "tool_result", "text"])
        # a proxy that never saw the turns (restart): stub tools named in the history, still tool_choice none
        p = pr.Translator(self.cfg, "m").translate(H.lead_req(hist, tools=False), "lead_wrapup")
        self.assertEqual(sorted(t["name"] for t in p.params["tools"]), ["fetch_content", "web_search"])
        self.assertIn("tools_stubbed_for_history", p.notes)

    def test_cache_placement(self):
        p = self.tr.translate(H.lead_req(lead_history_1()), "lead_turn")
        P = p.params
        self.assertEqual(P["messages"][0]["content"][0]["cache_control"], {"type": "ephemeral"})   # after system+tools+task
        self.assertEqual(P["cache_control"], {"type": "ephemeral"})                                # automatic for the tail
        self.assertNotIn("cache_control", P["system"][-1])
        self.assertTrue(all("cache_control" not in t for t in P["tools"]))
        n_markers = sum("cache_control" in b for m in P["messages"] for b in m["content"])
        self.assertEqual(n_markers, 1)
        cfg1h = cfg_for(cache_ttl="1h")
        P = pr.Translator(cfg1h, "m").translate(H.lead_req(lead_history_1()), "lead_turn").params
        self.assertEqual(P["messages"][0]["content"][0]["cache_control"], {"type": "ephemeral", "ttl": "1h"})
        self.assertEqual(P["cache_control"], {"type": "ephemeral", "ttl": "1h"})
        P = self.tr.translate(H.user_req(H.SECTION), "report_section").params   # one-shot: nothing cached
        self.assertNotIn("cache_control", P)
        self.assertTrue(all("cache_control" not in b for m in P["messages"] for b in m["content"]))
        cfgs = cfg_for(sites={"report_section": {"to": "claude", "cache": "system+auto"}})
        r = H.user_req(H.SECTION)
        r["messages"].insert(0, {"role": "system", "content": "Sys"})
        P = pr.Translator(cfgs, "m").translate(r, "report_section").params
        self.assertEqual(P["system"][-1]["cache_control"], {"type": "ephemeral"})
        # after an LDR compaction (task + notes merged into one user turn) the head marker stays on the task block
        comp = [{"role": "user", "content": "[Research notes: ...] notes"}] + lead_history_1()[1:]
        P = self.tr.translate(H.lead_req([{"role": "user", "content": "[Research notes] n"}]), "lead_turn").params
        self.assertEqual(P["messages"][0]["content"][0]["cache_control"], {"type": "ephemeral"})
        self.assertNotIn("cache_control", P["messages"][0]["content"][1])
        self.assertTrue(comp)


def answer_blocks(calls, text="", sig="s1"):
    out = [{"type": "thinking", "thinking": "", "signature": sig}]
    if text:
        out.append({"type": "text", "text": text})
    out += [{"type": "tool_use", "id": c, "name": n, "input": a} for c, n, a in calls]
    return out


class TestReplay(unittest.TestCase):
    def setUp(self):
        self.tr = pr.Translator(cfg_for(), "claude-opus-5-5")

    def ldr_turn(self, blocks):
        """What LDR sends back for an answer: content text + tool_calls (no thinking)."""
        text = "".join(b.get("text", "") for b in blocks if b["type"] == "text")
        return {"role": "assistant", "content": text,
                "tool_calls": [H.call(b["id"], b["name"], b["input"]) for b in blocks if b["type"] == "tool_use"]}

    def test_replay_verbatim_then_strip_after_compaction(self):
        p1 = self.tr.translate(H.lead_req(), "lead_turn")
        b1 = answer_blocks([("toolu_A1", "web_search", {"query": "q"})], "Searching.", "sig-1")
        self.tr.remember(p1, b1, 900)
        h2 = [self.ldr_turn(b1), {"role": "tool", "tool_call_id": "toolu_A1", "content": "[1] r"}]
        p2 = self.tr.translate(H.lead_req(h2), "lead_turn")
        self.assertEqual(p2.params["messages"][1]["content"], b1)          # thinking passed back unchanged
        self.assertEqual((p2.replayed, p2.stripped, p2.replay_out_tokens), (1, 0, 900))
        b2 = answer_blocks([("toolu_B1", "fetch_content", {"url": "u", "focus": "f"})], "", "sig-2")
        self.tr.remember(p2, b2, 700)
        h3 = h2 + [self.ldr_turn(b2), {"role": "tool", "tool_call_id": "toolu_B1", "content": "[2] page"}]
        p3 = self.tr.translate(H.lead_req(h3), "lead_turn")
        self.assertEqual(p3.replayed, 2)
        # LDR's compaction: [system, task, notes, *keep] - the kept turn's prefix changed: its thinking is left out,
        # its text / tool_use (from the store) stay
        comp = [{"role": "user", "content": "[Research notes: compacted] notes [1]"}] + h3[2:]
        p4 = self.tr.translate(H.lead_req(comp), "lead_turn")
        kept = p4.params["messages"][1]["content"]
        self.assertEqual([b["type"] for b in kept], ["tool_use"])
        self.assertEqual((p4.replayed, p4.stripped), (0, 1))
        # a new answer after the compaction is made under the new prefix: replayed next time, the old one still not
        b4 = answer_blocks([("toolu_C1", "web_search", {"query": "z"})], "", "sig-4")
        self.tr.remember(p4, b4, 500)
        h5 = comp + [self.ldr_turn(b4), {"role": "tool", "tool_call_id": "toolu_C1", "content": "[3] z"}]
        p5 = self.tr.translate(H.lead_req(h5), "lead_turn")
        self.assertEqual((p5.replayed, p5.stripped), (1, 1))
        self.assertEqual(p5.params["messages"][3]["content"], b4)

    def test_middle_strip_breaks_the_chain(self):
        p1 = self.tr.translate(H.lead_req(), "lead_turn")
        b1 = answer_blocks([("t1", "web_search", {"query": "a"})], "", "s1")
        self.tr.remember(p1, b1, 10)
        h = [self.ldr_turn(b1), {"role": "tool", "tool_call_id": "t1", "content": "r1"}]
        p2 = self.tr.translate(H.lead_req(h), "lead_turn")
        b2 = answer_blocks([("t2", "web_search", {"query": "b"})], "", "s2")
        self.tr.remember(p2, b2, 10)
        h2 = h + [self.ldr_turn(b2), {"role": "tool", "tool_call_id": "t2", "content": "r2"}]
        # the first turn's record is lost (e.g. evicted): turn 2 alone is a leading run -> still replayed
        self.tr.store.by_key.pop(pr.turn_key("", [{"id": "t1"}]))
        p3 = self.tr.translate(H.lead_req(h2), "lead_turn")
        self.assertEqual((p3.replayed, p3.store_hits), (1, 1))

    def test_text_answer_keyed_by_text_and_mismatch(self):
        p1 = self.tr.translate(H.lead_req(), "lead_turn")
        b = [{"type": "thinking", "thinking": "", "signature": "sx"}, {"type": "text", "text": "Final answer [1]."}]
        self.tr.remember(p1, b, 100)
        r = H.lead_req([{"role": "assistant", "content": "Final answer [1]."}, {"role": "user", "content": "more?"}])
        self.assertEqual(self.tr.translate(r, "lead_turn").params["messages"][1]["content"], b)
        r = H.lead_req([{"role": "assistant", "content": "Edited answer."}, {"role": "user", "content": "more?"}])
        self.assertEqual(self.tr.translate(r, "lead_turn").params["messages"][1]["content"],
                         [{"type": "text", "text": "Edited answer."}])

    def test_strip_mode_and_eviction(self):
        tr = pr.Translator(cfg_for(thinking_replay="strip"), "m")
        p1 = tr.translate(H.lead_req(), "lead_turn")
        self.assertNotIn("betas", p1.params)
        self.assertEqual(p1.params["thinking"], {"type": "adaptive"})
        st = pr.ReplayStore(max_bytes=2000)
        for i in range(50):
            st.put(f"k{i}", pr.Rec(f"r{i}", [], "p", None, False, "", [], 0, 300))
        self.assertLessEqual(st.bytes, 2000)
        self.assertGreater(st.evicted, 0)


class TestResponses(unittest.TestCase):
    def test_answer_and_finish(self):
        blocks = answer_blocks([("toolu_1", "web_search", {"query": "ü"}), ("toolu_2", "fetch_content", {"url": "u"})], "Hi")
        text, calls, fin = pr.openai_answer(blocks, "tool_use")
        self.assertEqual((text, fin), ("Hi", "tool_calls"))
        self.assertEqual(json.loads(calls[0]["function"]["arguments"]), {"query": "ü"})
        self.assertEqual([c["id"] for c in calls], ["toolu_1", "toolu_2"])
        self.assertEqual(pr.openai_answer([{"type": "text", "text": "x"}], "end_turn")[2], "stop")
        self.assertEqual(pr.openai_answer([{"type": "text", "text": "x"}], "max_tokens")[2], "length")
        self.assertEqual(pr.openai_answer([{"type": "text", "text": "x"}], "stop_sequence")[2], "stop")

    def test_usage(self):
        u = pr.usage_numbers({"input_tokens": 10, "output_tokens": 5, "cache_creation_input_tokens": 100,
                              "cache_read_input_tokens": 1000, "cache_creation": {"ephemeral_5m_input_tokens": 100}})
        self.assertEqual(pr.oa_usage(u), {"prompt_tokens": 1110, "completion_tokens": 5, "total_tokens": 1115,
                                          "prompt_tokens_details": {"cached_tokens": 1000}})

    def test_sse_chunks_parse(self):
        calls = [{"id": "toolu_1", "type": "function", "function": {"name": "web_search", "arguments": '{"query": "q"}'}}]
        u = {"prompt_tokens": 1, "completion_tokens": 2, "total_tokens": 3}
        for inc in (False, True):
            ch = pr.sse_chunks("x" * 4500, calls, "tool_calls", u, "claude-opus-5-5", inc)
            self.assertEqual(ch[-1], b"data: [DONE]\n\n")
            evs = [json.loads(c[6:]) for c in ch[:-1]]
            self.assertEqual(evs[0]["choices"][0]["delta"], {"role": "assistant", "content": ""})
            self.assertEqual("".join(e["choices"][0]["delta"].get("content") or "" for e in evs if e["choices"]), "x" * 4500)
            fin = [e for e in evs if e["choices"] and e["choices"][0]["finish_reason"]]
            self.assertEqual(fin[0]["choices"][0]["finish_reason"], "tool_calls")
            with_usage = [e for e in evs if "usage" in e]
            self.assertEqual(len(with_usage), 1)                      # usage exactly once (no double count)
            self.assertEqual(with_usage[0]["choices"] == [], inc)
            self.assertTrue(all(e["object"] == "chat.completion.chunk" and e["model"] == "claude-opus-5-5" for e in evs))

    def test_param_block(self):
        self.assertIsNone(pr.param_block({"type": "text", "text": "  "}))
        self.assertIsNone(pr.param_block({"type": "thinking", "thinking": "", "signature": ""}))
        self.assertEqual(pr.param_block({"type": "redacted_thinking", "data": "d"}), {"type": "redacted_thinking", "data": "d"})


class TestErrors(unittest.TestCase):
    def test_reason_mapping(self):
        import anthropic
        import httpx2
        req = httpx2.Request("POST", "http://127.0.0.1/v1/messages")

        def st(code, etype):
            resp = httpx2.Response(code, request=req, json={"type": "error", "error": {"type": etype, "message": "m"}})
            return anthropic.Anthropic(api_key="x", base_url="http://127.0.0.1:9")._make_status_error(
                "m", body=resp.json(), response=resp)
        cases = {401: "auth error (401)", 403: "permission error (403)", 402: "billing error (402)",
                 404: "model not found (404)", 400: "bad request (400)", 413: "request too large (413)",
                 429: "rate limit (429)", 500: "server error (5xx)", 529: "overloaded (529)", 503: "server error (5xx)"}
        for code, want in cases.items():
            self.assertEqual(pr.error_reason(st(code, "x"), anthropic)[0], want, code)
        mid = st(200, "overloaded_error")                     # an error event inside a 200 stream
        self.assertEqual(pr.error_reason(mid, anthropic)[0], "overloaded (529)")
        self.assertEqual(pr.error_reason(anthropic.APITimeoutError(request=req), anthropic)[0], "timeout")
        self.assertEqual(pr.error_reason(anthropic.APIConnectionError(request=req), anthropic)[0], "connection error")
        for r in ("auth error (401)", "permission error (403)", "run cap", "month cap", "billing error (402)"):
            self.assertIn(r, pr.RUN_SCOPE)
        for r in ("refusal", "rate limit (429)", "server error (5xx)", "timeout"):
            self.assertNotIn(r, pr.RUN_SCOPE)


class TestKey(unittest.TestCase):
    def test_key_status_and_read(self):
        d = H.tmpdir("key-")
        self.assertFalse(pb.key_status(d / "missing")[0])
        (d / "empty").write_text("")
        ok, why = pb.key_status(d / "empty")
        self.assertFalse(ok)
        self.assertIn("empty", why)
        (d / "short").write_text("\n")
        self.assertFalse(pb.key_status(d / "short")[0])
        (d / "ok").write_text(H.FAKE_KEY + "\n")
        self.assertTrue(pb.key_status(d / "ok")[0])
        self.assertEqual(pr.read_key(str(d / "ok")), H.FAKE_KEY)
        (d / "two").write_text("a b")
        with self.assertRaises(KeyError) as cm:
            pr.read_key(str(d / "two"))
        self.assertNotIn("a b", str(cm.exception))
        self.assertEqual(pr.scrub(f"bad {H.FAKE_KEY} x"), "bad sk-ant-[masked] x")

    def test_environment_scrub(self):
        os.environ["ANTHROPIC_API_KEY"] = H.fake_anthropic_key("should-never-be-used")
        os.environ["ANTHROPIC_LOG"] = "debug"
        os.environ["ANTHROPIC_BASE_URL"] = "http://example.invalid"
        names = pr.scrub_environment()
        self.assertEqual(names, ["ANTHROPIC_API_KEY", "ANTHROPIC_BASE_URL", "ANTHROPIC_LOG"])
        self.assertFalse(any(k.startswith("ANTHROPIC") for k in os.environ))


class TestBudget(unittest.TestCase):
    def setUp(self):
        self.d = H.tmpdir("ledger-")
        self.rates = pb.Rates("claude-opus-5-5", 4.0, 20.0, 5.0, 8.0, 0.2)

    def test_price(self):
        u = {"input_tokens": 1000, "output_tokens": 2000, "cache_creation_input_tokens": 10000,
             "cache_read_input_tokens": 100000, "cache_write_5m": 4000, "cache_write_1h": 6000}
        want = (1000 * 4 + 4000 * 5 + 6000 * 8 + 100000 * 0.2 + 2000 * 20) / 1e6
        self.assertAlmostEqual(pb.price(u, self.rates, "5m"), want)
        u2 = dict(u, cache_write_5m=0, cache_write_1h=0)          # no breakdown: the request's TTL
        self.assertAlmostEqual(pb.price(u2, self.rates, "1h"), (1000 * 4 + 10000 * 8 + 100000 * 0.2 + 2000 * 20) / 1e6)
        self.assertAlmostEqual(pb.worst_case(100000, 32000, self.rates, "5m", True), 0.5 + 0.64)
        self.assertAlmostEqual(pb.worst_case(100000, 32000, self.rates, "5m", False), 0.4 + 0.64)

    def test_reserve_lowers_then_refuses(self):
        led = pb.Ledger(self.d)
        out = 20 / 1e6
        r = led.reserve("job1", "lead_turn", "m", 0.5, out, 32000, 8000, 10.0, 50.0)
        self.assertEqual(r["max_tokens"], 32000)
        led.settle(r["ok"], {"job": "job1", "event": "ok", "cost_usd": 9.0})
        r = led.reserve("job1", "report_section", "m", 0.5, out, 60000, 8000, 10.0, 50.0)   # $0.50 left for output
        self.assertEqual(r["max_tokens"], 25000)
        self.assertTrue(r["lowered"])
        led.settle(r["ok"], {"job": "job1", "event": "ok", "cost_usd": 0.6})
        r = led.reserve("job1", "report_section", "m", 0.3, out, 60000, 8000, 10.0, 50.0)   # $0.40 left: < floor
        self.assertEqual(r["refuse"]["cap"], "run")
        r = led.reserve("job1", "report_section", "m", 0.01, out, 4000, 8000, 10.0, 50.0)   # asks less than the floor
        self.assertEqual(r["max_tokens"], 4000)

    def test_month_cap_binds_and_month_boundary(self):
        now = [time.mktime((2026, 11, 30, 23, 50, 0, 0, 0, -1))]
        led = pb.Ledger(self.d, clock=lambda: now[0])
        for j in range(5):
            r = led.reserve(f"other{j}", "s", "m", 0.0, 0.0, 1, 1, 10.0, 50.0)
            led.settle(r["ok"], {"job": f"other{j}", "event": "ok", "cost_usd": 9.8})
        self.assertAlmostEqual(led.month_summary()["usd"], 49.0)
        r = led.reserve("job1", "lead_turn", "m", 0.5, 20 / 1e6, 32000, 8000, 10.0, 50.0)
        self.assertEqual(r["max_tokens"], 25000)                      # $1 left in the month, not $10 of the run
        led.release(r["ok"])
        r = led.reserve("job1", "lead_turn", "m", 0.9, 20 / 1e6, 32000, 8000, 10.0, 50.0)
        self.assertEqual(r["refuse"]["cap"], "month")
        now[0] += 20 * 60                                              # December (local time): a new month
        self.assertEqual(pb.month_key(now[0]), "2026-12")
        r = led.reserve("job1", "lead_turn", "m", 0.5, 20 / 1e6, 32000, 8000, 10.0, 50.0)
        self.assertEqual(r["max_tokens"], 32000)
        led.settle(r["ok"], {"job": "job1", "event": "ok", "cost_usd": 1.0})
        led2 = pb.Ledger(self.d, clock=lambda: now[0])
        self.assertAlmostEqual(led2.run_summary("job1")["usd"], 1.0)
        self.assertAlmostEqual(led2.month_summary()["usd"], 1.0)
        self.assertAlmostEqual(led2.run_summary("other0")["usd"], 9.8)       # the previous month counts for a run

    def test_research_share(self):
        led = pb.Ledger(self.d)
        r = led.reserve("j", "lead_turn", "m", 0.0, 0.0, 1, 1, 10.0, 50.0)
        led.settle(r["ok"], {"job": "j", "event": "ok", "cost_usd": 7.5})
        r = led.reserve("j", "lead_turn", "m", 0.4, 20 / 1e6, 32000, 8000, 10.0, 50.0, research_cap=7.0)
        self.assertEqual(r["refuse"]["cap"], "research")
        r = led.reserve("j", "report_section", "m", 0.4, 20 / 1e6, 32000, 8000, 10.0, 50.0)
        self.assertIn("ok", r)

    def test_inflight_wait_and_concurrency(self):
        led = pb.Ledger(self.d)
        r1 = led.reserve("j", "a", "m", 4.0, 20 / 1e6, 50000, 8000, 10.0, 50.0)       # $5 reserved
        r2 = led.reserve("j", "b", "m", 4.0, 20 / 1e6, 50000, 8000, 10.0, 50.0)       # $5 more: run full
        self.assertIn("ok", r2)
        r3 = led.reserve("j", "c", "m", 0.5, 20 / 1e6, 30000, 8000, 10.0, 50.0)
        self.assertIn("wait", r3)                                      # fits once a running call settles
        led.settle(r1["ok"], {"job": "j", "event": "ok", "cost_usd": 0.3})
        self.assertIn("ok", led.reserve("j", "c", "m", 0.5, 20 / 1e6, 30000, 8000, 10.0, 50.0))
        # 16 threads x 20 calls against a fresh run: settled + reserved never pass the cap
        led2, peak, lock = pb.Ledger(H.tmpdir("conc-")), [0.0], threading.Lock()
        got = [0]

        def worker(k):
            for i in range(20):
                r = led2.reserve("J", "s", "m", 0.2, 20 / 1e6, 20000, 8000, 3.0, 50.0)
                if "ok" not in r:
                    continue
                tot = led2.exposure("J")[0]
                with lock:
                    peak[0] = max(peak[0], tot)
                    got[0] += 1
                time.sleep(0.002)
                led2.settle(r["ok"], {"job": "J", "event": "ok", "cost_usd": r["usd"] * 0.9})
        ts = [threading.Thread(target=worker, args=(k,)) for k in range(16)]
        [t.start() for t in ts]
        [t.join() for t in ts]
        self.assertLessEqual(peak[0], 3.0 + 1e-9)
        self.assertLessEqual(led2.run_summary("J")["usd"], 3.0 + 1e-9)
        self.assertGreater(got[0], 3)                                  # several calls did run concurrently

    def test_stale_reservation_charged(self):
        led = pb.Ledger(self.d)
        (self.d / "inflight.json").write_text(json.dumps({"dead-1": {"pid": 999999999, "job": "j", "usd": 1.25, "t": 0}}))
        self.assertAlmostEqual(led.month_summary()["usd"], 1.25)
        self.assertAlmostEqual(led.run_summary("j")["usd"], 1.25)


class TestCostLine(unittest.TestCase):
    def test_lines(self):
        d = H.tmpdir("cost-")
        cfg = pb.load_config(H.make_config(d))
        led = pb.Ledger(cfg["ledger_dir"])
        for i in range(3):
            r = led.reserve("job-x", "lead_turn", "claude-opus-5-5", 0, 0, 1, 1, 10, 50)
            led.settle(r["ok"], {"job": "job-x", "event": "ok", "cost_usd": 0.41,
                                 "usage": {"input_tokens": 100, "cache_creation_input_tokens": 100,
                                           "cache_read_input_tokens": 800, "output_tokens": 10}})
        led.update_stats("job-x", lambda s: s["fallbacks"].update({"run cap": 2}))
        r = led.reserve("other", "lead_turn", "m", 0, 0, 1, 1, 10, 50)
        led.settle(r["ok"], {"job": "other", "event": "ok", "cost_usd": 7.17})
        job = {"id": "job-x", "mode": "plus", "plus_model": "claude-opus-5-5", "plus_run_cap_usd": 10.0,
               "plus_parts": pb.parts_label(cfg)}
        self.assertEqual(pb.cost_line(job, cfg),
                         "Cost: deep research+ (lead + report on claude-opus-5-5; checks + reading on local Qwen): $1.23 "
                         "of $10.00 for this run (3 Claude calls, cache reads 80 %; 2 fell back to local Qwen: run cap); "
                         "this month $8.40 of $50.00")
        led.update_stats("job-x", lambda s: s["fallbacks"].update({"refusal": 1}))
        self.assertIn("3 fell back to local Qwen: run cap 2, refusal 1", pb.cost_line(job, cfg))
        self.assertEqual(pb.cost_line({"id": "q", "mode": "quick"}, cfg), "Cost: local only, $0.00 API")
        self.assertEqual(pb.cost_line({"id": "d"}, cfg), "Cost: local only, $0.00 API")
        un = {"id": "u", "mode": "plus", "plus_unavailable": "no Anthropic API key is set up (the key file is empty)"}
        self.assertEqual(pb.cost_line(un, cfg), "Cost: deep research+ was asked, but the Claude route was not available "
                         "(no Anthropic API key is set up (the key file is empty)): this run used local Qwen only, $0.00 "
                         "API; this month $8.40 of $50.00")
        none = {"id": "n", "mode": "plus", "plus_model": "claude-opus-5-5", "plus_parts": pb.parts_label(cfg)}
        self.assertIn("(0 Claude calls, cache reads -; none fell back to local Qwen)", pb.cost_line(none, cfg))


class TestEstimate(unittest.TestCase):
    def test_estimate_is_an_upper_bound_of_the_mock_count(self):
        sys.path.insert(0, str(HERE))
        import mock_anthropic as M
        tr = pr.Translator(cfg_for(), "m")
        est_cfg = pb.load_config(H.make_config(H.tmpdir("est-")))["estimate"]
        for req, site in ((H.lead_req(lead_history_1()), "lead_turn"), (H.user_req(H.SECTION * 30), "report_section"),
                          (H.user_req("Ünïcödé ✓ 漢字 " * 500), "report_section")):
            p = tr.translate(req, site)
            u = M.simulate_usage(copy.deepcopy(p.params), {}, 0)
            real = u["input_tokens"] + u["cache_creation_input_tokens"] + u["cache_read_input_tokens"]
            self.assertGreaterEqual(pr.estimate_input(p, est_cfg), real, site)

    def test_replayed_thinking_counted(self):
        tr = pr.Translator(cfg_for(), "m")
        est_cfg = pb.load_config(H.make_config(H.tmpdir("est-")))["estimate"]
        p1 = tr.translate(H.lead_req(), "lead_turn")
        tr.remember(p1, answer_blocks([("t1", "web_search", {"query": "a"})], "", "s"), 20000)
        p2 = tr.translate(H.lead_req([{"role": "assistant", "content": "", "tool_calls": [H.call("t1", "web_search", {"query": "a"})]},
                                      {"role": "tool", "tool_call_id": "t1", "content": "r"}]), "lead_turn")
        self.assertGreaterEqual(pr.estimate_input(p2, est_cfg) - pr.estimate_input(p1, est_cfg), 20000)


class TestConfig(unittest.TestCase):
    def test_bad_values(self):
        d = H.tmpdir("cfg-")
        for over in ({"cache_ttl": "10m"}, {"run_cap_usd": 0}, {"sites": {"lead_turn": {"to": "gpt"}}},
                     {"sites": {"lead_turn": {"to": "claude", "effort": "ultra"}}}, {"research_share": 1.5},
                     {"sites": {"lead_turn": {"to": "claude", "cache": "forever"}}}):
            with self.assertRaises(pb.ConfigError, msg=str(over)):
                pb.load_config(H.make_config(d, **over))
        with self.assertRaises(pb.ConfigError):
            pb.load_config(d / "nope.json")
        ok, why, _ = pb.availability(pb.load_config(H.make_config(d, key="")))
        self.assertFalse(ok)
        self.assertIn("empty", why)


if __name__ == "__main__":
    unittest.main(verbosity=1)
