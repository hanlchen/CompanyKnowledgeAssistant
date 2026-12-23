# Design notes (input, not the approved design)

These notes came out of the planning chat. They are a **starting point** for the agent's own design in `ARCHITECTURE.md`.

- Check them, question them and improve them. Don't copy them without review.
- The constraints in `REQUIREMENTS.md` are fixed. Everything here can change if the design explains why.
- AWS facts and prices were looked up on 2026-12-23. Confirm them against current AWS documentation.

## 1. Summary
One small web app, one API and one search index.
- A **loading job** on the laptop turns 26,000 documents into searchable chunks, each labelled with who may see it.
- The **chat app** finds chunks the signed-in user may see, has a model answer from them, checks the citations, and refuses if the evidence isn't there.
- The same code runs on the laptop and on AWS. Search, models and login are the same AWS services in both.

## 2. Where things run
```mermaid
flowchart TB
  U[User's browser] -->|HTTPS| CF[CloudFront]
  subgraph VPC
    ALB[Internal load balancer]
    subgraph Task[One Fargate task]
      ST[Streamlit chat]
      API[FastAPI + LangGraph + reranker]
    end
  end
  CF -->|VPC origin| ALB --> ST -->|localhost only| API
  ST -->|sign-in| COG[Cognito]
  API --> S3V[S3 Vectors index]
  API --> BR[Bedrock models]
  API --> DDB[DynamoDB chat history]
  API --> CW[CloudWatch logs]
  L[Laptop: loading job and evaluation] --> S3V
  L --> BR
```

| Terraform stack | Contains | Lifetime |
|---|---|---|
| `infra/base` | Budget alerts, state bucket, container registry, S3 vector bucket and index, Cognito user pool with its local-development client, DynamoDB table, `rag-dev` role | Whole project |
| `infra/app` | VPC, internal load balancer, CloudFront with a VPC origin, Fargate, the deployed Cognito client, task roles, logs | Up to 3 days |

**Network:** CloudFront is the only public entry point. The load balancer is private. The Fargate task has a public IP for outbound calls only, which avoids a NAT gateway; its security group accepts traffic only from the load balancer. Traffic from CloudFront to the load balancer is HTTP inside AWS, because HTTPS there needs a domain name.

## 3. Loading documents
```mermaid
flowchart LR
  A[Benchmark JSON] --> B[Select 26K] --> C[Normalize] --> D[Label access] --> E[Chunk] --> F[Embed] --> G[S3 Vectors]
```
- **Chunking:** about 500 tokens, split on natural boundaries: messages for Slack and email, speaker turns for transcripts, headings for wikis and docs, sections for tickets and CRM records. Every chunk starts with a short header (source, title, container, date), so it makes sense by itself. Expect roughly 80,000 chunks.
- **Repeatable:** a manifest stores a content hash and an access hash per document. Re-sync compares manifests:

| Change | Action |
|---|---|
| Text changed | Re-chunk, re-embed, replace, delete leftover chunks |
| Only access changed | Rewrite the metadata with the saved vectors; no embedding cost |
| Deleted | Delete all its chunks |

Access removals and deletions run first.

### Data in each vector
| Field | Example | Use |
|---|---|---|
| Key | `dsid_ab12…#0003` | Document ID and chunk number |
| Vector | 1,024 numbers | Semantic search |
| `text` | Chunk with its header | BM25 search, reranking, prompt |
| `allowed_groups` | `["engineering"]` | Access filter |
| `doc_id`, `source`, `container`, `title` | | Grouping and citations |
| `created_at`, `updated_at` | Numbers | Preferring newer documents |
| `status` | `published` | Conflicts and drafts |
| `access_version` | `3` | Finding stale labels |

Groups: `company`, `engineering`, `sales`, plus `user:<id>` for mailboxes and personal files. Hidden documents are **not loaded** into the index at all; they are only counted in the report.

## 4. Answering a question
```mermaid
flowchart TB
  Q[Question + verified token] --> R{Follow-up?}
  R -->|yes| W[Rewrite as a full question] --> S
  R -->|no| S[Hybrid search, access filter, top 50 chunks]
  S --> P[Second access check in code]
  P --> K[Rerank, keep best 8]
  K --> A[Model returns: answerable?, claims, citations]
  A --> V{Citations valid?}
  V -->|yes| O[Answer with sources]
  V -->|no, first time| A
  V -->|no, twice| X[Refuse]
  A -->|not answerable| X
```
1. **Rewrite** runs only on follow-ups. It sees earlier questions and answers, not earlier documents.
2. **Search** sends the question text and its embedding in one call. S3 Vectors merges BM25 and vector rankings.
3. **Second access check** drops any result whose groups don't match the user. It should never drop anything; if it does, it logs a security error.
4. **Rerank** runs a small cross-encoder on CPU, with at most 3 chunks per document.
5. **Answer** is one model call returning structured output: `answerable`, and a list of claims, each with chunk IDs.
6. **Citation check** is plain code: every claim cites a chunk that was in the prompt.

Limits per question: 2 answer calls, 8 chunks, about 8,000 input tokens, 30 seconds.

## 5. Access control
| Layer | What it does |
|---|---|
| Label | One config file maps folders, channels and owners to groups. No rule means hidden |
| Token | Cognito signs the user's group; the API verifies signature, expiry, issuer and audience |
| Search filter | Built only from the token, in one function every search must go through |
| Second check | Code compares each result with the user's groups |
| Citations | Only documents already shown to pass can be cited |

