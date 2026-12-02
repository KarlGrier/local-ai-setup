#!/bin/bash
# sudo-install.sh - Karl 2026-12-01: the root steps for Open WebUI (Claude has no sudo). Run it yourself:
#     sudo bash /home/USER/ai-speed-testing/strata-compare/configs/usability/open-webui/sudo-install.sh
# Running it again later (e.g. after `owui-net.py rule ...`) only loads the new rule (a reload: Open WebUI keeps
# running) and leaves the container as it is.
# 0. (12-01 20:30) Before changing anything: a container named open-webui must be the pinned one with its data on the
#    volume open-webui-conduit. The September install had that name, and the first run attached open-webui.service to
#    it; run sudo-old-owui.sh first (it backs that one up, stops it and renames it).
# 1. The firewall FIRST: /etc/nftables-open-webui.nft (a root copy of ~/.config/open-webui/open-webui.nft, read without
#    following links; the whole file must have owui-net.py's shape, then `nft -c`) + open-webui-firewall.service.
#    Port 8470 from this PC, and from the phone's VPN subnet only on the named interface to the named address (Karl
#    12-01: the wired interface); everyone else is logged ("owui-drop: ") and dropped. If the loaded table has no input
#    hook, Open WebUI is stopped.
# 2. Open WebUI v0.13.5 (the release of 2026-11-25, pinned by digest) as the container "open-webui", run by
#    open-webui.service, which is BOUND to the firewall unit (no firewall, no Open WebUI). Host network: it reaches the
#    loopback-only gateway 127.0.0.1:8461, SearXNG 8888 and the tool bridge 8465 directly, and Docker publishes no port
#    (so no Docker NAT rule bypasses the firewall). Port 8470. Data (chats, memories, settings, its signing key) in the
#    Docker volume "open-webui-conduit" (root-owned, outside the home folder; the September install keeps its own).
#    All capabilities dropped except the five file / user ones the image may need (no raw sockets on this PC's
#    interfaces), no-new-privileges, 3 GiB memory cap. Signup closed (the first account, made over loopback right
#    after the start, is the admin), no Ollama, no telemetry, no update check, no model downloads (OFFLINE_MODE).
# Versions (Karl 12-01): only versions the Conduit app supports (CONDUIT_MAX) are installed. VERSION must be at most
# CONDUIT_MAX unless it is the one exception Karl named (ABOVE_OK); this is checked before any change, and after the start
# the server must report VERSION itself, or Open WebUI is stopped again.
# Nothing else is changed. Prints states only, no secrets and nothing from the rule file. Undo: README.md, "Undo".
set -euo pipefail
[ "$(id -u)" = 0 ] || { echo "sudo-install: run it with sudo"; exit 1; }
D=/home/USER/ai-speed-testing/strata-compare/configs/usability/open-webui
NFT=/home/USER/.config/open-webui/open-webui.nft
OWNER=karl
IMG=ghcr.io/open-webui/open-webui@sha256:e0dc5a8bf5c71cadf339d1e7b9408b357da75fb2854f82cad57a1609fadf2a22   # v0.13.5
VERSION=0.13.5         # the version IMG is (the server must report it after the start)
CONDUIT_MAX=0.13.4     # the newest Open WebUI the Conduit app supports (Karl 12-01: upgrade only to versions Conduit supports)
ABOVE_OK=0.13.5        # Karl 12-01: 0.13.5 kept above CONDUIT_MAX for its security fixes (Conduit's warning dismissed);
                       # this one version only. Empty = no exception.
NAME=open-webui
VOL=open-webui-conduit
PORT=8470

# ---- 0. checks before any change ---------------------------------------------------------------------------------
/usr/bin/python3 -I -c '
import re, sys
v, mx, ok = sys.argv[1:4]
def t(x):
    if not re.fullmatch(r"\d+(\.\d+){1,3}", x):
        sys.exit("sudo-install: %r is not a version number - nothing changed" % x)
    return tuple(int(p) for p in x.split("."))
if t(v) > t(mx) and v != ok:
    sys.exit("sudo-install: Open WebUI %s is newer than %s, the newest the Conduit app supports - nothing changed" % (v, mx))
' "$VERSION" "$CONDUIT_MAX" "$ABOVE_OK"
if docker container inspect "$NAME" > /dev/null 2>&1; then
  have=$(docker container inspect -f '{{.Config.Image}}' "$NAME")
  vol=$(docker container inspect -f '{{range .Mounts}}{{if eq .Destination "/app/backend/data"}}{{.Name}}{{end}}{{end}}' "$NAME")
  if [ "$have" != "$IMG" ] || [ "$vol" != "$VOL" ]; then
    echo "sudo-install: the container $NAME is not the pinned v$VERSION one with its data on $VOL (image $have) - nothing changed"
    ufs=$(systemctl show -p UnitFileState --value open-webui.service); ufs=${ufs:-not installed}
    echo "sudo-install: open-webui.service is $ufs and $(systemctl show -p ActiveState --value open-webui.service);" \
         "run sudo-old-owui.sh first (backs that container up, stops it and renames it)"
    exit 1
  fi
  exists=1
