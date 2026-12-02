"""Shared helpers for the deep research+ tests: synthetic LDR-shaped requests (the prompt markers and tool sets LDR
1.10.7 + our deep patches send; no real research content) and a test configuration with a FAKE key file inside
staging/plus/tests/tmp (the real key file is never touched)."""
from __future__ import annotations

import json
import os
import shutil
import socket
import tempfile
from pathlib import Path


def fake_anthropic_key(rest: str) -> str:
    """A key-shaped FAKE Anthropic key, assembled at run time (Karl 11-16): no key-shaped string is stored in these
    files, so the weekly backup's secret scanners stay clean. `rest` is everything after the sk / ant prefix."""
    return "-".join(("sk", "ant", rest))


PLUS = Path(__file__).resolve().parent.parent
TOOLS = PLUS / "tools"
TMP_ROOT = PLUS / "tests" / "tmp"
FAKE_KEY = fake_anthropic_key("api03-TESTFAKEKEY-0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOP-xyz")

LEAD_SYS = ("You are a research assistant writing a research report. Today's date: 2026-11-11.\nThis is NOT a chat "
            "conversation. Your only job is to research the given topic and produce a comprehensive, well-cited "
            "report.\n" + "Strategy: search, read, delegate. " * 40)
SUB_SYS = ("You are a focused research assistant working for a lead researcher. Today's date: 2026-11-11.\nResearch "
           "the question you are given thoroughly:\n" + "- search and read. " * 30)
QUESTION = "Which synthetic widget standard was published in 2031, according to the test fixture?"


def tool(name: str, desc: str = "", props: dict | None = None) -> dict:
    return {"type": "function", "function": {"name": name, "description": desc or f"The {name} tool.",
                                             "parameters": {"type": "object", "properties": props or {"query": {"type": "string"}},
                                                            "required": list((props or {"query": 1}).keys())}}}


LEAD_TOOLS = [tool("web_search"), tool("fetch_content", props={"url": {"type": "string"}, "focus": {"type": "string"}}),
              tool("research_subtopic", props={"subtopics": {"type": "array", "items": {"type": "string"}}}),
              tool("calculate", props={"expression": {"type": "string"}})]
SUB_TOOLS = [tool("web_search"), tool("fetch_content", props={"url": {"type": "string"}, "focus": {"type": "string"}})]


def call(cid: str, name: str, args: dict) -> dict:
    return {"type": "function", "id": cid, "function": {"name": name, "arguments": json.dumps(args)}}


def lead_req(history: list | None = None, tools: bool = True, effort: str | None = "medium", **extra) -> dict:
    msgs = [{"role": "system", "content": LEAD_SYS}, {"role": "user", "content": QUESTION}] + list(history or [])
    r = {"model": "strata-qwen", "messages": msgs, "stream": True, "max_tokens": 30000, "temperature": 1.0,
         "top_p": 0.95, "top_k": 20, "min_p": 0.05, **extra}
    if tools:
        r["tools"] = LEAD_TOOLS
    if effort:
        r["reasoning_effort"] = effort
    return r


def sub_req(topic: str = "What is the widget's voltage?", history: list | None = None, tools: bool = True) -> dict:
    r = {"model": "strata-qwen", "messages": [{"role": "system", "content": SUB_SYS}, {"role": "user", "content": topic}]
         + list(history or []), "stream": True, "max_tokens": 30000, "reasoning_effort": "medium"}
    if tools:
        r["tools"] = SUB_TOOLS
    return r


def user_req(text: str, effort: str | None = None, max_tokens: int = 60000) -> dict:
    r = {"model": "strata-qwen", "messages": [{"role": "user", "content": text}], "stream": True, "max_tokens": max_tokens}
    if effort:
        r["reasoning_effort"] = effort
    return r


EXTRACT = ("You are a content-extraction step inside a multi-step research agent.\n\nYour role in the pipeline: "
           "quote what bears on the focus.\nPage: https://example.test/w\n" + "text " * 200)
