#!/bin/bash
# Tests for sudo-old-owui.sh.new, sudo-install.sh.new, owui-net.py.new (12-01, after review), with stubbed docker /
# systemctl / nft / install / ip. Every address here is made up and built from numbers (no IP literals in repo files);
# the sandbox is sb/ (never exported). Run: bash work/r23/nogap-run.sh work/owui/test-1201b/sb-logs/run.log bash THIS
set -u
W=/home/USER/ai-speed-testing/strata-compare/work/owui/test-1201b
D=/home/USER/ai-speed-testing/strata-compare/configs/usability/open-webui
PIN=ghcr.io/open-webui/open-webui@sha256:e0dc5a8bf5c71cadf339d1e7b9408b357da75fb2854f82cad57a1609fadf2a22
ip4() { printf '%d.%d.%d.%d' "$@"; }
A=$(ip4 10 77 5 191); A2=$(ip4 10 77 6 12); NET=$(ip4 10 77 8 0)/24
PUBNET=$(ip4 8 8 8 0)/24; WIDE=$(ip4 10 0 0 0)/8; PUBA=$(ip4 8 8 8 8); LOOPA=$(ip4 127 0 0 1)
export T_ADDR=$A T_ADDR2=$A2
pass=0; fail=0
ok() { pass=$((pass + 1)); echo "PASS $1"; }
bad() { fail=$((fail + 1)); echo "FAIL $1"; }
S=$W/sb; rm -rf "$S"; mkdir -p "$S"

# ---- owui-net.py.new -------------------------------------------------------------------------------------------
PATH="$W/stubs:$PATH" /usr/bin/python3 -I -B - "$D/owui-net.py" "$S/net" "$A" "$A2" "$NET" "$PUBNET" "$WIDE" <<'PY'
import importlib.machinery, importlib.util, os, sys
sys.dont_write_bytecode = True
src, out, A, A2, NET, PUBNET, WIDE = sys.argv[1:8]
os.makedirs(out, exist_ok=True)
ld = importlib.machinery.SourceFileLoader("owuinet", src)
m = importlib.util.module_from_spec(importlib.util.spec_from_loader("owuinet", ld)); ld.exec_module(m)
m.CDIR = out; m.NFT_FILE = os.path.join(out, "open-webui.nft")
res = []
def expect_exit(name, args):
    try:
        m.rule(args)
    except SystemExit as e:
        res.append(("PASS" if e.code not in (0, None) else "FAIL", name + " refused")); return
    res.append(("FAIL", name + " was NOT refused"))
expect_exit("subnet without --iface/--to", [NET])
expect_exit("--iface without --to", ["--iface", "enp14s0", NET])
expect_exit("--iface/--to without subnet", ["--iface", "enp14s0", "--to", A])
expect_exit("unknown interface", ["--iface", "wlan9", "--to", A, NET])
expect_exit("lo as interface", ["--iface", "lo", "--to", A, NET])
expect_exit("'..' as interface", ["--iface", "..", "--to", A, NET])
expect_exit("address of the other interface", ["--iface", "enp14s0", "--to", A2, NET])
expect_exit("public subnet", ["--iface", "enp14s0", "--to", A, PUBNET])
expect_exit("too wide", ["--iface", "enp14s0", "--to", A, WIDE])
expect_exit("bad iface chars", ["--iface", 'enp14s0" accept', "--to", A, NET])
m.rule([]); lo = open(m.NFT_FILE).read()
real = open(os.path.expanduser("~/.config/open-webui/open-webui.nft")).read()
import ipaddress, re
al = re.findall(r'^\t\tiifname "(\S+)" ip saddr (\S+) ip daddr (\S+) tcp dport 8470 accept$', real, re.M)
if al:   # the installed file, rendered again from its own values (no addresses written in this test)
    again = m.render([ipaddress.ip_network(n) for _, n, _ in al], al[0][0], ipaddress.IPv4Address(al[0][2]))
else:
    again = lo
