"""The search index in Amazon S3 Vectors. Use it only through `rag.search.search`."""

from collections.abc import Sequence
from typing import Any

from langchain_aws import AmazonS3Vectors
from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings

from rag.search.interface import Chunk, Filter, SearchHit


def _chunk(document: Document) -> Chunk:
    fields = dict(document.metadata)
    groups = tuple(fields.pop("allowed_groups"))
    for name in ("created_at", "updated_at"):
        if name in fields:
            fields[name] = int(fields[name])
    return Chunk(key=str(document.id), text=document.page_content, allowed_groups=groups, **fields)


READ_AT_ONCE = 100
"""The most keys AWS takes in one call."""


class _Ready(Embeddings):
    """Hands LangChain a vector we already have. It would embed the question itself otherwise."""

    def __init__(self, vector: Sequence[float]) -> None:
        self._vector = [float(value) for value in vector]

    def embed_query(self, text: str) -> list[float]:  # noqa: ARG002
        return self._vector

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        raise NotImplementedError


class S3VectorsIndex:
    def __init__(self, client: Any, bucket: str, index: str) -> None:  # noqa: ANN401
        self._client, self._bucket, self._index = client, bucket, index

    def _store(self, vector: Sequence[float] | None) -> AmazonS3Vectors:
        return AmazonS3Vectors(
            client=self._client,
            vector_bucket_name=self._bucket,
            index_name=self._index,
            page_content_metadata_key="text",
            create_index_if_not_exist=False,
            embedding=None if vector is None else _Ready(vector),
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
        store, condition = self._store(vector), dict(where)
        if text is None:
            if vector is None:
                raise ValueError("Give text, a vector or both")
            near = store.similarity_search_with_score("", k=limit, filter=condition)
            # AWS returns a distance, where lower is better.
            return [SearchHit(_chunk(document), 1 - distance) for document, distance in near]
        if vector is None:
            found = store.full_text_search_with_score(text, k=limit, filter=condition)
        else:
            found = store.hybrid_search_with_score(text, k=limit, filter=condition)
        return [SearchHit(_chunk(document), score) for document, score in found]

    def read(self, keys: Sequence[str]) -> list[Chunk]:
        found: list[Chunk] = []
        for start in range(0, len(keys), READ_AT_ONCE):
            reply = self._client.get_vectors(
                vectorBucketName=self._bucket,
                indexName=self._index,
                keys=list(keys[start : start + READ_AT_ONCE]),
                returnMetadata=True,
            )
            for vector in reply["vectors"]:
                fields = dict(vector["metadata"])
                text = fields.pop("text")
                found.append(_chunk(Document(text, id=vector["key"], metadata=fields)))
        return found
