# AWS setup

Han runs every command here, in the Terminal app, from the top folder of the repo. The agent never does.
In a Claude Code session, commands that ask a question don't work, so use Terminal.

## 1. Sign in
MFA is set in [AWS Settings](https://settings.aws.com). Then:
```
aws configure set region us-east-2 --profile rag-admin
aws login --profile rag-admin
```
The credentials are temporary. If a command says they expired, run `aws login --profile rag-admin` again.

## 2. Create the base
Create the file `infra/base/terraform.tfvars` with one line. Git ignores it.
```
alert_email = "you@example.com"
```
Then:
```
cd infra/base
terraform init
terraform plan -out=base.tfplan
```
Read the list. A first run says **23 to add, 0 to change, 0 to destroy**. If so:
```
terraform apply base.tfplan
```

## 3. Move the state into its bucket
The state records what Terraform created, and holds the login client secret.
```
BUCKET=$(terraform output -raw state_bucket)
cp backend.tf.example backend.tf
terraform init -migrate-state -backend-config="bucket=$BUCKET"
terraform plan
```
Answer `yes` to the copy question. The plan must say **No changes**. Only then delete the local copies:
```
rm terraform.tfstate terraform.tfstate.backup base.tfplan
```

## 4. Create the development profile
The agent uses `rag-dev`. It can call the three approved models, and use this project's indexes and table. It borrows the sign-in from step 1, so it stops working when that expires.
```
ROLE=$(terraform output -raw dev_role_arn)
aws configure set role_arn "$ROLE" --profile rag-dev
aws configure set source_profile rag-admin --profile rag-dev
aws configure set region us-east-2 --profile rag-dev
```

## 5. Set the test passwords
The script asks for each password twice. Nothing shows while you type.
```
bash set_passwords.sh
```

## 6. Save the chat's sign-in settings
```
bash write_login_file.sh
```
This writes `.streamlit/secrets.toml` on your laptop. It holds the login secret, so Git ignores it. Run it again if the login client changes.

## 7. Changing a search index
Never change an existing index: AWS refuses the update. Add a new name to `indexes` in `infra/base/variables.tf`, apply, load the data, switch to it, then remove the old name and apply again.

## 8. Look at the model limits
```
aws service-quotas list-service-quotas --service-code bedrock --profile rag-admin --output table --query "Quotas[?contains(QuotaName, 'Nemotron 3 Super') || contains(QuotaName, 'DeepSeek V3.2') || contains(QuotaName, 'Titan Text Embeddings V2')].[QuotaName,Value]"
```

## Removing everything
Only at the end of the project, and after `infra/app` is destroyed.
```
cd infra/base
rm backend.tf
terraform init -migrate-state
terraform destroy
```
