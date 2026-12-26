resource "aws_cognito_user_pool" "app" {
  name           = "rag"
  user_pool_tier = "ESSENTIALS"

  admin_create_user_config {
    allow_admin_create_user_only = true
  }

  account_recovery_setting {
    recovery_mechanism {
      name     = "admin_only"
      priority = 1
    }
  }

  password_policy {
    minimum_length                   = 14
    require_lowercase                = true
    require_uppercase                = true
    require_numbers                  = true
    require_symbols                  = false
    temporary_password_validity_days = 1
  }
}

resource "aws_cognito_user_pool_domain" "app" {
  domain       = "rag-${local.suffix}"
  user_pool_id = aws_cognito_user_pool.app.id
}

# Sign-in from the laptop. The deployed app gets its own client in infra/app.
resource "aws_cognito_user_pool_client" "local" {
  name                                 = "local"
  user_pool_id                         = aws_cognito_user_pool.app.id
  generate_secret                      = true # Streamlit can't sign in without one.
  allowed_oauth_flows_user_pool_client = true
  allowed_oauth_flows                  = ["code"]
  allowed_oauth_scopes                 = ["openid", "profile"]
  supported_identity_providers         = ["COGNITO"]
  callback_urls                        = ["http://localhost:8501/oauth2callback"]
  logout_urls                          = ["http://localhost:8501/oauth2callback"] # Where Streamlit returns to.
  explicit_auth_flows                  = ["ALLOW_REFRESH_TOKEN_AUTH"]
  prevent_user_existence_errors        = "ENABLED"
  id_token_validity                    = 60
  access_token_validity                = 60
  refresh_token_validity               = 1

  token_validity_units {
    id_token      = "minutes"
    access_token  = "minutes"
    refresh_token = "days"
  }
}

locals {
  roles = toset(["engineer", "sales"]) # One test user per role, with the same name.
}

resource "aws_cognito_user_group" "role" {
  for_each     = local.roles
  name         = each.key
  user_pool_id = aws_cognito_user_pool.app.id
}

# Nobody can sign in until Han sets the passwords. See docs/AWS_SETUP.md.
resource "aws_cognito_user" "test" {
  for_each       = local.roles
  username       = each.key
  user_pool_id   = aws_cognito_user_pool.app.id
  message_action = "SUPPRESS"
}

resource "aws_cognito_user_in_group" "test" {
  for_each     = local.roles
  username     = aws_cognito_user.test[each.key].username
  group_name   = aws_cognito_user_group.role[each.key].name
  user_pool_id = aws_cognito_user_pool.app.id
}
