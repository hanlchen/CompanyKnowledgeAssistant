# Keyword search baseline

Keyword search (BM25) in Amazon S3 Vectors, on all 25,722 documents (89,479 chunks of up to 500 tokens). Later search methods must beat it. The numbers come from `results/search/keyword-20.json` and `keyword-100.json`.

| | 20 starter questions | 100 development questions |
|---|---|---|
| Questions that have right documents | 18 | 94 |
| Right documents found in the top 10 (Recall@10) | 85.4% | 83.5% |
| MRR@10 | 0.761 | 0.752 |
| First right document in place 1 | 67% | 67% |
| In the top 3 | 83% | 84% |
| In the top 10 | 89% | 86% |
| Median search time, from the laptop | 0.23 s | 0.12 s |

The 20 are part of the 100. The first searches of a run are slower.

By question type, keyword search is weakest on questions worded differently from the document ("semantic": 64%) and on questions that need many documents ("completeness": 54%, only 4 questions).

## The misses in the 20
Three of the 18 questions miss at least one right document. The reasons are my reading of the questions and the document titles.

| Question | Where the right documents ranked | Likely reason |
|---|---|---|
| `qst_0450`: how many sales calls mention a data residency requirement? | 1, 2, 10, 13, 33, 52, and two not in the first 100 chunks | It needs 8 documents, and calls describe the need in different words. A counting question is hard for any top-10 search |
| `qst_0289`: why did a deployment start "cutting off live generated replies"? | 29 | The ticket says "truncated completions" and "session stall" |
| `qst_0204`: next steps for a "mid market product analytics SaaS" | 14 | The question describes the customer without its name, and many customers fit |

## Check the scores by hand
Recall@10 is the right documents in the top 10, divided by all the right documents. The MRR part is 1 divided by the place of the first right document, or 0 if it isn't in the top 10.

| Question | Right documents | Their places |
|---|---|---|
| `qst_0146` | 1 | 2 |
| `qst_0450` | 8 | 1, 2, 10, 13, 33, 52, two not found |
| `qst_0289` | 1 | 29 |

The saved answers are under `recall_by_question` and `first_place_by_question` in `keyword-20.json`.

## Judge five top results
Open each with `uv run rag data show <document>`. Does it answer the question?

| Question | Top document |
|---|---|
| What is the default wait time of the new tool-call batching invoker, and how do hosted and dedicated tiers differ? | `dsid_c7860fdbc17a48b0b6c5f9a0c5e3d054` |
| What stops oscillations in the new GPU scratch memory allocator? | `dsid_caf02469a41c46cf8387713b83c628f3` |
| After Console v4.3.2, why did saved dashboard filter presets revert, and what fixed it? | `dsid_1d53445cc74b4d7db325cd585736f87f` |
| Who owns the mixed-priority cgroup and soft-quota playbook, and how do you contact them? | `dsid_06682ba9559b4b2192ffe6dee7a7abba` |
| What minimum cache time-to-live was added to the policy recommendation service? | `dsid_cad53070d5b046c0b1bdca8bee87163d` |

The benchmark counts the first four as right. For the last one, its right document is in place 5.
