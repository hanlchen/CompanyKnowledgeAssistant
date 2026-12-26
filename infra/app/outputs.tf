output "address" {
  value = "https://${local.host}"
}

output "dashboard" {
  value = "https://${local.region}.console.aws.amazon.com/cloudwatch/home?region=${local.region}#dashboards/dashboard/${local.name}"
}
