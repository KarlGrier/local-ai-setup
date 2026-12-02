"""plus_route.py - deep research+ (2026-11-11, staged): strata-proxy's Claude route.

Active only while the research runner has written run/plus-run.json for a running deep research+ job (and the gate's
control file names that job and is fresh). Without it the proxy never calls decide()'s Claude branch: every call
goes to Strata exactly as before.

  decide(req, cls)   which LDR call site this is (lead / sub / extract / compact_lead / compact_sub / report /
                     verify_cite / critic / setupcheck / ... / other, from LDR's own prompt markers and tool sets;
                     unknown -> local) and whether it goes to Claude (plus.json "sites", sticky fallbacks).
  serve(io, req, rec, dec)
                     the Claude call: OpenAI chat request -> Anthropic Messages request (official SDK, always
                     streamed), worst case reserved in the ledger first (max_tokens lowered to fit, never below the
                     floor), the answer buffered and then handed to LDR in the OpenAI format it parses today
                     (SSE chunks or one JSON body). Returns done, or a fallback: the proxy then sends the same call
                     to Strata as today.

Thinking: Opus 5.5 always thinks and binds each thinking block to the exact conversation prefix. LDR keeps OpenAI
history (no thinking blocks), so every Claude answer's content blocks are kept here (by the tool-call ids handed to
LDR, or by a hash of the text for an answer without tool calls) and put back verbatim when LDR sends that turn
again - only while the prefix the turn was made under is unchanged and the chain of earlier blocks is intact
(an emulation of the API's history check, so LDR's history compaction never costs a 400); the request also sends
thinking.block_binding.prefix_mismatch_behavior "drop_block" (beta thinking-binding-controls-2026-08-01) as the
safety net.

The key: read from the key file inside this process for each call and handed to that call's SDK client
(api_key=...); never printed, logged, put in the environment or written. ANTHROPIC_* variables are deleted from this
process's environment when the route is created; the SDK runs with its OpenTelemetry spans off and no logging.
Error texts are reduced to status codes and error types; anything key-like is masked.
"""
from __future__ import annotations

import hashlib
import itertools
import json
import os
import re
import sys
import threading
import time
from collections import OrderedDict
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import plus_budget as pb  # noqa: E402

VERSION = "plus-staged-2026-11-11"
BETA_BINDING = "thinking-binding-controls-2026-08-01"
THINKING = ("thinking", "redacted_thinking")
KEY_LIKE = re.compile(r"sk-ant-[A-Za-z0-9_\-]{6,}")
_ID_BAD = re.compile(r"[^A-Za-z0-9_-]")

# ---- LDR 1.10.7 + our deep patches: the first words of each call site's prompt (keep in sync with
#      local_deep_research/deep/prompts.py, advisory.py, setup.py, checks.py, notyet.py, tried.py and the strategy)
LEAD_MARK = "You are a research assistant writing a research report."        # the lead agent's system prompt
SUB_MARK = "You are a focused research assistant"                              # subagents (deep and stock wording)
LEAD_ONLY_TOOL = "research_subtopic"                                           # only the lead gets it
EXTRACT_MARK = "You are a content-extraction step inside a multi-step research agent."
COMPACT_MARK = "You are the history-compaction step of a research agent."
REPORT_MARK = "You are the report-writing step of a research system."
VERIFY_MARK = "You are the claim-verification step of a research system."
SYNTH_MARKS = ("Synthesize a comprehensive answer to: ",)                       # the strategy's fallback synthesis
SYNTH_INNER = "Using the previous knowledge and new sources,"                   # LDR's citation pass (after a prefix)
FACTCHECK_MARK = "Analyze these sources for factual consistency:"
REPORT_KINDS = (("report_outline", "Research agents have finished investigating a task"),
                ("report_section", "Write one section of the final report."),
                ("report_opening", "The sections of the final report are written"))
# the words right after VERIFY_MARK (whitespace collapsed): which check this is
VERIFY_SITES = (
    ("verify_citation", "Below are sentences from a research report, each followed by passages of the sources it cites"),
    ("verify_citation", "A research report cites the source below for the claims listed."),
    ("check_verify2", "Below are sentences from a research report, each followed by passages of several sources"),
    ("check_critic", "Below are a research task and the final report written for it."),
    ("check_consist", "Below are a research task and the report written for it."),
    ("check_consist", "A research report recommends the settings below for the user's setup."),
    ("check_setup", "Below are the facts of the user's own computer"),
    ("check_arith", "Below is a research report. Find every CALCULATION"),
    ("engine_dirs", "A research task is about one program, or one engine of a project."),
    ("check_version", "A research report for the task below names the settings"),
    ("check_notyet", "Below is a research report written on"),
    ("check_notyet", "A research report written on"),
    ("tried_list", "Below are entries extracted part by part from the user's own project files"),
)
TRIED_MAP_RE = re.compile(r"^Below is part \d+ of \d+ of the user's own project files")

STOP_MAP = {"end_turn": "stop", "stop_sequence": "stop", "max_tokens": "length", "tool_use": "tool_calls",
            "pause_turn": "stop", "model_context_window_exceeded": "length"}
KNOWN_FIELDS = {"model", "messages", "tools", "functions", "tool_choice", "function_call", "parallel_tool_calls",
                "max_tokens", "max_completion_tokens", "stream", "stream_options", "stop", "response_format",
                "reasoning_effort", "n"}
# reasons that keep the whole rest of the run local (Karl: "after a cap or auth error the whole rest of the run
# stays local"); billing / model-not-found / no key / no SDK cannot get better within the run either
RUN_SCOPE = ("run cap", "month cap", "no API key", "auth error (401)", "permission error (403)", "billing error (402)",
             "model not found (404)", "SDK unavailable")


def scrub(text: object) -> str:
    return KEY_LIKE.sub("sk-ant-[masked]", str(text))


def norm(s: str) -> str:
    return " ".join((s or "").split())


def text_of(content) -> str:
    if content is None:
        return ""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        out = []
        for p in content:
            if isinstance(p, str):
                out.append(p)
            elif isinstance(p, dict) and isinstance(p.get("text"), str) and p.get("type") in (None, "text",
                                                                                                "input_text"):
                out.append(p["text"])
        return "".join(out)
    return str(content)


# ======================================================================================================== sites
def _first(req: dict, roles: tuple) -> str:
    return next((text_of(m.get("content")) for m in req.get("messages") or []
                 if isinstance(m, dict) and m.get("role") in roles), "")


def compact_task(first_user: str) -> str | None:
    m = re.search(r"<task>\n(.*?)\n</task>", first_user, re.S)
    return m.group(1) if m else None


def _proxy_text_of(content) -> str:            # exactly strata-proxy's text_of (for the same conversation ids)
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "".join(p.get("text", "") for p in content if isinstance(p, dict))
    return ""


def conv_id(req: dict) -> str:
    """strata-proxy's conversation id: a hash of the first two messages (system + the task for an agent)."""
    msgs = req.get("messages") or []
    head = json.dumps([[m.get("role"), _proxy_text_of(m.get("content"))[:4000]] for m in msgs[:2]], ensure_ascii=False)
    return hashlib.sha1(head.encode()).hexdigest()[:10]


