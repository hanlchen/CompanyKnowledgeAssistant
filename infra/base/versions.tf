terraform {
  required_version = ">= 1.11"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.75"
    }
  }
}

provider "aws" {
  region  = "us-east-2"
  profile = "rag-admin"

  default_tags {
    tags = { project = "company-knowledge-assistant", stack = "base" }
  }
}

data "aws_caller_identity" "current" {}

data "aws_iam_session_context" "current" {
  arn = data.aws_caller_identity.current.arn
}

locals {
  account_id = data.aws_caller_identity.current.account_id
  # Some names must be unique across all of AWS. This keeps the account number out of them.
  suffix = substr(sha256(local.account_id), 0, 8)
}
