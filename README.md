# Enterprise RAG chatbot

A chatbot that answers questions from a company's Slack, email, tickets, wikis and CRM, shows its sources, and respects who may see what.

You sign in and ask in a chat window. It searches by keyword and by meaning, and an AI model ranks the results and writes an answer with its sources. Each search returns only what your role may see.

You can ask follow-up questions such as "Who approved it?". It runs on a laptop with AWS services behind it.

The company is fictional. The data comes from [EnterpriseRAG-Bench](https://github.com/onyx-dot-app/EnterpriseRAG-Bench).

## Run it

You need [uv](https://docs.astral.sh/uv/). The tests don't use AWS or the internet.

```
uv sync
uv run rag --help
uv run pytest
```

To build the data, clone the benchmark to `~/projects/EnterpriseRAG-Bench`, then:

```
uv run rag data build
```

This selects [25,722 documents](docs/DATA_REPORT.md).

To start the chat, first [set up AWS](docs/AWS_SETUP.md) and load the data. This session costs at most $0.50:

```
uv run rag paid chat --approve-usd 0.50
```

## How well it works

On 100 questions, scored by a different AI model:

| | Result |
|---|---|
| Correct answers | 84% (keyword search alone: 71%) |
| Wrong answers given with confidence | 9% |
| Statements supported by the source they cite | 93% |
| Refused when the answer isn't in the documents | 4 of 4 |
| Median time | 2.2 seconds |
| Cost per question | $0.003 |

In test conversations, 35 of 38 answers were correct.

We tuned it on these 100 questions, so expect less on new ones. It can't count across many documents, and it can mix up similar documents. See [the answers](docs/ANSWER_RESULTS.md) and [the search tests](docs/SEARCH_COMPARISON.md).

## More

[Progress](docs/PROGRESS.md) · [Design](docs/ARCHITECTURE.md) · [Requirements](docs/REQUIREMENTS.md) · [Build plan](docs/BUILD_PLAN.md)