res.append(("PASS" if again == real else "FAIL", "the installed rule file is exactly what owui-net.py renders"))
res.append(("PASS" if "ip saddr" not in lo and 'iifname "lo" accept' in lo else "FAIL", "loopback-only render has no allow line"))
os.rename(m.NFT_FILE, os.path.join(out, "lo.nft"))
m.rule(["--iface", "enp14s0", "--to", A, NET])
t = open(m.NFT_FILE).read()
want = '\t\tiifname "enp14s0" ip saddr %s ip daddr %s tcp dport 8470 accept\n' % (NET, A)
res.append(("PASS" if want in t and sum(1 for x in t.splitlines() if x.endswith(" accept")) == 2 else "FAIL", "allow line written (iface + daddr)"))
os.rename(m.NFT_FILE, os.path.join(out, "good.nft"))
for r, n in res:
    print(r, "owui-net:", n)
sys.exit(1 if any(r == "FAIL" for r, _ in res) else 0)
PY
prc=$?; [ $prc = 0 ] && ok "owui-net block" || bad "owui-net block (rc $prc)"
[ -z "$(ls "$D/__pycache__" 2> /dev/null | grep -F 'owui-net.py.')" ] && ok "no .pyc written into the config folder" || bad "a .pyc was written into the config folder"

# ---- sudo-install.sh.new -----------------------------------------------------------------------------------------
mk_install() {   # test copy: no root check; temp copy + rule file inside the case folder; owner = this user
  sed -e '/^\[ "\$(id -u)" = 0 \]/d' -e "s#mktemp /run/owui-nft#mktemp \$T_ROOT/run/owui-nft#" \
      -e "s#^NFT=.*#NFT=\$T_NFT#" -e "s#^OWNER=karl#OWNER=\${T_OWNER:-$(id -un)}#" "$D/sudo-install.sh.new" > "$1"
  grep -q 'T_OWNER' "$1" || { echo "mk_install: OWNER substitution failed"; exit 2; }
}
run_install() {  # name nftfile env...
  local name=$1 nft=$2; shift 2
  local c=$S/inst-$name; mkdir -p "$c/run"; mk_install "$c/s.sh"
  env PATH="$W/stubs:/usr/bin:/bin" T_LOG="$c/log" T_ROOT="$c" T_NFT="$nft" "$@" bash "$c/s.sh" > "$c/out" 2>&1
  echo $? > "$c/rc"
}
nochange() {  # nothing installed, nothing created, the unit not enabled / started
  [ ! -e "$1/etc/nftables-open-webui.nft" ] && ! grep -q -E "docker create|systemctl (enable|start|reload|daemon-reload)|^nft -f" "$1/log"
}
G=$S/net/good.nft; L=$S/net/lo.nft
run_install A "$G" T_EXISTS=0 T_IMAGE=$PIN
c=$S/inst-A
if [ "$(cat $c/rc)" = 0 ] && grep -q -- "-v open-webui-conduit:/app/backend/data" $c/log && grep -q "systemctl start open-webui.service" $c/log \
   && cmp -s "$G" "$c/etc/nftables-open-webui.nft" && grep -q -F "from $NET on enp14s0 to $A" $c/out && grep -q "systemctl start open-webui-firewall" $c/log
