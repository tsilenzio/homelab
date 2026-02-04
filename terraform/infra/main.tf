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

    local = {
      source  = "hashicorp/local"
      version = "~> 2.5"
    }
  }
}

provider "proxmox" {
  endpoint = "https://${var.proxmox_host}:8006"
  username = "root@pam"
  password = var.proxmox_password
  insecure = true # self-signed cert

  ssh {
    agent    = true
    username = "root"
  }
}

provider "zfs" {
  host = var.proxmox_host
  user = "root"
}
