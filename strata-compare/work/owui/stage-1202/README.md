# Open WebUI for the iPhone app Conduit (Karl, 2026-12-01)

Open WebUI v0.13.5 (released 2026-11-25), pinned by digest, runs in Docker on this PC. It is the backend for Conduit.

**Versions (Karl 12-01):** only versions the Conduit app supports are installed. `sudo-install.sh` holds `VERSION`,
`CONDUIT_MAX` (the newest version Conduit supports; 0.13.4 on 12-01) and `ABOVE_OK`, one version Karl allowed above it.
It refuses a newer `VERSION` before changing anything, and stops Open WebUI if the running server doesn't report
`VERSION`. 0.13.5 is that one exception: its release notes announce security fixes whose advisories weren't published
yet, so Karl chose to stay on it and dismiss Conduit's warning. For an upgrade, change `IMG` (by digest), `VERSION` and,
when Conduit supports more, `CONDUIT_MAX`. The upgrade procedure itself isn't written yet: `sudo-old-owui.sh` still
treats the 0.13.5 container as the current one, so it needs a review before the first upgrade.

```
Conduit (phone, over the VPN) ──> :8470 Open WebUI (Docker, host network; login required)
                                     ├─> 127.0.0.1:8461 owui-gateway (lan-gateway.py serve-local) ──> 127.0.0.1:8080 Strata
                                     ├─> 127.0.0.1:8888 SearXNG (the chat instance; web search, per-chat toggle)
                                     └─> 127.0.0.1:8465 owui-mcp-bridge (Jan's MCP tools over Streamable HTTP)
```

- **Model, on demand.** The gateway starts an idle-stopped daily through strata-ensure.sh ("Open WebUI"). It refuses
  clearly during gaps, while Steam runs, during a DeepSeek session and after Stop model, the same as for the second PC.
- **Gaps.** Requests reach 8080, so chat-busy.py's /metrics check counts phone use like any local client.
- **Tools.** The bridge starts Jan's four tool servers exactly as Jan does (research, web, calc, code).
  research_quick returns its job ID at once here; Jan keeps its 25 s wait.
- **Firewall.** Only this PC and the phone's VPN subnet reach 8470, and the phone only through the wired interface to
  its address (Karl 12-01: the VPN reaches the wired network only). Everyone else is logged ("owui-drop: ") and
  dropped, including any try on the Wi-Fi address. The LAN gateway's own rule for 8460 is a separate table, unchanged.

## Files

| file | what |
|---|---|
| `sudo-install.sh` | Karl, with sudo: the firewall rule + unit, then the container (re-run = reload the rule); refuses a container named open-webui that is not the pinned one |
| `sudo-old-owui.sh` | Karl, with sudo, once: backs up the September install's data, then stops and renames its container |
| `open-webui-firewall.service` | system unit loading /etc/nftables-open-webui.nft (`reload` for a new rule) |
| `open-webui.service` | system unit running the container, bound to the firewall unit |
| `owui-net.py` | `rule [--iface IF --to ADDR CIDR...]` writes ~/.config/open-webui/open-webui.nft; `drops` reads the drop log |
| `owui-gateway.service`, `owui-mcp-bridge.service` | user units (enabled) |
| `mcp-http-bridge.py` | the tool bridge (`selftest`: offline) |
| `owui-admin.py` | admin API from this PC (`make-admin`, `get`, `post`); secrets never printed |

Outside the repo, in `~/.config/open-webui/` (mode 700):
- `admin.pw` (600; your password, not shown anywhere);
- `admin.email`;
- `gateway.key` (600);
- `open-webui.nft`.

Open WebUI's data (chats, memories, settings) is in the Docker volume `open-webui-conduit`. It is root-owned and
outside the home folder.

## Settings and results (12-01)

Applied through the admin API with Karl's API key (`work/owui/configure-lean.py`; `work/owui/set-connection.py` for
the connection key):
- the connection to the gateway, with its key;
- title, tag, follow-up and autocomplete generation off;
- web search on as a per-chat toggle, using SearXNG on 8888 (3 results);
- a fetched page (the built-in `fetch_url` tool, offered with web search) is cut at 25,000 characters, the same as
  Jan's `fetch_page` default (Karl 12-02; `work/owui/fetch-cap.py`; Jan's model may ask for up to 30,000, Open
  WebUI's tool has no such argument);
- a model override with the model's own id: picture input on, native tool calling, built-in tools off except memory
  and web search, no sampling values;
- memory on in Karl's user settings;
- the four MCP servers as tool servers, chosen per chat.

After a settings change through the API, refresh the model list (`GET /api/models?refresh=true`). Open WebUI keeps
models in memory, and the first "after" measurement still ran on the old entry. The apps refresh it when they start.

A plain "hi" (`work/owui/hi-cost.py`), in prompt tokens per request to Strata:

