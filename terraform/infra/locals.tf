locals {
  subnets = {
    network = "10.0.0"
    homelab = "10.0.1"
    mask    = 16
  }
  bridges = {
    internal = "vmbr0"
    public   = "vmbr1"
  }
  router          = "${local.subnets.network}.1"
  dataset_base    = "rpool/data/lxc-state"
  host_mount_base = "/mnt/lxc-state"
  ccd_cores = {
    0 = "0-7,16-23"
    1 = "8-15,24-31"
  }
}