The filter is an `$or` of `$eq` tests, one per group the user has. The evaluation tool may search without a filter, but that code isn't included in the deployed container.

## 6. API
| Call | Purpose |
|---|---|
| `POST /chat` | `{conversation_id?, question}` → `{answer, answerable, citations[], conversation_id, trace_id}` |
| `GET /conversations/{id}` | History, for its owner only |
| `GET /health` | Load balancer check; calls no paid service |

The API isn't public: only Streamlit, in the same task, can reach it. Questions are limited to 1,000 characters. Each user gets 10 questions a minute and 100 a day.

**Chat history** (DynamoDB): key is user ID and conversation ID plus time. It stores the question, answer, citation IDs, tokens and cost, and is deleted after 7 days.

## 7. When things go wrong
| Failure | Behavior |
|---|---|
| Bedrock is slow or throttled | Two retries with backoff, then a clear "try again" message |
| S3 Vectors is unavailable | Error message. Never answers from the model's own knowledge |
| Reranker fails | Uses the hybrid order and logs it |
| Model output is malformed | One retry, then refuse |
| Token expired | Sign in again |
| No results | "I couldn't find this in the documents you can access" |
| Daily limit reached | Refuses new questions until the next day |

## 8. Security
| Risk | Protection |
|---|---|
| User sees a forbidden document | Section 5, with at least 30 automated leak tests |
| Instructions hidden in a document | Document text is marked as data; the model has no tools; output is checked by code |
| Refusals hint at hidden documents | Same wording whether a document is missing or hidden |
| Leaked keys | Short-lived credentials and task roles; no stored keys |
| Runaway spending | `rag paid` guard, daily question limit, budget alerts, teardown |
| Sensitive text in logs | Logs hold IDs, scores, timings and cost, not questions or document text |

## 9. Measuring
Every question gets a trace ID with time per step, chunk IDs and scores, tokens and cost. Evaluation calls the same LangGraph flow as the app, so scores describe the real system. Results are saved with commit, config, corpus size and index version.

**Targets, to be confirmed after Stage 5:** median answer under 6 seconds, p95 under 15 seconds, under $0.005 per question.

## 10. Proposed decisions
| # | Decision | Instead of | Why | Downside |
|---|---|---|---|---|
| 1 | S3 Vectors for BM25, vectors and merging | OpenSearch | Pennies, nothing to run | New feature; merge weights can't be tuned |
| 2 | One Fargate task holding chat and API, API private | Two public services | Cheaper, smaller attack surface | They scale together |
| 3 | Cognito for local work too | A separate local login | One login path to test and secure | Local work needs the internet |
| 4 | A fixed LangGraph flow | A free-roaming agent | Predictable cost, testable | Less able to do multi-step research |
| 5 | One structured answer call, checked by code | Separate grading and answering calls | About half the cost | Relies on the model judging "answerable" well |
| 6 | Hidden documents never loaded | Load and filter them | Can't leak what isn't there | Granting access later needs a load |
| 7 | Loading and re-sync are commands run by hand | Queue and workers | Right size for 26K files | Not automatic |
| 8 | Gemma 4 31B answers, DeepSeek v3.2 judges | Larger models | Fits $25; judge differs from the answerer | May be less accurate; checked by hand in Stage 5 |
| 9 | CloudFront address, no custom domain | Buying a domain | No cost | Long web address; HTTP inside AWS |

## 11. Unknowns, tested in Stage 2 before anything depends on them
1. Does the access filter work on **text-only** queries? The AWS page shows it only on a hybrid query.
2. Does Terraform support the enhanced index mode and full-text fields?
3. How soon does a deletion or access change show up in text search?
4. Are both models available in the chosen region with structured output?

If 1 fails, stop: the BM25 baseline and access design need a new decision.

## 12. How this would grow
| Need | Change |
|---|---|
| All 512K documents | Same design; load in parallel; about $12 for embeddings |
| Live company sources | Connectors, a queue and workers in front of the loading steps |
| More roles | New groups in the config and Cognito; no code change |
| Many users | Split chat and API, scale tasks, add caching |
| Company sign-on | Connect it to Cognito |

## 13. Testing locally
S3 Vectors, Bedrock and Cognito have no local version, so there are three levels:

| Level | What runs where | Needs AWS | Cost | When |
|---|---|---|---|---|
| 1. Offline tests | Everything on the laptop, with fakes for search, models and login, and about 200 sample documents | No | $0 | Every change, and in CI |
| 2. Local app | Chat (`localhost:8501`) and API (`localhost:8000`) on the laptop, calling the real index, models and login through `rag-dev` | Yes | Under $0.01 per question | Each stage, and Han's checks |
| 3. Local container | The same container AWS will run, started in Docker on the laptop | Yes | Same | Stage 8, before deploying |

- Search, models and login each sit behind one small interface, so a test can swap in a fake.
- The fake search does real keyword and vector matching in memory and applies the same access filter. It proves our code, **not** S3 Vectors' behavior.
- So a small set of **contract tests** runs against a separate test index in AWS: access filters on text, vector and hybrid queries, updates and deletes. They cost under a cent and run only when Han starts them.
- Sign-in works locally because Cognito accepts `http://localhost` as a return address for testing.
- The first level that tests CloudFront, the load balancer and the Fargate role is the Stage 8 rehearsal.
