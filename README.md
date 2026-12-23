# Enterprise RAG chatbot

Ask a question about a company and get an answer from its Slack, email, tickets, wikis and CRM, with links to the sources.

- **It respects access.** Sales can't see engineering documents, and engineers can't see sales calls.
- **It admits when it doesn't know** instead of guessing.

The company is fictional. The data is 26,000 documents from [EnterpriseRAG-Bench](https://github.com/onyx-dot-app/EnterpriseRAG-Bench).

**Status:** designing. Nothing runs yet. See [progress](docs/PROGRESS.md).

## How it works

1. Search finds matching text the user is allowed to see (Amazon S3 Vectors, keyword + semantic).
2. A small model reranks the results and keeps the best 8.
3. An LLM on Amazon Bedrock answers from those 8 only.
4. Code checks that every claim has a source. If not, the bot refuses.

Built with Python, LangGraph, FastAPI, Streamlit and Terraform.

## More

[Requirements](docs/REQUIREMENTS.md) · [Build plan](docs/BUILD_PLAN.md)
