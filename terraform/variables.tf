variable "docker_host" {
  description = "Docker daemon socket"
  type        = string
  default     = "unix:///var/run/docker.sock"
}

variable "network_name" {
  description = "BlogSphere infrastructure network"
  type        = string
  default     = "blogsphere-infra"
}

variable "volume_name" {
  description = "BlogSphere infrastructure storage"
  type        = string
  default     = "blogsphere-infra-data"
}
