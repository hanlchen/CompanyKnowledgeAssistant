# Enterprise RAG chatbot

This will be a chatbot that answers questions from a company's Slack, email, tickets, wikis and CRM, shows its sources, and respects who may see what.

**It doesn't answer questions yet.** Today it can pick the documents, label who may see each one, and split the test questions. The AWS search index, login and models are set up and tested with made-up data.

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

This selects 25,722 documents. See the [data report](docs/DATA_REPORT.md). To set up AWS, follow [these steps](docs/AWS_SETUP.md).

## More

[Progress](docs/PROGRESS.md) · [Design](docs/ARCHITECTURE.md) · [Requirements](docs/REQUIREMENTS.md) · [Build plan](docs/BUILD_PLAN.md)
