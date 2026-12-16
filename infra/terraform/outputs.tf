output "instance_id" {
  value = aws_instance.app.id
}

output "public_ip" {
  value = aws_instance.app.public_ip
}

output "public_dns" {
  value = aws_instance.app.public_dns
}

output "sslip_domain" {
  value = "${replace(aws_instance.app.public_ip, ".", "-")}.sslip.io"
}

output "https_url" {
  value = "https://${replace(aws_instance.app.public_ip, ".", "-")}.sslip.io"
}
