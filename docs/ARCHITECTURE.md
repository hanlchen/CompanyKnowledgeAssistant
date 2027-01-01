# Architecture

Status: approved by Han; see `APPROVALS.md`. Prices and limits were checked on 2026-12-23 for `us-east-2` (Ohio).

Words used here:
- **Chunk:** a piece of a document, about 500 tokens long. Search finds chunks, not whole documents.
- **Group:** a label such as `engineering`. A user has groups, and a document lists the groups that may read it.
- **BM25:** keyword search. **Hybrid:** keyword and meaning-based (vector) search, merged.

## 1. Overview
A loading job on the laptop turns about 26,000 documents into labelled chunks in one Amazon S3 Vectors index. The chat app finds chunks the signed-in user may read, a model answers from them, and code checks the citations before anything is shown.

### System
```mermaid
flowchart LR
  U[Browser] --> ST[Streamlit chat]
  ST -->|sign-in| COG[Cognito]
  ST -->|question + ID token| API[FastAPI + LangGraph]
  API --> S3V[S3 Vectors index]
  API --> BR[Bedrock: Nemotron and Titan]
  API --> DDB[DynamoDB: history and limits]
  L[Laptop: loading and evaluation] --> S3V
  L --> BRJ[Bedrock: Titan, Nemotron, DeepSeek judge]
```

### Loading documents
```mermaid
flowchart LR
  A[Benchmark JSON] --> B[Select] --> C[Normalize] --> D[Label access] --> E[Chunk] --> F[Embed, save to disk] --> G[Load index]
  D --> R[Report: visible, hidden and why]
  F --> M[Manifest: content hash, access hash]
```

### Answering a question
```mermaid
flowchart TB
  Q[Question + token] --> V{Token valid, within limits?}
  V -->|no| E[Error, nothing searched]
  V -->|yes| H{Earlier turns?}
  H -->|yes| W[Rewrite only if it is a follow-up] --> S
  H -->|no| S[Keyword and vector search with access filter, 100 chunks each]
  S --> P[Second access check in code]
  P --> K[Merge by document, keep the best 20]
  K --> N{Any chunks left?}
  N -->|no| X[Refuse]
  N -->|yes| R[Nemotron puts its 10 best documents first]
  R --> T[Read up to 6 chunks of each of the top 5 documents, then the best chunk of others: 24 in all]
  T --> A[Model returns answerable, claims, chunk IDs]
  A -->|not answerable| X
  A --> C{Every claim cites a chunk in the prompt?}
  C -->|yes| O[Answer with sources]
  C -->|no, first time| A
  C -->|no, second time| X
```

### AWS network
```mermaid
flowchart TB
  I[Internet] -->|HTTPS| CF[CloudFront]
  subgraph VPC
    subgraph Private subnets
      ALB[Internal load balancer]
    end
    subgraph Public subnets
      ST[Chat task: Streamlit, no AWS permissions]
      T[API task: FastAPI]
    end
  end
  CF -->|VPC origin, HTTP| ALB -->|port 80 to chat| ST
  ST -->|port 8000, chat task only| ALB
  ALB -->|port 8000 to API| T
  T -->|outbound HTTPS| AWS[S3 Vectors, Bedrock, Cognito, DynamoDB, CloudWatch]
```
CloudFront reaches the private load balancer through a [VPC origin](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/private-content-vpc-origins.md). Each task has a public IP for outbound calls only, which avoids a NAT gateway.

**Why two tasks:** AWS says [containers in one task share its role and are not a security boundary](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/task-iam-roles.md). The chat faces the internet, so it gets its own task with no AWS permissions. A break-in there can't read the index. The load balancer accepts port 8000 only from the chat task.

VPC origins work in every `us-east-2` zone. CloudFront uses the `CachingDisabled` and `AllViewer` policies, so no personal response is cached. Streamlit needs WebSockets, which [CloudFront supports](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/distribution-working-with.websockets.md).

## 2. Components
| Component | Job | In → out | Must not |
|---|---|---|---|
| Selector | Pick documents with a fixed seed | Benchmark index → ID list | Show test questions to anyone |
| Normalizer | One record shape for all sources | JSON → document | Keep `original_location` or `dataset_*` fields, except the document ID |
| Labeller | Apply `config/access.yaml` | Document → groups | Guess: no rule means hidden |
| Chunker | Split by source rules | Document → chunks | Mix two documents in a chunk |
| Loader | Embed once, load, re-sync | Chunks → index | Run outside `rag paid` |
| Search | The only code that queries the index | Question + access scope → chunks | Run without a scope |
| Answer graph | Run the steps in section 6 | Question → answer or refusal | Use the model's own knowledge |
| Model client | The only code that calls Bedrock | Prompt → checked output, tokens, cost | Call a model without a spending allowance |
| API | Check the token, apply limits, run the graph | HTTP → JSON | Accept a role from the request |
| Chat | Show the conversation and sources | API → screen | Hold AWS permissions, share data between sessions, or show the token or error details |
| Evaluation | Score saved runs | Questions → report | Be included in the deployed image |

## 3. Data model
**Selection:** about 26,000 documents.
- All 722 answer documents. The 177 that are hidden from both roles get the groups `hidden` and `evaluation`, so only the local evaluation account can find them.
- 20,000 random documents, spread by source size, at least 500 per source.
- 5,000 lookalikes from the same folders as answer documents.
- Of the hidden documents picked in the last two groups, about 5% are kept as leak tests. The rest are swapped for visible documents, from the same source where possible.
- All 225 personal Drive files of the two test people count towards the 20,000. The selection report lists them separately, because they aren't random.

About 28% of the benchmark is hidden from both roles, mostly other people's email. So roughly 280 random hidden documents are loaded, not 5,600. Two effects to state beside every score: the corpus has less email than the benchmark, and questions about hidden documents have fewer competing documents.

