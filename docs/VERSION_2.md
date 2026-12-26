# Version 2: more correct answers

**Status: proposed on 2026-12-26. Nothing here is built or approved.** Version 1 keeps its final score: 81% correct, 15.5% confidently wrong. Work starts after Stage 9.

## Why search comes first
From the 94 development questions that have right documents (`results/answers/dev-1-scores.json`):

| The chatbot read | Questions | Correct |
|---|---|---|
| Every right document | 81 | 76 (94%) |
| Only some, or none | 13 | 2 (15%) |

In 9 of those 13 it read no right document at all:

| Where the document was lost | Questions | What could fix it |
|---|---|---|
| Neither search found it | 3 | Steps 1 and 2 |
| One search found it, but it fell out of the best 20 | 3 | Steps 1 and 2 |
| It was in the best 20, but wasn't read | 3 | Step 3 |

**What to expect:** if half of the misses are fixed, about 5 points more: 82% becomes about 87%. If all were fixed, about 92%. These are estimates from few questions, not promises.

## Questions to test with
The 400 held-back questions are used up, and 100 are too few to see a change of 3 points. A script splits the 400 once, evenly by type:
- **200 are opened.** With the 100, that makes 300 to develop with.
- **200 stay closed** for the final score of version 2. Nobody has seen their single results. They were part of version 1's totals, and the report says so.

## Steps
Each step has to pass its test before the next one is paid for. A step that fails is undone and reported.

| | Change | Test on the 300 | Expected cost |
|---|---|---|---|
| 0 | Split the questions. Measure version 1 on all 300 | None, this is the starting point | $1 |
| 1 | Cohere Embed v4 instead of Titan, on all documents, tested on the laptop before any change in AWS | Passes the search rule | $4 |
| 2 | Nemotron writes a short description of each document (people, project, topic in plain words), and both searches use it. First on 5% of the documents, to read the results | Passes the search rule | $11 |
| 3 | Rerank with a dedicated model (Cohere Rerank 3.5) instead of Nemotron | Passes the search rule | $1 |
| 4 | A second look before answering: does the source speak about the same company, project and date as the question? | Confidently wrong falls by at least 3 points, and correct doesn't fall | $2 |
| 5 | Load the new index. Run all 300, then the closed 200 once | Final score, whatever it is | $4 |

**The search rule:** the share of right documents read rises by at least 3 points, and the questions that got better outnumber those that got worse by more than chance (p below 0.05).

## Cost
About **$23**, on top of the $5.89 spent on models so far. Limits are about twice the expected cost, so the project limit would go from $25 to **$50**. Each paid run still needs its own approval, or a list with a total.

## Risks
- **Price and access:** $0.12 per million tokens for Embed v4 comes from price trackers, not from AWS, whose price page didn't show it. The free AWS plan may not include Cohere's models. Both are checked before step 1.
- **Region:** from Ohio, AWS may process Embed v4 calls in Virginia or Oregon. Rerank 3.5 isn't offered in Ohio at all, so step 3 would call another region.
- **Speed:** step 4 adds a model call, about 1 second.
- **Invented descriptions:** step 2 could add wrong facts. Descriptions are only used to find documents. The chatbot never reads or cites them.
- **Access:** a description gets the same access rule as its document, and the leak tests run again.

## Not in the plan
- Rewording the question, reranking 50 documents, and reading 36 chunks: tested in version 1, with little or no gain.
- A stronger answer model: with every right document read, 94% are already correct.
- Counting across many documents: it needs a different kind of search.

## What Han decides
1. This plan, as a new design approval in `docs/APPROVALS.md`.
2. The new limit of $50. `CLAUDE.md`, the requirements and the spending guard change only after that.
3. Opening 200 of the 400 questions.
