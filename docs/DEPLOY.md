# Put the app on AWS, test it, take it down

Han runs every command here, in the Terminal app, starting in the top folder of the repo. The agent never does.
Finish [AWS setup](AWS_SETUP.md) first, and open Docker Desktop.

**Cost:** about $0.14 an hour, or $0.22 with a second API server. Both tasks stop by themselves at the time you choose. The load balancer costs about $0.03 an hour until step 6, so don't skip it.

## 1. Sign in
```
aws login --profile rag-admin
git status --short
```
The second command must show nothing. Otherwise the image wouldn't match its commit.

## 2. Build and upload the image
```
TAG=$(git rev-parse HEAD | cut -c1-12)
REPO=$(aws ecr describe-repositories --repository-names rag --profile rag-admin --query 'repositories[0].repositoryUri' --output text)
aws ecr get-login-password --profile rag-admin | docker login --username AWS --password-stdin "${REPO%/*}"
docker buildx build --platform linux/arm64 --provenance=false -t "$REPO:$TAG" --push .
```

## 3. Choose the stop time
This one stops after 4 hours. The most is 12.
```
STOP=$(date -u -v+4H +%Y-%m-%dT%H:%M:%SZ)
printf 'image_tag = "%s"\nstop_at = "%s"\n' "$TAG" "$STOP" > infra/app/terraform.tfvars
cat infra/app/terraform.tfvars
```

## 4. Create it
```
cd infra/app
```
Only the first time:
```
cp backend.tf.example backend.tf
terraform init -backend-config="bucket=$(terraform -chdir=../base output -raw state_bucket)"
```
Every time:
```
terraform plan -out=app.tfplan
```
Read the list. A new deployment only adds: **0 to change, 0 to destroy**. Then:
```
terraform apply app.tfplan
terraform output
```
CloudFront takes 5 to 15 minutes. After that, give the tasks another 5 minutes to start.

## 5. Test it
Open the `address`. If it shows an error, wait a few minutes and reload.

| Check | Expected |
|---|---|
| The address starts with `https://`, with a lock | Yes |
| Sign in as `engineer` and ask questions 1 to 4 | Each names the source below |
| Sign out, sign in as `sales` and ask question 5 | It names the source below |
| Ask a follow-up to question 5: "Who is their CTO?" | Amara Singh |
| Still as `sales`, start a new conversation and ask question 1 | Nothing from that pull request |
| Click a thumb, and open the `dashboard` | Your questions show up within a few minutes |
| Leave the page alone for 10 minutes, then ask again | It still works |

| # | Question | Source |
|---|---|---|
| 1 | What is the default maximum file size for multipart uploads on the OpenAI-compatible endpoints? | PR 18421 |
| 2 | What was the root cause of the Feb 25, 2026 incident where Redwood Console traces had missing spans? | P1 Incident Postmortem: Metrics pipeline dropped tracing spans |
| 3 | What is the three-step message sequence of the new streaming handshake in the SDKs? | PR 95312 |
| 4 | What are the initial weights of the signals in the Model Resilience Propensity Index? | PM-921999 |
| 5 | What monthly inference budget ceiling did Zephyrus Labs mention? | Unit cost investigation - Zephyrus Labs |

If the page never loads, look at the two logs:
```
aws logs tail /rag-app/api --since 30m --profile rag-admin
aws logs tail /rag-app/chat --since 30m --profile rag-admin
```

## 6. Take it down
Inside `infra/app`. Allow about 30 minutes.
```
terraform destroy
```
CloudFront leaves its own network parts behind for a while, and they can block the last steps. If it fails on the network, wait 15 minutes and run it again. Then check that nothing is left:
```
terraform state list
aws resourcegroupstaggingapi get-resources --tag-filters Key=stack,Values=app --profile rag-admin --query 'ResourceTagMappingList[].ResourceARN'
```
The first must show nothing. The second can still list deleted tasks for about an hour.

Tell the agent how long it ran, so that the cost goes into [the cost list](COSTS.md). Check the AWS bill the next day.

## If the tasks stopped and you want them back
Do step 3 again, in the same Terminal window or after setting `TAG` as in step 2. Then plan and apply again as in step 4.
