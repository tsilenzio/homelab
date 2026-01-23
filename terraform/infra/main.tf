terraform {
  required_version = ">= 1.5"

  required_providers {
    proxmox = {
      source  = "bpg/proxmox"
      version = "~> 0.99"
    }

    zfs = {
      source  = "MathiasPius/zfs"
      version = "~> 0.6"
    }
  }
}

provider "proxmox" {
  endpoint  = "https://${var.proxmox_host}:8006"
  api_token = var.proxmox_api_token
  insecure  = true # self-signed cert

  ssh {
    agent    = true
    username = "root"
  }
}

provider "zfs" {
  host = var.proxmox_host
  user = "root"
}
