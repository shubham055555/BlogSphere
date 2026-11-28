terraform {
  required_providers {
    docker = { source = "kreuzwerker/docker", version = "~> 3.0" }
  }
}
variable "docker_host" { default = "npipe:////./pipe/docker_engine" }
provider "docker" { host = var.docker_host }
module "blog" { source = "./modules/blog" }
output "network" { value = module.blog.network }
