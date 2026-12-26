# Search comparison

All 25,722 documents, 94 development questions that have right documents. The numbers come from `results/search/` and `results/experiments/`.

| | Keyword | Semantic | Hybrid, equal weights (AWS's own) | Our hybrid | **Our hybrid + Nemotron** |
|---|---|---|---|---|---|
| Right documents in the top 10 (Recall@10) | 83.5% | 72.4% | 84.9% | 86.7% | **90.2%** |
| Right documents in 12 chunks | 84.2% | 71.8% | 84.9% | 89.0% | **91.2%** |
| Right documents in 24 chunks | 89.1% | 77.8% | 88.1% | **92.6%** | **92.6%** |
| MRR@10 | 0.752 | 0.583 | 0.720 | 0.747 | **0.874** |
| First result is right | 67% | 48% | 65% | 68% | **86%** |
| Reworded questions, top 10 | 64% | 48% | 60% | 68% | **76%** |
| Median time | 0.11 s | 0.11 s | 0.11 s | 0.12 s | about 0.8 s |
| Added cost per question | | | | | $0.0013 |

**Default: our hybrid + Nemotron, 24 chunks, at most 2 from one document.**

1. Keyword and semantic search each return 100 chunks, only from documents the user may read.
2. They are merged by document, with keyword counted double. The best 20 documents stay.
3. Nemotron reads the best chunk of each and lists 10, best first. The rest follow in search order. If it fails or takes over 5 seconds, the search order is used.

The Nemotron column was measured in one paid run. Its picks were then replayed through the final code, which made the same 94 lists of candidates. The search times don't include embedding the question. Nemotron took 0.67 s for the middle question and 1.75 s for the slowest.

## Tried and dropped
| What | Result |
|---|---|
| Nemotron picking from 50 documents | 89.8% in the top 10, 81% first. No better, and costs $0.0033 instead of $0.0013 |
| The same with only the first 600 characters of each | 87.6% in the top 10 |
| Reranking 50 chunks on the laptop with `ettin-reranker-32m-v1` | 88.0% in the top 10, but 3.1 s for each question |
| Smaller 8-bit versions of rerankers | The scores of one text depended on the others in its batch, so good results were partly luck |
| Rewording the question once with AI | 85.7% in the top 10. It mostly shortened the question |
| Three rewordings and a made-up passage | 93.8% in the top 20 instead of 92.6%, for 1.2 s more. 3 questions better, 2 worse |

## Limits
- With 94 questions, a few points may be chance. Compared with the hybrid before this change, the true change in the top 10 is probably between 2 points worse and 9 points better. The rise in first results is much larger.
- About 90 setups were tried on these same questions, so the best one probably looks better than it is. The 400 held-back questions give the fair score in Stage 9.
- Six questions still miss their only right document. It isn't among the 20 that Nemotron sees: `qst_0204`, `qst_0207`, `qst_0214`, `qst_0234`, `qst_0247` and `qst_0297`. Most describe things in words the document doesn't use.
- These figures count the right document, not the passage with the answer. Stage 5 found that the passage was often missing, and changed what the chatbot reads. See [the answer results](ANSWER_RESULTS.md).

## Three wins and three losses
The place of the first right document:

| | Question | Keyword | Default |
|---|---|---|---|
| Won | `qst_0178`: the pass rate for stepping down to low bit math | 43 | 1 |
| Won | `qst_0016`: how long contractor access lasts by default | 16 | 1 |
| Won | `qst_0254`: account notes for a two-person developer shop | 12 | 2 |
| Lost | `qst_0204`: next steps for a product analytics company | 14 | not in the 20 |
| Lost | `qst_0049`: the BrightPath marketplace pilot | 3 | 11 |
| Lost | `qst_0068`: the wait time of the tool-call batching invoker | 1 | 8 |
