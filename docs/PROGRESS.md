# Progress

| Stage | Status | Pull request | Date approved |
|---|---|---|---|
| Design: system design | Approved | [#1](https://github.com/hanlchen/CompanyKnowledgeAssistant/pull/1) | 2026-12-23 |
| 0 Repo setup | Approved | [#2](https://github.com/hanlchen/CompanyKnowledgeAssistant/pull/2) | 2026-12-23 |
| 1 Data | Approved | [#3](https://github.com/hanlchen/CompanyKnowledgeAssistant/pull/3) | 2026-12-23 |
| 2 AWS base and spending guard | Approved | [#4](https://github.com/hanlchen/CompanyKnowledgeAssistant/pull/4) | 2026-12-23 |
| 3 Load the data and BM25 baseline | Approved | [#5](https://github.com/hanlchen/CompanyKnowledgeAssistant/pull/5) | 2026-12-24 |
| 4 Hybrid search and reranking | Approved | [#6](https://github.com/hanlchen/CompanyKnowledgeAssistant/pull/6) | 2026-12-25 |
| 5 Answers and evaluation (20 questions) | Approved | [#7](https://github.com/hanlchen/CompanyKnowledgeAssistant/pull/7) | 2026-12-25 |
| 6 Access, API and chat | Approved | [#8](https://github.com/hanlchen/CompanyKnowledgeAssistant/pull/8) | 2026-12-25 |
| 7 Scale to 100 questions, follow-ups, re-sync | Approved | [#9](https://github.com/hanlchen/CompanyKnowledgeAssistant/pull/9) | 2026-12-26 |
| 8 AWS app stack and rehearsal | Merged 2026-12-26 | [#10](https://github.com/hanlchen/CompanyKnowledgeAssistant/pull/10) | |
| 9 Final score, demo and teardown | Final score done. Demo, teardown check and 10 answers open | [#11](https://github.com/hanlchen/CompanyKnowledgeAssistant/pull/11) | |

## Notes for the next session
- Stage 0: the fakes are in `tests/fakes.py`, with 20 made-up documents in `tests/fixtures/documents.json`. Grow these towards 200 as later stages need them.
- The search interface requires a filter on every query. The code that builds it from a user's groups comes in Stage 3.
- `docs/APPROVALS.md` has no design version yet. Han can add `019468b`.
- Stage 1: `uv run rag data build` writes `data/` in about 12 seconds. The seed is in `config/data.yaml`; changing it changes every set.
- Stage 3's access code must refuse the groups `hidden` and `evaluation` for normal users.
- Stage 2: the base is applied and its state is in the bucket. `uv run pytest tests/contract` tests real AWS for a fraction of a cent. It needs Han's sign-in: `aws login --profile rag-admin`.
- Every prompt must list all fields of its reply format. Otherwise Nemotron can leave one out and write blank lines until the length limit.
- LangChain ignores its own `reasoning_effort` setting for Nemotron, so `reasoning_effort: none` is sent as an extra model field.
- Stage 3: all 89,479 chunks are embedded in `data/vectors.sqlite` and loaded into `docs-v1`. Keep that file: making it again costs about $0.62. `data/loaded.sqlite` records what is loaded.
- `uv run rag eval search` measures the real index. The results and the misses are in `docs/SEARCH_BASELINE.md`.
- Some documents have a date that contradicts the dates in their text. This matters for "the newer document wins".
- Stage 4: the chatbot uses `hybrid`, then `rerank`, both in `rag.search`. Give the reranker a client with its own `TIMEOUT`. `uv run rag paid eval-rerank` measures it again for about $0.13. The results and what was dropped are in `docs/SEARCH_COMPARISON.md`.
- Stage 5: `rag.answer.graph.build` answers one question: `hybrid`, `rerank`, `read_more`, answer, check citations. `keep` is only used to compare searches. Results and causes are in `docs/ANSWER_RESULTS.md`.
- Search tests must check that the passage with the answer is read, not only the right document.
- Stage 6: `uv run rag paid chat --approve-usd <amount>` runs the API and the chat on the laptop, at most $0.50 a session. It needs `.streamlit/secrets.toml`, which Han writes with `infra/base/write_login_file.sh`. Never print that file.
- To stop a chat that runs in the background, send its process a normal stop signal, or its cost isn't recorded.
- Stage 7: `rag.answer.followup` rewrites follow-ups and `rag.api.history` keeps conversations. `uv run rag paid follow-ups` holds the 10 conversations in `tests/fixtures/conversations.yaml`.
- Stage 7: after new data, run `uv run rag sync` (free, removals only), then `uv run rag paid sync`. Reading the index takes about 20 seconds.
- Stage 7: nobody has used follow-ups, thumbs or the cache in a browser yet. The role comparison and the 10-minute break attempt of Stage 6 are open too. Do all of them before the app goes on AWS.
- Stage 8: `rag.api.serve` starts the API on the laptop and in the container. `docs/DEPLOY.md` has every command for Han. `tests/offline/test_infra.py` holds the AWS rules.
- Stage 8: the load test: start `tests/load/server.py` inside the image, then `uv run python tests/load/run.py <token file>`.
- Stage 8: before scaling, check Nemotron's limit on tokens a minute.
- Stage 7: a run's limit is now about twice its likely cost. `uv run rag stats` shows the chat's speed, cost, failures and ratings from `data/logs/chat.jsonl`, with warnings. Log through `rag.logs.event`, and never log text.
