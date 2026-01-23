terraform {
  required_version = ">= 1.5"

  required_providers {
    adguard = {
      source  = "gmichels/adguard"
      version = "~> 1.6"
    }

    infisical = {
      source  = "Infisical/infisical"
      version = "~> 0.16"
    }
  }
}

provider "adguard" {
  host     = var.adguard.url
  username = var.adguard.username
  password = var.adguard_password
}

provider "infisical" {
  host_url      = var.infisical.url
  client_id     = var.infisical.client_id
  client_secret = var.infisical_client_secret
}
