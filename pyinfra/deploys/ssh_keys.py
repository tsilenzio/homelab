from pathlib import Path

from pyinfra.operations import files

LOCAL_PUBKEY = Path.home() / ".ssh" / "id_ed25519.pub"

files.put(
    name="Push authorized_keys",
    src=str(LOCAL_PUBKEY),
    dest="/root/.ssh/authorized_keys",
    mode="600",
    create_remote_dir=True,
)
