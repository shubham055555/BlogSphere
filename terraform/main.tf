terraform {
  required_providers {
    docker = {
      source  = "kreuzwerker/docker"
      version = "~> 3.0"
    }
  }
}

provider "docker" {
  host = var.docker_host
}

module "blog" {
  source       = "./modules/blog"
  network_name = var.network_name
  volume_name  = var.volume_name
}
