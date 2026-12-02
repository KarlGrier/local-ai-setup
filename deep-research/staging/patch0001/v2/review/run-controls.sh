#!/bin/bash
# review scratch: build fake installed trees under review/f and run the real staged state() (via controls-copy.sh) on them
set -uo pipefail
WS=/home/USER/ai/deep-research; V=$WS/staging/patch0001/v2; R=$V/review; SP=$WS/.venv/lib/python3.12/site-packages; A=$WS/src/whl; P=$WS/patches/ldr
L=local_deep_research
eval "$(sed -n '/^FILES=(/,/^state() {/p' $V/apply.sh | sed '$d' | grep -v '^#')"
F=/home/USER/ai/deep-research/staging/patch0001/v2/review/f
mkdir -p "$F"
mkf() { local d="$F/${1:?}"; [ -e "$d" ] && return 1; mkdir -p "$d/$L"
  for f in "${FILES[@]}" "${NEWFILES[@]}"; do mkdir -p "$d/$(dirname $f)"; cp -p "$SP/$f" "$d/$f"; done
  cp -a "$SP/$L/deep" "$d/$L/deep"; echo "$d"; }
mkf copy >/dev/null
d=$(mkf extra-json); echo '{}' > "${d:?}/$L/deep/engines/other.json"
d=$(mkf orig); cp "${d:?}/$L/deep/claims.py" "$d/$L/deep/claims.py.orig"
d=$(mkf strata-byte); sed -i '1s/{/ {/' "${d:?}/$L/deep/engines/strata.json"
d=$(mkf emptydir); mkdir "${d:?}/$L/deep/engines2"
d=$(mkf eng-pycache); mkdir "${d:?}/$L/deep/engines/__pycache__"; echo x > "$d/$L/deep/engines/__pycache__/x.pyc"
d=$(mkf symlink); ln -s claims.py "${d:?}/$L/deep/extra.py"
d=$(mkf no-backups); find "${d:?}/$L/deep" \( -name '*.before-*' -o -name '*.pyc' \) -delete; rmdir "$d/$L/deep/__pycache__"
d=$(mkf missing-claims); mv "${d:?}/$L/deep/claims.py" "$d/claims.py.moved"
d=$(mkf roundtrip)   # apply.sh revert's steps, then apply's patch command
for f in "${FILES[@]}"; do cp "$A/$f" "${d:?}/$f"; done; for f in "${NEWFILES[@]}"; do rm -f "${d:?}/$f"; done
find "${d:?}/$L/deep" -delete; cp -a "$d" "$F/reverted"
run() { printf '%-36s %s\n' "$1" "$(bash $R/controls-copy.sh "$2" "$3" ${4:-} 2>&1 | tr '\n' ' ')"; }
run "real SP, v2 apply + v2 0001" $V/apply.sh $V/0001-deep-package.patch
run "real SP, v2 apply + installed 0001" $V/apply.sh $P/0001-deep-package.patch
run "real SP, installed apply + v2 0001" $P/apply.sh $V/0001-deep-package.patch
for c in copy extra-json orig strata-byte emptydir eng-pycache symlink no-backups missing-claims reverted; do run "fake $c" $V/apply.sh $V/0001-deep-package.patch $F/$c; done
run "fake reverted, installed apply.sh" $P/apply.sh $V/0001-deep-package.patch $F/reverted
for p in $V/0001-deep-package.patch $P/000[2-7]-*.patch; do patch -d "$d" -p1 -s -f < $p || echo "FAIL $p"; done
run "reverted + applied (apply's cmd)" $V/apply.sh $V/0001-deep-package.patch "$d"
cmp "$d/$L/deep/engines/strata.json" "$SP/$L/deep/engines/strata.json" && echo "round-trip strata.json == installed"
for c in c-checks-line c-claims-post0007-v1 c-drop-tried c-strata-char; do run "$c" $V/apply.sh $V/$c.patch; done
echo "temp dirs left in review/tmp: $(ls $R/tmp | wc -l)"