COMPACT_LEAD = ("You are the history-compaction step of a research agent.\n\nThe agent is researching this task:\n"
                f"<task>\n{QUESTION}\n</task>\n\n<previous_notes>\n(none yet)\n</previous_notes>\n\n<history>\n...\n</history>")
COMPACT_SUB = ("You are the history-compaction step of a research agent.\n\nThe agent is researching this task:\n"
               "<task>\nWhat is the widget's voltage?\n</task>\n\n<history>\n...\n</history>")
R = "You are the report-writing step of a research system."
V = "You are the claim-verification step of a research system."
OUTLINE = R + " Research agents have finished investigating a task; plan the final report from\ntheir collected evidence.\n<task>\nQ\n</task>"
SECTION = R + " Write one section of the final report.\n\n<task>\nQ\n</task>\nevidence..."
OPENING = R + " The sections of the final report are written (below). Write the opening of the\nreport."
VERIFY_JOINT = V + " Below are sentences from a research report, each followed by passages of the\nsources it cites, as the research stored them."
VERIFY_SRC = V + " A research report cites the source below for the claims listed. Check each claim"
CRITIC = V + " Below are a research task and the final report written for it. Review the report as a critical expert"
CONSIST = V + " Below are a research task and the report written for it. Find statements in"
CONSIST_FOCUS = V + " A research report recommends the settings below for the user's setup. For"
SETUP = V + " Below are the facts of the user's own computer, as the user gave them, and a research report"
ARITH = V + " Below is a research report. Find every CALCULATION in it: a number the"
ENGINE = V + " A research task is about one program, or one engine of a project. Below"
VERSION = V + " A research report for the task below names the settings listed after it"
NOTYET_F = V + " Below is a research report written on 2026-11-11. List every statement in it that something"
NOTYET_J = V + ' A research report written on 2026-11-11 says: "x"'
VERIFY2 = V + " Below are sentences from a research report, each followed by passages of several sources the research read"
TRIED_MAP = V + " Below is part 2 of 5 of the user's own project files (a.md). List every technique,"
TRIED_MERGE = V + " Below are entries extracted part by part from the user's own project files: what the"
SYNTH = "Synthesize a comprehensive answer to: " + QUESTION + "\n\nBased on these sources:\n[1] x"
WRAP_UP_LEAD = ("TIME TO WRAP UP: the research budget is used up (time budget reached). Do not call any more tools. "
                "Write your final answer now from what has been gathered, citing sources as [N].")


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def tmpdir(prefix: str) -> Path:
    TMP_ROOT.mkdir(parents=True, exist_ok=True)
    return Path(tempfile.mkdtemp(prefix=prefix, dir=TMP_ROOT))


def make_config(d: Path, base_url: str = "http://127.0.0.1:9", key: str | None = FAKE_KEY, **over) -> Path:
    """plus.json (the staged defaults) + pricing.json + a fake key file in d; returns the plus.json path."""
    cfg = json.loads((PLUS / "config" / "plus.json").read_text())
    shutil.copy(PLUS / "config" / "pricing.json", d / "pricing.json")
    kf = d / "anthropic.key"
    if key is not None:
        fd = os.open(kf, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        if key:
            os.write(fd, (key + "\n").encode())
        os.close(fd)
    cfg.update(key_file=str(kf), base_url=base_url, ledger_dir=str(d / "ledger"), run_state_file=str(d / "plus-run.json"),
               pricing_file="pricing.json", retries=0, retry_wait_cap_s=0.2, read_timeout_s=10, connect_timeout_s=2)
    for k, v in over.items():
        if isinstance(v, dict) and isinstance(cfg.get(k), dict):
            cfg[k] = {**cfg[k], **v}
        else:
            cfg[k] = v
    p = d / "plus.json"
    p.write_text(json.dumps(cfg, indent=1))
    return p
