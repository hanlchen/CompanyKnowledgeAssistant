# Search comparison

All 25,722 documents, 94 development questions that have right documents. The numbers come from `results/search/` and `results/experiments/`.

| | Keyword | Semantic | Hybrid, equal weights (AWS's own) | **Hybrid, keyword counted double** |
|---|---|---|---|---|
| Right documents in the top 10 (Recall@10) | 83.5% | 72.4% | 84.9% | **86.7%** |
| Right documents in 12 chunks | 84.2% | 71.8% | 84.9% | **86.7%** |
| Right documents in 24 chunks | 89.1% | 77.8% | 88.1% | **91.8%** |
| MRR@10 | **0.752** | 0.583 | 0.720 | 0.734 |
| First right document in place 1 | **67%** | 48% | 65% | 66% |
| Median search time, from the laptop | 0.11 s | 0.11 s | 0.11 s | 0.12 s |

**Default: hybrid with keyword counted double, 24 chunks, at most 2 from one document.** It finds the most. Keyword search alone puts the first right document slightly higher.

Times don't include embedding the question.

## How many chunks
| Chunks | Right documents | Estimated tokens to read |
|---|---|---|
| 8 | 84.8% | 3,400 |
| 12 | 86.7% | 5,100 |
| 16 | 88.0% | 6,800 |
| **24** | **91.8%** | 10,300 |
| 30 | 92.0% | 12,900 |

More text can distract the answer model. Stage 5 compares answers with 12 and 24 chunks.

## Tried and dropped
| What | Result |
|---|---|
| Reranking 50 chunks with `ettin-reranker-32m-v1` | 88.0% in the top 10, 89.1% in 12 chunks, but 3.1 s for each question |
| Reranking 25 chunks, merged with the search order | 87.6% in 12 chunks for about 1.6 s. At 24 chunks it adds nothing |
| Smaller 8-bit versions of rerankers | The scores of one text depended on the others in its batch, so good results were partly luck |
| Rewording the question with AI | No gain: 86.7% in 12 chunks with and without it |

## Limits
- With 94 questions, differences of a few points may be chance. Compared with keyword search, the default finds more on 7 questions and less on 2 (top 10).
- About 30 setups were tried on these same questions, so the best one probably looks a little better than it is. The 400 held-back questions give the fair score in Stage 9.
- Questions worded differently from the document are still the weak spot: 64% in the top 10, the same as keyword search.

## Three wins and three losses
The place of the first right document:

| | Question | Keyword | Hybrid |
|---|---|---|---|
| Won | `qst_0093`: the founder's statement about keeping health data in the US | 34 | 6 |
| Won | `qst_0289`: the cause of the March 2026 east coast spike | 29 | 4 |
| Won | `qst_0140`: the minimum cache time-to-live | 5 | 1 |
| Lost | `qst_0209`: response targets for a small company's live chat helper | 1 | 16 |
| Lost | `qst_0197`: the first 60 to 90 minutes of a major outage | 2 | 7 |
| Lost | `qst_0466`: who volunteered as softball captain | 1 | 5 |

Hybrid loses when keyword search is right and semantic search ranks other documents higher.
