# Answer results

## Final test: the 400 held-back questions
Run once on 2026-12-26, with the setup frozen after Stage 7. The totals are in `results/answers/final-scores.json` and `results/search/*-400.json`.

| | 100 development questions | 400 held-back questions |
|---|---|---|
| Correct | 84% | 81.25% (325 of 400; 95% range 77% to 85%) |
| Wrong, given with confidence (target: at most 10%) | 9% | **15.5%, missed** (62 of 400; 95% range 12% to 19%) |
| Refused, although the answer exists | 7 of 96 | 13 of 384 |
| Refused, when there is no answer | 4 of 4 | 16 of 16 |
| Statements supported by their source | 93% | 94% |
| Right documents among those read | 89% | 87% |
| Main score, without high-level questions | 78.1% | 78.2% |

The chatbot refused less often than on the development questions, and was wrong more often instead. The weakest large group is questions worded differently from the document ("semantic"): 66 of 100 correct. Nothing is tuned after this test.

## 100 development questions
Answered by Nemotron 3 Super and judged by DeepSeek v3.2, over 25,722 documents. The 20 starter questions below are among them.

| | **24 chunks (used)** | 36 chunks | Keyword search only | Target |
|---|---|---|---|---|
| Correct | **84%** | 82% | 71% | at least 80% |
| Confidently wrong (answered, but not correct) | **9%** | 13% | 22% | at most 10% |
| Headline score, without the 2 high-level questions | **78%** | 75% | 66% | above keyword search |
| Statements supported by the source they cite | 93% | 91% | **94%** | |
| "Not found" questions refused | 4 of 4 | 4 of 4 | 4 of 4 | at least 3 of 4 |
| Refused although the answer exists | 7 of 96 | **5 of 96** | 7 of 96 | |
| Cost per question | $0.0031 | $0.0037 | **$0.0018** | |
| Median time | 2.2 s | 2.0 s | **1.1 s** | |

Results are in `results/answers`: `dev-1`, `dev-36` and `dev-keyword`.

- **Keyword search only** gives the best 24 keyword chunks, at most 2 of a document, straight to the same answer model. It is faster and cheaper, but wrong with confidence more than twice as often. Of the 21 questions where the two differ, our setup is right on 17. Chance alone would rarely do that (p = 0.007).

- **The judge:** a separate Claude agent marked 20 of the 80 new answers, 12 of them failures. It agreed with DeepSeek on 18. Over both checks that is 38 of 40.
- **Why 16 failed:** in 9 the right document was never read, in 4 the answer was wrong or incomplete, in 2 the chatbot refused with the right documents in front of it, and 1 needed counting.
- **Weakest type:** semantic questions, which describe something without naming it: 17 of 25 correct.
- **Runs differ:** between the two runs, 10 questions changed between correct and incorrect. A difference of 2 points means little.
- The search settings were chosen with these questions, so the 400 held-back questions give the fair score.

## Follow-up questions
Two sets of 10 conversations. The first was used to improve the rewriting. The second was written afterwards, so it is the fairer one. Code marks the answers, by exact names and numbers.

| | First set | **Second set** |
|---|---|---|
| Correct, all questions | 27 of 33 | **35 of 38** |
| Correct, and citing the expected document | 25 of 33 | **35 of 38** |
| Right document found, searched as typed | 1 of 20 | 5 of 24 |
| Right document found, after rewriting | 20 of 20 | **23 of 24** |

- **Main weakness:** the right document is read, but the answer comes from a similar one.
- **Before better rewrite rules**, the first set gave 25 of 33.
- **Tried and undone:** reading the documents behind the earlier answers first. The first set went from 27 to 31, but 2 of those 4 are in a conversation whose first question, which the change does not touch, happened to come out right this time. The second set stayed at 35 of 38. The rule set beforehand was to keep it only if the second set improved.

Results are in `results/answers`: `follow-ups-first`, `follow-ups`, `follow-ups-new-before`, and with the undone change `follow-ups-after` and `follow-ups-new-after`.

## 20 starter questions (Stage 5)
20 starter questions, answered by Nemotron 3 Super and judged by DeepSeek v3.2, over 25,722 documents.

| | 12 chunks | 24 chunks | **24 chunks, reading more of the best documents** |
|---|---|---|---|
| Correct | 8 | 10 | **15** |
| Headline score (completeness if correct, otherwise 0) | 38% | 48% | **70%** |
| Statements supported by the source they cite | 74% | 86% | **88%** |
| Refused although the answer exists | 4 | 1 | **0** |
| "Not found" questions refused | 2 of 2 | 2 of 2 | **2 of 2** |
| Median time | 1.7 s | 1.9 s | **2.4 s** |
| Cost per question | $0.0023 | $0.0031 | **$0.0031** |

Results are in `results/answers`: `starter-12-first`, `starter-24-first` and `starter-24`. Each has a readable `-scored.md`.

### What changed
In 8 of the first 10 failures, the chatbot had found the right document but not read a passage with the answer. It read at most 2 chunks of a document. Now it reads up to 6 chunks of each of the 5 best documents, then the best chunk of others.

On the 94 development questions that have a right document, the passage with the answer is now read for 87% of the expected facts, up from 63%. The right document is read slightly less often: 88.6% instead of 92.6%. The passage figure is an estimate that matches facts to passages by shared words (`results/experiments/read-more.json`).

### Is the judge right?
A separate Claude agent marked the first 24-chunk answers without seeing the scores. It agreed with DeepSeek on **20 of 20**. Neither has checked the newest answers against a second marker.

### The five that still fail
| Question | Cause | What happened |
|---|---|---|
| `qst_0450` | Question type | Asks for a count across 8 documents. Search brings only some of them, so the chatbot said 4. It should say it can't count |
| `qst_0374` | Search and answer | One of three documents wasn't read. It also took the settings from a different document and left out rollback triggers |
| `qst_0289` | Search | The right document ranked too low to be read. **Correct before the change** |
| `qst_0204` | Search | The right document isn't found. It answered about a different company |
| `qst_0209` | Search and answer | The right passage was read, but ranked low. It used a similar company's targets. **Correct before the change** |

In all five, the chatbot gave a wrong or incomplete answer with a real source, instead of saying it wasn't sure.

### Limits
- One question is worth 5 points, and the order from the reranker changes a little between runs. A second run could differ by a question or two.
- The change was designed after looking at these 20 failures, so 15 of 20 probably flatters it. Stage 7 uses 80 other questions.
- "Correct" compares the answer with the expected one. It doesn't measure how clearly it is written. Some answers are very short, such as "100ms".

### Five citations to check
| Question | Command |
|---|---|
| `qst_0068` | `uv run rag data show dsid_c7860fdbc17a48b0b6c5f9a0c5e3d054` |
| `qst_0389` | `uv run rag data show dsid_1d53445cc74b4d7db325cd585736f87f` |
| `qst_0391` | `uv run rag data show dsid_0b0595a6d39247ada6238d8311b587f8` |
| `qst_0338` | `uv run rag data show dsid_06682ba9559b4b2192ffe6dee7a7abba` |
| `qst_0313` | `uv run rag data show dsid_e9f22ba025e34bb6b7b8c61d26a38a19` |

The answers are in `results/answers/starter-24-scored.md`.
