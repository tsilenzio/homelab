# container module

Wraps `proxmox_virtual_environment_container` plus host-side cgroup config
and unprivileged-mount ownership into a single unit. Each homelab LXC
instantiates this module once.

## Inputs

| Name | Description |
|---|---|
| `name` | Short name, used as hostname and for error messages |
| `config` | Per-container config object (cores, memory, mounts, networks, ccd_pin, privileged, keyctl, tags) |
| `proxmox_node`, `proxmox_host` | Where to deploy, and the SSH target for host-side provisioners |
| `template` | OS template file ID |
| `container_datastore` | Proxmox datastore for the rootfs |
| `host_mount_base`, `dataset_base` | Bind-mount path and ZFS dataset parent |
| `bridges` | `internal` / `public` bridge names |
| `subnets`, `router`, `public` | Network config |
| `ccd_cores` | Map of CCD index to cpuset.cpus string, consumed when `config.ccd_pin` is set |

## Outputs

- `lxc`: the container resource itself. Use `module.containers["<name>"].lxc.vm_id` from callers.
