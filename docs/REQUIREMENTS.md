# Requirements

Owner: Han · Agreed: 2026-12-23

## 1. Goal
Build an enterprise-style chatbot that answers employees' questions from internal company data. Treat the data as if it were a real company's.

**Success means:**
- Search beats a keyword-only baseline, with measured numbers for each improvement.
- Users never see documents outside their access.
- Answers cite their sources, and the bot says when the answer isn't in the data.
- It runs on AWS from Terraform, and total spending stays under $25.

**Not in scope:** real company data, live connectors to Slack or Gmail, single sign-on, mobile, an always-on public demo, the full 512K documents, model fine-tuning.

## 2. Data
| Item | Requirement |
|---|---|
| Source | EnterpriseRAG-Bench: a fictional company, Redwood Inference; nine source types |
| Input format | The repo's JSON files, not the release zips (the zips drop metadata) |
| Selection | About 26,000 documents: all 722 answer documents, 20,000 random, 5,000 lookalikes from the same folders |
| Reproducible | Fixed random seed; the same command gives the same selection |
| Metadata kept | Source, title, owner, people, container (channel, space, repo), dates, status, confidentiality, path |

## 3. Users and access
Login is required. There is one test account per role.

| | Engineer | Sales |
|---|---|---|
| GitHub, Linear, Jira | Yes | No |
| Slack | Engineering, incident, release and support channels | Sales, customer-success, marketing and partnerships channels |
| Confluence | Engineering, SRE, security and architecture spaces | Sales-enablement and customer-success spaces |
| Google Drive shared drives | `engineering`, `product`, `security-and-compliance` | `go-to-market`, `customer-success` |
| HubSpot | No | Yes |
| Fireflies | No | Sales, customer-success and partner calls |
| Gmail | Own mailbox only | Own mailbox only |
| Google Drive personal folders | Only if owner or collaborator | Only if owner or collaborator |
| Company-wide (handbook, policies, product docs, all-hands, announcements) | Yes | Yes |
| Confluence pages marked restricted | No | No |
| Finance, legal and people-ops content | No | No |

Proposed people: engineer is Sofia Ivanova (Engineering Manager), sales is Jordan Blake (Chief Revenue Officer). Both have mailboxes in the data. Han confirms these and the full folder mapping in Stage 1.

**Rules**
- A document no rule covers is **hidden** and reported, never shown.
- Access is a filter inside the search query, applied to text, vector and hybrid search alike.
- The role comes only from the verified login token, never from the request or the prompt.
- Citations, errors and logs must not reveal the title or existence of a hidden document.
- Evaluation uses a full-access account that exists only in local development and can't be deployed.

## 4. Chat behavior
- Answers only from retrieved documents, with a citation for each claim.
- Says plainly when the answer isn't in the documents the user can see.
- When documents conflict, uses the most recent or authoritative one and mentions the conflict.
- Ignores instructions written inside documents.
- Single questions first; follow-up questions from Stage 7.
- Questions that make sense alone are searched exactly as typed. Only follow-ups are rewritten, using the conversation and nothing else, keeping IDs, names and numbers exact. The answering model sees both versions.
- If answers are ever cached, the cache key includes the user's access groups.
- Interface: simple Streamlit web chat, calling the API.

## 5. Architecture
**Fixed by Han:** Amazon S3 Vectors for search, LangChain and LangGraph, AWS, Terraform, Streamlit, two roles with login, build locally first, $25 in total.

The rest of this section is a proposal. The agent confirms or improves it in `ARCHITECTURE.md`, which becomes the source of truth once approved.

| Layer | Local | AWS |
|---|---|---|
| Search | Amazon S3 Vectors, called from the laptop | The same index |
| Embeddings | Bedrock Titan Text Embeddings V2 | Same |
| Answers | Gemma 4 31B on Bedrock | Same |
| Judge | DeepSeek v3.2 on Bedrock | Not deployed |
| Reranker | Small open-source cross-encoder, on CPU | Same, in the API container |
| Orchestration | LangChain and LangGraph | Same |
| API | FastAPI | Fargate (ARM), one small task |
| Chat | Streamlit | Same Fargate task |
| Login | Cognito, test accounts | Cognito |
| Chat history | DynamoDB | DynamoDB |
| Entry point | localhost | CloudFront (HTTPS), then a private load balancer |
| Logs and traces | Structured JSON logs | CloudWatch, 3-day retention |