then ok "install A: new container on its own volume, rule installed"; else bad "install A"; cat $c/out; fi
run_install A2 "$G" T_EXISTS=0 T_IMAGE=$PIN T_FWACTIVE=0
c=$S/inst-A2
if [ "$(cat $c/rc)" = 0 ] && grep -q "systemctl reload open-webui-firewall" $c/log && ! grep -q "systemctl start open-webui-firewall" $c/log
then ok "install A2: an active firewall is reloaded, not restarted"; else bad "install A2"; cat $c/out; fi
run_install B "$G" T_EXISTS=1 T_IMAGE=ghcr.io/open-webui/open-webui:main T_DATAVOL=open-webui
c=$S/inst-B
if [ "$(cat $c/rc)" = 1 ] && nochange $c && grep -q "run sudo-old-owui.sh first" $c/out && grep -q "open-webui.service is enabled and active" $c/out
then ok "install B: September container refused before any change, unit state shown"; else bad "install B"; cat $c/out; fi
run_install C "$G" T_EXISTS=1 T_IMAGE=$PIN T_DATAVOL=open-webui
c=$S/inst-C
if [ "$(cat $c/rc)" = 1 ] && nochange $c; then ok "install C: pinned image on the old volume refused before any change"; else bad "install C"; cat $c/out; fi
run_install D "$G" T_EXISTS=1 T_IMAGE=$PIN T_DATAVOL=open-webui-conduit
c=$S/inst-D
if [ "$(cat $c/rc)" = 0 ] && grep -q "left as it is" $c/out && grep -q "systemctl start open-webui.service" $c/log && ! grep -q "docker create" $c/log
then ok "install D: pinned container on its volume kept + started"; else bad "install D"; cat $c/out; fi
run_install E "$G" T_EXISTS=0 T_IMAGE=$PIN T_PSVOL="open-webui-old-2026-09-18"
c=$S/inst-E
if [ "$(cat $c/rc)" = 1 ] && nochange $c; then ok "install E: volume used by another container refused before any change"; else bad "install E"; cat $c/out; fi
run_install F "$L" T_EXISTS=0 T_IMAGE=$PIN
c=$S/inst-F
if [ "$(cat $c/rc)" = 0 ] && cmp -s "$L" "$c/etc/nftables-open-webui.nft" && grep -q "firewall on - port 8470 from this PC; everyone" $c/out
then ok "install F: loopback-only rule accepted"; else bad "install F"; cat $c/out; fi
run_install G "$G" T_EXISTS=0 T_IMAGE=$PIN T_CHAIN='table inet open_webui {\n\tchain input {\n\t\ttcp dport 8470 drop\n\t}\n}'
c=$S/inst-G
if [ "$(cat $c/rc)" = 1 ] && grep -q "systemctl stop open-webui.service" $c/log && ! grep -q "docker create" $c/log
then ok "install G (negative control): a loaded table without its hook stops Open WebUI"; else bad "install G"; cat $c/out; fi
ln -s "$G" "$S/net/link.nft"; run_install H "$S/net/link.nft" T_EXISTS=0 T_IMAGE=$PIN
c=$S/inst-H
if [ "$(cat $c/rc)" = 1 ] && nochange $c && grep -q "without following a link" $c/out; then ok "install H: a symlinked rule file is refused"; else bad "install H"; cat $c/out; fi
run_install I "$G" T_EXISTS=0 T_IMAGE=$PIN T_OWNER=root
c=$S/inst-I
if [ "$(cat $c/rc)" = 1 ] && nochange $c && grep -q "must be a regular file of root" $c/out; then ok "install I: a rule file of another owner is refused"; else bad "install I"; cat $c/out; fi
# rule negative controls: each must be refused before anything is installed, and print nothing from the file
neg() {  # name sed-expression
  local f=$S/net/neg-$1.nft; sed -e "$2" "$G" > "$f"
  cmp -s "$f" "$G" && { bad "neg $1: the sed changed nothing (test bug)"; return; }
  run_install "neg-$1" "$f" T_EXISTS=0 T_IMAGE=$PIN
  local c=$S/inst-neg-$1
  if [ "$(cat $c/rc)" != 0 ] && nochange $c && ! grep -q -F "ip saddr" $c/out; then ok "rule refused: $1"; else bad "rule NOT refused: $1"; cat $c/out; fi
}
neg no-iface 's/iifname "enp14s0" //'
neg old-form "s#^\t\tiifname.*\$#\t\ttcp dport 8470 ip saddr $NET accept#"
neg iface-missing 's/"enp14s0"/"wlan9"/'
neg iface-lo 's/iifname "enp14s0"/iifname "lo"/'
neg iface-dotdot 's/iifname "enp14s0"/iifname ".."/'
neg daddr-loopback "s#ip daddr $A#ip daddr $LOOPA#"
neg daddr-public "s#ip daddr $A#ip daddr $PUBA#"
neg saddr-public "s#ip saddr $NET#ip saddr $PUBNET#"
neg saddr-wide "s#ip saddr $NET#ip saddr $WIDE#"
neg two-drops 's/^\t\ttcp dport 8470 drop$/&\n\t\ttcp dport 8470 drop/'
neg plain-accept 's/^\t\ttcp dport 8470 drop$/\t\ttcp dport 8470 accept\n&/'
neg any-port 's/ tcp dport 8470 accept/ accept/'
neg no-hook '/type filter hook input/d'
neg delete-after '$a delete table inet open_webui'
neg allow-after-log 's/^\t\ttcp dport 8470 ct state/&/; /iifname "enp14s0"/{h;d}; /tcp dport 8470 drop/{x;G}'
neg indented-comment 's/^\t\tiifname "lo" accept$/&\n\t# hello/'
neg no-log '/log prefix/d'

