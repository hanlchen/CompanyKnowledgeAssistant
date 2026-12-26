#!/bin/bash
# Han runs this once. It saves the chat's sign-in settings on this laptop, and shows nothing.
set -euo pipefail
cd "$(dirname "$0")"

pool=$(terraform output -raw user_pool_id)
client=$(terraform output -raw login_client_id)
secret=$(terraform output -raw login_client_secret)
file=../../.streamlit/secrets.toml

umask 077
rm -f "$file"
cat > "$file" <<END
[auth]
redirect_uri = "http://localhost:8501/oauth2callback"
cookie_secret = "$(openssl rand -hex 32)"
client_id = "$client"
client_secret = "$secret"
server_metadata_url = "https://cognito-idp.us-east-2.amazonaws.com/$pool/.well-known/openid-configuration"
expose_tokens = "id"
client_kwargs = { scope = "openid profile", prompt = "login" }

[auth.logout_params]
logout_uri = "{post_logout_redirect_uri}"
post_logout_redirect_uri = ""
id_token_hint = ""
END
echo "Saved .streamlit/secrets.toml. Git ignores this file. Don't share it."
