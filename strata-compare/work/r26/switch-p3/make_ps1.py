#!/usr/bin/env python3
"""make_ps1.py - r26 switch prep (2026-11-23): writes work/r26/switch-p3/opencode-lan-check.ps1, the check Karl runs on his
Windows PC after the switch: ONE tool call in OpenCode's request shape through the LAN gateway (the main PC's LAN address,
port 8460 -> 127.0.0.1:8080). The request = OpenCode's recorded first request of the usability round
(logs/usability/turns/client-check-opencode-10171324/0001.req.json.gz: its system prompt, its 10 tools, stream with usage,
max_completion_tokens 32768, store false, reasoning medium, T 1 / top-p 0.95 / top-k 20 / min-p 0.05), as
work/r22/toolrecovery/toolrecovery_live.py's opencode shape builds it (today's date put in), with toolrecovery's must-call
prompt o-read ("Read README.md and tell me its first line.", want: read). The recorded working directory (a main-PC path)
is replaced by a neutral C:/work/repo; "Platform: linux" by win32, as OpenCode on Windows says.
The script reads the key from Karl's own copy on Windows (-KeyFile), else $env:STRATA_LAN_API_KEY, else a hidden prompt -
never from this PC, never printed - and prints only the HTTP status (on an error, the gateway's own message), the finish
reason, the call's name and the argument check (valid JSON, the required key "path" present).
  make_ps1.py [--check]      --check: only says whether the file on disk is what it would write"""
import gzip
import json
import re
import sys
from pathlib import Path

WS = Path("/home/USER/ai-speed-testing/strata-compare")
REQ = WS / "logs/usability/turns/client-check-opencode-10171324/0001.req.json.gz"
OUT = WS / "work/r26/switch-p3/opencode-lan-check.ps1"
PROMPT = "Read README.md and tell me its first line."      # toolrecovery_live.py o-read (want: read)


def body():
    b = json.loads(gzip.decompress(REQ.read_bytes()))
    sys_msgs = [m for m in b["messages"] if m["role"] in ("system", "developer")]
    for m in sys_msgs:
        c = m["content"]
        c = re.sub(r"Today's date: .*", "Today's date: @@TODAY@@", c)
        c = re.sub(r"/home/[^\s]+/client-check-opencode-10171324/repo", "C:/work/repo", c)
        c = c.replace("Platform: linux", "Platform: win32")
        assert "/home/" not in c and "karl" not in c.lower(), "a main-PC path left in the system prompt"
        m["content"] = c
    out = {"model": "strata-qwen3.8-flash-next-iq3s", "messages": sys_msgs + [{"role": "user", "content": PROMPT}],
           "tools": b["tools"]}
    for k in ("stream", "stream_options", "max_completion_tokens", "store", "reasoning_effort", "temperature", "top_p", "top_k", "min_p"):
        if k in b:
            out[k] = b[k]
    assert out["stream"] is True and any(t["function"]["name"] == "read" for t in out["tools"])
    return out