# version check (Karl 12-01: only versions Conduit supports; 0.13.5 is his one exception)
run_v() {  # name sed-expression env...
  local name=$1 ex=$2; shift 2
  local c=$S/inst-$name; mkdir -p "$c/run"; mk_install "$c/s0.sh"; sed -e "$ex" "$c/s0.sh" > "$c/s.sh"
  env PATH="$W/stubs:/usr/bin:/bin" T_LOG="$c/log" T_ROOT="$c" T_NFT="$G" T_EXISTS=0 T_IMAGE=$PIN "$@" bash "$c/s.sh" > "$c/out" 2>&1
  echo $? > "$c/rc"
}
run_v V1 's/^x//'
c=$S/inst-V1
if [ "$(cat $c/rc)" = 0 ] && grep -q "Open WebUI 0.13.5 answers" $c/out; then ok "version V1: 0.13.5 as Karl's named exception passes and is confirmed live"; else bad "version V1"; cat $c/out; fi
run_v V2 's/^ABOVE_OK=0.13.5 /ABOVE_OK= /'
c=$S/inst-V2
if [ "$(cat $c/rc)" = 1 ] && nochange $c && grep -q "newer than 0.13.4, the newest the Conduit app supports" $c/out; then ok "version V2 (negative control): 0.13.5 without the exception is refused before any change"; else bad "version V2"; cat $c/out; fi
run_v V3 's/^VERSION=0.13.5 /VERSION=0.13.6 /'
c=$S/inst-V3
if [ "$(cat $c/rc)" = 1 ] && nochange $c; then ok "version V3: a newer version than the exception is refused before any change"; else bad "version V3"; cat $c/out; fi
run_v V4 's/^VERSION=0.13.5 /VERSION=0.13.4 /' T_APIVER=0.13.4 T_IMGVER=0.13.4
c=$S/inst-V4
if [ "$(cat $c/rc)" = 0 ] && grep -q "Open WebUI 0.13.4 answers" $c/out; then ok "version V4: a supported version passes"; else bad "version V4"; cat $c/out; fi
run_v V5 's/^x//' T_APIVER=0.13.4
c=$S/inst-V5
if [ "$(cat $c/rc)" = 1 ] && grep -q "reports version 0.13.4, not 0.13.5 - Open WebUI stopped again" $c/out && [ "$(grep -c 'systemctl stop open-webui.service' $c/log)" = 1 ]; then ok "version V5 (negative control): the live server not matching the pin stops Open WebUI"; else bad "version V5"; cat $c/out; fi
run_v V6 's/^x//' T_APIVER=
c=$S/inst-V6
if [ "$(cat $c/rc)" = 1 ] && grep -q "could not read the server's version (5 tries)" $c/out && [ "$(grep -c 'api/version' $c/log)" = 5 ] && grep -q 'systemctl stop open-webui.service' $c/log
then ok "version V6: no version answer in 5 tries stops Open WebUI"; else bad "version V6"; cat $c/out; fi
run_v V8 's/^x//' T_IMGVER=0.13.4
c=$S/inst-V8
if [ "$(cat $c/rc)" = 1 ] && nochange $c && grep -q "the image is version '0.13.4', not 0.13.5 - nothing changed" $c/out
then ok "version V8 (review, negative control): an image that is not VERSION is refused before anything starts"; else bad "version V8"; cat $c/out; fi
run_v V9 's/^x//' T_IMGVER=
c=$S/inst-V9
if [ "$(cat $c/rc)" = 1 ] && nochange $c && grep -q "the image is version 'unreadable'" $c/out; then ok "version V9: an unreadable image version is refused before anything starts"; else bad "version V9"; cat $c/out; fi
run_v V10 's/^x//' T_FAILFIRST=2 T_CNT=$S/inst-V10.cnt
c=$S/inst-V10
if [ "$(cat $c/rc)" = 0 ] && [ "$(grep -c 'api/version' $c/log)" = 3 ] && ! grep -q 'systemctl stop' $c/log; then ok "version V10 (review): two failed version reads, then a good one -> kept running"; else bad "version V10"; cat $c/out; fi

