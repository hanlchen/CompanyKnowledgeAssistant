# Enterprise RAG chatbot

This will be a chatbot that answers questions from a company's Slack, email, tickets, wikis and CRM, shows its sources, and respects who may see what.

**It doesn't answer questions yet.** Today the repo holds the approved design, a small command-line tool, and offline tests that use made-up documents.

The company is fictional. The data will come from [EnterpriseRAG-Bench](https://github.com/onyx-dot-app/EnterpriseRAG-Bench).

## Run it

You need [uv](https://docs.astral.sh/uv/). The tests don't use AWS or the internet.

```
uv sync
uv run rag --help
uv run pytest
```

## More

[Progress](docs/PROGRESS.md) · [Design](docs/ARCHITECTURE.md) · [Requirements](docs/REQUIREMENTS.md) · [Build plan](docs/BUILD_PLAN.md)
