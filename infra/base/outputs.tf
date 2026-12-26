output "state_bucket" {
  value = aws_s3_bucket.state.id
}

output "dev_role_arn" {
  value = aws_iam_role.dev.arn
}

output "user_pool_id" {
  value = aws_cognito_user_pool.app.id
}

# For the chat on the laptop. infra/base/write_login_file.sh reads both.
output "login_client_id" {
  value = aws_cognito_user_pool_client.local.id
}

output "login_client_secret" {
  value     = aws_cognito_user_pool_client.local.client_secret
  sensitive = true
}
