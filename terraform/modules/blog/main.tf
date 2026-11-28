terraform {
  required_providers {
    docker = { source = "kreuzwerker/docker" }
  }
}
resource "docker_network" "blog" { name = "blogsphere-infra" }
resource "docker_volume" "data" { name = "blogsphere-infra-data" }
output "network" { value = docker_network.blog.name }
