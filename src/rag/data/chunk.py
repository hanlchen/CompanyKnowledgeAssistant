"""Splits documents into chunks. The rules per source are in ARCHITECTURE.md, section 15.

Text is cut into small pieces that keep their own line breaks, so that all the pieces of a
document put together are its text again. Pieces are then packed into chunks.
"""

import re
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import UTC, datetime
from itertools import pairwise
from typing import Literal

from rag.data.normalize import Document
from rag.search.interface import Chunk

Overlap = Literal["rules", "none", "everywhere"]
"""rules: repeat one message or turn in conversations. everywhere: repeat about 50 tokens."""

CHARACTERS_PER_TOKEN = 4
LONGEST_TITLE = 200
REPEATED = 50 * CHARACTERS_PER_TOKEN

# Fields that hold the whole text. Their names say nothing, so they aren't shown.
MAIN_FIELDS = re.compile(
    r"(content|body|text|messages?|threads?|conversation|document|raw_\w+|\w*transcript\w*)"
    r"(_\w+|\d)?"
)
HEADING = re.compile(
    r"^(?:#{1,6} +(?P<hash>[^\n]+)"
    r"|(?P<under>[^\n]{2,100})\n(?:={3,}|-{3,}) *(?=\n|$)"
    r"|(?P<colon>[A-Z][^\n.:|]{1,60}): *(?=\n))",
    re.MULTILINE,
)
MESSAGE = re.compile(r"^(?=[\w@][\w .@'()/-]{0,50}: )", re.MULTILINE)
TURN = re.compile(r"^(?=\[\d+:\d+(?::\d+)?\]|[A-Z][\w .'()/,-]{1,60}: )", re.MULTILINE)
EMAIL = re.compile(r"^(?=From: )", re.MULTILINE)
EMAIL_HEADER = re.compile(r"^(?:From|Date|Subject): .*$", re.MULTILINE)


