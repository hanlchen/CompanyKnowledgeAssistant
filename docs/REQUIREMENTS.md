# Requirements

Owner: Han · Agreed: 2026-12-23

## 1. Goal
Build an enterprise-style chatbot that answers employees' questions from internal company data. Treat the data as if it were a real company's.

**Success means:**
- Search beats a keyword-only baseline, with measured numbers for each improvement.
- Users never see documents outside their access.
- Answers cite their sources, and the bot says when the answer isn't in the data.
- It runs on AWS from Terraform, and total spending stays under $40.

**Not in scope:** real company data, live connectors to Slack or Gmail, single sign-on, mobile, an always-on public demo, the full 512K documents, model fine-tuning.

## 2. Data
| Item | Requirement |
|---|---|
| Source | EnterpriseRAG-Bench: a fictional company, Redwood Inference; nine source types |
| Input format | The repo's JSON files, not the release zips (the zips drop metadata) |
| Selection | About 26,000 documents: all 722 answer documents, 20,000 random, 5,000 lookalikes from the same folders. Hidden answer documents can only be found by the evaluation account. About 5% of the hidden random and lookalike documents are loaded, as leak tests; visible documents replace the rest |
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

People: engineer is Ethan Park (Engineering Manager), sales is Rohan Mehta (Sales Development Representative). Both have a mailbox and personal Drive files in the data. The full folder mapping is in `ARCHITECTURE.md` section 5; Han confirms it in Stage 1.

**Rules**
- A document no rule covers is **hidden** and reported, never shown.
- Access is a filter inside the search query, applied to text, vector and hybrid search alike.
- The role comes only from the verified login token, never from the request or the prompt.
- Citations, errors and logs must not reveal the title or existence of a hidden document.
- Evaluation uses an account with both roles' access combined, plus the hidden answer documents. It exists only in local development and can't be deployed.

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
**Fixed by Han:** Amazon S3 Vectors for search, LangChain and LangGraph, AWS, Terraform, Streamlit, two roles with login, build locally first, $40 in total.

The rest of this section is a proposal. The agent confirms or improves it in `ARCHITECTURE.md`, which becomes the source of truth once approved.

| Layer | Local | AWS |
|---|---|---|
| Search | Amazon S3 Vectors, called from the laptop | The same index |
| Embeddings | Bedrock Titan Text Embeddings V2 | Same |
| Answers | NVIDIA Nemotron 3 Super 120B on Bedrock | Same |
| Judge | DeepSeek v3.2 on Bedrock | Not deployed |
| Orchestration | LangChain and LangGraph | Same |
| API | FastAPI | Fargate (ARM), one small task |
| Chat | Streamlit | Its own small Fargate task, with no AWS permissions |
| Login | Cognito, test accounts | Cognito |
| Chat history | DynamoDB | DynamoDB |
| Entry point | localhost | CloudFront (HTTPS), then a private load balancer |
| Logs and traces | Structured JSON logs | CloudWatch, 3-day retention |

**Flow:** question → S3 Vectors keyword and vector search, both access-filtered → merge, keyword counted double → Nemotron puts the best documents first → check the evidence → answer with citations, or refuse.

**Design rules**
- One search service: S3 Vectors in `ENHANCED` index mode, which is needed for full-text search and for filtering before the search.
- Each vector holds one chunk: the embedding, the chunk text as a full-text searchable field, and filterable metadata (document ID, source, dates, `allowed_groups`).
- Three query types from the same index: text only (the BM25 baseline), vector only, and hybrid. The chatbot merges keyword and vector results in code with Reciprocal Rank Fusion, because S3 Vectors counts both the same.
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
| Faithfulness | Claims supported by the chunks they cite ÷ claims made | Yes |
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

## 7. Budget: $40 in total
| Item | Planned |
|---|---|
| Embeddings and loading, once | $1.20 |
| Evaluation: three runs of 20, four of 100, one of 400 | $6.65 |
| Tests, local chat sessions and search experiments | $1.25 |
| AWS hosting, at most 30 hours, and the rest of AWS | $4.90 |
| **Planned total** | **$14.00** |
| Reserve | $26.00 |