def site_of(req: dict, cls: str = "", lead_convs=(), sub_convs=(), lead_tasks=(), question: str = "") -> tuple[str, str]:
    """(site, detail) of one chat request, deterministic from LDR's prompt markers and tool sets (unknown -> other /
    agent_other, which go local). The lead: research_subtopic is in its tools (no subagent ever gets it) or its system
    prompt is the lead's; its wrap-up (tools=[]) by the conversation id of a known lead conversation or the lead's
    system prompt. lead_tasks / question tell the lead's history compaction (<task> = the question) from a
    subagent's (<task> = its subtopic)."""
    system = _first(req, ("system", "developer")).lstrip()
    tools = [((t.get("function") or {}).get("name") if isinstance(t, dict) else None) for t in req.get("tools") or []]
    if tools:
        if system.startswith(SUB_MARK):
            return "sub_turn", ("with the lead's tool?" if LEAD_ONLY_TOOL in tools else "")
        if LEAD_ONLY_TOOL in tools or system.startswith(LEAD_MARK):
            return "lead_turn", ""
        return "agent_other", "unknown agent"
    conv = conv_id(req)
    if conv in lead_convs or system.startswith(LEAD_MARK):
        return "lead_wrapup", ""
    if conv in sub_convs or system.startswith(SUB_MARK):
        return "sub_wrapup", ""
    user = _first(req, ("user",))
    if user.startswith(EXTRACT_MARK):
        return "extract", ""
    if user.startswith(COMPACT_MARK):
        task = norm(compact_task(user) or "")
        known = {norm(t) for t in lead_tasks} | ({norm(question)} if question else set())
        return ("lead_compact", "") if task and task in known else ("sub_compact", "")
    if user.startswith(REPORT_MARK):
        rest = norm(user[len(REPORT_MARK):])
        return next((k for k, m in REPORT_KINDS if rest.startswith(m)), "report_other"), ""
    if user.startswith(VERIFY_MARK):
        rest = norm(user[len(VERIFY_MARK):])
        if TRIED_MAP_RE.match(rest):
            return "tried_list", "map"
        for site, m in VERIFY_SITES:
            if rest.startswith(m):
                return site, ""
        return "verify_other", ""
    if user.startswith(SYNTH_MARKS) or SYNTH_INNER in user[:4000]:
        return "lead_synth", ""
    if user.startswith(FACTCHECK_MARK):
        return "verify_other", "citation fact check"
    return "other", ""


# ======================================================================================================== translation
class TranslateError(Exception):
    pass


def _canon(obj) -> bytes:
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()


def _view(blocks: list) -> list:
    """Blocks as the history check compares them: no thinking, no cache_control."""
    return [{k: v for k, v in b.items() if k != "cache_control"} for b in blocks if b.get("type") not in THINKING]


def _sha(*parts: bytes) -> str:
    h = hashlib.sha256()
    for p in parts:
        h.update(p)
    return h.hexdigest()


def _roll(h: str, role: str, blocks: list) -> str:
    return _sha(h.encode(), _canon([role, _view(blocks)]))


def _tb(text: str) -> dict:
    return {"type": "text", "text": text}


def _tid(x, i: int = 0) -> str:
    return _ID_BAD.sub("_", str(x or "")) or f"call_{i}"


def _user_blocks(content, notes: set) -> list:
    if content is None:
        return []
    if isinstance(content, str):
        return [_tb(content)] if content.strip() else []
    blocks = []
    for p in content if isinstance(content, list) else [content]:
        if isinstance(p, str):
            if p.strip():
                blocks.append(_tb(p))
        elif isinstance(p, dict) and p.get("type") in ("text", "input_text") and isinstance(p.get("text"), str):
            if p["text"].strip():
                blocks.append(_tb(p["text"]))
        elif isinstance(p, dict) and p.get("type") == "image_url":
            iu = p.get("image_url")
            url = iu.get("url") if isinstance(iu, dict) else iu
            m = re.match(r"data:(image/[A-Za-z0-9.+-]+);base64,(.*)$", url or "", re.S)
            if m:
                blocks.append({"type": "image", "source": {"type": "base64", "media_type": m.group(1),
                                                           "data": m.group(2)}})
            else:
                notes.add("image_dropped")
        else:
            notes.add(f"part_dropped:{p.get('type') if isinstance(p, dict) else type(p).__name__}")
    return blocks


def _assistant_blocks(m: dict, notes: set) -> tuple[str, list]:
    text = text_of(m.get("content"))
    blocks = [_tb(text)] if text.strip() else []
    for i, tc in enumerate(m.get("tool_calls") or []):
        f = tc.get("function") or {}
        args = f.get("arguments")
        if isinstance(args, str):
            try:
                inp = json.loads(args) if args.strip() else {}
            except ValueError:
                inp = {"_unparsed_arguments": args}
                notes.add("bad_tool_arguments")
        else:
            inp = args if isinstance(args, dict) else {}
        if not isinstance(inp, dict):
            inp = {"value": inp}
        blocks.append({"type": "tool_use", "id": _tid(tc.get("id"), i), "name": str(f.get("name") or "unknown"),
                       "input": inp})
    return text, blocks


def turn_key(text: str, tool_uses: list) -> str:
    if tool_uses:
        return "tc:" + ",".join(sorted(str(b["id"]) for b in tool_uses))
    return "tx:" + hashlib.sha256((text or "").strip().encode()).hexdigest()


@dataclass
class Rec:
    rid: str
    blocks: list            # the answer's content blocks in request form, thinking included, as the API sent them
    prefix: str             # hash of everything before the answer (system, tools, messages; thinking excluded)
    chain: str | None       # the record whose thinking came last before this answer in the request that made it
    has_thinking: bool
    text: str
    calls: list
    out_tokens: int         # the answer's output tokens (what its replay costs as input, thinking included)
    size: int


class ReplayStore:
    """Answer blocks by turn key and prefix hash; least recently used dropped past max_bytes."""

    def __init__(self, max_bytes: int):
        self.max_bytes = max_bytes
        self.lock = threading.Lock()
        self.by_key: dict[str, OrderedDict] = {}
        self.order: OrderedDict = OrderedDict()
        self.bytes = 0
        self.evicted = 0
        self._ids = itertools.count(1)

    def new_id(self) -> str:
        return f"r{next(self._ids)}"

    def put(self, key: str, rec: Rec) -> None:
        with self.lock:
            d = self.by_key.setdefault(key, OrderedDict())
            old = d.pop(rec.prefix, None)
            if old is not None:
                self.bytes -= old.size
                self.order.pop((key, rec.prefix), None)
            d[rec.prefix] = rec
            self.order[(key, rec.prefix)] = rec.size
            self.bytes += rec.size
            while self.bytes > self.max_bytes and len(self.order) > 1:
                (k, p), size = self.order.popitem(last=False)
                self.bytes -= size
                self.evicted += 1
                dd = self.by_key.get(k)
                if dd is not None:
                    dd.pop(p, None)
                    if not dd:
                        del self.by_key[k]

    def find(self, key: str, prefix: str) -> tuple[Rec | None, bool]:
        """(record, prefix matches): the record made under this prefix, else the newest under the key."""
        with self.lock:
            d = self.by_key.get(key)
            if not d:
                return None, False
            if prefix in d:
                self.order.move_to_end((key, prefix))
                return d[prefix], True
            return next(reversed(d.values())), False

    def stats(self) -> dict:
        with self.lock:
            return {"records": len(self.order), "bytes": self.bytes, "evicted": self.evicted}


