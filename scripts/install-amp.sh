#!/bin/bash
set -euo pipefail

if [ $# -ne 1 ]; then
    echo "usage: $0 <container-ip>" >&2
    exit 1
fi

HOST="$1"
REPO_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SECRETS="$REPO_ROOT/pyinfra/secrets/homelab.json"

if [ ! -f "$SECRETS" ]; then
    echo "secrets file not found: $SECRETS" >&2
    echo "run the amp prep deploy first to generate it" >&2
    exit 1
fi

get_secret() {
    python3 -c "import json; print(json.load(open('$SECRETS'))['$1'])"
}

AMP_USER_PASS=$(get_secret amp_admin_password)
AMP_SYS_PASS=$(get_secret amp_sys_password)

ssh "root@$HOST" bash -s <<SSH_SCRIPT
set -e
if command -v ampinstmgr >/dev/null; then
    echo "ampinstmgr already installed, nothing to do"
    exit 0
fi
export LANG=en_US.UTF-8
export LC_ALL=en_US.UTF-8
export USE_ANSWERS=y
export ANSWER_AMPUSER=admin
export ANSWER_AMPPASS='$AMP_USER_PASS'
export ANSWER_SYSPASSWORD='$AMP_SYS_PASS'
export ANSWER_INSTALLJAVA=y
export ANSWER_INSTALLSRCDSLIBS=y
export ANSWER_INSTALLDOCKER=y
export ANSWER_HTTPS=n
curl -sSL https://cubecoders.com/getamp.sh | bash
SSH_SCRIPT
