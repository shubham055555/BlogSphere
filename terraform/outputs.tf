output "network_name" {
  description = "Created Docker network"
  value       = module.blog.network
}

output "volume_name" {
  description = "Created Docker volume"
  value       = module.blog.volume
}
