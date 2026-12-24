# Enterprise RAG chatbot

This will be a chatbot that answers questions from a company's Slack, email, tickets, wikis and CRM, shows its sources, and respects who may see what.

**It doesn't answer questions yet.** Today it can search all the documents by keyword, and each search returns only what that role may see. The login and the AI models are set up, but not connected yet.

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

## How well it works

Keyword search, on the 94 development questions that have a right document:

| Right documents in the top 10 | First right document in place 1 |
|---|---|
| 83.5% | 67% |

It is weakest when a question uses different words from the document. See [the baseline](docs/SEARCH_BASELINE.md).

## Set up AWS

Follow [these steps](docs/AWS_SETUP.md).

## More

[Progress](docs/PROGRESS.md) · [Design](docs/ARCHITECTURE.md) · [Requirements](docs/REQUIREMENTS.md) · [Build plan](docs/BUILD_PLAN.md)
