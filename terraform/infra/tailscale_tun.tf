# Tailscale needs /dev/net/tun in the container, which unprivileged LXCs
# don't get by default. Load the host module and grant the device.
resource "terraform_data" "tailscale_tun" {
  triggers_replace = ["tun"]

  provisioner "remote-exec" {
    inline = [
      "modprobe tun",
      "grep -q '^tun$' /etc/modules || echo tun >> /etc/modules",
      "conf=/etc/pve/lxc/${local.containers["tailscale"].ctid}.conf",
      "grep -q 'lxc.cgroup2.devices.allow: c 10:200' \"$conf\" || echo 'lxc.cgroup2.devices.allow: c 10:200 rwm' >> \"$conf\"",
      "grep -q 'lxc.mount.entry: /dev/net/tun' \"$conf\" || echo 'lxc.mount.entry: /dev/net/tun dev/net/tun none bind,create=file' >> \"$conf\"",
      "pct reboot ${local.containers["tailscale"].ctid}",
    ]

    connection {
      type = "ssh"
      host = var.proxmox_host
      user = "root"
    }
  }

  depends_on = [proxmox_virtual_environment_container.lxc]
}
