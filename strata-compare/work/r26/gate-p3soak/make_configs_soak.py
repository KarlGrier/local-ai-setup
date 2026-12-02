#!/usr/bin/env python3
"""make_configs_soak.py - the arm of THE P3 SOAK (work/r26/gate-p3soak/gap-soak.sh), r26 2026-11-23 evening; NOT RUN on a gap.
  make OUTDIR --log PATH [--src FILE] [--no-sha]   OUTDIR/P3.json = P3's served file (configs/P028x.json.p3-1123, sha
                                                    70b7a1133538 = results/r26/port0217/r26-port0217-p3.json) with exactly
                                                    two changes: "log" = PATH (its own engine log in the private folder) and
                                                    env STRATA_DEBUG=1 (THE ONE NAMED DEVIATION, read by the server only: r24's
                                                    corpus replayer needs its raw-ids line). Nothing else is written; the
                                                    source is only read. --src / --no-sha: the mock only.
The gap checks the result with soak_rules.py cfgcheck (the served file + those two only)."""
import hashlib
import json
import sys
from pathlib import Path

SRC = Path("/home/USER/ai-speed-testing/strata-compare/configs/P028x.json.p3-1123")
SHA = "70b7a1133538"


def main(argv):
    if argv[:1] != ["make"] or len(argv) < 4 or "--log" not in argv:
        print(__doc__)
        return 2
    out = Path(argv[1])
    log = argv[argv.index("--log") + 1]
    src = Path(argv[argv.index("--src") + 1]) if "--src" in argv else SRC
    if "--no-sha" not in argv and hashlib.sha256(src.read_bytes()).hexdigest()[:12] != SHA:
        print(f"CONFIGS FAILED: {src} is not P3 ({SHA})")
        return 1
    c = json.loads(src.read_text())
    c["log"] = log
    c["env"] = dict(c["env"], STRATA_DEBUG="1")
    out.mkdir(parents=True, exist_ok=True)
    (out / "P3.json").write_text(json.dumps(c, indent=2) + "\n")
    print(f"CONFIGS OK: {out}/P3.json = {src.name} + log {log} + STRATA_DEBUG=1 "
          f"({hashlib.sha256((out / 'P3.json').read_bytes()).hexdigest()[:12]})")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
