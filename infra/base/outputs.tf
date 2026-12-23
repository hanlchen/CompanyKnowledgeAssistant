output "state_bucket" {
  value = aws_s3_bucket.state.id
}

output "dev_role_arn" {
  value = aws_iam_role.dev.arn
}

output "user_pool_id" {
  value = aws_cognito_user_pool.app.id
}
