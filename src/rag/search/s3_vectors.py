"""The search index in Amazon S3 Vectors. Use it only through `rag.search.search`."""

from collections.abc import Sequence
from typing import Any

from langchain_aws import AmazonS3Vectors
from langchain_core.documents import Document

from rag.search.interface import Chunk, Filter, SearchHit


def _chunk(document: Document) -> Chunk:
    fields = dict(document.metadata)
    groups = tuple(fields.pop("allowed_groups"))
    for name in ("created_at", "updated_at"):
        if name in fields:
            fields[name] = int(fields[name])
    return Chunk(key=str(document.id), text=document.page_content, allowed_groups=groups, **fields)


class S3VectorsIndex:
    def __init__(self, client: Any, bucket: str, index: str) -> None:  # noqa: ANN401
        self._store = AmazonS3Vectors(
            client=client,
            vector_bucket_name=bucket,
            index_name=index,
            page_content_metadata_key="text",
            create_index_if_not_exist=False,
        )

    def query(
        self,
        *,
        where: Filter,
        text: str | None = None,
        vector: Sequence[float] | None = None,
        limit: int = 50,
    ) -> list[SearchHit]:
        if not where:
            raise ValueError("Every search needs an access filter")
        if limit > 100:
            raise ValueError("LangChain reads only the first 100 results")
        if vector is not None or text is None:
            raise NotImplementedError("Vector and hybrid search come in Stage 4")
        found = self._store.full_text_search_with_score(text, k=limit, filter=dict(where))
        return [SearchHit(_chunk(document), score) for document, score in found]