@dataclass
class Plan:
    params: dict
    site: str
    conv: str
    prefix_hash: str
    last_replayed: str | None
    effort: str | None
    effort_source: str
    max_tokens: int
    cache_mode: str
    ttl: str
    stream: bool
    include_usage: bool
    has_tools: bool
    replayed: int = 0
    stripped: int = 0
    store_hits: int = 0
    replay_out_tokens: int = 0
    replay_chars: int = 0
    notes: list = field(default_factory=list)
    dropped: list = field(default_factory=list)


class Translator:
    """OpenAI chat request -> Anthropic Messages parameters, with the per-run memory (answer blocks, tool sets)."""

    def __init__(self, cfg: dict, model: str, store_max_mb: int = 256):
        self.cfg, self.model = cfg, model
        self.store = ReplayStore(int(store_max_mb) * 1024 * 1024)
        self.toolsets: OrderedDict = OrderedDict()
        self.lock = threading.Lock()
        self.binding = True                  # thinking-binding-controls beta on (off after the API refused it)

    def _remember_tools(self, conv: str, tools: list) -> None:
        with self.lock:
            self.toolsets[conv] = [dict(t) for t in tools]
            self.toolsets.move_to_end(conv)
            while len(self.toolsets) > 500:
                self.toolsets.popitem(last=False)

    def _recall_tools(self, conv: str) -> list | None:
        with self.lock:
            t = self.toolsets.get(conv)
            return [dict(x) for x in t] if t is not None else None

    def site_spec(self, site: str) -> dict:
        return (self.cfg.get("sites") or {}).get(site) or {"to": "local", "cache": "none"}

    def effort_for(self, req: dict, site: str, lead_effort: str | None = None) -> tuple[str | None, str]:
        eff = self.cfg["effort"]
        if self.site_spec(site).get("effort"):
            return self.site_spec(site)["effort"], f"site:{site}"
        raw = req.get("reasoning_effort")
        src = "request"
        if raw in (None, "") and (req.get("chat_template_kwargs") or {}).get("enable_thinking") is False:
            raw, src = "off", "request:thinking-off"
        if raw in (None, "") and site in (self.cfg.get("lead_group") or ()) and lead_effort:
            raw, src = lead_effort, "lead"                       # the wrap-up turn keeps the lead's effort
        if raw in (None, ""):
            return eff.get("default"), "default"
        r = str(raw).strip().lower()
        r = (eff.get("map") or {}).get(r, r)
        if r not in pb.EFFORTS:
            return eff.get("default"), f"default (unknown {raw!r})"
        return r, src

    def translate(self, req: dict, site: str, lead_effort: str | None = None, force_strip: bool = False) -> Plan:
        cfg = self.cfg
        if not isinstance(req, dict):
            raise TranslateError("the request body is not a JSON object")
        oa = req.get("messages")
        if not isinstance(oa, list) or not oa:
            raise TranslateError("messages must be a non-empty list")
        if req.get("n") not in (None, 1):
            raise TranslateError("n > 1 is not supported")
        notes: set = set()
        dropped = sorted(k for k in req if k not in KNOWN_FIELDS)   # temperature, top_p, top_k, min_p, seed, ...

        tools = []
        for t in list(req.get("tools") or []) + [{"type": "function", "function": f} for f in req.get("functions") or []]:
            if not isinstance(t, dict) or t.get("type", "function") != "function" or not isinstance(t.get("function"), dict):
                raise TranslateError("only function tools are supported")
            f = t["function"]
            if not f.get("name"):
                raise TranslateError("a tool has no name")
            schema = f.get("parameters") if isinstance(f.get("parameters"), dict) else {"type": "object",
                                                                                         "properties": {}}
            if schema.get("type") != "object":
                schema = {"type": "object", "properties": {"value": schema}, "required": ["value"]}
                notes.add("non_object_tool_schema_wrapped")
            d = {"name": str(f["name"]), "input_schema": schema}
            if f.get("description"):
                d["description"] = str(f["description"])
            if f.get("strict") is True:
                d["strict"] = True
            tools.append(d)
        tools.sort(key=lambda d: d["name"])                     # deterministic (the binding is a name-sorted set)

        system: list = []
        entries: list = []
        seen_turn = False
        head_n = 0
        for i, m in enumerate(oa):
            if not isinstance(m, dict):
                raise TranslateError(f"messages[{i}] is not an object")
            role = m.get("role")
            if role in ("system", "developer"):
                text = text_of(m.get("content"))
                if not seen_turn:
                    if text.strip():
                        system.append(_tb(text))
                elif text.strip():
                    notes.add("late_system_as_user")
                    entries.append(["user", [_tb("[system note]\n" + text)], None])
                continue
            seen_turn = True
            if role == "user":
                blocks = _user_blocks(m.get("content"), notes)
                if not blocks:
                    notes.add("empty_user_message")
                    blocks = [_tb("(empty message)")]
                if not entries:
                    head_n = len(blocks)          # the task message: the 'head' breakpoint goes on its last block
                entries.append(["user", blocks, None])
            elif role == "assistant":
                text, blocks = _assistant_blocks(m, notes)
                if not blocks:
                    notes.add("empty_assistant_skipped")
                    continue
                entries.append(["assistant", blocks, {"text": text,
                                                      "tool_uses": [b for b in blocks if b["type"] == "tool_use"]}])
            elif role in ("tool", "function"):
                content = text_of(m.get("content"))
                entries.append(["user", [{"type": "tool_result", "tool_use_id": _tid(m.get("tool_call_id") or m.get("name"), i),
                                          "content": content if content.strip() else "(empty result)"}], None])
            else:
                raise TranslateError(f"messages[{i}]: unknown role {role!r}")
        merged: list = []
        for e in entries:            # consecutive user entries (tool results, notes) -> one user turn, results first
            if merged and e[0] == "user" and merged[-1][0] == "user":
                merged[-1][1] = merged[-1][1] + e[1]
            else:
                merged.append([e[0], list(e[1]), e[2]])
        for e in merged:
            if e[0] == "user":
                e[1] = [b for b in e[1] if b["type"] == "tool_result"] + [b for b in e[1] if b["type"] != "tool_result"]
        if not merged:
            raise TranslateError("no user or assistant messages")
        if merged[0][0] != "user":
            merged.insert(0, ["user", [_tb("(conversation start)")], None])
            notes.add("leading_user_inserted")
        if merged[-1][0] == "assistant":
            raise TranslateError("the last message is an assistant message (prefill is not accepted)")

        conv = _sha(_canon(["system", _view(system)]), _canon([merged[0][0], _view(merged[0][1])]))
        has_tool_blocks = any(b["type"] in ("tool_use", "tool_result") for e in merged for b in e[1])
        tool_choice = None
        if tools:
            self._remember_tools(conv, tools)
        elif has_tool_blocks:
            # the wrap-up turn: LDR drops the tools but the history holds tool calls (the API refuses tool blocks
            # without tools) - the conversation's own tool list again, with tool_choice none (the prefix stays)
            again = self._recall_tools(conv)
            if again is None:
                names = sorted({b["name"] for e in merged for b in e[1] if b["type"] == "tool_use"})
                again = [{"name": n, "description": "(no longer available)",
                          "input_schema": {"type": "object", "properties": {}}} for n in names]
                notes.add("tools_stubbed_for_history")
            else:
                notes.add("tools_reattached")
            tools, tool_choice = again, {"type": "none"}
        if tools and tool_choice is None:
            tc = req.get("tool_choice")
            if tc == "none" or (isinstance(tc, dict) and tc.get("type") == "none"):
                tool_choice = {"type": "none"}
            elif tc == "required" or (isinstance(tc, dict) and tc.get("type") in ("function", "tool", "any", "required")):
                notes.add("forced_tool_choice_sent_as_auto")      # Opus 5.5 / Fable refuse forced tool use (400)
            if req.get("parallel_tool_calls") is False:
                tool_choice = {"type": "auto", "disable_parallel_tool_use": True}

        # assistant turns: the answer's own blocks where kept here; thinking only where still valid
        replay = (cfg.get("thinking_replay") == "store") and not force_strip
        base = _sha(_canon(["system", _view(system)]), _canon(["tools", [_view([dict(t, type="tool")]) for t in tools]]))
        h, last = base, None
        n_rep = n_strip = n_hit = rep_tokens = rep_chars = 0
        out: list = []
        for role, blocks, meta in merged:
            if role == "assistant":
                rec, prefix_ok = self.store.find(turn_key(meta["text"], meta["tool_uses"]), h)
                if rec is not None and (rec.text != meta["text"].strip() or
                                        rec.calls != [[b["id"], b["name"]] for b in meta["tool_uses"]]):
                    rec = None
                    notes.add("store_mismatch")
                if rec is not None:
                    n_hit += 1
                    use = rec.blocks
                    if rec.has_thinking:
                        if replay and prefix_ok and (rec.chain == last or last is None):
                            last = rec.rid
                            n_rep += 1
                            rep_tokens += rec.out_tokens
                            rep_chars += len(_canon(rec.blocks))
                        else:
                            use = [b for b in use if b["type"] not in THINKING]
                            n_strip += 1
                    blocks = [dict(b) for b in use]
            out.append({"role": role, "content": blocks})
            h = _roll(h, role, blocks)

        # caching (per site, plus.json sites.<site>.cache): the lead's loop grows turn by turn - "head+auto" = an
        # explicit breakpoint after system + tools + the task message (an LDR compaction keeps that head, so it is
        # still read afterwards; desk study 11-11) plus top-level automatic caching for the transcript. One-shot
        # sites: none by default (no prefix of theirs is reused within a run).
        mode = self.site_spec(site).get("cache") or "none"
        ttl = cfg.get("cache_ttl") or "5m"
        cc = {"type": "ephemeral", "ttl": "1h"} if ttl == "1h" else {"type": "ephemeral"}
        sys_param = [dict(b) for b in system]
        cached = False
        if mode in ("head+auto", "head") and head_n and out and out[0]["role"] == "user" \
                and len(out[0]["content"]) >= head_n:
            out[0]["content"][head_n - 1] = dict(out[0]["content"][head_n - 1], cache_control=dict(cc))
            cached = True
        elif mode in ("head+auto", "head", "system+auto", "system") and sys_param:
            sys_param[-1]["cache_control"] = dict(cc)
            cached = True
        effort, esrc = self.effort_for(req, site, lead_effort)
        asked = req.get("max_completion_tokens") or req.get("max_tokens")
        try:
            asked = int(asked) if asked is not None else None
        except (TypeError, ValueError):
            raise TranslateError("max_tokens must be an integer") from None
        mtc = cfg["max_tokens"]
        mt = asked if asked and asked > 0 else int(mtc["cap"])
        mt = max(mt, int((mtc.get("min") or {}).get(site) or 0))    # room for thinking + the answer
        if mt > int(mtc["cap"]):
            notes.add(f"max_tokens_clamped_from_{mt}")
            mt = int(mtc["cap"])
        thinking: dict = {"type": "adaptive"}
        params: dict = {"model": self.model, "max_tokens": mt, "messages": out, "thinking": thinking}
        if mode in ("head+auto", "system+auto", "auto"):
            params["cache_control"] = dict(cc)
            cached = True
        if self.binding and replay:
            thinking["block_binding"] = {"prefix_mismatch_behavior": "drop_block"}
            params["betas"] = [BETA_BINDING]
        if sys_param:
            params["system"] = sys_param
        if tools:
            params["tools"] = [dict(t) for t in tools]
        if tool_choice:
            params["tool_choice"] = tool_choice
        oc: dict = {}
        if effort:
            oc["effort"] = effort
        rf = req.get("response_format")
        if isinstance(rf, dict) and rf.get("type") == "json_schema" and isinstance((rf.get("json_schema") or {}).get("schema"), dict):
            oc["format"] = {"type": "json_schema", "schema": rf["json_schema"]["schema"]}
        if oc:
            params["output_config"] = oc
        stop = req.get("stop")
        stop = [stop] if isinstance(stop, str) else stop
        if isinstance(stop, list) and [s for s in stop if isinstance(s, str) and s.strip()]:
            params["stop_sequences"] = [s for s in stop if isinstance(s, str) and s.strip()]
        so = req.get("stream_options") if isinstance(req.get("stream_options"), dict) else {}
        return Plan(params=params, site=site, conv=conv[:16], prefix_hash=h, last_replayed=last, effort=effort,
                    effort_source=esrc, max_tokens=mt, cache_mode=mode if cached else "none", ttl=ttl,
                    stream=bool(req.get("stream")), include_usage=bool(so.get("include_usage")),
                    has_tools=bool(tools) and tool_choice != {"type": "none"}, replayed=n_rep, stripped=n_strip,
                    store_hits=n_hit, replay_out_tokens=rep_tokens, replay_chars=rep_chars, notes=sorted(notes),
                    dropped=dropped)

    def remember(self, plan: Plan, blocks: list, out_tokens: int) -> None:
        """Keep an answer's blocks (request form) for the next time LDR sends this turn."""
        if not any(b["type"] not in THINKING for b in blocks):
            return
        text = "".join(b.get("text", "") for b in blocks if b["type"] == "text")
        tus = [b for b in blocks if b["type"] == "tool_use"]
        rec = Rec(rid=self.store.new_id(), blocks=blocks, prefix=plan.prefix_hash, chain=plan.last_replayed,
                  has_thinking=any(b["type"] in THINKING for b in blocks), text=text.strip(),
                  calls=[[b["id"], b["name"]] for b in tus], out_tokens=int(out_tokens or 0),
                  size=len(_canon(blocks)) + 200)
        self.store.put(turn_key(text, tus), rec)


