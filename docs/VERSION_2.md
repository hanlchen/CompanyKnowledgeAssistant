# Version 2: more correct answers

**Status: proposed on 2026-12-29, updated on 2027-01-01. Nothing here is built or approved.** Version 1 keeps its final score: 81% correct, 15.5% confidently wrong. Work starts after Stage 9.

## Target
On questions held back from development: **at least 87% correct, and at most 10% confidently wrong.** 90% would be a very good result. The total stays under **$40**.

**Why not 95%:** even when the chatbot reads every right document, it is correct 94% of the time. The best result we found for this benchmark is [91.2%](https://getunblocked.com/benchmarks/context/), reported by the vendor itself, on all 512K documents.

## Where the errors come from
From the 94 development questions that have right documents (`results/answers/dev-1-scores.json`):

| The chatbot read | Questions | Correct |
|---|---|---|
| Every right document | 81 | 76 (94%) |
| Only some, or none | 13 | 2 (15%) |

In 9 of those 13 it read no right document at all:
- **6 weren't among the 20 documents** that the reranker sees.
- **3 were among the 20, but weren't read.** With 36 chunks all three were read, and the answers were still wrong. So the right passage matters, not only the right document.
- **In 5 of the 9 the chatbot refused.** In the other 4 it gave a wrong answer.

The right documents are in the best 20 for 92.6%, and in the best 50 for 96.5% (`results/experiments/reword-several.json`).

## Questions to test with
100 questions are too few to see a change of 3 points. A script splits the 400 used questions once, evenly by type:
- **200 are opened.** With the 100, that makes 300 to develop with.
- **200 stay closed** for the final score. Nobody has seen their single results. They were part of version 1's totals, and the report says so. With 200 questions, the final score is only exact to about 5 points either way.

## Steps
The cheapest test comes first. Each step has to pass before the next one is paid for. A step that fails is undone and reported.

| | Change | Passes if | Expected cost |
|---|---|---|---|
| 0 | Split the questions. Run version 1 on the 200 opened ones | No test, this is the starting point | $1.00 |
| 1 | Cohere Rerank 3.5 scores up to 100 chunks and replaces Nemotron as reranker. The same scores show whether 50 is enough | The search rule. Then all 300 are answered and judged, and correct doesn't fall | $2.20 |
| 2 | Check and search again (below) | The answer rule | $2.40 |
| 3, **only with a separate approval** | Cohere Embed v4 instead of Titan, on all documents. Tested on the laptop before any new index in AWS | The search rule. Then as in step 1 | $5.60 |
| 4 | The closed 200, once | Final score, whatever it is | $1.60 |
| | **Total** | | **$12.80** |

**The search rule:** the share of right documents read rises by at least 3 points, and the share of answer passages read doesn't fall.

**The answer rule:** correct answers rise by at least 3 points, confidently wrong answers don't rise, and at most one more "not found" question is answered.

**Both rules:** the questions that got better outnumber those that got worse by more than chance (p below 0.05).

**After step 2, work stops.** The report shows the results of steps 1 and 2, and how many failures are still caused by search. If there are too few to gain 3 points, step 3 is skipped. Otherwise Han decides: step 3 needs its own approval, and approving this plan doesn't include it. Without step 3, the plan costs $7.20.

### Step 2: check and search again
1. Before answering, a model checks the sources. Do they cover every part of the question, for the same company, project and date?
2. If not, it writes up to two new searches, based on what is missing.
3. The new results are merged and reranked, and the chatbot answers or refuses. There is only one extra round.

Rewording every question didn't help in version 1. This is different, because it only happens when something is missing, and the model has seen what the first search found. It may still fail its test.

## Cost
| | |
|---|---|
| Spent on models so far (`docs/COSTS.md`) | $5.89 |
| This plan, with step 3 | $12.80 |
| Reserved for the AWS rehearsal and demo: 30 hours at most, images and logs | $4.60 |
| **Total** | **$23.29** |
| **Left of $40** | **$16.71** |

Without step 3, $22.31 is left. That leaves room for repeated runs, but it isn't a reason to add steps. Each paid run still needs its own approval, or a list with a total.

Prices from AWS's public price list, read on 2026-12-29: Embed v4 $0.12 per million tokens, Rerank 3.5 $0.002 per search of up to 100 chunks. Embedding everything assumes the 31.2 million tokens that Titan counted. Cohere may count differently.

A question would cost about $0.005 instead of $0.003.

## Risks
- **Access to Cohere:** its models are sold through AWS Marketplace, and the free AWS plan may not include them. One small call checks this before step 1. If Rerank 3.5 is refused, Amazon Rerank 1.0 is the backup, at half the price.
- **Region:** Rerank 3.5 [isn't offered in Ohio](https://docs.aws.amazon.com/bedrock/latest/userguide/rerank-supported.html), so the app would call Virginia. Embed v4 [works from Ohio](https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-cohere-embed-v4.html), but AWS may process it in another US region. The roles need new permissions, which Han applies.
- **Embeddings may not help:** in the [benchmark's paper](https://arxiv.org/html/2605.05253), a large OpenAI embedding model did worse than keyword search. That is why this step comes late.
- **Speed:** step 2 adds a model call to every question, and a second search to some. We measure it and report it.
- **Access:** the second search uses the same search module and the same filter. The model can't change who the user is. The leak tests run again with two rounds.

## Later, only with a new approval
- **A short AI description of each document**, used only for searching. It fits our weakest large group, questions worded differently from the document (66 of 100 correct). It costs about $11. That now fits in the budget, but it isn't part of this plan.
- **A stronger answer model.** It is needed to pass about 94%, but search loses more answers today.

## Not in the plan
- Rewording every question, and reading 36 chunks: tested in version 1, with little or no gain.
- Counting across many documents: it needs a different kind of search.

## What Han decides
1. Steps 0, 1, 2 and 4 and the target, as a new design approval in `docs/APPROVALS.md`. `ARCHITECTURE.md` and the build plan are updated after that, before any code.
2. Opening 200 of the 400 questions.
3. Using Cohere Rerank 3.5, and calling Virginia for it.
4. After step 2: whether to do step 3.
