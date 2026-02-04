import json
from pathlib import Path

SHARED_CONFIG_PATH = Path(__file__).parent.parent.parent / "shared-config.json"


def load_shared_config():
    if not SHARED_CONFIG_PATH.exists():
        raise FileNotFoundError(
            f"{SHARED_CONFIG_PATH} not found. "
            "Run `terraform apply` in terraform/infra/ first to generate it."
        )
    return json.loads(SHARED_CONFIG_PATH.read_text())