**Flow:** question → S3 Vectors hybrid search (BM25 and vectors), access-filtered → rerank → check the evidence → answer with citations, or refuse.

**Design rules**
- One search service: S3 Vectors in `ENHANCED` index mode, which is needed for full-text search and for filtering before the search.
- Each vector holds one chunk: the embedding, the chunk text as a full-text searchable field, and filterable metadata (document ID, source, dates, `allowed_groups`).
- Three query types from the same index: text only (the BM25 baseline), vector only, and hybrid. S3 Vectors merges hybrid results with Reciprocal Rank Fusion.
- `allowed_groups` is a list. Match it with `$eq` per group, joined with `$or`: AWS documents `$eq` as matching any list element, but doesn't say so for `$in`.
- A full-text query is limited to 1,024 characters, so shorten long questions before searching.
- One index per version, with the active name in config, so re-indexing never breaks search.
- S3 Vectors has no local version. The app runs locally, but search needs an internet connection and the `rag-dev` role.
- No NAT gateway. Fargate runs in public subnets with inbound traffic allowed only from the load balancer.
- The load balancer is private and reachable only through CloudFront.

## 6. Evaluation
| Set | Size | Use |
|---|---|---|
| Starter | 20 | Find problems; Han reads every answer |
| Development | 100, includes the 20 | Tune |
| Test | 400 | Held back; run once at the end |

Starter mix: 5 basic, 4 semantic, 2 intra-document, 2 project, 2 constrained, 2 not found, 1 conflicting, 1 completeness, 1 miscellaneous. The development set takes one fifth of every type.

| Metric | How it's calculated | LLM judge |
|---|---|---|
| Recall@10 | Answer documents in the top 10 ÷ answer documents expected | No |
| MRR@10 | Average of 1 ÷ rank of the first answer document; 0 if not in the top 10 | No |
| Document recall | Answer documents in the final cited list ÷ expected | No |
| Invalid extra documents | Cited documents that aren't in the answer key | No |
| Correctness | Agrees with the gold answer on key points and numbers: yes or no | Yes |
| Completeness | Required facts present ÷ required facts | Yes |
| Faithfulness | Claims supported by retrieved text ÷ claims made | Yes |
| Latency | Median and p95, per step and total | No |
| Cost per question | Tokens × price, for the app only (not the judge) | No |

**Headline score:** completeness if the answer is correct, otherwise 0, averaged.

**Also tracked:** refusals on "not found" questions, wrong refusals on the others, and access leaks (must be 0).

**Notes**
- The benchmark's own evaluator supports only OpenAI and Anthropic. Reuse its judge prompts and formulas (MIT license, with attribution) through a Bedrock client, matching its `--no-correction` mode.
- Questions with no answer documents are left out of recall, MRR and extra-document averages.
- Report the high-level questions separately; the selection may not contain enough to answer them.
- Always state the corpus size with a score. Scores on 26K documents can't be compared with the public leaderboard.
- With 20 questions, one question is worth 5 points. Don't draw conclusions from small differences.

## 7. Budget: $25 in total
| Item | Planned |
|---|---|
| Embeddings, once | $1 |
| Evaluation: ten runs of 20, four of 100 (one with faithfulness), one of 400 | $12 |
| S3 Vectors: loading, storage and queries | $0.50 |
| Fargate, load balancer and the rest of AWS hosting | $4 |
| **Planned total** | **$17.50** |
| Reserve | $7.50 |

These are estimates made on 2026-12-23. Stage 2 replaces them with checked prices. If money runs short, shrink the 400-question run first. AWS alerts can lag and don't stop spending, so the `rag paid` command is the real guard.

## 8. Decision log
| Date | Decision | Reason |
|---|---|---|
| 2026-12-23 | Build locally first, then AWS | Cheaper and quicker to change |
| 2026-12-23 | Two roles: engineer and sales | Enough to prove access control |
| 2026-12-23 | Streamlit, login only | Simple; the API matters more |
| 2026-12-23 | Terraform for all AWS resources | Repeatable, and easy to remove |
| 2026-12-23 | AWS for up to 3 days, then teardown | $25 limit |
| 2026-12-23 | S3 Vectors instead of OpenSearch | Han's choice. Hybrid search with BM25 was added on 2026-11-16; costs pennies; nothing to run or shut down |
| 2026-12-23 | The agent writes the system design and Han approves it before any code | Catch mistakes while they're cheap to fix |
| 2026-12-23 | Start with 20 questions, then 100, then 400 | Fix obvious problems cheaply |