# ======================================================================================================== estimates
def est_text_tokens(s: str, est: dict) -> int:
    n = len(s)
    non_ascii = n - len(s.encode("ascii", "ignore"))
    return int((n - non_ascii) / float(est["ascii_chars_per_token"]) + non_ascii * float(est["non_ascii_tokens_per_char"])) + 1


def estimate_input(plan: Plan, est: dict, factor: float = 1.0) -> int:
    """A conservative count of the request's input tokens from its characters; replayed turns count their own
    output tokens (the thinking they carry is billed as input but is not visible in the request)."""
    p = plan.params
    chars = json.dumps({k: p.get(k) for k in ("system", "tools", "messages")}, ensure_ascii=False)
    tokens = est_text_tokens(chars, est)
    if plan.replayed:
        visible = int(plan.replay_chars / float(est["ascii_chars_per_token"]))
        tokens += max(0, int(plan.replay_out_tokens * float(est["replayed_turn_margin"])) - visible) + visible // 10
    tokens += len(p.get("messages") or []) * int(est["per_message_tokens"]) + int(est["overhead_tokens"])
    return int(tokens * max(1.0, factor))


# ======================================================================================================== responses
def param_block(b) -> dict | None:
    """A response content block (SDK object or dict) -> request form, as it is sent back next turn."""
    g = (lambda k, d=None: b.get(k, d)) if isinstance(b, dict) else (lambda k, d=None: getattr(b, k, d))
    t = g("type")
    if t == "thinking":
        sig = g("signature")
        return {"type": "thinking", "thinking": g("thinking", "") or "", "signature": sig} if sig else None
    if t == "redacted_thinking":
        return {"type": "redacted_thinking", "data": g("data")}
    if t == "text":
        return {"type": "text", "text": g("text")} if (g("text") or "").strip() else None
    if t == "tool_use":
        inp = g("input")
        return {"type": "tool_use", "id": g("id"), "name": g("name"), "input": inp if isinstance(inp, dict) else {}}
    return None


