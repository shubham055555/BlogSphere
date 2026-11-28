output "network" {
  value = docker_network.blog.name
}

output "volume" {
  value = docker_volume.data.name
}