PS1 = r'''# opencode-lan-check.ps1 - for Karl's Windows PC, after the main PC's daily switched to P3 (r26, 2026-11-23; written by
# work/r26/switch-p3/make_ps1.py on the main PC). ONE tool call in OpenCode's request shape through the LAN gateway
# (http://<main PC>:8460/v1/chat/completions -> 127.0.0.1:8080): OpenCode's recorded request (its system prompt, its 10
# tools, streamed) with the prompt "Read README.md and tell me its first line." - the model must call "read" with valid
# JSON arguments holding "path". Nothing is read or written on this PC but the key you point to; nothing is run.
# The key: -KeyFile <your own copy of the LAN key>, else $env:STRATA_LAN_API_KEY, else you paste it at a hidden prompt.
# It is sent only in the request's Authorization header and never printed.
# Prints: the HTTP status (on an error, the gateway's message), the finish reason, the call's name, the argument check, and
# a last line "OPENCODE-SHAPE TOOL CALL THROUGH THE LAN GATEWAY: PASS" (or FAIL with the reason).
#   powershell -ExecutionPolicy Bypass -File .\opencode-lan-check.ps1 -MainPC <the main PC's LAN address> [-KeyFile <path>]
param(
  [Parameter(Mandatory = $true)][string]$MainPC,
  [string]$KeyFile = "",
  [int]$Port = 8460
)
$ErrorActionPreference = "Stop"
if ($KeyFile) { $key = (Get-Content -Raw -LiteralPath $KeyFile).Trim() }
elseif ($env:STRATA_LAN_API_KEY) { $key = $env:STRATA_LAN_API_KEY.Trim() }
else {
  $sec = Read-Host -AsSecureString "LAN key (paste it; it is not shown)"
  $key = [Runtime.InteropServices.Marshal]::PtrToStringBSTR([Runtime.InteropServices.Marshal]::SecureStringToBSTR($sec))
}
if ($key.Length -lt 32) { Write-Output "the key looks too short (under 32 characters) - nothing sent"; exit 2 }
$body = @'
@@BODY@@
'@
$today = (Get-Date).ToString("ddd MMM dd yyyy", [Globalization.CultureInfo]::InvariantCulture)
$body = $body.Replace("@@TODAY@@", $today)
$uri = "http://$($MainPC):$Port/v1/chat/completions"
try {
  $r = Invoke-WebRequest -UseBasicParsing -Method Post -Uri $uri -Headers @{ Authorization = "Bearer $key" } `
         -ContentType "application/json; charset=utf-8" -Body ([Text.Encoding]::UTF8.GetBytes($body)) -TimeoutSec 900
} catch {
  $code = $null; $msg = $_.Exception.Message
  if ($_.Exception.Response) {
    $code = [int]$_.Exception.Response.StatusCode
    try { $sr = New-Object IO.StreamReader($_.Exception.Response.GetResponseStream()); $msg = $sr.ReadToEnd() } catch { }
  }
  Write-Output ("HTTP " + $code + ": " + ($msg.Substring(0, [Math]::Min(300, $msg.Length))))
  Write-Output "OPENCODE-SHAPE TOOL CALL THROUGH THE LAN GATEWAY: FAIL (the request was not answered)"
  exit 1
}
Write-Output ("HTTP " + [int]$r.StatusCode)
$finish = $null; $names = @{}; $argsBy = @{}
foreach ($line in ($r.Content -split "`n")) {
  $l = $line.Trim()
  if (-not $l.StartsWith("data:")) { continue }
  $d = $l.Substring(5).Trim()
  if ($d -eq "[DONE]") { break }
  try { $ev = $d | ConvertFrom-Json } catch { continue }
  foreach ($ch in @($ev.choices)) {
    if ($null -eq $ch) { continue }
    if ($ch.finish_reason) { $finish = $ch.finish_reason }
    foreach ($tc in @($ch.delta.tool_calls)) {
      if ($null -eq $tc) { continue }
      $i = [int]$tc.index
      if ($tc.function.name) { $names[$i] = "" + $names[$i] + $tc.function.name }
      if ($tc.function.arguments) { $argsBy[$i] = "" + $argsBy[$i] + $tc.function.arguments }
    }
  }
}
Write-Output ("finish reason: " + $finish)
$name = $names[0]
Write-Output ("call: " + $(if ($name) { $name } else { "(none)" }) + $(if ($names.Count -gt 1) { " (+" + ($names.Count - 1) + " more)" } else { "" }))
$argOk = $false
if ($argsBy.ContainsKey(0)) {
  try { $a = $argsBy[0] | ConvertFrom-Json; $argOk = ($null -ne $a.path) } catch { $argOk = $false }
}
Write-Output ("arguments: " + $(if ($argOk) { 'valid JSON, the required key "path" present' } else { 'NOT valid JSON with "path"' }))
if ($finish -eq "tool_calls" -and $name -eq "read" -and $argOk) {
  Write-Output "OPENCODE-SHAPE TOOL CALL THROUGH THE LAN GATEWAY: PASS"; exit 0
}
Write-Output "OPENCODE-SHAPE TOOL CALL THROUGH THE LAN GATEWAY: FAIL (want finish tool_calls, the call read, valid arguments with path)"
exit 1
'''


def render():
    js = json.dumps(body(), indent=1, ensure_ascii=True)
    assert not any(l.lstrip().startswith("'@") for l in js.splitlines()), "a body line would end the here-string"
    return PS1.replace("@@BODY@@", js)


def main(argv):
    t = render()
    if "--check" in argv:
        same = OUT.exists() and OUT.read_text() == t
        print("opencode-lan-check.ps1: " + ("as written" if same else "differs / missing"))
        return 0 if same else 1
    OUT.write_text(t)
    import hashlib
    print(f"wrote {OUT} {hashlib.sha256(OUT.read_bytes()).hexdigest()[:12]} ({len(t):,} chars; tools {len(body()['tools'])})")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
