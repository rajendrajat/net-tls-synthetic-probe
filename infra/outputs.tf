output "instance_id" {
  description = "EC2 Instance ID"
  value       = aws_instance.probe_host.id
}

output "public_ip" {
  description = "Public IP address of the EC2 host"
  value       = aws_instance.probe_host.public_ip
}

output "ssh_command" {
  description = "SSH command from Windows PowerShell"
  value       = "ssh ubuntu@${aws_instance.probe_host.public_ip}"
}

output "grafana_url" {
  description = "Grafana dashboard URL"
  value       = "http://${aws_instance.probe_host.public_ip}:3000"
}

output "prometheus_url" {
  description = "Prometheus targets URL"
  value       = "http://${aws_instance.probe_host.public_ip}:9090/targets"
}

output "metrics_url" {
  description = "Probe exporter /metrics endpoint"
  value       = "http://${aws_instance.probe_host.public_ip}:8000/metrics"
}
