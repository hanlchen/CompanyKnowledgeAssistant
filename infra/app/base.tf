# What infra/base already made.
data "aws_caller_identity" "current" {}

data "aws_cognito_user_pools" "app" {
  name = "rag"
}

data "aws_ecr_repository" "app" {
  name = "rag"
}

data "aws_ecr_image" "app" {
  repository_name = data.aws_ecr_repository.app.name
  image_tag       = var.image_tag
}

data "aws_dynamodb_table" "app" {
  name = "rag"
}

locals {
  pool_id = one(data.aws_cognito_user_pools.app.ids)
  issuer  = "https://cognito-idp.${local.region}.amazonaws.com/${local.pool_id}"
  # By its content, so nothing else can run under this tag.
  image = "${data.aws_ecr_repository.app.repository_url}@${data.aws_ecr_image.app.image_digest}"
  index = "arn:aws:s3vectors:${local.region}:${data.aws_caller_identity.current.account_id}:bucket/rag-vectors/index/docs-v1"
}