else
  exists=0
  [ -z "$(ss -H -ltn "( sport = :$PORT )")" ] || { echo "sudo-install: something listens on port $PORT already - nothing changed"; exit 1; }
  users=$(docker ps -a --filter "volume=$VOL" --format '{{.Names}}' | paste -sd' ')
  [ -z "$users" ] || { echo "sudo-install: the volume $VOL is used by another container ($users) - nothing changed"; exit 1; }
  # (review 12-01) the image itself must be VERSION, read from its package.json by a throwaway cat (no network, no
  # capabilities, no volume) BEFORE Open WebUI ever starts on the volume: a wrong VERSION next to a new IMG would
  # otherwise only show after the app had migrated the database
  docker pull -q "$IMG" > /dev/null
  imgver=$(docker run --rm --network none --cap-drop ALL --security-opt no-new-privileges --entrypoint cat "$IMG" /app/package.json \
           | /usr/bin/python3 -I -c 'import json, sys; print(json.load(sys.stdin)["version"])' 2> /dev/null) || imgver=""
  [ "$imgver" = "$VERSION" ] || { echo "sudo-install: the image is version '${imgver:-unreadable}', not $VERSION - nothing changed (image pulled only)"; exit 1; }
fi

# ---- 1. firewall -------------------------------------------------------------------------------------------------
# (review 12-01) a root-owned copy: the rule file is opened without following a link and must be a regular file of
# karl's under 64 KiB (no other file can be read through it)
T=$(mktemp /run/owui-nft.XXXXXX); trap 'rm -f "$T"' EXIT
/usr/bin/python3 -I -c '
import os, pwd, stat, sys
src, dst, owner = sys.argv[1:4]
try:
    fd = os.open(src, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
except OSError as e:
    sys.exit("sudo-install: cannot open %s without following a link (%s) - not installed" % (src, e.strerror))
st = os.fstat(fd)
if not stat.S_ISREG(st.st_mode) or st.st_uid != pwd.getpwnam(owner).pw_uid or st.st_size > 65536:
    sys.exit("sudo-install: %s must be a regular file of %s under 64 KiB - not installed" % (src, owner))
data = b""
while True:
    b = os.read(fd, 65536)
    if not b:
        break
    data += b
with open(dst, "wb") as f:
    f.write(data)
' "$NFT" "$T" "$OWNER"
# (review 12-01) the WHOLE file must have owui-net.py's shape: its fixed lines in this order, with zero or more allow
# lines in their one place, plus comment lines; anything else (a missing hook line, a delete after the table, an extra
# rule) is refused. Nothing from the file is printed.
ADDR='([0-9]{1,3}\.){3}[0-9]{1,3}'
CIDR="$ADDR/[0-9]{1,2}"
IFRE='[A-Za-z0-9_.-]{1,15}'
ALLOW_RE=$'^\t\tiifname "'"$IFRE"'" ip saddr '"$CIDR"' ip daddr '"$ADDR"' tcp dport '$PORT' accept$'
fixed() {   # $1 = 1: with the ALLOW place
  printf '%s\n' 'table inet open_webui' 'delete table inet open_webui' 'table inet open_webui {' $'\tchain input {' \
    $'\t\ttype filter hook input priority filter; policy accept;' $'\t\tiifname "lo" accept'
  [ "$1" = 0 ] || echo ALLOW
  printf '%s\n' $'\t\ttcp dport '$PORT' ct state new limit rate 10/minute burst 20 packets log prefix "owui-drop: " level info' \
    $'\t\ttcp dport '$PORT' drop' $'\t}' '}'
}
shape=$(grep -v -E '^(#.*)?$' "$T" | sed -E "s#$ALLOW_RE#ALLOW#" | awk '!($0 == "ALLOW" && prev == "ALLOW") {print} {prev = $0}')
if [ "$shape" != "$(fixed 0)" ] && [ "$shape" != "$(fixed 1)" ]; then
  echo "sudo-install: $NFT does not have the shape owui-net.py writes (re-write it with owui-net.py rule) - not installed"
  exit 1
fi
allow=$(grep -E "$ALLOW_RE" "$T" || true)
nets=$(awk 'NF {print $5}' <<< "$allow" | paste -sd' ')
tos=$(awk 'NF {print $8}' <<< "$allow" | sort -u | paste -sd' ')
ifs=$(awk 'NF {gsub(/"/, "", $2); print $2}' <<< "$allow" | sort -u | paste -sd' ')
for i in $ifs; do
  { [ "$i" != lo ] && [ -e "/sys/class/net/$i/ifindex" ]; } || { echo "sudo-install: interface $i is not on this PC - not installed"; exit 1; }
done
# every allowed subnet: private or carrier-grade NAT (a VPN), at most /16 wide; every target address: a private address
# (owui-net.py's own rules, checked again)
/usr/bin/python3 -I -c '
import ipaddress, sys
cg = ipaddress.IPv4Network((100 << 24 | 64 << 16, 10))
for s in sys.argv[1].split():
    n = ipaddress.IPv4Network(s, strict=False)
    if n.prefixlen < 16 or not (n.is_private or n.subnet_of(cg)) or n.is_loopback or n.is_link_local:
        sys.exit("sudo-install: the allowed subnet %s is not a private / VPN subnet of /16 or narrower - not installed" % n)
for s in sys.argv[2].split():
    a = ipaddress.IPv4Address(s)
    if not a.is_private or a.is_loopback or a.is_link_local or a.is_unspecified or a.is_multicast:
        sys.exit("sudo-install: the target address %s is not a private address - not installed" % a)
' "$nets" "$tos"
addrs=$(ip -4 -o addr show)
for a in $tos; do
  grep -q -F " inet $a/" <<< "$addrs" || echo "sudo-install: note - $a is not on this PC right now; its allow line matches nothing until it is"
done
nft -c -f "$T"
install -m 644 -o root -g root "$T" /etc/nftables-open-webui.nft
install -m 644 -o root -g root "$D/open-webui-firewall.service" /etc/systemd/system/open-webui-firewall.service
install -m 644 -o root -g root "$D/open-webui.service" /etc/systemd/system/open-webui.service
systemctl daemon-reload
systemctl enable open-webui-firewall.service > /dev/null 2>&1
if systemctl is-active -q open-webui-firewall.service; then
  systemctl reload open-webui-firewall.service           # nft -f replaces the table in one step; Open WebUI keeps running
else
  systemctl start open-webui-firewall.service
fi
# (review 12-01) the loaded table must have its input hook and its drop line; otherwise Open WebUI is stopped
chain=$(nft list chain inet open_webui input 2> /dev/null || true)
if ! grep -q 'hook input' <<< "$chain" || ! grep -q "tcp dport $PORT drop" <<< "$chain"; then
  systemctl stop open-webui.service 2> /dev/null || true
  echo "sudo-install: the firewall table is not loaded as written - Open WebUI stopped, stopping here"
  exit 1
fi
echo "sudo-install: firewall on - port $PORT from this PC${nets:+ and from $nets on $ifs to $tos}; everyone else logged + dropped"

# ---- 2. Open WebUI -----------------------------------------------------------------------------------------------
if [ "$exists" = 1 ]; then
  echo "sudo-install: the container $NAME (v$VERSION on $VOL) exists already - left as it is"
else
  docker create --name "$NAME" --network host --restart no \
    --memory 3g --pids-limit 1024 --security-opt no-new-privileges \
    --cap-drop ALL --cap-add CHOWN --cap-add DAC_OVERRIDE --cap-add FOWNER --cap-add SETUID --cap-add SETGID \
    --log-opt max-size=10m --log-opt max-file=3 \
    -v "$VOL:/app/backend/data" \
    -e PORT=$PORT -e HOST=0.0.0.0 -e WEBUI_SECRET_KEY_FILE=/app/backend/data/.webui_secret_key \
    -e ENABLE_SIGNUP=False -e DEFAULT_USER_ROLE=pending \
    -e ENABLE_OLLAMA_API=False -e OPENAI_API_BASE_URL=http://127.0.0.1:8461/v1 \
    -e ANONYMIZED_TELEMETRY=False -e DO_NOT_TRACK=True -e SCARF_NO_ANALYTICS=True \
    -e ENABLE_VERSION_UPDATE_CHECK=False -e OFFLINE_MODE=True -e ENABLE_COMMUNITY_SHARING=False \
    "$IMG" > /dev/null
  echo "sudo-install: container $NAME created (v$VERSION, data on the new volume $VOL)"
fi
systemctl enable open-webui.service > /dev/null 2>&1
systemctl start open-webui.service
for i in $(seq 1 90); do
  if curl -sf -m 2 "http://127.0.0.1:$PORT/health" > /dev/null 2>&1; then
    # (12-01) the running server must be VERSION; up to 5 tries, and it is stopped only on a version that differs or
    # when no try could read one (review 12-01: one slow answer must not cut a chat in use)
    running=""
    for j in 1 2 3 4 5; do
      running=$(curl -sf -m 5 "http://127.0.0.1:$PORT/api/version" | /usr/bin/python3 -I -c 'import json, sys; print(json.load(sys.stdin)["version"])' 2> /dev/null) || running=""
      [ -z "$running" ] || break
      sleep 2
    done
    if [ "$running" != "$VERSION" ]; then
      systemctl stop open-webui.service
      if [ -n "$running" ]; then echo "sudo-install: the server reports version $running, not $VERSION - Open WebUI stopped again"
      else echo "sudo-install: could not read the server's version (5 tries) - Open WebUI stopped again"; fi
      exit 1
    fi
    echo "sudo-install: Open WebUI $running answers on port $PORT (after ~$((i * 2)) s); open-webui.service $(systemctl is-active open-webui.service)"
    echo "sudo-install: listening on $(ss -H -ltn "( sport = :$PORT )" | awk '{print $4}' | paste -sd' ')"
    exit 0
  fi
  sleep 2
done
echo "sudo-install: Open WebUI did not answer within 3 min - see: sudo docker logs --tail 40 $NAME"
exit 1
