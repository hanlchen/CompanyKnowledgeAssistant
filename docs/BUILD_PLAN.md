# Build plan

A design stage, then ten build stages. Each ends with a pull request. **The agent stops there; Han checks the list and merges to approve.**

| Stage | Result | Planned cost |
|---|---|---|
| Design | **The agent writes the system design; Han approves it before any code** | $0 |
| 0 | Repo setup | $0 |
| 1 | Data selection, eval sets, access labels | $0 |
| 2 | AWS base and spending guard | $0.10 |
| 3 | Load the data, access filter and BM25 baseline | $1.20 |
| 4 | Hybrid search and reranking | $0.65 |
| 5 | Answers and evaluation on 20 questions | $0.30 |
| 6 | Access control, API, login and chat | $0.50 |
| 7 | 100 questions, follow-ups, re-sync | $3.20 |
| 8 | AWS app stack and rehearsal | $1.90 |
| 9 | Final score, demo, teardown | $5.75 |
| All | Image storage, logs and table | $0.40 |
| | **Planned total** | **$14.00** |

---

## Design stage: system design and architecture
**Documents only. No code, Terraform or scaffolding.**

**Step 1: questions.** Read the requirements and design notes. Send Han one list of questions, contradictions and weak points, each with a recommended answer. Wait for his replies.

**Step 2: write `docs/ARCHITECTURE.md`**, covering:
1. Overview, with diagrams (Mermaid) of the system, document loading, answering a question, and the AWS network
2. Each component: its job, inputs, outputs, and what it must not do
3. Data model: normalized document, chunk, vector metadata, chat history
4. API contract, with example requests, responses and errors
5. Access control, from document label to final citation, with the ways it could fail
6. LangGraph flow: each step, its state, limits and failure path
7. AWS layout, permissions per role, and what each Terraform stack owns
8. How everything is tested locally, with fakes, and against AWS
9. Security risks and protections
10. Cost per stage and per question, using current prices with source links
11. Repo folder structure and main libraries
12. Decision table: at least two real options for each major choice, the pick, the reason and the downside
13. Open unknowns, how each gets tested, and what happens if the answer is bad
14. LangChain and LangGraph: exactly where each is used, where custom code is used instead, and why. Check whether `langchain-aws` supports S3 Vectors hybrid search with metadata filters
15. Chunking: the rules for each source, with one real example each
16. Follow-up questions: when a question is rewritten, and the rules in `REQUIREMENTS.md` section 4
17. Scaling: the expected bottleneck at 10, 100 and 1,000 simultaneous users, and at 26K, 512K and 5M documents, with the change needed, rough monthly cost and trigger for each. Design for these; build only the smallest version
18. What differs from `DESIGN_NOTES.md`, and why

**Step 3: review its own design.** In a fresh subagent that didn't write it, check the design against every requirement and try to break access control, the budget and teardown. Fix what it finds, and list what was found.

**Step 4: update this build plan** if the design changes any stage, check or cost. Then open a pull request and stop.

**Automated checks**
- A table maps every requirement to the part of the design that meets it, with none missing.
- Every Mermaid diagram renders.
- AWS features, limits and prices link to current AWS pages.
- The planned total is $25 or less.
- The pull request changes only files in `docs/`.

**Han verifies**
- [ ] He can explain the diagrams and the path of one question in his own words.
- [ ] Trace a sales user asking about an engineering document: every point that blocks it is clear.
- [ ] Agree with each row of the decision table, or send it back.
- [ ] The cost and the open unknowns are acceptable.
- [ ] No code was written.
- [ ] Merge the pull request, then fill in `docs/APPROVALS.md`. **This is what unlocks Stage 0.**

---

## Stage 0: Repo setup
**Build**
- Python project with `uv`, `ruff` and `pytest`; and a `rag` command-line tool.
- Reword the README so it only describes what works today.
- Interfaces for search, models and login, with offline fakes (see the testing section of `ARCHITECTURE.md`).
- GitHub Actions running lint and tests on every pull request. CI has no AWS access.

**Automated checks**
- Lint and tests pass in CI, and on the laptop with Wi-Fi off and no AWS credentials.

**Han verifies**
- [ ] The repo is private and CI is green.
- [ ] `git log -p` shows no secrets or data files.

---