def usage_numbers(u) -> dict:
    g = (lambda k: u.get(k)) if isinstance(u, dict) else (lambda k: getattr(u, k, None))
    cc = g("cache_creation")
    gc = (lambda k: cc.get(k)) if isinstance(cc, dict) else (lambda k: getattr(cc, k, None))
    return {"input_tokens": int(g("input_tokens") or 0), "output_tokens": int(g("output_tokens") or 0),
            "cache_creation_input_tokens": int(g("cache_creation_input_tokens") or 0),
            "cache_read_input_tokens": int(g("cache_read_input_tokens") or 0),
            "cache_write_5m": int(gc("ephemeral_5m_input_tokens") or 0) if cc is not None else 0,
            "cache_write_1h": int(gc("ephemeral_1h_input_tokens") or 0) if cc is not None else 0}


def oa_usage(u: dict) -> dict:
    """Claude usage -> the OpenAI usage LDR reads (prompt = uncached + cache writes + cache reads)."""
    prompt = u["input_tokens"] + u["cache_creation_input_tokens"] + u["cache_read_input_tokens"]
    return {"prompt_tokens": prompt, "completion_tokens": u["output_tokens"],
            "total_tokens": prompt + u["output_tokens"],
            "prompt_tokens_details": {"cached_tokens": u["cache_read_input_tokens"]}}


def openai_answer(blocks: list, stop_reason: str | None) -> tuple[str, list, str]:
    """(content text, OpenAI tool_calls, finish_reason) from the answer's blocks."""
    text = "".join(b.get("text", "") for b in blocks if b["type"] == "text")
    calls = [{"id": b["id"], "type": "function",
              "function": {"name": b["name"], "arguments": json.dumps(b["input"], ensure_ascii=False)}}
             for b in blocks if b["type"] == "tool_use"]
    finish = "tool_calls" if calls and stop_reason in (None, "tool_use", "end_turn") else \
        STOP_MAP.get(stop_reason or "end_turn", "stop")
    return text, calls, finish


def sse_chunks(text: str, calls: list, finish: str, usage: dict, model: str, include_usage: bool,
               cid: str | None = None, created: int | None = None, piece: int = 2000) -> list[bytes]:
    """The answer as OpenAI chat.completion.chunk events (what LDR's ChatOpenAI parses): role, content pieces, one
    chunk per tool call (id + name, then its arguments), the finish chunk - with usage, as Strata sends it, unless
    the client asked for stream_options.include_usage (then a usage-only chunk) - and [DONE]."""
    cid = cid or f"chatcmpl-{os.urandom(12).hex()}"
    created = created or int(time.time())

    def ev(delta: dict, finish_reason=None, extra=None, choices=True) -> bytes:
        obj = {"id": cid, "object": "chat.completion.chunk", "created": created, "model": model,
               "choices": [{"index": 0, "delta": delta, "logprobs": None, "finish_reason": finish_reason}]
               if choices else []}
        if extra:
            obj.update(extra)
        return b"data: " + json.dumps(obj, ensure_ascii=False).encode() + b"\n\n"
    out = [ev({"role": "assistant", "content": ""})]
    for i in range(0, len(text), piece):
        out.append(ev({"content": text[i:i + piece]}))
    for k, c in enumerate(calls):
        out.append(ev({"tool_calls": [{"index": k, "id": c["id"], "type": "function",
                                       "function": {"name": c["function"]["name"], "arguments": ""}}]}))
        out.append(ev({"tool_calls": [{"index": k, "function": {"arguments": c["function"]["arguments"]}}]}))
    if include_usage:
        out.append(ev({}, finish))
        out.append(ev({}, extra={"usage": usage}, choices=False))
    else:
        out.append(ev({}, finish, extra={"usage": usage}))
    out.append(b"data: [DONE]\n\n")
    return out


def json_answer(text: str, calls: list, finish: str, usage: dict, model: str, mid: str) -> dict:
    msg = {"role": "assistant", "content": text if (text or not calls) else None}
    if calls:
        msg["tool_calls"] = calls
    return {"id": f"chatcmpl-{mid}", "object": "chat.completion", "created": int(time.time()), "model": model,
            "choices": [{"index": 0, "message": msg, "logprobs": None, "finish_reason": finish}], "usage": usage}


# ======================================================================================================== errors
def error_reason(e, anthropic) -> tuple[str, int | None, str]:
    """(fallback reason, HTTP status, API error type) of an SDK exception - codes and types only."""
    etype = ""
    body = getattr(e, "body", None)
    if isinstance(body, dict):
        err = body.get("error") if isinstance(body.get("error"), dict) else body
        etype = str((err or {}).get("type") or "")
    etype = etype or str(getattr(e, "type", "") or "")
    if isinstance(e, anthropic.APITimeoutError):
        return "timeout", None, "timeout"
    if isinstance(e, anthropic.APIConnectionError):
        return "connection error", None, "connection"
    chain, x = [], e                                 # inside a stream the HTTP library's own errors arrive bare
    while x is not None and len(chain) < 6:
        chain.append(type(x).__name__)
        x = x.__cause__ or x.__context__
    if any("Timeout" in n for n in chain):
        return "timeout", None, "timeout"
    if any(n in ("ReadError", "WriteError", "RemoteProtocolError", "ConnectError", "NetworkError", "StreamError",
                 "ConnectionResetError", "BrokenPipeError", "LocalProtocolError") for n in chain):
        return "connection error", None, "connection"
    if isinstance(e, anthropic.APIStatusError):
        st = int(getattr(e, "status_code", 0) or 0)
        if st == 200 or not st:                                   # an error event inside the stream
            st = {"overloaded_error": 529, "rate_limit_error": 429, "api_error": 500,
                  "authentication_error": 401, "permission_error": 403, "billing_error": 402}.get(etype, 500)
        named = {401: "auth error (401)", 402: "billing error (402)", 403: "permission error (403)",
                 404: "model not found (404)", 400: "bad request (400)", 413: "request too large (413)",
                 429: "rate limit (429)", 529: "overloaded (529)"}
        return named.get(st, "server error (5xx)" if st >= 500 else f"API error ({st})"), st, etype or "?"
    return "proxy error", None, type(e).__name__


