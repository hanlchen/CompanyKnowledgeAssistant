# Progress

| Stage | Status | Pull request | Date approved |
|---|---|---|---|
| Design: system design | Approved | [#1](https://github.com/hanlchen/CompanyKnowledgeAssistant/pull/1) | 2026-12-23 |
| 0 Repo setup | Waiting for Han's review | [#2](https://github.com/hanlchen/CompanyKnowledgeAssistant/pull/2) | |
| 1 Data | Not started | | |
| 2 AWS base and spending guard | Not started | | |
| 3 Load the data and BM25 baseline | Not started | | |
| 4 Hybrid search and reranking | Not started | | |
| 5 Answers and evaluation (20 questions) | Not started | | |
| 6 Access, API and chat | Not started | | |
| 7 Scale to 100 questions, follow-ups, re-sync | Not started | | |
| 8 AWS app stack and rehearsal | Not started | | |
| 9 Final score, demo and teardown | Not started | | |

## Notes for the next session
- Stage 0: the fakes are in `tests/fakes.py`, with 20 made-up documents in `tests/fixtures/documents.json`. Grow these towards 200 as later stages need them.
- The search interface requires a filter on every query. The code that builds it from a user's groups comes in Stage 3.
- `docs/APPROVALS.md` has no design version yet. Han can add `019468b`.