| | requests | prompt tokens |
|---|---|---|
| before (defaults) | 4: reply, follow-ups, title, tags | 5,848 + 361 + 305 + 229 = 6,743 |
| after, memory off | 1 | 11 |
| after, memory on (Karl's setting) | 2: the model searched memory once | 1,359 + 1,392 |

The 5.8K were the built-in tool descriptions. The memory tools cost about 1,350 tokens. "Hi" sent straight to Strata
is 11 tokens.

Tests (`work/owui/owui-tests.py`, test chats deleted afterwards):
- a chat: the answer, with the reasoning shown;
- a photo: a made-up red/blue picture, with its colours and sides right;
- LDR: `research_quick` gave the job id at once (the bridge logged 0.0 s), then `research_status` said "starting";
- memory: `add_memory` in one chat, `recall_memories` in a new one, answer right. The test memory is left for Karl.

## Parity with Jan (12-01)

`work/owui/PARITY-1201.md` holds the write-up.
- The calculator, code and LDR tools behave the same in Jan and in Open WebUI as Conduit sends: the same tool, the
  same arguments, the same results. One difference is by design: `research_quick` returns at once here, while Jan
  waits 25 s.
- On the first request, Open WebUI costs about 1,865 more prompt tokens than Jan: about 630 for its own formatting
  and about 1,230 for the memory tools and preload.
- Web search: the built-in one (SearXNG, Conduit's toggle) is kept. Jan's web server was taken out of Open WebUI's tool
  servers. In Open WebUI its tool names get a server prefix, and the model called the bare name three times.

## Context compaction and default tools (12-01)

**Compaction** (`work/owui/compaction.py`) is on, at 200,000 tokens.
- The cap is 262,144, Strata's own `max_context`: no per-model or per-chat trigger can go past the real context.
- 0.13.5 has no per-model context-length setting; the cap is its context figure.
- The size estimate starts from the token counts Strata reports with each reply (the model's `usage` capability asks
  for them on every request) and adds characters ÷ 4 for anything newer.
- It keeps the newest 40 % of messages, and Strata writes the summary.
- Test: a chat of about 2,190 tokens did not compact under the 200K trigger. Under a 1,500 trigger set on that test
  chat only, it compacted: a summary request of 2,290 tokens, then the answer from 828 tokens instead of 2,039, facts
  intact.
- The test needs the app's request shape. The `user_message` object carries the user message id, and without it
  compaction never runs.

**Defaults for new chats:** `meta.toolIds` holds deep research, calculator and code search, and `meta.defaultFeatureIds`
holds web search. A plain "hi" in a new chat went from 1,446 to 4,307 prompt tokens (`work/owui/defaults-cost.py`).
The web app pre-selects these on its side; Conduit has to read the same model settings.

## The September install

Karl's earlier Open WebUI (v0.11.4, on 127.0.0.1:3000) had the same container name, `open-webui`. `sudo-old-owui.sh`
sets it aside:
- it backs up the container's data, with the container stopped, to `/var/backups/open-webui-old/<date-time>/`
  (root only: one tar per volume, a `.sha256` and a `README.txt`);
- it renames the container to `open-webui-old-<created date>` with restart policy `no`, so it no longer starts at
  boot;
- its own volume stays exactly as it was. Nothing is deleted.

To look at the old chats: `sudo docker start open-webui-old-<date>`, open http://127.0.0.1:3000 on this PC, then
`sudo docker stop open-webui-old-<date>`. Removing the old container or its volume is a separate step, and only on
Karl's OK.

## Firewall

To allow the phone's VPN subnet once its address is known:

1. `python3 -I owui-net.py drops` shows the addresses it dropped, with the interface and target address.
2. `python3 -I owui-net.py rule --iface <wired interface> --to <its address> <VPN subnet>` writes the new rule. The
   interface must exist and have that address now.
3. Karl runs `sudo bash sudo-install.sh` again. It checks the file line by line and with `nft -c`, then reloads the
   rule in one step. Open WebUI keeps running, and the container is left as it is.

The firewall fails closed. `open-webui.service` runs the container and is bound to `open-webui-firewall.service`, so
if the rule can't load or the unit is stopped, Open WebUI stops too. One gap remains: a tool that flushes the whole
nft ruleset (`nft flush ruleset`, or nftables.service if it is ever enabled) would remove the table without systemd
noticing.

## Undo

```
systemctl --user disable --now owui-gateway.service owui-mcp-bridge.service
sudo systemctl disable --now open-webui.service open-webui-firewall.service
sudo docker rm open-webui               # the container; add `sudo docker volume rm open-webui-conduit` to delete chats + settings
sudo rm /etc/systemd/system/open-webui.service /etc/systemd/system/open-webui-firewall.service /etc/nftables-open-webui.nft
sudo systemctl daemon-reload
```

To undo the code changes, restore the backups next to each file: `lan-gateway.py.before-owui1201` and
`~/ai/deep-research/tools/research-mcp.py.before-owui1201`.