def tokens(text: str) -> int:
    """An estimate, because Titan's tokenizer isn't public."""
    return -(-len(text) // CHARACTERS_PER_TOKEN)


@dataclass(frozen=True)
class Block:
    """Pieces that belong together, such as one field, one email or one wiki section."""

    section: str
    pieces: tuple[str, ...]
    alone: bool = False
    """Never share a chunk with another block."""
    conversation: bool = False
    headed: bool = False
    """The text already starts with the section's name."""
    repeat: str = ""
    """Shown again when the block continues in another chunk, such as an email's sender."""


@dataclass(frozen=True)
class Piece:
    """A chunk being built. `fresh` is its new text, without header, labels and overlap."""

    section: str
    before: str
    fresh: tuple[str, ...]
    labelled: str


def _cut(text: str, pattern: re.Pattern[str]) -> list[str]:
    starts = sorted({0, *(m.start() for m in pattern.finditer(text)), len(text)})
    return [text[a:b] for a, b in pairwise(starts)]


def _shorten(piece: str, limit: int) -> Iterator[str]:
    """Split a piece that is too long at paragraphs, then lines, sentences, words, anywhere."""
    if len(piece) <= limit:
        yield piece
        return
    for end in (r"\n\s*\n", r"\n", r"(?<=[.!?;]) +", r"\s+"):
        cuts = sorted({0, *(match.end() for match in re.finditer(end, piece)), len(piece)})
        if len(cuts) > 2:
            for start, stop in pairwise(cuts):
                yield from _shorten(piece[start:stop], limit)
            return
    for start in range(0, len(piece), limit):
        yield piece[start : start + limit]


def _headed(text: str, field: str) -> Iterator[Block]:
    """One block per heading. A table stays in one piece if it fits."""
    starts, headings = {0: field}, set()
    for match in HEADING.finditer(text):
        name = match["hash"] or match["under"] or match["colon"]
        starts[match.start()] = name.strip().strip("#*").strip()
        headings.add(match.start())
    cuts = [*sorted(starts), len(text)]
    for a, b in pairwise(cuts):
        if text[a:b]:
            paragraphs = _cut(text[a:b], re.compile(r"(?<=\n\n)"))
            yield Block(starts[a], tuple(paragraphs), headed=a in headings)


def _blocks(document: Document) -> Iterator[Block]:
    for section in document.body:
        main = bool(MAIN_FIELDS.fullmatch(section.field))
        name = "" if main else section.field.replace("_", " ")
        text = "\n".join(section.parts) + "\n"
        if document.source == "slack":
            yield Block(name, tuple(_cut(text, MESSAGE)), conversation=True)
        elif document.source == "gmail":
            for email in _cut(text, EMAIL):
                sender = "\n".join(EMAIL_HEADER.findall(email)[:3])
                yield Block(name, (email,), alone=True, repeat=sender)
        elif document.source == "fireflies" and main:
            yield Block(name, tuple(_cut(text, TURN)), alone=True, conversation=True)
        elif document.source in ("confluence", "google_drive") and main:
            yield from _headed(text, name)
        else:
            yield Block(name, tuple(f"{part}\n" for part in section.parts))


def _header(document: Document, section: str) -> str:
    changed = document.updated_at or document.created_at
    date = datetime.fromtimestamp(changed, UTC).strftime("%Y-%m-%d") if changed else ""
    title = document.title[:LONGEST_TITLE]
    parts = [document.source.replace("_", " "), document.container, title, date]
    header = " | ".join(part for part in parts if part)
    return f"{header}\nSection: {section[:80]}" if section else header


def _pack(document: Document, size: int, overlap: Overlap) -> Iterator[Piece]:
    longest_header = max(
        len(_header(document, block.section)) + len(block.repeat) for block in _blocks(document)
    )
    room = size * CHARACTERS_PER_TOKEN - longest_header - 3
    if room < 200:
        raise ValueError(f"The header of {document.doc_id} leaves no room for text")
    section, before, shown = "", "", ""
    fresh: list[str] = []

    for block in _blocks(document):
        label = f"{block.section}:\n" if block.section and not block.headed else ""
        pieces = [p for piece in block.pieces for p in _shorten(piece, room - len(label))]
        whole = len(label) + sum(map(len, pieces))
        # A field or section that doesn't fit in what is left starts a new chunk.
        if fresh and (block.alone or len(before) + len(shown) + whole > room):
            yield Piece(section, before, tuple(fresh), shown)
            before = shown[-REPEATED:] if overlap == "everywhere" else ""
            fresh, shown = [], ""
        if fresh:
            shown += label
        else:
            section = block.section
        for number, piece in enumerate(pieces):
            if number and fresh and len(before) + len(shown) + len(piece) > room:
                yield Piece(section, before, tuple(fresh), shown)
                before = f"{block.repeat}\n" if block.repeat else ""
                last = pieces[number - 1]
                if overlap == "everywhere":
                    before += shown[-REPEATED:]
                elif overlap == "rules" and block.conversation and len(last) <= room // 4:
                    before += last
                section, fresh, shown = block.section, [], ""
            if len(before) + len(shown) + len(piece) > room:
                before = ""
            fresh.append(piece)
            shown += piece
        if block.alone and fresh:
            yield Piece(section, before, tuple(fresh), shown)
            before, fresh, shown = "", [], ""
    if fresh:
        yield Piece(section, before, tuple(fresh), shown)


def split(
    document: Document, size: int, overlap: Overlap = "rules"
) -> list[tuple[Chunk, tuple[str, ...]]]:
    """Return each chunk with its new text, which the checks use to prove nothing is lost."""
    result = []
    pieces = [piece for piece in _pack(document, size, overlap) if "".join(piece.fresh).strip()]
    for number, piece in enumerate(pieces, start=1):
        text = f"{_header(document, piece.section)}\n\n{(piece.before + piece.labelled).strip()}"
        chunk = Chunk(
            key=f"{document.doc_id}#{number:04d}",
            doc_id=document.doc_id,
            title=document.title,
            text=text,
            source=document.source,
            container=document.container,
            allowed_groups=document.allowed_groups,
            status=document.status,
            created_at=document.created_at,
            updated_at=document.updated_at,
        )
        result.append((chunk, piece.fresh))
    return result


def problems(
    document: Document, chunks: list[tuple[Chunk, tuple[str, ...]]], size: int
) -> list[str]:
    """What is wrong with a document's chunks. Free, and run on every document."""

    def letters(text: str) -> str:
        return re.sub(r"\s+", "", text)

    found = []
    full = "".join(part for section in document.body for part in section.parts)
    if letters("".join(piece for _, fresh in chunks for piece in fresh)) != letters(full):
        found.append("text lost or repeated")
    for chunk, fresh in chunks:
        if tokens(chunk.text) > size:
            found.append(f"{chunk.key} is too long")
        if not chunk.text.startswith(_header(document, "")):
            found.append(f"{chunk.key} has no header")
        if any(piece.strip() not in chunk.text for piece in fresh):
            found.append(f"{chunk.key} doesn't show its own text")
        if chunk.allowed_groups != document.allowed_groups or chunk.doc_id != document.doc_id:
            found.append(f"{chunk.key} has another document's labels")
    if len({chunk.key for chunk, _ in chunks}) != len(chunks):
        found.append("repeated keys")
    return found