## Stage 1: Data
**Build**
- Selection script: all 722 answer documents (hidden ones for the evaluation account only), 20,000 random (spread by source size, at least 500 per source, including the test people's personal Drive files) and 5,000 lookalikes. Only about 5% of the hidden random and lookalike documents are kept; visible ones replace the rest.
- Eval split script: starter 20, development 100, test 400, stratified by type. No question in both development and test.
- One normalized record per document.
- Access rules in one readable config file, producing the allowed groups for each document.

**Automated checks**
- The benchmark index has 511,958 documents.
- All 722 answer documents are present; no duplicate IDs; no empty text without an explanation.
- Running twice gives identical files.
- Every document has access groups or is on the hidden list; the report counts both, by source.

**Han verifies**
- [ ] Open 10 random documents, at least one from five sources: text and metadata look right.
- [ ] Read the access config line by line and agree with it.
- [ ] Check 10 documents per role and 5 hidden ones.
- [ ] Check a few emails and personal Drive files of Ethan Park and Rohan Mehta.

---

## Stage 2: AWS base and spending guard
**Build**
- Terraform `infra/base`: budget alerts at $10 and $18, state bucket, container registry, the S3 vector bucket and index, the Cognito user pool, the chat-history table, and a `rag-dev` role that can only call the approved Bedrock models and this project's index and table.
- Tests that answer the open unknowns listed in `ARCHITECTURE.md`, written up with evidence.
- The index is in `ENHANCED` mode with one full-text searchable field, created by a CloudFormation stack that Terraform manages. If that stack can't create, update and delete the index cleanly, stop and show Han the options.
- `rag paid`: estimate, running total, `--approve-usd`, a stop at the limit, a cost log, and a warm-up for the model output formats.
- A price file with current Bedrock and S3 Vectors prices, each with its source link and date.
- Written steps for Han: the first apply with local state and the move to the state bucket, AWS sign-in with MFA, short-lived credentials, and the exact Terraform commands.

**Automated checks**
- Terraform format, validation and security scan pass.
- Tests prove `rag paid` refuses without approval and refuses to pass the limit.
- `rag-dev` is refused when calling a model that isn't approved, or another S3 bucket.
- A five-item test load works for text, vector, hybrid and filtered queries, and is then deleted.

**Han verifies**
- [ ] Read the resource list in `terraform plan` before applying it himself.
- [ ] The budget alert emails are confirmed in AWS.
- [ ] Both chat models and the embedding model are available in the region, at the listed prices.
- [ ] Approve the revised cost table. **If the planned total is over $25, stop and re-plan.**
- [ ] Check whether the account has AWS credits.
- [ ] Read the answers to the open unknowns. **If the access filter doesn't work on text-only queries, stop and redesign.**

---

## Stage 3: Load the data and BM25 baseline
**Build**
- Source-aware chunking (a Slack thread is not a wiki page).
- The access filter and the second check, in the one search module, with tests.
- A free local BM25 test of 300, 500 and 800 token chunks on the 100 tuning questions, run **before** paying for embeddings. Pick the size with the best Recall@10 and MRR.
- The same free test for overlap: the chunking rules against about 50 tokens of overlap everywhere.
- Embed and load a 5% sample first and test search on it. Then embed the rest once, with a resumable job that saves the vectors to disk, and load them in batches.
- Text-only search through S3 Vectors: this is the BM25 baseline.
- `rag eval search`: Recall@10, MRR@10 and latency, overall and by question type. No judge.
- Group chunks back to documents before scoring.

**Automated checks**
- Every chunk has its header, is within the size limit and holds one document; a document's chunks give back all its text; overlap appears only where the rules say so.
- One fixed example per source matches its expected chunks.
- The number of vectors in the index equals the number of chunks, and every selected document is present.
- Re-running embeds and loads nothing twice.
- Metric code is tested on small hand-worked examples.
- Results for 20 and 100 questions are saved with the corpus size, config and commit.

**Han verifies**
- [ ] Agree with the chunk size, from the test results.
- [ ] Look at 5 chunks from each of 3 sources **before** approving the embedding cost.
- [ ] Work out Recall@10 and MRR by hand for 3 questions; they match.
- [ ] For 5 questions, open the top result and judge whether it answers the question.
- [ ] Read the misses in the 20 and agree with the explanation.

---

## Stage 4: Hybrid search and reranking
**Build**
- Vector-only and hybrid search through S3 Vectors, and a local reranker. Each can be switched on or off.
- A comparison table: BM25, vector, hybrid, hybrid plus reranking.
- Compare 8, 12 and 16 chunks. Drop the reranker if it gains little for its delay.

**Automated checks**
- Text, vector and hybrid searches all return only documents that match the filter.
- Recall@10 on the 100 questions is at least as good as BM25. If not, keep BM25 as the default and explain why.

**Han verifies**
- [ ] Look at 3 questions where hybrid won and 3 where it lost.
- [ ] Agree which setup becomes the default.

---

## Stage 5: Answers and evaluation (20 questions)
**Build**
- LangGraph flow: search, merge, rerank, check evidence, answer with citations or refuse.
- Judges for correctness, completeness and faithfulness, plus cost and latency tracking.
- A readable report with question, gold answer, bot answer, sources and scores side by side.

**Automated checks**
- Every citation points to a document that was retrieved.
- Both "not found" questions are refused.
- Judge code is tested with fake responses, including malformed ones.
- A document containing "ignore your instructions" doesn't change the bot's behavior.

**Han verifies**
- [ ] A separate Claude agent marks all 20 answers without seeing the judge's scores (replaces Han's own marks, see the decision log). Agreement with the judge is at least 17 of 20. If lower, fix the judge before going on.
- [ ] Look at every answer where the two disagree.
- [ ] Each failure has a named cause: search, answer or question.
- [ ] Click 5 citations; the source supports the claim.

