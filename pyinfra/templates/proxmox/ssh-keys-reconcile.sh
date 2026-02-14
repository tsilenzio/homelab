#!/bin/bash
set -euo pipefail

REPO_FILE_DIGEST_PATH=/etc/ssh-keys-reconcile.expected-digest
SOURCE=/root/.ssh/authorized_keys
FORCE_OVERWRITE="${FORCE_OVERWRITE:-0}"

[ -f "$SOURCE" ] || { echo "no source authorized_keys" >&2; exit 1; }

if [ -f "$REPO_FILE_DIGEST_PATH" ]; then
    expected=$(cat "$REPO_FILE_DIGEST_PATH")
    actual=$(sha256sum "$SOURCE" | cut -d' ' -f1)
    if [ "$expected" != "$actual" ] && [ "$FORCE_OVERWRITE" != "1" ]; then
        echo "DRIFT: $SOURCE was modified outside the repo flow." >&2
        echo "Expected: $expected" >&2
        echo "Actual:   $actual" >&2
        echo "Copy the host file back to the repo, or re-run with FORCE_OVERWRITE=1." >&2
        exit 1
    fi
fi

pct list 2>/dev/null | awk 'NR>1 && $2=="running" {print $1}' | while read ctid; do
    pct exec "$ctid" -- mkdir -p /root/.ssh 2>/dev/null || continue
    pct push "$ctid" "$SOURCE" /root/.ssh/authorized_keys 2>&1 | sed "s/^/[$ctid] /"
    pct exec "$ctid" -- chmod 600 /root/.ssh/authorized_keys 2>/dev/null || true
done

sha256sum "$SOURCE" | cut -d' ' -f1 > "$REPO_FILE_DIGEST_PATH"
