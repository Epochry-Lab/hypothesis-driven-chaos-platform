output "server_public_ip" { value = aws_instance.server.public_ip }
output "worker_public_ip" { value = aws_instance.worker.public_ip }
output "server_availability_zone" { value = aws_instance.server.availability_zone }
output "worker_availability_zone" { value = aws_instance.worker.availability_zone }
output "dashboard_url" { value = "http://${aws_instance.server.public_ip}" }

