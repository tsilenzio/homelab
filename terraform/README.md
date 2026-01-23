# Terraform

Split into two stages to handle the bootstrapping order. Infrastructure has to exist before services running on it can be configured.

## Stages

### `infra/`

Provisions everything on the Proxmox host: LXC containers, ZFS datasets, firewall rules, and bind mounts. Talks to the Proxmox API and SSH.

```sh
cd infra
cp terraform.tfvars.example terraform.tfvars  # fill in your API token
terraform init
terraform plan
terraform apply
```

### `services/`

Configures running services after they've been installed and gone through their initial setup. Only works after the relevant containers from `infra/` are up.

Currently manages Infisical only. AdGuard Home Terraform config will be added once Merlin firmware gets the DNS stability fix from the latest stock firmware (3.0.0.6.102_39260). Until then the AdGuard container exists but isn't activated on the router, and DNS rewrites are managed manually if needed.

```sh
cd services
cp terraform.tfvars.example terraform.tfvars  # fill in credentials
terraform init
terraform plan
terraform apply
```

## Workflow

1. Apply `infra/` to create containers, datasets, and firewall rules
2. SSH into each container and install its service (or run provisioning scripts from `scripts/`)
3. Complete initial setup for Infisical (web UI first-run, create admin account, generate machine identity)
4. Apply `services/` to configure Infisical project, environments, and machine identities
5. (Later) Once Merlin firmware is updated and AdGuard Home is activated, add AdGuard provider config and DNS rewrites to this stage
