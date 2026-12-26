# Enterprise RAG chatbot

A chatbot that answers questions from a company's Slack, email, tickets, wikis and CRM, shows its sources, and respects who may see what.

You sign in and ask a question in a chat window. The chatbot searches by keyword and by meaning, an AI model puts the best documents first, and another call writes an answer with its sources. Each search returns only what your role may see.

It runs on a laptop with AWS services behind it. Each question stands alone: it doesn't remember earlier ones yet.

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

This selects 25,722 documents. See the [data report](docs/DATA_REPORT.md).

To start the chat, first [set up AWS](docs/AWS_SETUP.md) and load the data. Then this runs a session that can cost at most $0.50:

```
uv run rag paid chat --approve-usd 0.50
```

## How well it works

On 20 starter questions, scored by a different AI model:

| | Result |
|---|---|
| Correct answers | 15 of 20 |
| Statements supported by the source they cite | 88% |
| Refused when the answer isn't in the documents | 2 of 2 |
| Median time | 2.4 seconds |
| Cost per question | $0.003 |

We improved it using these same questions, so expect less on new ones. It can't count across many documents, and it can give a wrong answer with a real source. See [the answers](docs/ANSWER_RESULTS.md) and [the search tests](docs/SEARCH_COMPARISON.md).

## More

[Progress](docs/PROGRESS.md) · [Design](docs/ARCHITECTURE.md) · [Requirements](docs/REQUIREMENTS.md) · [Build plan](docs/BUILD_PLAN.md)
