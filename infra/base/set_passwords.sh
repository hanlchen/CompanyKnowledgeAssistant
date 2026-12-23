#!/bin/bash
# Han runs this to set the two test users' passwords. Nothing is saved or shown.
set -euo pipefail
cd "$(dirname "$0")"

pool=$(terraform output -raw user_pool_id)
echo "At least 14 characters, with upper case, lower case and a number."
for user in engineer sales; do
  while true; do
    read -rsp "New password for $user (hidden): " password </dev/tty; echo
    read -rsp "Same password again: " again </dev/tty; echo
    if [[ "$password" != "$again" ]]; then echo "They differ. Try again."; continue; fi
    if aws cognito-idp admin-set-user-password --user-pool-id "$pool" --username "$user" \
      --password "$password" --permanent --profile rag-admin; then
      echo "Password set for $user."
      break
    fi
    echo "AWS refused it. See the message above, or press Ctrl + C to stop."
  done
done
