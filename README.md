# Enterprise RAG chatbot

A chatbot that answers questions from a company's Slack, email, tickets, wikis and CRM, shows its sources, and respects who may see what.

You sign in and ask in a chat window. It searches by keyword and by meaning, and an AI model ranks the results and writes an answer with its sources. Each search returns only what your role may see.

You can ask follow-up questions. It runs on a laptop with AWS services behind it.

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

On 400 questions held back until the end, marked by a different AI model:

| | Result |
|---|---|
| Correct answers | 81% |
| Wrong answers given with confidence | 15.5% (our target was 10%) |
| Statements supported by the source they cite | 94% |
| Refused when the answer isn't in the documents | 16 of 16 |
| Right documents in the search's top 10 | 87% (keyword only: 86%, meaning only: 73%) |
| Median time | 1.7 seconds |
| Cost per question | $0.003 |

About one answer in six is wrong but sounds sure, so check the sources. It can't count across documents, and can mix up similar ones. See [the answers](docs/ANSWER_RESULTS.md) and [the search tests](docs/SEARCH_COMPARISON.md).

## More

[Progress](docs/PROGRESS.md) · [Design](docs/ARCHITECTURE.md) · [Requirements](docs/REQUIREMENTS.md) · [Build plan](docs/BUILD_PLAN.md)