**Normalized document**
| Field | Example |
|---|---|
| `doc_id` | `dsid_374eb94a…` |
| `source`, `container` | `github`, `redwood` |
| `path` | `github/redwood/pr-18449-….json` |
| `title` | From the field named in `title_field_name` |
| `body` | Ordered list of (field, text), from `content_field_names` |
| `owner`, `people` | `Rafael Mendes`, list of names |
| `created_at`, `updated_at` | Seconds since 1970, or empty |
| `status`, `confidentiality` | `merged`, `internal` |
| `allowed_groups`, `access_rule` | `["engineering"]`, `github` (which rule decided) |
| `content_hash`, `access_hash` | For re-sync |

**Vector** (one per chunk)
| Field | Type | Use |
|---|---|---|
| key | `dsid_374eb94a…#0003` | Document and chunk number |
| vector | 1,024 numbers, cosine | Meaning search |
| `text` | Not filterable, full-text, English | Keyword search, prompt |
| `title` | Not filterable | Citations |
| `allowed_groups` | Filterable list | Access |
| `doc_id`, `source`, `container`, `status` | Filterable | Grouping and conflicts |
| `created_at`, `updated_at` | Filterable numbers | Conflicts |

Limits are [100 KB of metadata per vector and 500 vectors per write](https://docs.aws.amazon.com/AmazonS3/latest/userguide/s3-vectors-limitations.md); a chunk uses about 3 KB. The non-filterable list and the text analyzer [can't be changed later](https://docs.aws.amazon.com/AmazonS3/latest/userguide/s3-vectors-configuring-full-text-search.md), so a change means a new index version.

**Index names:** `docs-v1`, `docs-v2` and so on, plus `contract-test`. Each has its own CloudFormation stack, so creating a new version never deletes the old one. To switch: load the new version, give the app role access to it, change the active name in config, then delete the old stack.

**DynamoDB** (one table, pay per request)
| Item | Key | Holds | Deleted after |
|---|---|---|---|
| Turn | `USER#<sub>` / `CONV#<id>#<time>` | Question as typed, question as searched, answer, and the key and content hash of every chunk the model saw. Cost is in the Answer item | 7 days |
| Answer | `USER#<sub>` / `ANSWER#<trace ID>` | Refusal reason, cited chunk keys, cost, seconds and the rating. No text | 7 days |
| Cached reply | `CACHE#<fingerprint of the whole prompt>` / `REPLY` | The model's reply | 1 day |
| User limit | `USER#<sub>` / `LIMIT#<date>` | Questions today | 2 days |
| App budget | `APP` / `SPEND#<date>` | Dollars reserved and spent | 30 days |

Daily limits use conditional writes, so two requests can't both take the last slot. Each question first sets aside $0.03 of the day's budget, more than one question can cost, and then replaces it by the real cost. If a question fails, the $0.03 stays, because AWS may have billed it. The 10-a-minute limit counts per clock minute in the same table, so several API tasks share it.

**Cache:** a repeated question skips Nemotron if it would read exactly the same text. The key covers the question, every passage, the rules and the model. Search and both access checks still run each time. So after any change to a document that was read, to its access, or to what the search finds, the old reply is no longer found. Refusals and broken replies aren't cached, and test runs don't use the cache. Only the same wording counts as the same question: matching similar questions could give the answer to a different one.

### Re-sync
Re-sync compares `data/documents.jsonl` with what the index really holds, in this order. `rag sync` does step 1 and the delete of step 2, free. `rag paid sync` does the rest:

| Step | Change | Action |
|---|---|---|
| 1 | Deleted, or now hidden | Delete all its chunks |
| 2 | Access narrowed | Delete all its chunks, then write them back with the new groups |
| 3 | Text changed | Embed first, then delete the old chunks and write the new ones |
| 4 | Access widened | Rewrite the chunks with the saved vectors |
| 5 | New | Embed and write |

- A document's manifest entry is updated only after its last write. After a crash, the next run repeats that document. The worst case is a missing document, never one with old access.
- Every run ends by listing all keys and groups in the index and comparing them with the manifest. This finds leftovers even if the manifest was lost.
- Anything that writes to the index needs `rag paid`. Removals never wait for it.
- `rag sync` refuses to remove over 10% of the documents without `--many`, because a broken file looks like that.

## 4. API
On AWS the API is reachable only from the chat task, through the private load balancer. On the laptop it is `localhost:8000`. Every call except health needs `Authorization: Bearer <Cognito ID token>`.

**`POST /chat`**
```json
{"question": "What does the KMS circuit breaker do when it is open?", "conversation_id": null}
```
```json
{
  "conversation_id": "c_01", "trace_id": "t_9f2", "answerable": true,
  "answer": [{"text": "It fails fast with KMS_CIRCUIT_OPEN instead of retrying.", "citations": [1], "conflict": false}],
  "sources": [{"n": 1, "title": "Implement KMS circuit breaker + fallback mode…", "source": "github",
               "container": "redwood", "updated_at": "2025-10-29", "excerpt": "Adds a per-key circuit breaker…"}]
}
```
A refusal has `answerable: false`, no sources, and always the same text: "I couldn't find this in the documents you can access."

| Call | Purpose |
|---|---|
| `GET /conversations/{id}` | The owner's history, access rechecked. Anyone else gets 404 |
| `POST /feedback` | Thumbs up, thumbs down or taken back, for one of the user's own answers. Anyone else's gets 404 |
| `GET /health` | Status only. Calls no paid service |

| Error | When | Body |
|---|---|---|
| 401 | Token missing, forged or expired | `{"error": "sign_in_required", "trace_id": "…"}` |
| 403 | Valid token without exactly one known role | `{"error": "no_access", …}` |
| 404 | Conversation missing, expired or someone else's, also in `POST /chat` | `{"error": "not_found", …}` |
| 422 | Question empty or over 1,000 characters, or unknown fields such as `role` | `{"error": "invalid_request", …}` |
| 429 | Over 10 a minute, 100 a day, or the app's daily budget | `{"error": "limit_reached", …}` |
| 503 | Search or model unavailable after retries | `{"error": "try_again", …}` |

A claim with `conflict: true` tells the reader that documents disagree. It needs citations like any other claim.

If a new conversation can't be saved, the answer is still given, with `conversation_id: null`.

Answers are not streamed, because citations must be checked before anything is shown. The chat shows a progress message instead.

## 5. Access control
**The API is the security boundary.** AWS says metadata filters ["don't authorize requests"](https://docs.aws.amazon.com/AmazonS3/latest/userguide/s3-vectors-metadata-filtering.md), and recommends one index per tenant with its own role. We don't follow that, because personal files would need an index per person. The result is that anyone holding the API's AWS role could read the whole index. So only the API task has that role, and most hidden content is not loaded.

### Labels
One file, `config/access.yaml`. Rules run in this order, and the first match wins:
1. Confidentiality starting with "restricted" → `hidden`.
2. Mailbox or personal Drive file → `user:<person>` if it belongs to a test user, otherwise `hidden`. Drive files match the exact full name of the owner or a collaborator.
3. Folder rule from the table below.
4. Anything else → `hidden`, and listed in the report.

| Source | `engineering` | `sales` | `company` (everyone) | `hidden` |
|---|---|---|---|---|
| GitHub, Linear, Jira | All | | | |
| HubSpot | | All | | |
| Slack | `eng`, `eng-*`, `architecture`, `incidents`, `postmortems`, `support`, `product`, `design`, `devex`, `docs`, `build-failures`, `temp-alerts`, `release-war-room` | `sales`, `customer-success`, `marketing`, `partnerships` | `all-hands`, `announcements`, `general`, `random`, `new-hires`, `help`, `lunch-plans`, `memes`, `sports`, `watercooler` | `finance`, `people-ops`, `vendors`, files with no channel folder |
| Confluence | `eng-*`, `applied-ml-and-evals`, `architecture-and-standards`, `oncall-and-incident-response`, `security-and-compliance` | `sales-enablement`, `customer-success-and-support` | `company-handbook`, `policies-and-process`, `product-docs` | `finance-and-legal`, `people-ops`, `misc`, `scratchpad` |
| Drive shared | `engineering`, `product`, `security-and-compliance` | `go-to-market`, `customer-success` | `company` | `finance-and-legal`, `people-ops` |
| Fireflies | | `sales-calls`, `customer-success`, `partners`, `marketing` | `all-hands` | `interviews`, `misc`, files with no folder |

The current folder decides. About 7% of sampled documents were moved by the benchmark, so a misfiled document gets its new folder's access, as it would in a real company.

### Users
| Login | Person | Groups |
|---|---|---|
| `engineer` | Ethan Park, Engineering Manager | `company`, `engineering`, `user:ethan_park` |
| `sales` | Rohan Mehta, Sales Development Rep | `company`, `sales`, `user:rohan_mehta` |

**Sign-in:** Streamlit exposes the ID token to its own server code (`expose_tokens = "id"`) and passes it to the API. Streamlit's login cookie lasts 30 days but the token lasts 60 minutes, so the chat signs the user out when the token expires.

The role comes from the signed `cognito:groups` claim. `config/users.yaml` maps the signed, unchangeable username to the person. Only an administrator can create accounts.

### Path of one question
Rohan (sales) asks about the KMS circuit breaker, which is in a GitHub pull request labelled `engineering`:

| # | Point | What happens |
|---|---|---|
| 1 | Token | The API checks signature, expiry, issuer, audience and token type. Role `sales` |
| 2 | Scope | Code builds `company`, `sales`, `user:rohan_mehta`. An empty, unknown, `hidden` or `evaluation` group raises an error, so the API never sends a query without a filter |
| 3 | Search filter | `{"$or": [{"allowed_groups": {"$eq": "company"}}, …]}`. **The pull request doesn't match, so it is not returned** |
| 4 | Second check | Code compares every result with the scope. If the filter ever failed, **the chunk is dropped** and a security error is logged |
| 5 | Prompt | The model sees only chunks that passed, so it can't quote others |
| 6 | Citations | Only chunks from the prompt can be cited |
| 7 | Reply | The standard refusal, the same as for a document that doesn't exist |

### How it could fail
| Failure | Protection | What remains |
|---|---|---|
| Wrong label | Han reads the config; report by rule; unknown means hidden | A misfiled document |
| Filter ignored on text-only search | Stage 2 contract test; second check | None known |
| A second search path without the filter | One search module; a test fails if other code uses the S3 Vectors client | Review needed |
| Role changed after sign-in | ID tokens last 60 minutes | Up to 60 minutes of old access |
| Access removed from a document | Re-sync runs removals first; history is rechecked | Old access until re-sync runs |
| Old answers reused in follow-ups | A turn is used only if every chunk behind it is unchanged and still allowed | None known |
| Evaluation account reaches AWS | It holds both roles' groups and `evaluation`, still uses the filter, and can't see the leak tests. Its code is not in the image, and a test checks this | None known |
| Break-in to the chat task | It has no AWS permissions and can only call the API with a user's token | Tokens of users signed in at that time |
| Streamlit shares cached data between users | Personal data only in `st.session_state`; shared caches banned by a test; error details off; a two-user test | None known |
| Hidden titles in errors or logs | Logs hold chunk keys only, never titles or text | Keys of dropped chunks, in security logs |
| Timing or ranking hints | Same refusal text, and scores are never shown | Small timing differences, and word rarity may be counted over the whole index. Accepted |

**History recheck:** each turn stores the key and content hash of every chunk the model saw, including those behind earlier turns it used. Opening a conversation, or using it in a follow-up, reads those chunks again. If any is gone, changed or no longer allowed, the answer and the rewritten question are dropped, and the user sees "This answer is no longer available." Their own typed question stays.

## 6. LangGraph flow
State: `question`, `scope`, `history`, `search_question`, `chunks`, `draft`, `attempts`, `result`, `trace`. The scope is set once by the API and no step can change it.

| Step | Does | Limit | If it fails |
|---|---|---|---|
| `load_history` | Reads up to 5 earlier turns, rechecks every chunk behind them | 3 s | Treat as a new question and tell the user |
| `rewrite` | Only when history exists (section 16), at most 200 output tokens | 1 call, 5 s | Search as typed |
| `search` | Keyword and vector search at the same time, 100 chunks each | 5 s, 2 retries | 503. Never answers without search |
| `check_access` | Second check | | Drop the chunk, log a security error |
| `merge` | Merge by document and place, keyword counted double, keep 20 documents. Each is shown by its best chunk from each search | | Plain code |
| `rerank` | Nemotron reads the best chunk of each document and lists 10, best first, at most 150 output tokens. The rest follow in search order | 1 call, 5 s | Search order |
| `read` | Searches inside the 5 best documents, with the same access filter and second check. Takes up to 6 chunks of each, then the best chunk of each other document, 24 in all | 5 s, 2 retries | 503 |
| `answer` | One structured model call, at most 1,200 output tokens | 2 calls in total, 20 s each | One retry, then 503 |
| `check_citations` | Plain code | | One new answer call, then refuse |
| `save` | Stores the turn and actual cost | 2 s | Show the answer, warn that history wasn't saved |

The whole question stops after 60 seconds, and each step gets only the time that is left. The answer output is:
```json
{"answerable": true, "claims": [{"text": "…", "chunk_ids": ["c3"], "conflict": false}]}
```
- Chunks get short IDs (`c1` to `c24`) in the prompt, so the model can't invent a real document ID.
- Document text sits inside marked blocks, and the prompt says it is data, not instructions. The model has no tools. The rules are repeated after the chunks: without that, a document that asked for a refusal got one (`rag paid injection`).
- **Conflicts:** each chunk shows its source, status and date. The prompt gives the rule: published beats draft, then newer, then wiki beats chat. It never mentions today's date.
- Nemotron's [reasoning is adjustable](https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-nvidia-nemotron-super-3-120b.html). Start with `none`; try `low` in Stage 5 if answers are weak.
- The first call with an output format can [take up to 90 seconds, and the result is kept for 24 hours](https://docs.aws.amazon.com/bedrock/latest/userguide/structured-output.md). A normal question would time out. So `rag paid warmup` calls each format once with a 120-second limit, before each day's evaluation, chat session or deployment.

## 7. AWS layout
| Stack | Owns | Lifetime |
|---|---|---|
| `infra/base` | Budget alerts at $10, $18 and $30, state bucket, image registry, vector bucket, index stack, Cognito pool and local login client, DynamoDB table, `rag-dev` role | Whole project |
| `infra/app` | VPC, load balancer, CloudFront, two Fargate tasks, deployed login client, task roles, cookie secret, logs kept 3 days, automatic stop | Hours, only when needed |

`infra/base` also owns the Cognito domain, the two role groups and the two test users. Han applies Terraform with his own administrator sign-in, under a separate AWS profile. The agent uses only the `rag-dev` profile and never Han's.

**Vector index:** the [Terraform resource](https://github.com/hashicorp/terraform-provider-aws/blob/main/website/docs/r/s3vectors_index.html.markdown) has no full-text setting, so Terraform creates one small [CloudFormation stack](https://docs.aws.amazon.com/AWSCloudFormation/latest/TemplateReference/aws-properties-s3vectors-index-metadataconfiguration.html). New buckets [create `ENHANCED` indexes by default](https://docs.aws.amazon.com/AmazonS3/latest/userguide/s3-vectors-metadata-filtering.md).

| Role | May | May not |
|---|---|---|
| `rag-dev` (laptop) | Call Nemotron, DeepSeek and Titan; read, write and delete vectors in this project's indexes; use the table | Anything else, including creating resources |
| Chat task | Nothing | Everything |
| API task | Call Nemotron and Titan; `QueryVectors` and `GetVectors` on the active index; read and write the table | Call the judge, list, write or delete vectors |
| Task start-up (used by AWS, not our code) | Pull the images, write logs, pass the cookie and login secrets to the chat task | Read data |

Filtered queries need [both `QueryVectors` and `GetVectors`](https://docs.aws.amazon.com/AmazonS3/latest/userguide/s3-vectors-metadata-filtering.md).

**Secrets**
- The cookie secret is written to an encrypted SSM parameter with Terraform's write-only values, so it never enters state.
- Streamlit's code requires a login client secret. So the one exception Han agreed to applies: that secret sits in the encrypted, private state bucket.
- Han sets the two test passwords.

**Order to create:** Han applies `infra/base` with local state, then moves the state into the new bucket. Within `infra/app` the order is load balancer, VPC origin, CloudFront, login client, tasks. This avoids a loop, because the login client needs the CloudFront address.

**Teardown**
1. Destroy `infra/app` first, because its state is in the base bucket. Allow about 30 minutes.
2. CloudFront adds its own network interface and a security group named `CloudFront-VPCOrigins-Service-SG` to the VPC. If they block the VPC's deletion, wait and run destroy again. Stage 8 rehearses this.
3. Check by tag that only base resources remain, and check the bill the next day.
4. To remove `infra/base` too: move its state back to the laptop, then destroy. The image registry, state bucket and vector bucket are set to allow deletion with content **from the first apply**, because the vector bucket's setting only works if it was applied earlier.

**One image** for both tasks, built for ARM. It runs without administrator rights and can only write to `/tmp`. Tasks use it by its content hash.

**Watching:** eight numbers from the API's log, six alarms and one dashboard, inside CloudWatch's [free allowance](https://aws.amazon.com/cloudwatch/pricing/). The alarms show on the dashboard and send no email, because the app only runs while someone is testing it.

**Automatic stop:** a schedule set at each deployment scales both tasks to zero at the agreed time. This stops about three quarters of the hourly cost. The load balancer still costs about $0.75 a day until destroy, so Han also sets a reminder.

## 8. Testing
| Level | Uses | Cost | When |
|---|---|---|---|
| Offline | Fakes and about 200 made-up documents | $0 | Every change, and CI |
| Contract | The real `contract-test` index with 5-20 made-up vectors | Under $0.01 | Stage 2, and when search code changes. The agent may run it with `rag-dev` |
| Local app | Real services from the laptop | About $0.002 a question, through `rag paid` | Each stage |
| Local container | The same image AWS runs | Same | Stage 8 |
| AWS | Smoke test: HTTPS, both logins, 5 known questions | Hosting | Stages 8 and 9 |

- **Fakes:** search (BM25 and vectors in memory, with the same filter format), model (fixed replies, including broken ones), login (locally signed tokens). They prove our code, not AWS.
- **Contract tests:** the filter on text, vector and hybrid queries; `$eq` on lists; deletes and access changes; how IDs such as `ENG-4824` are matched.
- **Made-up access documents** cover cases the data barely has, such as Drive collaborators.
- **Not testable locally:** CloudFront, the load balancer and the task role. The Stage 8 rehearsal is their first test.

## 9. Security
| Risk | Protection |
|---|---|
| Reading forbidden documents | Section 5, with at least 30 leak tests over both roles and all search types |
| Instructions inside documents | Marked as data, no tools, output checked by code. In `rerank` they could only change the order of documents the user may already read. A misleading document can still produce a wrong but cited answer |
| Forged tokens | Cognito's public keys, fixed algorithm, issuer, audience, expiry and token type |
| Another user's conversation | The key includes the user ID from the token |
| Runaway spending | `rag paid`, per-user limits, daily app budget, short hosting |
| Leaked keys | Short-lived credentials and task roles only |
| Questions or documents in logs | Logs are JSON lines with IDs, counts, timings and cost. A test checks that no question or title gets in. LangSmith tracing and Streamlit statistics are off |
| Load balancer reached directly | Private. Port 80 accepts only [CloudFront's managed address list](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/private-content-vpc-origins.md) |
| Unsafe packages or images | Locked versions, image scan before deployment |

Accepted: traffic from CloudFront to the load balancer, and from the chat to the API, is HTTP inside AWS, because HTTPS there needs a domain name.

## 10. Cost
### Prices
| Item | Price | Source |
|---|---|---|
| Nemotron 3 Super 120B | $0.15 in / $0.65 out per 1M tokens | [Bedrock pricing](https://aws.amazon.com/bedrock/pricing/) |
| DeepSeek v3.2 | $0.62 / $1.85 | Same |
| Titan Text Embeddings V2 | $0.02 in | Same |
| S3 Vectors | $0.20 per GB written, $0.06 per GB a month, $2.50 per 1M queries plus data scanned | [S3 pricing](https://aws.amazon.com/s3/pricing/) |
| Fargate ARM | $0.03238 per CPU-hour, $0.00356 per GB-hour | [Fargate pricing](https://aws.amazon.com/fargate/pricing/) |
| Load balancer | $0.0225 an hour, plus $0.008 per capacity unit | [ELB pricing](https://aws.amazon.com/elasticloadbalancing/pricing/) |
| Public IPv4 | $0.005 an hour | [VPC pricing](https://aws.amazon.com/vpc/pricing/) |

### Per question
| Part | Tokens | Cost |
|---|---|---|
| Question embedding and search | | under $0.00001 |
| Rerank 20 documents | 8,900 in, 40 out (measured) | $0.0013 |
| Answer | 10,900 in, 90 out (measured) | $0.0018 |
| Rewrite, follow-ups only | 2,000 in, 100 out | $0.0004 |
| **App total** | | **about $0.0031, or $0.0035 for a follow-up** |
| Judge: correctness, one call per fact, and faithfulness against the cited chunks | 3,000 in, 100 out (measured) | $0.0020 |
| **Evaluated question** | | **$0.0051** |

### Per stage
Model costs include a 50% margin for retries and longer answers.

| Stage | What | Planned |
|---|---|---|
| 0, 1 | | $0 |
| 2 | Contract tests, five-item load, one test call per model | $0.10 |
| 3 | Embed up to 40M tokens ($0.80), load 0.6 GB ($0.12), margin | $1.20 |
| 4 | Reranking and rewording tests (actual $0.62) | $0.65 |
| 5 | Three runs of 20 and injection checks (actual $0.28) | $0.30 |
| 6 | Local chat sessions, at most $0.50 | $0.50 |
| 7 | Four runs of 100 (one with faithfulness, one judged BM25), follow-up tests | $3.20 |
| 8 | Rehearsal: 12 hours hosted ($1.70), a few questions | $1.90 |
| 9 | One run of 400 ($3.10), 18 hours hosted ($2.50), questions | $5.75 |
| All | Image storage, logs, table | $0.40 |
| | **Planned total** | **$14.00** |
| | **Reserve** | **$26.00** |

These figures use the token counts measured in Stage 5 with 24 chunks. The spending guard plans for the worst case, which is far higher: about $2.50 to answer 100 questions and $4.00 to judge them. At that rate the run of 400 would be refused, so Stage 7 must split it or tighten the worst case.

**Hosting** is an API task (2 CPUs, 4 GB), a chat task (half a CPU, 1 GB), the load balancer and two IPs: about $0.14 an hour. Total hosting is capped at **30 hours, or $4.20**.

**How spending is limited**
- **One ledger:** `docs/COSTS.md` adds up everything, local and AWS. `rag paid` updates it.
- `rag paid` reserves the highest possible cost before a run: input tokens plus each call's output limit. Afterwards it records the actual cost. It stops before the total passes $40.
- Every attempt counts. The AWS library's own hidden retries are off. If a call times out, its full reservation stays counted, because AWS may still bill it.
- The model client refuses to run without an allowance from `rag paid` or, on AWS, from the daily app budget of $0.50. Each API server also stops at $0.50 until it is started again.
- Before each deployment, the planned hosting hours and the app's full daily budget are recorded as spent, with a destroy time.
- **What remains:** the guard is our code, not an AWS control. Someone using the `rag-dev` credentials directly could go around it. AWS can't enforce $40 itself, because budget alerts lag.

## 11. Repo and libraries
```
config/        access.yaml, users.yaml, prices.yaml, settings.yaml
src/rag/
  data/        select, normalize, label, chunk
  index/       embed, load, resync
  search/      search, merge, rerank and access filter (only S3 Vectors queries)
  answer/      graph, prompts, citation check
  models/      Bedrock client, spending guard
  api/         FastAPI, token check, limits
  chat/        Streamlit
  evals/       metrics, judges, reports, evaluation scope (not in the image)
  cli.py       the `rag` command
infra/base/  infra/app/
tests/         offline/, contract/, fixtures/
results/       saved scores (committed); results/raw/ is not
docs/
```
| Library | For |
|---|---|
| `langchain-aws`, `langgraph` | Search, model calls, flow |
| `fastapi`, `streamlit` with Authlib, `pyjwt` | API, chat and sign-in, token check |
| `bm25s` | Free local chunk-size test and the fake search |
| `boto3`, `pydantic`, `typer` | AWS, data checks, command line |

## 12. Decisions
| # | Choice | Other option | Why | Downside |
|---|---|---|---|---|
| 1 | S3 Vectors for all search (fixed by Han) | OpenSearch | Costs cents, nothing to run | New feature; merge weights can't be tuned |
| 2 | One index with a group filter | One index per role, as AWS recommends | Personal files and shared documents would need many copies | Our code, not AWS, enforces access |
| 3 | Load about 5% of hidden documents, plus the 177 hidden answers | None, or all | Real leak tests, and every question can be scored | A filter bug could show some hidden text; the second check covers it |
| 4 | Nemotron 3 Super | Gemma 4 31B, MiniMax M2.5 | Standard Bedrock API, enforced output format, about Gemma's price | Untested on this data; MiniMax is the backup at twice the price |
| 5 | DeepSeek v3.2 as judge | Nemotron judging itself | A different model is less likely to favor its own answers | Costs more than the answers |
| 6 | Index through CloudFormation | Wait for Terraform; create it by script | Works today, still managed by Terraform | Two tools for one resource |
| 7 | Fixed LangGraph flow | An agent that chooses its steps | Predictable cost, easy to test | Weak at multi-step research |
| 8 | One answer call that also judges "answerable" | A separate grading call | About half the cost | Relies on the model admitting it doesn't know |
| 9 | Chat and API in two tasks, API private | Both in one task | A break-in to the chat can't reach the data | About $0.75 more over 30 hours |
| 10 | Fargate behind CloudFront | App Runner; one EC2 server | Private entry point, no server to patch | More parts, and the load balancer costs money when idle |
| 11 | Cognito locally too | A separate local login | One login path to test | Local use needs internet |
| 12 | Nemotron reranks 20 documents | Small reranker on CPU; Cohere or Amazon reranker | The first result is right for 86% of questions instead of 68% ([comparison](SEARCH_COMPARISON.md)). The small one gained less and took 3.1 s. The others are not in `us-east-2` | About $0.0013 and 0.7 s more for each question |
| 13 | English text analyzer | Standard analyzer | Matches "running" with "run" | Can't be changed without a new index |
| 14 | DynamoDB for history and limits | PostgreSQL | No server, almost free | Only simple lookups |
| 15 | Loading is a command run by hand | Queue and workers | Right size for 26,000 files | Not automatic |

## 13. Open unknowns
| # | Unknown | Tested in | If the answer is bad |
|---|---|---|---|
| 1 | Does the filter work on text-only queries? AWS shows it only on a hybrid query | Stage 2: **yes** | |
| 2 | Does `$eq` match list items in all three query types? | Stage 2: **yes** | |
| 3 | Does the CloudFormation stack create, update and delete the index cleanly? | Stage 2: **create and delete yes, update no** | Han chose to never update an index, which the design doesn't need |
| 4 | Does Nemotron reliably follow the output format, with reasoning off? | Stage 2: **10 of 10 on short made-up prompts**, but only when the prompt lists every field. Without that, 4 of 10 answers with claims were complete. Stage 5: **no format errors in 60 real answers** | Try `low` reasoning, then MiniMax M2.5 |
| 5 | Does Streamlit sign-in work with Cognito, including sign-out when the token expires? | Stage 6: **sign-in and sign-out yes**, on the laptop. Signing out at expiry is tested offline only | Write a small sign-in step of our own |
| 6 | Are IDs such as `ENG-4824` found by keyword? | Stage 2: **yes**, with the English analyzer | |
| 7 | Is a reranker worth its delay? | Stage 4: **a small one on the CPU no, Nemotron yes** | |
| 8 | Are there enough model requests per minute on a new account? | Stage 2: **yes for Nemotron and DeepSeek**, 10,000 a minute each. Titan allows 6,000 requests and 300,000 tokens a minute, so embedding everything takes about 2 hours | Slow down evaluation runs |
| 9 | Do Streamlit's connections stay open through CloudFront and the load balancer? | Stage 8 | Raise the timeouts |
| 10 | Does `infra/app` destroy cleanly, including CloudFront's own network parts? | Stage 8 | Write the extra steps into the runbook before Stage 9 |

Already answered: writes are [strongly consistent](https://docs.aws.amazon.com/AmazonS3/latest/userguide/s3-vectors-ingesting-full-text-data.md), so deletions and access changes show up immediately. Stage 2 confirmed it. The evidence for the Stage 2 answers is in `tests/contract`.

## 14. LangChain and LangGraph
| Part | Uses | Why |
|---|---|---|
| Question flow | LangGraph | Clear steps, retries, and a test for each step |
| Text, vector and hybrid search | `langchain-aws` `AmazonS3Vectors` | Release 1.10.4 has all three with filters (checked in the [source](https://github.com/langchain-ai/langchain-aws/blob/main/libs/aws/langchain_aws/vectorstores/s3_vectors/base.py)) |
| Model and embedding calls | `langchain-aws` | Standard Converse and embedding calls |
| Access filter and second check | Our code | Security code should be short and readable |
| Chunking | Our code | The rules depend on each source |
| Bulk loading and re-sync | `boto3` | Needs saved vectors, exact keys and batches of 500 |
| Citation check, spending guard, metrics | Our code | Simple, and must be exact |

Three settings matter: automatic index creation is **off**; no search asks for more than 100 results, because the library reads only the first page; and question embeddings go through a small cache.

## 15. Chunking
Rules for every source:
- `content_field_names` lists the text fields in each document. Use them in that order.
- Aim for 500 tokens, but let the free test in Stage 3 choose between 300, 500 and 800.
- Split at the boundary in the table. Split a longer unit at paragraphs, then sentences. Join short units.
- No overlap, except one repeated message or turn in conversations. Stage 3 tests this choice.
- Every chunk starts with a header: source, container, title, date and section.

| Source | Split at | Real example |
|---|---|---|
| Slack | Messages (`Name: text`) | `partnerships`, "marketplace billing recon and iam": the turns by Eli, Tam, Rhea and Marcus stay whole |
| Gmail | Each email in the thread; header keeps From, Date and Subject | "Proof package & sanitization roadmap…": 5 emails, 5 or more chunks |
| Confluence | Headings, then paragraphs; a table stays whole if it fits | "Responder wellbeing and orchestration guide": "Overview", "Owner and escalation", "Escalation matrix" |
| Google Drive | Headings, then paragraphs | "Monarch Analytics — Before/After Inference Economics Synthesis": "Executive summary" with its cost list |
| Fireflies | Summary and topics together, then speaker turns | "Orbit Analytics — Vectorization throughput…": the meeting header and summary, then the discussion |
| GitHub | Description, release notes, then review comments in groups | PR 18449, "Implement KMS circuit breaker…": the description, then the comments by Sean, Rafael and Allison |
| Jira | Each field; comments in groups | INT-884422: "description", "steps to reproduce", "resolution" |
| Linear | Each field; short lists together | PM-394857: "requirements", "acceptance criteria", "launch checklist" |
| HubSpot | One chunk if it fits, with company, stage and owner in the header; otherwise by field | LatticeBeam Integrations: notes, timeline and blockers |

A sample suggests about 1,200 tokens per document on average, so expect 65,000-85,000 chunks.

**Tests that chunks are as expected**
- Free and automatic, on every selected document: each chunk has its header, is within the size limit and holds one document only; joining a document's chunks gives back all its text; overlap appears only where the rules say so.
- Fixed examples: one real document per source, with the expected chunks written out. Han reads these before paying for embeddings.
- Free keyword-search comparison on the 100 development questions: 300, 500 and 800 tokens, then the best size with the rules above against about 50 tokens of overlap everywhere. If results are close, use 500 tokens and the rules above.

## 16. Follow-up questions
1. **First question in a conversation:** searched exactly as typed. No model call.
2. **Later questions:** one model call sees the question and up to 5 earlier turns that pass the access recheck. It returns `{"standalone": true}` or a rewritten question.
3. **Standalone:** searched exactly as typed.
4. **Rewritten:** code checks that every ID, number and quoted name in the rewrite appears in the question or the earlier turns. If not, the rewrite is dropped and the question is searched as typed.
5. The answering model sees both versions.

If the rewrite fails, takes over 5 seconds or is too long, the question is also searched as typed. A rewritten question depends on the chunks behind the turns it used, so those are saved with the new turn too.

The rewrite call never sees documents. Search text over [1,024 characters](https://docs.aws.amazon.com/AmazonS3/latest/userguide/s3-vectors-limitations.md) is cut at a word; the embedding uses the full text.

Example: "Who approved it?" after a question about PR 18449 becomes "Who approved PR 18449, the KMS circuit breaker?"

## 17. Scaling
Only the smallest version is built. Costs are rough. They assume each active user asks one question every 5 minutes, 176 working hours a month, with hosting on all the time.

| Simultaneous users | Expected bottleneck | Change | Monthly cost | Trigger |
|---|---|---|---|---|
| 10 (2 questions a minute) | None | As built | $180 ($100 hosting, $80 models) | |
| 100 (20 a minute) | API CPU | 2-4 API tasks | $1,050 | CPU over 60%, or p95 over 15 s |
| 1,000 (200 a minute) | Model request limits | 10 or more API tasks, higher Bedrock limits, answer cache keyed by access groups | $9,000-10,000 | Throttling over 1% |

| Documents | Expected bottleneck | Change | Embedding, once | Index per month | Trigger |
|---|---|---|---|---|---|
| 26K (80K chunks) | None | As built | $1 | under $0.10 | |
| 512K (1.5M chunks) | Loading time | Parallel loading | $14 | about $1 | Loading takes over 2 hours |
| 5M (15M chunks) | Search speed and quality, re-sync | Queue and workers; split indexes by group | $135 | about $10 | Search p95 over 1 s, or lower recall |

One API task works on 30 questions at once, because they mostly wait for the models. In the load test (`tests/load`, with stand-ins as slow as the real services, 2 CPUs) it answered about 800 questions a minute, and up to 30 at once in 2.2 seconds. With 60 at once, half wait and it takes 4.3 seconds. The API scales from 1 to 2 tasks at 400 questions a minute per task, not on CPU, which stays low while waiting. The load balancer keeps each user on one chat task, because Streamlit holds the conversation in memory. The model's token limit per minute is not checked yet, and more tasks don't help once it is reached.

S3 Vectors allows [2 billion vectors per index and 2,500 writes a second](https://docs.aws.amazon.com/AmazonS3/latest/userguide/s3-vectors-limitations.md), so its limits are not the first problem.

## 18. What differs from the design notes
| Design notes | Now | Why |
|---|---|---|
| Gemma 4 31B | Nemotron 3 Super | Gemma 4 isn't on the standard Bedrock API |
| Hidden documents never loaded | About 5% loaded | Real leak tests; Han's choice |
| Sofia Ivanova, Jordan Blake | Ethan Park, Rohan Mehta | They have personal Drive files |
| Best 8 chunks, 3 per document | 24 chunks: up to 6 from each of the 5 best documents, then 1 from each other | Often the right document was found but not the passage with the answer ([results](ANSWER_RESULTS.md)) |
| Up to 3 days on AWS | 30 hours in total | Fits the budget |
| Chat and API in one task | Two tasks | Containers in one task share AWS permissions |
| `access_version` in each vector | Access hash in the manifest | Same purpose, less data |
| History only checked for its owner | Every chunk behind an answer rechecked | Old answers could outlive access |
| Filter added in Stage 6 | Stage 3 | Stage 4 tests it |
| 30 seconds per question | 60 seconds | Allows one retry |

## 19. Requirements check
| Requirement | Where |
|---|---|
| §1 Beat a keyword baseline, with numbers | 8, 10; Stages 3, 4, 7 |
| §1 Never show documents outside access | 5 |
| §1 Cite sources, admit gaps | 4, 6 |
| §1 Terraform, under $40 | 7, 10 |
| §2 Source, selection, fixed seed, metadata | 3 |
| §3 Login, one account per role, access table | 5 |
| §3 Uncovered documents hidden and reported | 5 (labels) |
| §3 Filter in every search type | 5, 8 |
| §3 Role only from the token | 4, 5 |
| §3 No hints about hidden documents | 4, 5 |
| §3 Evaluation account never deployed | 5, 11 |
| §4 Only from documents, a citation per claim | 6 |
| §4 Conflicts | 6 |
| §4 Ignore instructions in documents | 6, 9 |
| §4 Follow-ups | 16 |
| §4 Cache key includes groups | 17 (no answer cache is built) |
| §4 Streamlit calling the API | 1, 4 |
| §5 S3 Vectors, one index, three query types | 3, 14 |
| §5 `$eq` joined with `$or` | 5 |
| §5 1,024-character limit | 16 |
| §5 Versioned index name | 3 |
| §5 No NAT gateway, private load balancer | 1, 7 |
| §5 Structured logs, 3 days | 7, 9 |
| §6 Sets, metrics, judge, headline score | 20 |
| §7 Budget | 10 |

## 20. Evaluation
Evaluation runs the same graph as the app, with both roles' groups and the `evaluation` group. It uses the same filter and can't see the leak-test documents. Each result file holds the commit, config, corpus size, index version and cost.

- **Search metrics** (Recall@10, MRR@10): group the chunks found by document, keep each document's best rank, then score the top 10 documents.
- **Judging:** the benchmark's own correctness and per-fact prompts (MIT license, credited), called through Bedrock. This matches its `--no-correction` mode. Faithfulness uses our own prompt and checks each statement against the chunks it cites.
- **Headline score:** completeness if correct, otherwise 0. High-level questions are left out and shown beside it, together with the all-questions score.
- **Final 400:** search metrics for BM25, vector and hybrid. Answers and judging for the frozen setup only.
- **Judge check:** in Stage 5, a separate Claude agent marked 20 answers without seeing the judge's scores. Another marks 20 in Stage 7. Han looks at disagreements.
- **Held-back questions:** scripts read them, but reports for them show totals only until Stage 9 is final.
- **Speed targets:** median under 6 seconds, p95 under 15. Stage 5 measured 2.4 and 3.3 on the laptop.

## 21. Review findings
A fresh agent that didn't write the design reviewed it on 2026-12-23. All findings were fixed above or recorded as accepted risks.

| Severity | Found | Now |
|---|---|---|
| High | Chat and API shared one AWS role | Two tasks; the chat has no permissions (1, 7) |
| High | Old content could leak through history and the free-text conflict note | Every chunk behind an answer is rechecked; conflicts need citations (4, 5, 6) |
| High | Re-sync wasn't designed; leftover chunks could keep old access | Order, crash behavior and full comparison (3) |
| High | The spending guard could miss timeouts and hidden retries | Output limits, no hidden retries, full reservation kept (10) |
| High | The first call with an output format would always time out | `rag paid warmup` (6) |
| Medium | Streamlit needs a client secret; the login cookie outlives the token | Agreed exception used; sign-out at expiry (5, 7) |
| Medium | No CloudFront cache rule, no rule on shared Streamlit caches | Both added (1, 5) |
| Medium | Full-access scope undefined | Replaced by both roles' groups combined, always filtered (5, 20) |
| Medium | No single cost ledger; the guard can be bypassed | One ledger; bypass stated (10) |
| Medium | No automatic stop; teardown order and blockers missing | Scheduled stop and teardown steps (7) |
| Medium | A new index version could delete the old one | One stack per version (3) |
| Medium | One availability zone isn't supported in `us-east-1` | Doesn't apply in `us-east-2` (1) |
| Low | Missing owners, step times over the total, per-minute limit, AWS's opposite advice, ranking hints, non-random files | Fixed or stated (3, 5, 6, 7, 12) |
