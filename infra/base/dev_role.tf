# The role used for development on the laptop. It can use the project, but not change it.
data "aws_iam_policy_document" "dev_trust" {
  statement {
    actions = ["sts:AssumeRole"]
    principals {
      type        = "AWS"
      identifiers = [data.aws_iam_session_context.current.issuer_arn]
    }
  }
}

data "aws_iam_policy_document" "dev" {
  statement {
    sid     = "ApprovedModels"
    actions = ["bedrock:InvokeModel"]
    resources = [for model in [
      "nvidia.nemotron-super-3-120b",
      "deepseek.v3.2",
      "amazon.titan-embed-text-v2:0",
    ] : "arn:aws:bedrock:us-east-2::foundation-model/${model}"]
  }

  statement {
    sid = "ProjectIndexes"
    actions = [
      "s3vectors:DeleteVectors",
      "s3vectors:GetIndex",
      "s3vectors:GetVectors",
      "s3vectors:ListVectors",
      "s3vectors:PutVectors",
      "s3vectors:QueryVectors",
    ]
    resources = ["${aws_s3vectors_vector_bucket.search.vector_bucket_arn}/index/*"]
  }

  statement {
    sid = "ProjectTable"
    actions = [
      "dynamodb:DeleteItem",
      "dynamodb:GetItem",
      "dynamodb:PutItem",
      "dynamodb:Query",
      "dynamodb:UpdateItem",
    ]
    resources = [aws_dynamodb_table.app.arn]
  }
}

resource "aws_iam_role" "dev" {
  name                 = "rag-dev"
  assume_role_policy   = data.aws_iam_policy_document.dev_trust.json
  max_session_duration = 3600
}

resource "aws_iam_role_policy" "dev" {
  name   = "use-the-project"
  role   = aws_iam_role.dev.id
  policy = data.aws_iam_policy_document.dev.json
}
