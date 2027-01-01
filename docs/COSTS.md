# Costs

Limit: **$40.00**, raised from $25 on 2027-01-01. Budget alerts at $10, $18 and $30.

`rag paid` writes this table. A run marked "not finished" counts at its full estimate.

| Date | Stage | What ran | Tokens in / out | Estimated | Actual | Total so far |
|---|---|---|---|---|---|---|
| 2026-12-23 | 2 | Model warm-up | 1,049 / 1,407 | $0.0111 | $0.0012 | $0.0012 |
| 2026-12-23 | 2 | Model warm-up | 1,049 / 1,407 | $0.0111 | $0.0012 | $0.0024 |
| 2026-12-23 | 2 | Model warm-up | 2,004 / 340 | $0.0180 | $0.0009 | $0.0033 |
| 2026-12-23 | 3 | Embed the 5% sample | 5,002,730 / 0 | $0.1568 | $0.1002 | $0.1035 |
| 2026-12-24 | 3 | Load the 5% sample | 0 / 0 | $0.0068 | $0.0057 | $0.1092 |
| 2026-12-24 | 3 | Embed all chunks | 31,224,895 / 0 | $0.9815 | $0.6245 | $0.7337 |
| 2026-12-24 | 3 | Load all chunks | 0 / 0 | $0.1219 | $0.1016 | $0.8353 |
| 2026-12-24 | 4 | Reword the development questions | 20,942 / 2,510 | $0.0349 | $0.0046 | $0.8399 |
| 2026-12-25 | 4 | Try Nemotron as a reranker on 10 questions | 299,660 / 242 | $0.1830 | $0.0452 | $0.8851 |
| 2026-12-25 | 4 | Try Nemotron as a reranker on 94 questions | 2,817,266 / 7,012 | $1.7172 | $0.4272 | $1.3123 |
| 2026-12-25 | 4 | Try Nemotron as a reranker, top 20, 94 questions | 825,651 / 3,536 | $0.5184 | $0.1262 | $1.4385 |
| 2026-12-25 | 4 | Reword the development questions, several ways | 51,580 / 12,807 | $0.0707 | $0.0147 | $1.4532 |
| 2026-12-25 | 5 | Model warm-up | 1,044 / 75 | $0.0046 | $0.0003 | $1.4535 |
| 2026-12-25 | 5 | Instructions inside documents | 1,243 / 111 | $0.0052 | $0.0003 | $1.4538 |
| 2026-12-25 | 5 | Instructions inside documents | 2,941 / 214 | $0.0106 | $0.0006 | $1.4544 |
| 2026-12-25 | 5 | Instructions inside documents, fix: second-look | 4,018 / 276 | $0.0241 | $0.0008 | $1.4552 |
| 2026-12-25 | 5 | Instructions inside documents, fix: reasoning | 2,941 / 222 | $0.0241 | $0.0006 | $1.4558 |
| 2026-12-25 | 5 | Instructions inside documents, fix: rules-last | 5,149 / 242 | $0.0241 | $0.0010 | $1.4568 |
| 2026-12-25 | 5 | Answer the 20 starter questions, 24 chunks | 399,974 / 2,312 | $0.4380 | $0.0615 | $1.5183 |
| 2026-12-25 | 5 | Answer the 20 starter questions, 12 chunks | 296,536 / 2,318 | $0.3188 | $0.0460 | $1.5643 |
| 2026-12-25 | 5 | Judge the 20 starter answers, 24 chunks | 49,899 / 1,880 | $0.7422 | $0.0345 | $1.5988 |
| 2026-12-25 | 5 | Judge the 20 starter answers, 12 chunks | 50,010 / 1,788 | $0.7249 | $0.0344 | $1.6332 |
| 2026-12-26 | 5 | Instructions inside documents | 5,305 / 226 | $0.0243 | $0.0010 | $1.6342 |
| 2026-12-26 | 5 | Answer the 20 starter questions, 24 chunks | 396,273 / 2,517 | $0.5035 | $0.0611 | $1.6953 |
| 2026-12-26 | 5 | Judge the 20 starter answers, 24 chunks | 59,127 / 1,955 | $0.7997 | $0.0403 | $1.7356 |
| 2026-12-26 | 6 | Local chat session | 94,121 / 497 | $0.50 | $0.0145 | $1.7501 |
| 2026-12-26 | 7 | Model warm-up | 1,190 / 75 | $0.0047 | $0.0003 | $1.7504 |
| 2026-12-26 | 7 | Answer 100 questions: dev-1 | 1,996,773 / 16,004 | $0.7817 | $0.3100 | $2.0604 |
| 2026-12-26 | 7 | Judge 100 answers: dev-1 | 343,350 / 9,909 | $0.8225 | $0.2313 | $2.2917 |
| 2026-12-26 | 7 | Answer 100 questions: dev-36 | 2,420,199 / 13,592 | $0.9812 | $0.3719 | $2.6636 |
| 2026-12-26 | 7 | Judge 100 answers: dev-36 | 333,801 / 9,856 | $0.8104 | $0.2252 | $2.8888 |
| 2026-12-26 | 7 | Answer 100 questions: dev-keyword | 1,172,058 / 10,405 | $0.7817 | $0.1826 | $3.0714 |
| 2026-12-26 | 7 | Judge 100 answers: dev-keyword | 324,966 / 10,063 | $0.7965 | $0.2201 | $3.2915 |
| 2026-12-26 | 7 | Hold 10 conversations: follow-ups | 664,050 / 2,904 | $0.2748 | $0.1014 | $3.3929 |
| 2026-12-26 | 7 | Hold 10 conversations: follow-ups | 662,793 / 2,896 | $0.2748 | $0.1013 | $3.4942 |
| 2026-12-26 | 7 | Local chat session | 644 / 50 | $0.50 | $0.0002 | $3.4944 |
| 2026-12-26 | 7 | Hold 10 conversations: follow-ups-new-before | 784,684 / 3,664 | $0.3164 | $0.1200 | $3.6144 |
| 2026-12-26 | 7 | Hold 10 conversations: follow-ups-after | 662,013 / 2,897 | $0.2748 | $0.1012 | $3.7156 |
| 2026-12-26 | 7 | Hold 10 conversations: follow-ups-new-after | 784,110 / 3,634 | $0.3164 | $0.1200 | $3.8356 |
| 2026-12-26 | 8 | Local chat session | 644 / 50 | $0.50 | $0.0002 | $3.8358 |
| 2026-12-26 | 9 | Embed the test questions | 15,216 / 0 | $0.0006 | $0.0004 | $3.8362 |
| 2026-12-26 | 9 | Answer 400 questions: final | 7,945,102 / 53,950 | $3.1285 | $1.2269 | $5.0631 |
| 2026-12-26 | 9 | Judge 400 answers: final | 1,210,663 / 39,047 | $3.0324 | $0.8229 | $5.8860 |
