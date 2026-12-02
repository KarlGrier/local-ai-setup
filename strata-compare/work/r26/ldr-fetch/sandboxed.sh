#!/bin/bash
# sandboxed.sh CMD... - runs CMD with LDR's whole workspace /home/USER/ai/deep-research (its logs, its data dir, its venv) bound
# READ-ONLY (bwrap, user space; the network, the rest of the file system and the process tree as usual). Karl 11-30: the fetch
# harness must never write into LDR's real logs again; refetch.py refuses to run when that folder is writable for it.
set -euo pipefail
exec bwrap --dev-bind / / --ro-bind /home/USER/ai/deep-research /home/USER/ai/deep-research -- "$@"
