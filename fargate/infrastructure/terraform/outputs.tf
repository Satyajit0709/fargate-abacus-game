output "web_server_public_ip" {
  description = "Public IP of web server"
  value       = aws_instance.web_server.public_ip
}

output "app_server_private_ip" {
  description = "Private IP of application server"
  value       = aws_instance.app_server.private_ip
}

output "rds_endpoint" {
  description = "RDS instance endpoint"
  value       = aws_db_instance.abacus_db.endpoint
}

output "application_url" {
  description = "Application URL"
  value       = "http://${aws_instance.web_server.public_ip}"
}

output "admin_panel_url" {
  description = "Admin panel URL"
  value       = "http://${aws_instance.web_server.public_ip}/admin"
}