#!/bin/bash
# sudo-old-owui.sh - Karl 2026-12-01: set the September Open WebUI install aside, with a backup of its data, before the
# v0.13.5 install (Claude has no sudo). Run it yourself, then sudo-install.sh:
#     sudo bash /home/USER/ai-speed-testing/strata-compare/configs/usability/open-webui/sudo-old-owui.sh
# Why: the old container is also named "open-webui". The first sudo-install.sh run (12-01 19:56) found it, left it as it
# was and started open-webui.service, which attached itself to the OLD container (v0.11.4 on 127.0.0.1:3000);
# v0.13.5 never started. sudo-install.sh now refuses any container of that name that is not the pinned one.
# In this order; it stops at the first error, and running it again is safe:
# 0. Refuses unless sudo-install.sh is the new one (its data on the volume open-webui-conduit): the old one would mount
#    the September volume into v0.13.5 once the name is free (review 12-01).
# 1. Shows the container named "open-webui": image, created, state, restart policy, published ports, the size of its
#    writable layer, its mounts (names only). If it is the pinned v0.13.5 container on its own volume, it changes
#    nothing.
# 2. Stops it: restart policy "no" first (no start at boot or after a Docker restart; the old policy is printed and
#    kept in the backup's README.txt), then open-webui.service (stop + disable; sudo-install.sh enables it again),
#    then the container.
# 3. Backs up everything it mounts, with the container stopped (so its SQLite database is consistent): one tar per
#    volume or folder in /var/backups/open-webui-old/<date-time>/ (root only: folder 700, files 600) with a .sha256;
#    each tar is checked twice (it lists every file and folder; tar --diff finds no difference). Refuses if the disk
#    would end under 100 GB free.
# 4. Only after every backup checked out: the name open-webui-old-<created date>. Its volumes stay exactly as they
#    are, and so does anything in its writable layer; nothing is deleted.
# Prints names, sizes and counts only: no file names from inside the data (tar's messages go to a root-only log), no
# settings, no env, no keys.
set -euo pipefail
[ "$(id -u)" = 0 ] || { echo "sudo-old-owui: run it with sudo"; exit 1; }
D=/home/USER/ai-speed-testing/strata-compare/configs/usability/open-webui
NAME=open-webui
VOL=open-webui-conduit
IMG=ghcr.io/open-webui/open-webui@sha256:e0dc5a8bf5c71cadf339d1e7b9408b357da75fb2854f82cad57a1609fadf2a22   # v0.13.5
BK=/var/backups/open-webui-old
FLOOR=$((100 * 1000 * 1000 * 1000))     # the disk floor: 100 GB free after the backup

# ---- 0. the new sudo-install.sh must be in place -------------------------------------------------------------------
grep -q -x "VOL=$VOL" "$D/sudo-install.sh" \
  || { echo "sudo-old-owui: $D/sudo-install.sh is still the old one (it would reuse the old volume) - install the new one first; nothing changed"; exit 1; }

if ! docker container inspect "$NAME" > /dev/null 2>&1; then
  echo "sudo-old-owui: no container is named $NAME - nothing to do"
  docker ps -a --filter name=open-webui-old --format '  kept: {{.Names}} ({{.Status}})'
  exit 0
fi
f() { docker container inspect -f "$1" "$NAME"; }
image=$(f '{{.Config.Image}}')
datavol=$(f '{{range .Mounts}}{{if eq .Destination "/app/backend/data"}}{{.Name}}{{end}}{{end}}')
if [ "$image" = "$IMG" ] && [ "$datavol" = "$VOL" ]; then
  echo "sudo-old-owui: $NAME is already the pinned v0.13.5 container on $VOL - nothing changed"
  exit 0
fi
if [ "$image" = "$IMG" ]; then
  echo "sudo-old-owui: $NAME runs the pinned v0.13.5 image but keeps its data on '$datavol', not $VOL - not the September"
  echo "  install; this script does not set it aside. Nothing changed; tell Claude what you see."
  exit 1
fi

# ---- 1. what it is -----------------------------------------------------------------------------------------------
created=$(f '{{.Created}}' | cut -c1-10)
# (re-review 12-01) the original restart policy is kept once per container in a root-only file (written in step 2), so
# a re-run after a partial failure (which already set "no") still reports and records the original one
PF=$BK/restart-policy.$(f '{{.Id}}' | cut -c1-12)
if [ -s "$PF" ]; then policy=$(cat "$PF"); else policy=$(f '{{.HostConfig.RestartPolicy.Name}}'); fi
echo "sudo-old-owui: the old container $NAME"
echo "  image    $image (image id $(f '{{.Image}}' | cut -c8-19))"
echo "  created  $created"
echo "  state    $(f '{{.State.Status}}'), restart policy ${policy:-none}, network $(f '{{.HostConfig.NetworkMode}}')"
echo "  ports    $(f '{{range $p, $b := .HostConfig.PortBindings}}{{range $b}}{{.HostIP}}:{{.HostPort}}->{{$p}} {{end}}{{end}}')"
rw=$(docker container inspect -s -f '{{.SizeRw}}' "$NAME" 2> /dev/null || true)
case $rw in ''|*[!0-9]*) rw="an unknown amount" ;; *) rw="$((rw / 1000000)) MB" ;; esac
echo "  layer    $rw written outside its mounts (not in the backup; stays inside the renamed container)"
mounts=$(f '{{range .Mounts}}{{.Type}}|{{.Name}}|{{.Source}}|{{.Destination}}{{println}}{{end}}')
nb=0
while IFS='|' read -r typ vname src dst; do
  [ -n "$typ" ] || continue
  case $typ in
    volume|bind) [ -d "$src" ] || { echo "sudo-old-owui: the $typ on $dst is not a folder - stopping here, nothing changed"; exit 1; }
                 nb=$((nb + 1)); echo "  mount    $typ ${vname:-$src} on $dst" ;;
    *)           echo "  mount    $typ on $dst (no files on disk; not backed up)" ;;
  esac
