# Sign-in for the deployed chat. Same settings as the laptop's client in infra/base.
resource "aws_cognito_user_pool_client" "app" {
  name                                 = local.name
  user_pool_id                         = local.pool_id
  generate_secret                      = true
  allowed_oauth_flows_user_pool_client = true
  allowed_oauth_flows                  = ["code"]
  allowed_oauth_scopes                 = ["openid", "profile"]
  supported_identity_providers         = ["COGNITO"]
  callback_urls                        = [local.callback]
  logout_urls                          = [local.callback]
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

# Never written to state, because it is ephemeral and the parameter's value is write-only.
ephemeral "random_password" "cookie" {
  length  = 64
  special = false
}

resource "aws_ssm_parameter" "login" {
  name             = "/${local.name}/login"
  description      = "The chat's sign-in settings"
  type             = "SecureString"
  value_wo_version = 1
  value_wo = templatefile("${path.module}/login.toml.tftpl", {
    callback      = local.callback
    cookie_secret = ephemeral.random_password.cookie.result
    client_id     = aws_cognito_user_pool_client.app.id
    client_secret = aws_cognito_user_pool_client.app.client_secret
    issuer        = local.issuer
  })
}
