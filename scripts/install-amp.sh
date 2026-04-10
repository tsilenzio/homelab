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

get_secret_or() {
    python3 -c "import json; print(json.load(open('$SECRETS')).get('$1', '$2'))"
}

AMP_USER=$(get_secret_or amp_admin_user admin)
AMP_USER_PASS=$(get_secret amp_admin_password)
AMP_SYS_PASS=$(get_secret amp_sys_password)
AMP_LETSENCRYPT_EMAIL=$(get_secret amp_letsencrypt_email)
AMP_EXT_HOSTNAME="${AMP_EXT_HOSTNAME:-gaming.tsilenz.io}"

ssh "root@$HOST" bash -s <<SSH_SCRIPT
set -e
if command -v ampinstmgr >/dev/null; then
    echo "ampinstmgr already installed, nothing to do"
    exit 0
fi
export LANG=en_US.UTF-8
export LC_ALL=en_US.UTF-8
export USE_ANSWERS=y
export ANSWER_AMPUSER='$AMP_USER'
export ANSWER_AMPPASS='$AMP_USER_PASS'
export ANSWER_SYSPASSWORD='$AMP_SYS_PASS'
export ANSWER_INSTALLJAVA=y
export ANSWER_INSTALLSRCDSLIBS=y
export ANSWER_INSTALLDOCKER=y
export ANSWER_HTTPS=y
export ANSWER_EMAIL='$AMP_LETSENCRYPT_EMAIL'
export EXT_HOSTNAME='$AMP_EXT_HOSTNAME'
bash <(wget -qO- https://cubecoders.com/getamp.sh)
SSH_SCRIPT