These are the estimates for version 1, updated on 2026-12-25; `ARCHITECTURE.md` section 10 shows the working. Stage 2 replaces them with checked prices. If money runs short, shrink the 400-question run first. AWS alerts can lag and don't stop spending, so the `rag paid` command is the real guard.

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
| 2026-12-23 | Load about 5% of the documents hidden from both roles, labelled so no user can match them | Real leak tests. Replaces "hidden documents are never loaded" in the design notes |
| 2026-12-23 | The API is the security boundary: filter in the search query, plus a second check in code | AWS says metadata filters don't authorize requests |
| 2026-12-23 | Terraform creates the vector index through a small CloudFormation stack | The Terraform AWS provider has no full-text setting yet |
| 2026-12-23 | Local chat sessions start through `rag paid` with a dollar cap; the AWS app has a daily dollar cap | The app calls paid models too |
| 2026-12-23 | Host on AWS only for testing or when needed, then destroy | Replaces "up to 3 days"; saves budget |
| 2026-12-23 | Folder rules as proposed: product, design, devex and docs for engineer; Fireflies marketing for sales; social channels for everyone; the rest hidden | Han confirms the full list in Stage 1 |
| 2026-12-23 | A document's current folder decides access. `original_location` and `dataset_*` fields are never indexed or used | They reveal how the benchmark was built |
| 2026-12-23 | Personal Drive files match on exact full name of owner or collaborator | There are no per-user folders |
| 2026-12-23 | Don't add extra email for the test users | Little email is fine |
| 2026-12-23 | Hide any confidentiality value starting with "restricted"; a missing value counts as internal | The data has several variants |
| 2026-12-23 | Recheck access to cited documents whenever chat history is opened or used | History can outlive access |
| 2026-12-23 | Build the access filter in Stage 3; Stage 6 adds login and the full leak tests | Stage 4 already tests the filter |
| 2026-12-23 | Start with 12 chunks, at most 2 per document; compare 8, 12 and 16 | Some questions need up to 10 documents |
| 2026-12-23 | Drop the reranker if Stage 4 shows little gain for its delay | It may be slow on a small CPU |
| 2026-12-23 | Use 500-token chunks if the free BM25 test is close | BM25 alone may not suit vector search |
| 2026-12-23 | Conflicts: published beats draft, then newer wins, then wiki beats chat. Never compare with today's date | Some documents are dated in the future |
| 2026-12-23 | Use `langchain-aws` for search inside one module, with automatic index creation off | It now supports hybrid search with filters |
| 2026-12-23 | One of the four 100-question runs is a judged BM25 baseline | Stage 7 compares headline scores |
| 2026-12-23 | Final 400: search metrics for all three setups, answers and judging for the frozen setup only | Saves money |
| 2026-12-23 | Headline score excludes high-level questions; report them, and the all-questions score, beside it | The selection may not contain enough to answer them |
| 2026-12-23 | Report judge agreement over 40 hand-read answers (Stages 5 and 7); the 17 of 20 gate stays | 20 is weak evidence |
| 2026-12-23 | Login client without a secret if Streamlit supports it; otherwise one exception in an encrypted, private state bucket. Han sets the test passwords | Terraform stores generated secrets in its state |
| 2026-12-23 | Han runs the first apply with local state, then moves it to the bucket | The bucket can't store its own creation |
| 2026-12-23 | Region: `us-east-1` | The models are available there |
| 2026-12-23 | The agent may run search-only AWS tests with `rag-dev` after Han signs in | Chat model calls still need approval |
| 2026-12-23 | Reword the README in Stage 0 | It describes features that don't exist yet |
| 2026-12-23 | Answers come from NVIDIA Nemotron 3 Super 120B; MiniMax M2.5 is the backup | Gemma 4 isn't on the standard Bedrock API; Nemotron costs about the same |
| 2026-12-23 | Test people are Ethan Park (engineer) and Rohan Mehta (sales); all their personal Drive files are included | The first two had almost no personal Drive files |
| 2026-12-23 | Hidden answer documents are not loaded. The 5% leak tests come from the other hidden documents | Han's choice. Questions that need them are scored separately |
| 2026-12-23 | Test that chunks are as expected, and compare chunk overlap in Stage 3 | Han's choice; the tests are free |
| 2026-12-23 | Load the 177 hidden answer documents after all, visible only to the local evaluation account. Replaces the earlier decision | Without them only 72 of 100 development questions could be scored, and no completeness question |
| 2026-12-23 | Region: `us-east-2` (Ohio). Replaces `us-east-1` | AWS assigned it to Han's account. Same models, same prices |
| 2026-12-23 | Never update a search index in place; only create and delete. A change means a new index version | CloudFormation's update failed three times with "The security token included in the request is invalid", also with its own role. AWS rolled back cleanly each time |
| 2026-12-23 | Stay on the AWS Free plan | Sign-up credit pays for usage. The $25 limit still counts everything at full price |
| 2026-12-23 | Embed a 5% sample first, at 300, 500 and 800 tokens, and test it before embedding everything | Han's idea: a wrong chunk size then costs cents, not a full re-embedding |
| 2026-12-23 | 500-token chunks, repeating one message or turn in conversations | Results at 300, 500 and 800 were too close to call, for keyword search on everything and for hybrid on the sample |
| 2026-12-25 | Hybrid search runs keyword and vector search separately and counts keyword double | Han approved. It found 86.7% in the top 10; AWS's equal merge found 84.9%, keyword alone 83.5% |
| 2026-12-25 | Keep 24 chunks instead of 12; compare both on answers in Stage 5 | Han approved. 91.8% of the right documents instead of 86.7%. Raises the planned total from $16.60 to $19.10 |
| 2026-12-25 | No reranker and no AI rewording of first questions | Han approved. At 24 chunks reranking added nothing, and rewording never helped. **The reranker part was replaced the same day, see below** |
| 2026-12-25 | Nemotron reranks the 20 best documents. Search goes 100 chunks deep and merges by document | Han approved. 90.2% in the top 10 instead of 86.7%, and the first result is right for 86% of questions instead of 68%. Adds about $0.0013 and 0.7 s to each question, and raises the planned total from $19.10 to $21.60 |
| 2026-12-25 | Still no AI rewording of first questions | A better version (3 queries and a made-up passage) brought 93.8% into the top 20 instead of 92.6%, for 1.2 s more. That may be chance |
| 2026-12-25 | A separate Claude agent marks the 20 starter answers instead of Han. The bar stays at 17 of 20 | Han's request. The agent saw only the questions, expected answers and chatbot answers. It agreed with DeepSeek on 20 of 20 |
| 2026-12-25 | Keep DeepSeek v3.2 as the judge | Han asked for a stronger one. GLM 5 and Kimi are closed to new customers on Bedrock. Claude Sonnet 5.6 costs about 4 times more and needs new permissions. The 20 of 20 agreement made it unnecessary |
| 2026-12-25 | Judge faithfulness against the chunks a statement cites, not everything that was read | Stricter, and it tests the citations themselves. Also much cheaper |
| 2026-12-25 | Keep 24 chunks, not 12 | 10 of 20 correct instead of 8, and 1 wrong refusal instead of 4 |
| 2026-12-25 | Read up to 6 chunks of each of the 5 best documents, then the best chunk of others, 24 in all | Han approved. In 8 of 10 failures the right document was found but a passage with the answer wasn't read. It raised correct answers from 10 to 15 of 20 at the same cost |
| 2026-12-25 | Targets on the 100 development questions: at least 80% correct, and at most 10% confidently wrong (answered, but not correct) | Han approved. A confident wrong answer is worse than a refusal. The targets are not lowered if missed |
| 2026-12-25 | In Stage 7 a separate Claude agent marks 20 of the 80 new answers. Han looks at disagreements | Han approved, as in Stage 5 |
| 2026-12-25 | A run's spending limit is about twice its expected cost, not its theoretical worst case. Every call still sets aside its worst case first | The old limit for the final 400 questions was higher than the money left. A run that reaches its limit stops and reports what is missing |
| 2026-12-25 | Stay at 24 chunks, not 36 | Han approved the test. With 36, 82 of 100 were correct instead of 84, and 13% were confidently wrong instead of 9%. More text brought more wrong guesses |
| 2026-12-26 | JSON logs with a trace ID, step times, retries and cost. Thumbs up and down for each answer. `rag stats` shows them with warnings. A CloudWatch dashboard and alarms come in Stage 8 | Han's request. Plain text logs missed the requirement above |
| 2026-12-26 | Cache answers to repeated questions for a day, keyed by everything the model reads | Han's request. A changed document can never give an old answer, and nothing has to be cleared by hand |
| 2026-12-26 | One API server handles 30 questions at once, and the per-minute limit is in the database. In Stage 8 the API scales from 1 to 2 tasks, with users kept on one chat task | Han approved. Needed for about 200 users |
| 2026-12-26 | Free work in the approved plan goes on without asking. Paid runs are grouped into one list with a total limit. Han still runs Terraform and merges each stage | Han agreed, to finish faster |
| 2026-12-26 | Follow-up tests are marked by code, on exact names and numbers, not by the judge | Free, and it can't be too kind |
| 2026-12-26 | Follow-ups don't read the documents of earlier answers first. Han approved a test, and it was undone | 35 of 38 on new conversations with and without it |
| 2026-12-26 | The setup is final, and the 400-question run is prepared before Stage 8 is merged | Han decided. The run needs nothing from the AWS rehearsal. Its single results stay in `data/`, which Git ignores |
| 2027-01-01 | The total budget is $40 instead of $25 | Han decided. It leaves room for repeated runs in version 2. Each paid run still needs its own approval |
| 2027-01-01 | In the version 2 plan, step 3 (new embeddings) needs its own approval after step 2 | Han agreed. It is the most expensive step and the least certain to help. This doesn't approve version 2 itself |