# ---- sudo-old-owui.sh.new ----------------------------------------------------------------------------------------
printf 'NAME=open-webui\nVOL=open-webui-conduit\n' > "$S/new-install.sh"; printf 'NAME=open-webui\n' > "$S/old-install.sh"
mk_old() {  # test copy: no root check, backups in the case folder, D = a folder whose sudo-install.sh is $2
  mkdir -p "$(dirname "$1")/d"; cp "$2" "$(dirname "$1")/d/sudo-install.sh"
  sed -e '/^\[ "\$(id -u)" = 0 \]/d' -e "s#^BK=.*#BK=\$T_ROOT/backups#" -e "s#^D=.*#D=$(dirname "$1")/d#" \
      -e 's#^FLOOR=\$((100 \* 1000 \* 1000 \* 1000))#FLOOR=${T_FLOOR:-$((100 * 1000 * 1000 * 1000))}#' "$D/sudo-old-owui.sh" > "$1"
  grep -q 'T_FLOOR' "$1" || { echo "mk_old: FLOOR substitution failed"; exit 2; }
}
mk_data() {  # a fake volume: files, a subfolder, a name with spaces, an empty folder, a socket
  mkdir -p "$1/sub/empty" && echo a > "$1/webui.db" && echo b > "$1/sub/b.txt" && echo c > "$1/sub/name with spaces"
  [ -e "$1/sock" ] || /usr/bin/python3 -I -B -c 'import socket, sys; socket.socket(socket.AF_UNIX).bind(sys.argv[1])' "$1/sock"
}
run_old() {  # name extra-path install-file env...
  local name=$1 xp=$2 inst=$3; shift 3
  local c=$S/old-$name; mkdir -p "$c"; mk_old "$c/s.sh" "$inst"; mk_data "$c/vol"; mkdir -p "$c/bindsrc"; echo x > "$c/bindsrc/f"
  env PATH="$xp$W/stubs:/usr/bin:/bin" T_LOG="$c/log" T_ROOT="$c" T_IMAGE=ghcr.io/open-webui/open-webui:main T_DATAVOL=open-webui \
      T_MOUNTS="volume|open-webui|$c/vol|/app/backend/data\n" "$@" bash "$c/s.sh" > "$c/out" 2>&1
  echo $? > "$c/rc"
}
untouched() { ! grep -q -E "docker (stop|update|rename)|systemctl" "$1/log" && [ ! -e "$1/backups" ]; }
NEWI=$S/new-install.sh; OLDI=$S/old-install.sh
run_old a "" "$NEWI"
c=$S/old-a; o=$(ls -d $c/backups/2* 2> /dev/null | head -1)
ln_() { grep -n -- "$1" $c/log | head -1 | cut -d: -f1; }
lupd=$(ln_ "docker update --restart no open-webui"); lstop=$(ln_ "systemctl stop open-webui.service"); ldst=$(ln_ "docker stop")
lren=$(ln_ "docker rename open-webui open-webui-old-2026-09-18")
if [ "$(cat $c/rc)" = 0 ] && [ -n "$o" ] && [ -f "$o/open-webui.tar" ] && ( cd "$o" && sha256sum -c --quiet open-webui.tar.sha256 ) \
   && [ "$(stat -c %a "$o")" = 700 ] && [ "$(stat -c %a "$o/open-webui.tar")" = 600 ] && [ "$(stat -c %a "$o/README.txt")" = 600 ] \
   && [ "$(stat -c %a "$o/open-webui.tar.log")" = 600 ] \
   && [ -n "$lupd" ] && [ -n "$lstop" ] && [ -n "$ldst" ] && [ -n "$lren" ] && [ "$lupd" -lt "$lstop" ] && [ "$lstop" -lt "$ldst" ] && [ "$ldst" -lt "$lren" ] \
   && grep -q "systemctl disable open-webui.service" $c/log && grep -q "restart policy was always" "$o/README.txt"