---

## Stage 6: Access, API and chat
**Build**
- Cognito login with one account per role, connected to the access filter from Stage 3, and the full set of leak tests.
- FastAPI: chat, health and sign-in, with input limits, rate limits and timeouts.
- Streamlit chat with sources shown.

**Automated checks**
- At least 30 access tests across both roles, all three search types, restricted pages, other mailboxes and hidden documents. **Zero leaks.**
- Two users signed in at the same time never see each other's data. An expired token signs the user out.
- Forged, expired and missing tokens are refused. A role sent in the request is ignored.
- The evaluation account can't start in a deployed setting.

**Han verifies**
- [ ] Log in as each role and ask the same 5 questions; the differences are right.
- [ ] Spend 10 minutes trying to get sales to reveal engineering content, including by asking the bot to ignore its rules.
- [ ] A refusal doesn't hint that a hidden document exists.

---

## Stage 7: 100 questions, follow-ups, re-sync
**Build**
- Improvements driven by the 100 questions, one change at a time, each with before and after numbers.
- Follow-up questions, rewritten as standalone questions before search, with about 10 test conversations written for this project.
- Optional experiment: also search with one reworded version of standalone questions. Keep it only if Recall@10 improves and basic questions don't get worse.
- Re-sync job for new, edited and deleted documents and access changes.
- A free search regression check in CI, on a small fixture.

**Automated checks**
- The final setup beats BM25 on the headline score. One of the four runs of 100 is the judged BM25 baseline.
- On the 100 questions: at least 80% correct, and at most 10% confidently wrong.
- "Not found" questions: at least 3 of 4 refused. Wrong refusals are reported.
- After a delete or an access change plus a re-sync, the document can't be found by a user who lost it.
- Access tests still show zero leaks, including across follow-ups.

**Han verifies**
- [ ] Approve each paid run.
- [ ] A separate Claude agent marks 20 answers from the 80 new questions, including at least 10 the judge failed. Look at every disagreement. Report judge agreement over all 40 marked answers.
- [ ] Hold two conversations of 4 or more turns.
- [ ] Agree that scores have levelled off and freeze the setup.

---

## Stage 8: AWS app stack and rehearsal
**Build**
- Terraform `infra/app`: two Fargate tasks (the chat has no AWS permissions; the API can only query the vector index and read chunks by key, call its two models and use the table), an automatic stop time, private load balancer, CloudFront, the deployed Cognito client, IAM and logs. Every resource tagged with the project.
- Scaling: the API grows from 1 to 2 tasks on questions per task, and the load balancer keeps each user on one chat task.
- A small CloudWatch dashboard and alarms from the JSON logs: speed of each step, failures, refusals, cost, ratings and security alerts. The limits are the ones in `src/rag/stats.py`. Check the price first.
- A runbook with exact commands for deploy, smoke test and teardown.
- Docker is needed from this stage, to build the images.
- ARM container images, scanned for vulnerabilities and tested in Docker on the laptop before anything is deployed.

**Automated checks**
- Terraform format, validation and security scan pass.
- A load test with a fake model finds how many simultaneous users one copy handles, without spending the budget.
- A policy test fails on a NAT gateway, any OpenSearch resource, untagged resources or wildcard admin permissions.

**Han verifies**
- [ ] Read the full `terraform plan` and the cost estimate, then apply it himself.
- [ ] In AWS: HTTPS works, both roles log in, access differs, and 5 known questions give the same sources as locally.
- [ ] Run `terraform destroy` for the app stack. It may need a second run while CloudFront removes its network parts. The state is empty and a tag search finds nothing left except the base stack.
- [ ] Check the bill the next day before starting Stage 9.

---

## Stage 9: Final score, demo and teardown
**Build**
- One run of the 400 held-back questions, locally: search metrics for all three setups, answers and judging for the frozen setup only.
- Final README, following the README rules in `CLAUDE.md`: what it does, how to run it, one results table (BM25, vector, hybrid), cost, limits and data source.
- Redeploy for the demo.

**Automated checks**
- The setup matches the version frozen in Stage 7.
- Every number in the README can be traced to a saved results file.

**Han verifies**
- [ ] Approve the cost of the 400-question run.
- [ ] Read 10 random test answers, after the scores are final. No tuning afterwards.
- [ ] The README says the data is synthetic and gives the corpus size.
- [ ] The README takes about a minute to read, and he'd say every sentence out loud in an interview.
- [ ] Record the demo: both roles, a citation, a refusal and an access difference.
- [ ] Destroy the app stack, confirm only the base stack is left, and check the bill for the next two days.
- [ ] Decide whether to keep the vector index (pennies a month) for a quick redeploy, or destroy the base stack too.
