terraform {
  required_providers {
    docker = {
      source = "kreuzwerker/docker"
    }
  }
}

resource "docker_network" "blog" {
  name   = var.network_name
  driver = "bridge"
}

resource "docker_volume" "data" {
  name = var.volume_name

  lifecycle {
    prevent_destroy = true
  }
}