then ok "old a: restart no -> unit stop -> stop -> backup (2 checks, relative sha256, 700/600) -> rename"; else bad "old a"; cat $c/out; fi
if ! grep -q -E "sock|b\.txt|name with spaces|webui\.db" $c/out; then ok "old a: no file name from inside the data printed"; else bad "old a: a file name was printed"; cat $c/out; fi
mkdir -p $c/restore && /usr/bin/tar -xf "$o/open-webui.tar" -C $c/restore 2> /dev/null
if diff -r --no-dereference $c/vol $c/restore 2>&1 | grep -v -q -x "Only in $c/vol: sock"; then bad "old a: restore differs"; else ok "old a: restore equals the volume (except the socket)"; fi
run_old b "$W/badtar:" "$NEWI"
c=$S/old-b
if [ "$(cat $c/rc)" = 1 ] && grep -q "backup is NOT good" $c/out && ! grep -q "docker rename" $c/log
then ok "old b (negative control): a tar missing one file is caught, no rename"; else bad "old b: a bad backup was NOT caught"; cat $c/out; fi
run_old b2 "$W/badtar2:" "$NEWI"
c=$S/old-b2
if [ "$(cat $c/rc)" = 1 ] && grep -q "tar --diff finds differences" $c/out && ! grep -q "docker rename" $c/log && ! grep -q "b.txt" $c/out
then ok "old b2 (negative control): a tar --diff difference is caught, no rename, nothing printed from it"; else bad "old b2"; cat $c/out; fi
run_old c "" "$NEWI" T_IMAGE=$PIN T_DATAVOL=open-webui-conduit
c=$S/old-c
if [ "$(cat $c/rc)" = 0 ] && grep -q "already the pinned" $c/out && untouched $c; then ok "old c: pinned container on its volume left alone"; else bad "old c"; cat $c/out; fi
run_old c2 "" "$NEWI" T_IMAGE=$PIN T_DATAVOL=open-webui
c=$S/old-c2
if [ "$(cat $c/rc)" = 1 ] && untouched $c; then ok "old c2: pinned image on the old volume refused, nothing changed"; else bad "old c2"; cat $c/out; fi
run_old d "" "$NEWI" T_EXISTS=0
c=$S/old-d
if [ "$(cat $c/rc)" = 0 ] && untouched $c; then ok "old d: no container, nothing done"; else bad "old d"; cat $c/out; fi
run_old e "" "$NEWI" T_FLOOR=999999999999999999
c=$S/old-e
if [ "$(cat $c/rc)" = 1 ] && grep -q "under 100 GB" $c/out && ! grep -q "docker rename" $c/log && [ -z "$(ls -d $c/backups/2* 2> /dev/null)" ]
then ok "old e: disk floor refuses, no rename"; else bad "old e"; cat $c/out; fi
run_old f "" "$NEWI" T_RUNNING=true
c=$S/old-f
if [ "$(cat $c/rc)" = 1 ] && grep -q "still running" $c/out && ! grep -q "docker rename" $c/log; then ok "old f: still running -> stops, no backup"; else bad "old f"; cat $c/out; fi
run_old g "" "$NEWI" T_TAKEN=open-webui-old-2026-09-18
c=$S/old-g
if [ "$(cat $c/rc)" = 0 ] && grep -q -E "docker rename open-webui open-webui-old-2026-09-18-[0-9]{8}-[0-9]{6}" $c/log; then ok "old g: name taken -> date-time suffix"; else bad "old g"; cat $c/out; fi
run_old h "" "$NEWI" T_MOUNTS="tmpfs||/x|/run/x\n"
c=$S/old-h
if [ "$(cat $c/rc)" = 1 ] && grep -q "mounts no volume or folder" $c/out && untouched $c; then ok "old h: no volume -> nothing changed"; else bad "old h"; cat $c/out; fi
run_old i "" "$OLDI"
c=$S/old-i
if [ "$(cat $c/rc)" = 1 ] && grep -q "still the old one" $c/out && untouched $c && ! grep -q docker $c/log 2> /dev/null
then ok "old i (review M1): the old sudo-install.sh in place -> refused before anything"; else bad "old i"; cat $c/out; fi
c=$S/old-j; mkdir -p $c; run_old j "" "$NEWI" T_MOUNTS="volume|open-webui|$c/vol|/app/backend/data\nbind||$c/bindsrc|/app/extra\n"
o=$(ls -d $c/backups/2* 2> /dev/null | head -1)
if [ "$(cat $c/rc)" = 0 ] && [ -f "$o/open-webui.tar" ] && [ -f "$o/bind-app-extra.tar" ] && ( cd "$o" && sha256sum -c --quiet bind-app-extra.tar.sha256 )
then ok "old j: a volume + a bind mount -> two checked tars"; else bad "old j"; cat $c/out; fi
c=$S/old-k; mkdir -p $c/emptyvol; run_old k "" "$NEWI" T_MOUNTS="volume|open-webui|$c/emptyvol|/app/backend/data\n"
if [ "$(cat $c/rc)" = 1 ] && grep -q "NOT good" $c/out && ! grep -q "docker rename" $c/log; then ok "old k: an empty volume is refused, no rename"; else bad "old k"; cat $c/out; fi
run_old l "" "$NEWI" T_SIZERW="<no value>"
c=$S/old-l
if [ "$(cat $c/rc)" = 0 ] && grep -q "an unknown amount written" $c/out; then ok "old l: an unknown layer size does not stop it"; else bad "old l"; cat $c/out; fi
c=$S/old-m; mkdir -p $c/emptybind; run_old m "" "$NEWI" T_MOUNTS="volume|open-webui|$c/vol|/app/backend/data\nbind||$c/emptybind|/app/unused\n"
if [ "$(cat $c/rc)" = 0 ] && grep -q "docker rename" $c/log; then ok "old m (re-review): an empty extra mount does not block the set-aside"; else bad "old m"; cat $c/out; fi
run_old n "" "$NEWI" T_FLOOR=999999999999999999
c=$S/old-n
first=$(cat $c/rc); mv $c/log $c/log1; mv $c/out $c/out1
env PATH="$W/stubs:/usr/bin:/bin" T_LOG="$c/log" T_ROOT="$c" T_IMAGE=ghcr.io/open-webui/open-webui:main T_DATAVOL=open-webui T_POLICY=no \
    T_MOUNTS="volume|open-webui|$c/vol|/app/backend/data\n" bash "$c/s.sh" > "$c/out" 2>&1; echo $? > $c/rc
o=$(ls -d $c/backups/2* 2> /dev/null | head -1)
if [ "$first" = 1 ] && [ "$(cat $c/rc)" = 0 ] && grep -q "restart policy was always" "$o/README.txt" && grep -q "it was always" $c/out \
   && [ "$(stat -c %a $c/backups/restart-policy.0123456789ab)" = 600 ]
then ok "old n (re-review): a re-run after a partial failure keeps the original restart policy"; else bad "old n"; cat $c/out1 $c/out; fi
echo "=== $pass passed, $fail failed"
[ $fail = 0 ]
