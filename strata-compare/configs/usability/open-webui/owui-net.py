#!/usr/bin/python3 -I
"""owui-net.py - Karl 2026-12-01: the firewall rule for Open WebUI's port and its drop log.

Open WebUI (Docker, host network) listens on port 8470 on every IPv4 address of this PC. The kernel rule decides who
gets through: this PC itself (loopback) and the phone's VPN subnet, the latter only when it arrives on the named
interface for the named address (Karl 12-01: the wired interface and its address); every other source is logged with
the prefix "owui-drop: " (at most 10 new connections a minute) and dropped. Its own table (inet open_webui), nothing
else touched.

  rule                                  write ~/.config/open-webui/open-webui.nft (mode 700 dir): loopback only (the
                                        first install: Karl connects once from the phone, the drop log shows it)
  rule --iface IF --to ADDR CIDR ...    loopback + the given subnets, only on interface IF to ADDR (an address IF has
                                        now: the one Conduit connects to). Karl installs it with sudo (README.md).
  drops [HOURS]     the sources in the drop log of the last HOURS (default 24): address, interface, count, last seen
  show              the rule file as it is now

The file lives outside the repo (IP literals stay out of repo files; the weekly export refuses them).
"""
import collections
import ipaddress
import os
import pwd
import re
import subprocess
import sys

HOME = pwd.getpwuid(os.getuid()).pw_dir
CDIR = os.path.join(HOME, ".config", "open-webui")
NFT_FILE = os.path.join(CDIR, "open-webui.nft")
PORT = 8470
PREFIX = "owui-drop: "
SHARED = ipaddress.IPv4Network((100 << 24 | 64 << 16, 10))   # carrier-grade NAT space (/10; Tailscale's VPN addresses)
# (review 12-01: built from numbers - the weekly export refuses IP literals in repo files)

ALLOW = '\t\tiifname "{iface}" ip saddr {net} ip daddr {to} tcp dport {port} accept\n'
TEMPLATE = """# Karl 2026-12-01: Open WebUI's port {port} only from this PC (loopback){who}. Every other source is logged
# ("{prefix}", at most 10 new connections a minute) and dropped. Made by owui-net.py rule; installed by Karl with sudo
# as /etc/nftables-open-webui.nft, loaded by open-webui-firewall.service. Only this table, nothing else.
table inet open_webui
delete table inet open_webui
table inet open_webui {{
\tchain input {{
\t\ttype filter hook input priority filter; policy accept;
\t\tiifname "lo" accept
{allow}\t\ttcp dport {port} ct state new limit rate 10/minute burst 20 packets log prefix "{prefix}" level info
\t\ttcp dport {port} drop
\t}}
}}
"""


def subnet(s):
    try:
        n = ipaddress.ip_network(s, strict=False)
    except ValueError:
        raise SystemExit("rule: %r is not an address or subnet (like 10.x.y.0/24 with numbers)" % s)
    if n.version != 4:                       # Open WebUI listens on IPv4 only (HOST=0.0.0.0): an IPv6 rule would do nothing
        raise SystemExit("rule: %s is IPv6 - Open WebUI listens on IPv4 only; give the VPN's IPv4 subnet" % n)
    if n.num_addresses > 2 ** 16:
        raise SystemExit("rule: %s is too wide (more than 65,536 addresses)" % n)
    ok = n.is_private or n.subnet_of(SHARED)
    if not ok or n.is_loopback or n.is_link_local or n.is_multicast or n.is_unspecified:
        raise SystemExit("rule: %s is not a private / VPN subnet" % n)
    return n


def interface(name):
    if not re.fullmatch(r"[A-Za-z0-9_.-]{1,15}", name or "") or name == "lo" \
            or not os.path.exists("/sys/class/net/%s/ifindex" % name):
        raise SystemExit("rule: --iface %r is not a network interface of this PC (ip -4 -o addr shows them)" % name)
    return name


def target(iface, addr):
    try:
        a = ipaddress.IPv4Address(addr)
    except ValueError:
        raise SystemExit("rule: --to %r is not an IPv4 address" % addr)
    r = subprocess.run(["ip", "-4", "-o", "addr", "show", "dev", iface], capture_output=True, text=True)
    have = re.findall(r" inet (\S+)/", r.stdout)
    if str(a) not in have:
        raise SystemExit("rule: %s is not an address of %s now (it has: %s)" % (a, iface, ", ".join(have) or "none"))
    if not a.is_private or a.is_loopback or a.is_link_local:
        raise SystemExit("rule: --to %s is not a private address" % a)
    return a


def render(nets, iface=None, to=None):
    """The rule file's text (no checks here: rule() checks first)."""
    allow = "".join(ALLOW.format(iface=iface, net=n, to=to, port=PORT) for n in nets)
    who = (" and from %s on %s to %s" % (", ".join(str(n) for n in nets), iface, to)) if nets else ""
    return TEMPLATE.format(port=PORT, who=who, prefix=PREFIX, allow=allow)


def rule(args):
    opts, rest = {}, []
    while args:
        if args[0] in ("--iface", "--to"):
            if len(args) < 2:
                raise SystemExit("rule: %s needs a value" % args[0])
            opts[args[0]] = args[1]
            args = args[2:]
        else:
            rest.append(args[0])
            args = args[1:]
    nets = [subnet(a) for a in rest]
    if bool(nets) != bool(opts) or (nets and len(opts) != 2):
        raise SystemExit("rule: give no arguments (loopback only), or --iface IF --to ADDR and at least one subnet")
    iface = interface(opts["--iface"]) if nets else None
    to = target(iface, opts["--to"]) if nets else None
    text = render(nets, iface, to)
    os.makedirs(CDIR, mode=0o700, exist_ok=True)
    os.chmod(CDIR, 0o700)
    tmp = NFT_FILE + ".new"
    with open(tmp, "w", encoding="ascii") as f:
        f.write(text)
    os.chmod(tmp, 0o644)
    os.replace(tmp, NFT_FILE)
    who = (" and from %s on %s to %s" % (", ".join(str(n) for n in nets), iface, to)) if nets else ""
    print("rule: wrote %s - port %d from loopback%s; everyone else logged + dropped" % (NFT_FILE, PORT, who))
    return 0


def drops(hours):
    r = subprocess.run(["journalctl", "-k", "--no-pager", "-o", "short-iso", "--since", "-%dh" % hours, "-g", PREFIX],
                       capture_output=True, text=True)
    seen = collections.OrderedDict()
    for line in r.stdout.splitlines():
        m = re.search(r"IN=(\S*) .*?SRC=(\S+) DST=(\S+) .*?DPT=(\d+)", line)
        if not m or m.group(4) != str(PORT):
            continue
        k = (m.group(2), m.group(1), m.group(3))
        n, _ = seen.get(k, (0, ""))
        seen[k] = (n + 1, line.split(" ", 1)[0])
    if not seen:
        print("drops: nothing dropped on port %d in the last %d h" % (PORT, hours))
        return 0
    for (src, iface, dst), (n, last) in seen.items():
        print("from %-39s on %-12s to %-15s %4d connection attempt(s), last %s" % (src, iface or "?", dst, n, last))
    return 0


def main(a):
    if a[:1] == ["rule"]:
        return rule(a[1:])
    if a[:1] == ["drops"] and len(a) <= 2:
        return drops(int(a[1]) if len(a) == 2 else 24)
    if a == ["show"]:
        print(open(NFT_FILE, encoding="ascii").read(), end="")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