# ======================================================================================================== the route
@dataclass
class RunState:
    job_id: str
    model: str
    run_cap: float
    month_cap: float
    research_share: float
    question: str


@dataclass
class Decision:
    route: str              # "claude" | "local"
    site: str
    detail: str = ""
    reason: str | None = None   # why a Claude site goes local (sticky fallback)


@dataclass
class Outcome:
    done: bool
    reason: str | None = None
    gone: bool = False
    answer: tuple | None = None     # (text, {i: arguments}, {i: name}, finish) of an answered call


class _Stopped(Exception):
    pass


class PlusRoute:
    def __init__(self, config_path: str | None = None, control_file: str | None = None, log=None):
        self.removed_env = scrub_environment()
        self.config_path = config_path or str(pb.config_path())
        self.control_file = control_file or ""
        self.log = log or (lambda msg: print(f"strata-proxy plus: {scrub(msg)}", file=sys.stderr, flush=True))
        self.lock = threading.RLock()
        self.cfg: dict | None = None
        self.cfg_error: str | None = None
        self._state: RunState | None = None
        self._checked = 0.0
        self.job: str | None = None
        self.tr: Translator | None = None
        self.rates: pb.Rates | None = None
        self.ledger: pb.Ledger | None = None
        self.sticky = {"run": None, "lead": None}
        self.lead_tasks: set = set()
        self.lead_convs: set = set()
        self.sub_convs: set = set()
        self.lead_effort: str | None = None
        self.est_factor = 1.0
        self.claude_inflight = 0
        self._sdk = None
        self._sdk_error: str | None = None
        self._http = None
        self._load_config()

    # ---- settings / state
    def _load_config(self) -> None:
        try:
            self.cfg = pb.load_config(self.config_path)
            self.cfg_error = None
        except pb.ConfigError as e:
            self.cfg, self.cfg_error = None, str(e)

    def _control_ok(self, job_id: str) -> bool:
        if not self.control_file:
            return True
        try:
            c = json.loads(Path(self.control_file).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return False
        return c.get("job") == job_id and time.time() - float(c.get("updated") or 0) < 120

    def active(self) -> RunState | None:
        """The running deep research+ job, or None (then nothing here applies)."""
        with self.lock:
            now = time.time()
            if now - self._checked < 1.0:
                return self._state
            self._checked = now
            path = (self.cfg or {}).get("run_state_file") or str(pb.WS / "run" / "plus-run.json")
            st = pb.read_run_state(path)
            if st is None or not self._control_ok(st["job_id"]):
                self._state = None
                return None
            if st["job_id"] != self.job:
                self._start_run(st)
            self._state = RunState(st["job_id"], st.get("model") or (self.cfg or {}).get("model") or "",
                                   float(st.get("run_cap_usd") or 0), float(st.get("month_cap_usd") or 0),
                                   float(st.get("research_share") or 1.0), str(st.get("question") or ""))
            return self._state

    def _start_run(self, st: dict) -> None:
        self._load_config()
        self.job = st["job_id"]
        self.lead_tasks, self.lead_convs, self.sub_convs = set(), set(), set()
        self.lead_effort, self.est_factor = None, 1.0
        if self.cfg is None:
            self.tr = self.rates = self.ledger = None
            self.sticky = {"run": "SDK unavailable", "lead": None}
            self.log(f"deep research+ settings unusable: {self.cfg_error}")
            return
        self.ledger = pb.Ledger(self.cfg["ledger_dir"])
        model = st.get("model") or self.cfg["model"]
        self.tr = Translator(self.cfg, model, self.cfg["store_max_mb"])
        try:
            self.rates = pb.load_rates(self.cfg, model)
        except pb.ConfigError as e:
            self.rates = None
            self.log(str(e))
        saved = self.ledger.stats(self.job)
        self.sticky = dict({"run": None, "lead": None}, **(saved.get("sticky") or {}))   # survives a proxy restart
        self.ledger.update_stats(self.job, lambda d: d.update(model=model))
        self.log(f"deep research+ run {self.job}: model {model}, run cap ${float(st.get('run_cap_usd') or 0):.2f}, "
                 f"month cap ${float(st.get('month_cap_usd') or 0):.2f}, sticky {self.sticky}")

    def sdk(self):
        """The anthropic module (this interpreter's, at least min_sdk), or None."""
        if self._sdk is not None or self._sdk_error:
            return self._sdk
        try:
            import anthropic
            have = tuple(int(x) for x in re.findall(r"\d+", anthropic.__version__)[:3])
            want = tuple(int(x) for x in re.findall(r"\d+", (self.cfg or {}).get("min_sdk") or "0")[:3])
            if have < want:
                raise ImportError(f"anthropic {anthropic.__version__} < {(self.cfg or {}).get('min_sdk')}")
            self._sdk = anthropic
            self._http = anthropic.DefaultHttpxClient(trust_env=False, follow_redirects=False)
        except Exception as e:  # noqa: BLE001
            self._sdk_error = f"{type(e).__name__}: {e}"[:200]
            self.log(f"Claude route unavailable: {self._sdk_error}")
        return self._sdk

    def status(self) -> dict:
        st = self.active()
        out = {"version": VERSION, "sdk": getattr(self.sdk(), "__version__", None), "sdk_error": self._sdk_error,
               "config": self.config_path, "config_error": self.cfg_error, "active_job": st.job_id if st else None,
               "claude_inflight": self.claude_inflight}
        if st and self.ledger is not None:
            out.update(model=st.model, sticky=dict(self.sticky), run_usd=self.ledger.run_summary(st.job_id)["usd"],
                       store=self.tr.store.stats() if self.tr else None)
        return out

    # ---- fallbacks
    def _count_fallback(self, site: str, reason: str) -> None:
        def f(d):
            d["fallbacks"][reason] = int(d["fallbacks"].get(reason, 0)) + 1
            d["fallback_sites"][site] = int(d["fallback_sites"].get(site, 0)) + 1
            d["sticky"] = dict(self.sticky)
        if self.ledger is not None and self.job:
            self.ledger.update_stats(self.job, f)

    def _fail(self, site: str, reason: str) -> Outcome:
        """A Claude call that did not answer: it goes to local Qwen; stickiness as Karl set it."""
        with self.lock:
            if reason in RUN_SCOPE and not self.sticky["run"]:
                self.sticky["run"] = reason
                self.log(f"run {self.job}: the rest of the run stays local ({reason})")
            if self._in_lead_group(site) and not self.sticky["lead"]:
                self.sticky["lead"] = reason
                self.log(f"run {self.job}: the lead agent stays local from now on ({reason})")
        self._count_fallback(site, reason)
        return Outcome(False, reason)

    def _in_lead_group(self, site: str) -> bool:
        return site in ((self.cfg or {}).get("lead_group") or ())

    def _sticky_reason(self, site: str) -> str | None:
        with self.lock:
            if self.sticky["run"]:
                return self.sticky["run"]
            if self._in_lead_group(site) and self.sticky["lead"]:
                return self.sticky["lead"]
        return None

    # ---- routing
    def decide(self, req: dict, cls: str) -> Decision | None:
        """None when no deep research+ job runs (the caller then does exactly what it did before); else the site
        and where it goes."""
        st = self.active()
        if st is None:
            return None
        with self.lock:
            site, detail = site_of(req, cls, self.lead_convs, self.sub_convs, self.lead_tasks, st.question)
            if site == "lead_turn":                    # learn the lead: its conversation (wrap-ups) and its task
                self.lead_convs.add(conv_id(req))
                task = _first(req, ("user",))
                if task:
                    self.lead_tasks.add(norm(task))
                if req.get("reasoning_effort"):
                    self.lead_effort = str(req["reasoning_effort"])
            elif site == "sub_turn":
                self.sub_convs.add(conv_id(req))
        if self.cfg is None or ((self.cfg.get("sites") or {}).get(site) or {}).get("to") != "claude":
            return Decision("local", site, detail)
        why = self._sticky_reason(site)
        if why is None and (self.sdk() is None or self.rates is None or self.tr is None):
            self._fail(site, "SDK unavailable")
            return Decision("local", site, detail, "SDK unavailable")
        if why is not None:
            self._count_fallback(site, why)
            return Decision("local", site, detail, why)
        return Decision("claude", site, detail)

    # ---- the call
    def serve(self, io, req: dict, rec: dict, dec: Decision) -> Outcome:
        """Answer one call on Claude. io: open_stream() / comment(text) -> bool / chunk(bytes) / end() /
        send_json(code, obj) / streamed / client_gone. Returns Outcome(done=True) when answered (or the client left),
        else a fallback reason (nothing has been answered; io may have opened the event stream)."""
        st = self._state
        why = self._sticky_reason(dec.site)
        if st is None or why:
            return self._fail(dec.site, why or "run ended")
        A = self.sdk()
        if A is None:
            return self._fail(dec.site, "SDK unavailable")
        cfg, tr, rates, led = self.cfg, self.tr, self.rates, self.ledger
        try:
            plan = tr.translate(req, dec.site, self.lead_effort)
        except TranslateError as e:
            rec["plus_error"] = f"translation: {e}"[:200]
            return self._fail(dec.site, "translation error")
        est = estimate_input(plan, cfg["estimate"], self.est_factor)
        cached = plan.cache_mode != "none"
        in_cost = est * pb.input_rate(rates, plan.ttl, cached) / 1e6
        out_price = rates.output / 1e6
        research_cap = st.run_cap * st.research_share if (self._in_lead_group(dec.site) and st.research_share < 1.0) else None
        info = {"site": dec.site, "detail": dec.detail, "model": st.model, "effort": plan.effort,
                "effort_source": plan.effort_source, "cache": plan.cache_mode, "ttl": plan.ttl if cached else None,
                "est_in_tokens": est, "asked_max_tokens": plan.max_tokens, "replayed": plan.replayed,
                "stripped": plan.stripped, "store_hits": plan.store_hits, "notes": plan.notes,
                "dropped_fields": plan.dropped}
        rec["claude"] = info
        if io.streamed:
            io.open_stream()               # headers now, keep-alive comments while Claude works (as for a held call)
        # ---- reserve the worst case (wait while only running calls hold the rest of a cap)
        t0, last_note = time.time(), 0.0
        while True:
            r = led.reserve(st.job_id, dec.site, st.model, in_cost, out_price, plan.max_tokens,
                            int(cfg["max_tokens"]["floor"]), st.run_cap, st.month_cap, research_cap)
            if "ok" in r:
                break
            if "refuse" in r or time.time() - t0 > float(cfg["inflight_wait_s"]):
                cap = (r.get("refuse") or r["wait"])["cap"]
                info["cap"] = r.get("refuse") or r["wait"]
                reason = {"run": "run cap", "month": "month cap", "research": "research share of run cap"}[cap]
                return self._fail(dec.site, reason)
            if io.streamed and time.time() - last_note >= float(cfg.get("keepalive_s") or 10):
                last_note = time.time()
                if not io.comment("deep research+: waiting for running Claude calls to settle"):
                    return Outcome(True, gone=True)
            time.sleep(0.5)
        rid, mt = r["ok"], r["max_tokens"]
        info.update(max_tokens=mt, reserved_usd=round(r["usd"], 6), lowered=r["lowered"])
        plan.params["max_tokens"] = mt
        try:
            key = read_key(cfg["key_file"])
        except KeyError as e:
            led.release(rid)
            rec["plus_error"] = str(e)
            return self._fail(dec.site, "no API key")
        with self.lock:
            self.claude_inflight += 1
        try:
            return self._call(A, key, io, req, plan, rec, info, dec, st, rid, r["usd"], est)
        finally:
            key = None
            with self.lock:
                self.claude_inflight -= 1

    def _client(self, A, key: str):
        cap = float(self.cfg["retry_wait_cap_s"])

        class _Capped(A.Anthropic):            # the SDK's retries, with retry-after waits capped
            def _calculate_retry_timeout(self, remaining_retries, options, response_headers=None):
                return min(cap, super()._calculate_retry_timeout(remaining_retries, options, response_headers))
        return _Capped(api_key=key, base_url=self.cfg["base_url"], http_client=self._http,
                       max_retries=int(self.cfg["retries"]), open_telemetry=False,
                       timeout=A.Timeout(float(self.cfg["read_timeout_s"]), connect=float(self.cfg["connect_timeout_s"])))

    def _call(self, A, key, io, req: dict, plan: Plan, rec: dict, info: dict, dec: Decision, st: RunState, rid: str,
              reserved: float, est: int) -> Outcome:
        cfg, led, rates = self.cfg, self.ledger, self.rates
        client = self._client(A, key)
        holder: dict = {"stream": None, "stop": None}
        done = threading.Event()

        def ticker():
            deadline = time.time() + float(cfg["call_deadline_s"])
            every = float(cfg.get("keepalive_s") or 10)
            nxt = time.time() + every
            while not done.wait(min(1.0, every)):
                why = None
                if time.time() >= deadline:
                    why = "timeout"
                elif io.streamed and time.time() >= nxt:
                    nxt = time.time() + every
                    if not io.comment("deep research+: Claude is working"):
                        why = "client gone"
                if why:
                    holder["stop"] = why
                    s = holder["stream"]
                    if s is not None:
                        try:
                            s.close()
                        except Exception:  # noqa: BLE001
                            pass
                    return
        tk = threading.Thread(target=ticker, daemon=True)
        tk.start()
        final, start_usage, fail, sent = None, None, None, False
        t_send = time.time()
        attempt = 0
        while True:
            try:
                sent = True
                with client.beta.messages.stream(**plan.params) as stream:
                    holder["stream"] = stream
                    if holder["stop"]:
                        raise _Stopped(holder["stop"])
                    for ev in stream:
                        if ev.type == "message_start":
                            start_usage = usage_numbers(ev.message.usage)
                            info["ttfb_s"] = round(time.time() - t_send, 3)
                        if holder["stop"]:
                            raise _Stopped(holder["stop"])
                    if holder["stop"]:
                        raise _Stopped(holder["stop"])
                    final = stream.get_final_message()
                break
            except _Stopped as e:
                fail = (str(e), None, str(e))
                break
            except Exception as e:  # noqa: BLE001 - every failure settles the reservation and falls back
                if holder["stop"]:
                    fail = (holder["stop"], None, holder["stop"])
                    break
                reason, status, etype = error_reason(e, A)
                msg = scrub(str(getattr(e, "message", "") or e)).replace(key, "[key]")
                # the binding beta refused, or a replayed thinking block rejected: once, without them
                if attempt == 0 and status == 400 and start_usage is None and (
                        re.search(r"block_binding|thinking-binding|anthropic-beta", msg) or
                        (plan.replayed and re.search(r"signature|thinking", msg, re.I))):
                    attempt += 1
                    if re.search(r"block_binding|thinking-binding|anthropic-beta", msg):
                        self.tr.binding = False
                        self.log("the API refused the thinking-binding beta: thinking blocks are no longer sent back")
                    info.setdefault("notes", []).append("retried_without_thinking_after_400")
                    keep_mt = plan.params["max_tokens"]
                    plan = self.tr.translate(req, dec.site, self.lead_effort, force_strip=True)
                    plan.params["max_tokens"] = keep_mt
                    continue
                fail = (reason, status, etype)
                info["error"] = {"status": status, "type": etype}
                break
        done.set()
        tk.join(timeout=5)                            # no keep-alive write may cross the answer's chunks
        # ---- money
        usage, cost, estimated = None, 0.0, False
        if final is not None:
            usage = usage_numbers(final.usage)
            cost = pb.price(usage, rates, plan.ttl)
        elif start_usage is not None:                 # cut off after it started: input known, output not
            usage = start_usage
            cost = pb.price({**start_usage, "output_tokens": 0}, rates, plan.ttl) + plan.params["max_tokens"] * rates.output / 1e6
            estimated = True
        elif sent and fail and fail[0] in ("timeout", "client gone", "proxy error"):
            cost, estimated = reserved, True          # it may have run: charged at the reserved worst case
        line = {"job": st.job_id, "site": dec.site, "cls": rec.get("cls"), "model": st.model,
                "event": "ok" if final is not None and final.stop_reason != "refusal" else
                ("refusal" if final is not None else ("client_gone" if fail and fail[0] == "client gone" else "error")),
                "status": 200 if final is not None else (fail[1] if fail else None),
                "error_type": None if final is not None else (fail[2] if fail else None),
                "stop_reason": getattr(final, "stop_reason", None), "usage": usage, "cost_usd": cost,
                "estimated": estimated, "reserved_usd": round(reserved, 6), "max_tokens": plan.params["max_tokens"],
                "ttl": plan.ttl if plan.cache_mode != "none" else None, "effort": plan.effort, "est_in_tokens": est,
                "duration_s": round(time.time() - t_send, 3), "request_id": getattr(final, "_request_id", None)}
        led.settle(rid, line)
        info.update(cost_usd=round(cost, 6), usage=usage, estimated=estimated)
        if final is not None and usage:
            prompt = usage["input_tokens"] + usage["cache_creation_input_tokens"] + usage["cache_read_input_tokens"]
            if prompt > est:                          # the estimate was low: later estimates of this run grow
                self.est_factor = max(self.est_factor, prompt / max(1, est) * 1.1)
                info["estimate_exceeded"] = True
                self.log(f"run {st.job_id}: input estimate {est} < real {prompt}; factor {self.est_factor:.2f}")
            it = getattr(final, "input_transformations", None) or []
            dropped = sum(1 for x in it if getattr(x, "type", None) == "thinking_dropped")
            if dropped:
                info["thinking_dropped_by_api"] = dropped
                led.update_stats(st.job_id, lambda d: d.update(thinking_dropped=int(d.get("thinking_dropped", 0)) + dropped))
        if fail and fail[0] == "client gone":
            rec.update(client_gone=True)
            return Outcome(True, gone=True)
        if final is None:
            return self._fail(dec.site, fail[0] if fail else "proxy error")
        if final.stop_reason == "refusal":
            sd = getattr(final, "stop_details", None)
            info["refusal_category"] = getattr(sd, "category", None)
            return self._fail(dec.site, "refusal")
        blocks = [b for b in (param_block(x) for x in final.content) if b is not None]
        text, calls, finish = openai_answer(blocks, final.stop_reason)
        if final.stop_reason in ("max_tokens", "model_context_window_exceeded") and (calls or not text.strip()):
            # no usable answer (thinking used it all, or a tool call cut off): local Qwen answers this call
            info["max_tokens_hit"] = True
            return self._fail(dec.site, "max_tokens without an answer")
        try:
            self.tr.remember(plan, blocks, usage["output_tokens"])
        except Exception as e:  # noqa: BLE001
            info.setdefault("notes", []).append(f"store_failed:{type(e).__name__}")
        ou = oa_usage(usage)
        rec.update(status=200, finish=finish, content_chars=len(text), reasoning_chars=0, n_tool_calls=len(calls),
                   usage=ou, stream_error=None, t_first_token=round(time.time(), 3), route="claude")
        answer = (text, {i: c["function"]["arguments"] for i, c in enumerate(calls)},
                  {i: c["function"]["name"] for i, c in enumerate(calls)}, finish)
        try:
            if io.streamed:
                io.open_stream()
                for c in sse_chunks(text, calls, finish, ou, st.model, plan.include_usage):
                    io.chunk(c)
                io.end()
            else:
                io.send_json(200, json_answer(text, calls, finish, ou, st.model, getattr(final, "id", "plus")))
        except OSError:
            rec["client_gone"] = True
        return Outcome(True, answer=answer)


def read_key(path: str) -> str:
    """The API key, read fresh for one call. Errors never carry the file's content."""
    try:
        with open(path, encoding="utf-8") as f:
            key = f.read().strip()
    except OSError as e:
        raise KeyError(f"key file cannot be read ({type(e).__name__})") from None
    if not key or any(c.isspace() for c in key):
        raise KeyError("key file does not hold one key")
    return key


def scrub_environment() -> list[str]:
    """Delete ANTHROPIC_* (key, auth token, base URL, custom headers, SDK logging, profiles) from this process."""
    names = sorted(k for k in os.environ if k.upper().startswith("ANTHROPIC"))
    for k in names:
        del os.environ[k]
    return names
