data "aws_iam_policy_document" "tasks" {
  statement {
    actions = ["sts:AssumeRole"]
    principals {
      type        = "Service"
      identifiers = ["ecs-tasks.amazonaws.com"]
    }
    condition {
      test     = "StringEquals"
      variable = "aws:SourceAccount"
      values   = [data.aws_caller_identity.current.account_id]
    }
  }
}

# The API's own rights. The chat task has no role at all, so it can do nothing in AWS.
data "aws_iam_policy_document" "api" {
  statement {
    sid     = "ApprovedModels"
    actions = ["bedrock:InvokeModel"]
    resources = [for model in ["nvidia.nemotron-super-3-120b", "amazon.titan-embed-text-v2:0"] :
      "arn:aws:bedrock:${local.region}::foundation-model/${model}"
    ]
  }

  statement {
    sid       = "ReadTheIndex"
    actions   = ["s3vectors:GetVectors", "s3vectors:QueryVectors"]
    resources = [local.index]
  }

  statement {
    sid       = "ProjectTable"
    actions   = ["dynamodb:GetItem", "dynamodb:PutItem", "dynamodb:Query", "dynamodb:UpdateItem"]
    resources = [data.aws_dynamodb_table.app.arn]
  }
}

resource "aws_iam_role" "api" {
  name               = "${local.name}-api"
  assume_role_policy = data.aws_iam_policy_document.tasks.json
}

resource "aws_iam_role_policy" "api" {
  name   = "answer-questions"
  role   = aws_iam_role.api.id
  policy = data.aws_iam_policy_document.api.json
}

# AWS itself uses these to start a task. Our code never gets them.
data "aws_iam_policy_document" "start" {
  for_each = aws_cloudwatch_log_group.task

  statement {
    sid       = "SignInToTheRegistry"
    actions   = ["ecr:GetAuthorizationToken"]
    resources = ["*"] # AWS allows no narrower choice here.
  }

  statement {
    sid       = "PullTheImage"
    actions   = ["ecr:BatchCheckLayerAvailability", "ecr:BatchGetImage", "ecr:GetDownloadUrlForLayer"]
    resources = [data.aws_ecr_repository.app.arn]
  }

  statement {
    sid       = "WriteLogs"
    actions   = ["logs:CreateLogStream", "logs:PutLogEvents"]
    resources = ["${each.value.arn}:*"]
  }

  dynamic "statement" {
    for_each = each.key == "chat" ? [1] : []
    content {
      sid       = "SignInSettings"
      actions   = ["ssm:GetParameters"]
      resources = [aws_ssm_parameter.login.arn]
    }
  }
}

resource "aws_iam_role" "start" {
  for_each           = aws_cloudwatch_log_group.task
  name               = "${local.name}-start-${each.key}"
  assume_role_policy = data.aws_iam_policy_document.tasks.json
}

resource "aws_iam_role_policy" "start" {
  for_each = aws_cloudwatch_log_group.task
  name     = "start-the-task"
  role     = aws_iam_role.start[each.key].id
  policy   = data.aws_iam_policy_document.start[each.key].json
}