done <<< "$mounts"
[ "$nb" -gt 0 ] || { echo "sudo-old-owui: $NAME mounts no volume or folder - its data is inside the container; stopping here, nothing changed"; exit 1; }

# ---- 2. stop it --------------------------------------------------------------------------------------------------
install -d -m 700 -o root -g root "$BK"
[ -s "$PF" ] || ( umask 077; printf '%s\n' "${policy:-no}" > "$PF" )
docker update --restart no "$NAME" > /dev/null
# open-webui.service before the container: it has Restart=always and would start it again after a bare docker stop
systemctl stop open-webui.service 2> /dev/null || true
systemctl disable open-webui.service > /dev/null 2>&1 || true
docker stop -t 30 "$NAME" > /dev/null
[ "$(f '{{.State.Running}}')" = false ] || { echo "sudo-old-owui: $NAME is still running - stopping here"; exit 1; }
echo "sudo-old-owui: stopped; restart policy now no (it was ${policy:-none}; sudo docker update --restart ${policy:-no} $NAME puts it back)"
echo "  open-webui.service stopped and disabled until sudo-install.sh"
keep="$NAME stays stopped under its own name (restart policy no)"

# ---- 3. back up every volume / folder ----------------------------------------------------------------------------
total=0
while IFS='|' read -r typ vname src dst; do
  case $typ in volume|bind) total=$((total + $(du -sb "$src" 2> /dev/null | cut -f1))) ;; esac
done <<< "$mounts"
avail=$(df -B1 --output=avail "$BK" | tail -1 | tr -d ' ')
[ $((avail - total)) -ge "$FLOOR" ] || { echo "sudo-old-owui: the backup ($((total / 1000000)) MB) would leave under 100 GB free - stopping here; $keep"; exit 1; }
STAMP=$(date +%Y%m%d-%H%M%S)
OUT=$BK/$STAMP
install -d -m 700 -o root -g root "$OUT"
( umask 077
  { echo "Backup of the September Open WebUI container, made $STAMP by sudo-old-owui.sh (container stopped)."
    echo "container: $NAME, renamed open-webui-old-<created>; image $image; created $created; restart policy was ${policy:-none}"
    echo "restore one tar into an empty folder or volume:  sudo tar --numeric-owner --xattrs -xpf FILE.tar -C DEST"
    echo "check:  cd $OUT && sudo sha256sum -c FILE.tar.sha256"
  } > "$OUT/README.txt" )
while IFS='|' read -r typ vname src dst; do
  case $typ in volume|bind) ;; *) continue ;; esac
  base=${vname:-bind$(printf '%s' "$dst" | tr -c 'A-Za-z0-9._\n' '-')}
  tarf=$OUT/$base.tar
  log=$OUT/$base.tar.log
  ( umask 077; : > "$log"
    tar --numeric-owner --xattrs --warning=no-file-ignored -C "$src" -cf "$tarf" . 2>> "$log" ) \
    || { echo "sudo-old-owui: tar failed for $typ ${vname:-$src} (details in $log, root only) - $keep"; exit 1; }
  n=$(find "$src" -mindepth 1 ! -type s -printf . 2>> "$log" | wc -c)      # tar skips sockets
  t=$(tar -tf "$tarf" 2>> "$log" | wc -l)                                   # every entry + "./"
  if [ "$t" != $((n + 1)) ]; then
    echo "sudo-old-owui: $base.tar lists $t entries, the folder has $((n + 1)) - the backup is NOT good; $keep"
    exit 1
  fi
  # (re-review 12-01) an empty data volume means this is not the data we think it is; another empty mount is just noted
  if [ "$n" = 0 ] && [ "$dst" = /app/backend/data ]; then
    echo "sudo-old-owui: the data volume on /app/backend/data is empty - the backup is NOT good (nothing to keep?); $keep"
    exit 1
  fi
  tar --numeric-owner --xattrs -C "$src" -df "$tarf" >> "$log" 2>&1 \
    || { echo "sudo-old-owui: tar --diff finds differences for $base.tar (details in $log, root only) - the backup is NOT good; $keep"; exit 1; }
  ( umask 077; cd "$OUT" && sha256sum "$base.tar" > "$base.tar.sha256" )
  echo "$base.tar  $typ ${vname:-$src} on $dst  $n entries" >> "$OUT/README.txt"
  w=$(wc -l < "$log"); [ "$w" = 0 ] && w="" || w=" ($w tar message line(s) in $base.tar.log)"
  echo "sudo-old-owui: backed up $typ ${vname:-$src}: $(du -m "$tarf" | cut -f1) MB, $n files and folders, both checks passed$w"
done <<< "$mounts"
chmod 600 "$OUT"/*

# ---- 4. set it aside ---------------------------------------------------------------------------------------------
NEW=open-webui-old-$created
if docker container inspect "$NEW" > /dev/null 2>&1; then NEW=$NEW-$STAMP; fi
docker rename "$NAME" "$NEW"
echo "sudo-old-owui: the old container is now $NEW (stopped, no start at boot); its volumes are kept as they are"
echo "sudo-old-owui: backup in $OUT (root only); next: sudo bash $D/sudo-install.sh"
