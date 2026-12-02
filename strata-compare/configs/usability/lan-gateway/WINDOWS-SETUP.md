# DS Harness on the Windows second PC, through the LAN gateway (Karl 2026-11-14)

The main PC's model stays on 127.0.0.1:8080. `lan-gateway.service` listens on the main PC's LAN address, port 8081,
lets only the second PC in, and only with the key. Addresses are not written here; `set-peer` puts them in the
private files under `~/.config/strata-lan/` (never exported).

## Once, on the main PC
1. On Windows, `ipconfig`: note the IPv4 address of the adapter on the home network.
2. On the main PC: `/usr/bin/python3 -I ~/ai-speed-testing/strata-compare/configs/usability/lan-gateway/lan-gateway.py set-peer <that IPv4>`.
   It writes `~/.config/strata-lan/lan-gateway.json`, `lan8081.nft` and `windows/cordis.patch.yml`, then restarts the
   gateway. It prints the address the gateway listens on (the main PC's address on the same subnet).
3. The firewall rule (sudo, in your own terminal; only port 8081 changes, nothing else):
   ```
   sudo nft -c -f ~/.config/strata-lan/lan8081.nft
   sudo install -m 644 ~/.config/strata-lan/lan8081.nft /etc/nftables-lan8081.nft
   sudo install -m 644 ~/ai-speed-testing/strata-compare/configs/usability/lan-gateway/lan8081-firewall.service /etc/systemd/system/
   sudo systemctl daemon-reload
   sudo systemctl enable --now lan8081-firewall.service
   sudo nft list table inet strata_lan8081
   ```
   Undo: `sudo systemctl disable --now lan8081-firewall.service`.
4. Fixed addresses: the router's DHCP reservation for the main PC's adapter (and for the Windows PC), so neither
   address changes. Nothing is opened or forwarded on the router.

## On Windows
1. Copy two files from the main PC yourself (USB stick or the like; not through a cloud or a chat):
   - `~/.config/strata-lan/lan-gateway.key` (the key), and
   - `~/.config/strata-lan/windows/cordis.patch.yml` (the DS Harness profile).
2. Put the profile at `%USERPROFILE%\.dsh\profiles\web\cordis.patch.yml` (the profile you start DS Harness with; the
   main PC uses `--profile web`). Rename an existing file to `.bak` first.
3. Start DS Harness. Settings > Models > "Strata Qwen (main PC)" > API key: paste the key file's contents, Apply. DS
   Harness keeps it in its own credential store (`STRATA_LAN_API_KEY`); the profile holds only that name. Then delete
   the copied key file from wherever it travelled.
4. The values the profile sets:
   | Setting | Value |
   |---|---|
   | Base URL | `http://<main PC address>:8081/v1` |
   | API | OpenAI-compatible chat completions (`openai-completions`) |
   | Model id | `strata-qwen3.8-flash-next-iq3s` (the served id; the server's model guard refuses only DeepSeek's id) |
   | Context window | 262,144 |
   | Max output | 131,072 |
   | Compaction | `compaction-basic` `headroomTokens: 8192` in each preset -> compacts at 122,880 tokens, like the main PC |
   | Reasoning | medium (the menu offers the others) |

## What to expect
- The model idle-stopped (45 min without requests): the first request waits about a minute while it loads.
- The model can't be used (Steam open on the main PC, a measurement gap, a DeepSeek session, Stop model, a held
  queue): DS Harness shows at once "The local model can't be used right now: <why>".
- While the second PC's session is active (a request running, or one within the last 15 min), no gap starts.
- Wrong key: 401. Any other address: 403 (and the firewall drops it before that).
