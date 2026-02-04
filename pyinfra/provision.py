#!/usr/bin/env python3
"""Orchestrates pyinfra deploys in tier dependency order.

Run directly: uv run python provision.py
Or import TIERS for use by the upgrade orchestration system.
"""

import subprocess
import sys
from pathlib import Path

PYINFRA_DIR = Path(__file__).parent
INVENTORY = PYINFRA_DIR / "inventories" / "homelab.py"

TIERS = [
    ("foundation", [
        ("infisical-db", "10.0.1.100"),
        ("infisical",    "10.0.1.101"),
    ]),
    ("core", [
        ("adguard",         "10.0.1.110"),
        ("tailscale",       "10.0.1.111"),
        ("victoriametrics", "10.0.1.112"),
        ("grafana",         "10.0.1.113"),
    ]),
    ("services", [
        ("caddy",          "10.0.1.120"),
        ("forgejo",        "10.0.1.121"),
        ("ntfy",           "10.0.1.122"),
        ("woodpecker",     "10.0.1.123"),
        ("github-runner",  "10.0.1.124"),
        ("forgejo-runner", "10.0.1.125"),
    ]),
    ("applications", [
        ("amp",     "10.0.1.130"),
        ("dokploy", "10.0.1.131"),
    ]),
]


def run_deploy(service_name, host_ip):
    deploy_file = PYINFRA_DIR / "deploys" / f"{service_name.replace('-', '_')}.py"
    if not deploy_file.exists():
        print(f"  skipping {service_name} (no deploy file yet)")
        return True

    cmd = [
        "uv", "run", "pyinfra",
        str(INVENTORY),
        str(deploy_file),
        "--limit", host_ip,
    ]
    result = subprocess.run(cmd, cwd=PYINFRA_DIR)
    return result.returncode == 0


def main():
    failed = []

    for tier_name, services in TIERS:
        print(f"\n{'=' * 40}")
        print(f"  {tier_name}")
        print(f"{'=' * 40}")

        for service_name, host_ip in services:
            print(f"\n  deploying {service_name} ({host_ip})...")
            if not run_deploy(service_name, host_ip):
                failed.append(service_name)
                print(f"  FAILED: {service_name}")
                print(f"  stopping tier {tier_name}, skipping remaining tiers")
                break
        else:
            continue
        break

    if failed:
        print(f"\nfailed services: {', '.join(failed)}")
        sys.exit(1)

    print("\nall services deployed successfully")


if __name__ == "__main__":
    main()
