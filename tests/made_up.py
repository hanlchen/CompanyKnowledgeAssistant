"""Small made-up documents."""

from rag.data.normalize import Document, Section


def made_up(count: int, hidden_every: int) -> list[Document]:
    return [
        Document(
            doc_id=f"d{n}",
            source="jira",
            container="eng",
            path=f"jira/eng/{n}.json",
            title=f"Ticket {n}",
            body=(Section("description", (f"Problem {n}",)),),
            owner=None,
            people=(),
            created_at=None,
            updated_at=None,
            status=None,
            confidentiality=None,
            allowed_groups=("hidden",) if n % hidden_every == 0 else ("company",),
            access_rule="test",
        )
        for n in range(count)
    ]
