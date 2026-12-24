from dataclasses import replace

import pytest

from rag.data.chunk import Overlap, problems, split, tokens
from rag.data.normalize import Document, Section, fix_line_breaks


def document(source: str, *sections: tuple[str, list[str]], title: str = "Title") -> Document:
    return Document(
        doc_id="d1",
        source=source,
        container="place",
        path=f"{source}/place/d1.json",
        title=title,
        body=tuple(Section(field, tuple(parts)) for field, parts in sections),
        owner=None,
        people=(),
        created_at=0,
        updated_at=86400,
        status=None,
        confidentiality=None,
        allowed_groups=("engineering",),
        access_rule="test",
    )


def bodies(doc: Document, size: int = 100, overlap: Overlap = "rules") -> list[str]:
    chunks = split(doc, size, overlap)
    assert problems(doc, chunks, size) == []
    return [chunk.text.partition("\n\n")[2] for chunk, _ in chunks]


LONG = "word " * 50  # 250 characters; a chunk of 100 tokens holds about 360.

EXAMPLES = {
    "slack": (
        document("slack", ("messages", [f"ana: {LONG}\nlee: short reply\nana: {LONG}"])),
        [f"ana: {LONG}\nlee: short reply", f"lee: short reply\nana: {LONG}"],
    ),
    "gmail": (
        document(
            "gmail",
            ("messages", ["From: a@x\nSubject: Hi\n\nOne", "From: b@x\nSubject: Re: Hi\n\nTwo"]),
        ),
        ["From: a@x\nSubject: Hi\n\nOne", "From: b@x\nSubject: Re: Hi\n\nTwo"],
    ),
    "confluence": (
        document("confluence", ("body", [f"# Plan\n{LONG}\n\n# Owner\n{LONG}"])),
        [f"# Plan\n{LONG}", f"# Owner\n{LONG}"],
    ),
    "google_drive": (
        document("google_drive", ("content", [f"Summary:\n{LONG}\n\nCosts\n-----\n{LONG}"])),
        [f"Summary:\n{LONG}", f"Costs\n-----\n{LONG}"],
    ),
    "fireflies": (
        document(
            "fireflies",
            ("summary", ["Short call"]),
            ("topics", ["price", "date"]),
            ("transcript", ["[00:00] Ana: Hello\n[00:05] Lee: Hi"]),
        ),
        ["Short call\ntopics:\nprice\ndate", "[00:00] Ana: Hello\n[00:05] Lee: Hi"],
    ),
    "github": (
        document("github", ("description", [LONG]), ("review_comments", ["Sean: ok", LONG])),
        [LONG, f"Sean: ok\n{LONG}"],
    ),
    "jira": (
        document("jira", ("description", [LONG]), ("resolution", [LONG])),
        [LONG, LONG],
    ),
    "linear": (
        document("linear", ("requirements", ["a", "b"]), ("launch_checklist", ["c"])),
        ["a\nb\nlaunch checklist:\nc"],
    ),
    "hubspot": (
        document("hubspot", ("notes", ["Large customer"]), ("blockers", ["Budget"])),
        ["Large customer\nblockers:\nBudget"],
    ),
}


@pytest.mark.parametrize("source", EXAMPLES)
def test_one_example_per_source(source: str) -> None:
    doc, expected = EXAMPLES[source]
    assert bodies(doc) == [text.strip() for text in expected]


def test_header() -> None:
    doc = document("google_drive", ("content", [f"Costs:\n{LONG}"]))
    text = split(doc, 100)[0][0].text
    assert text.startswith("google drive | place | Title | 1970-01-02\nSection: Costs\n\nCosts:")


def test_overlap_only_where_the_rules_say_so() -> None:
    turns = "\n".join(f"ana: message {n} {'x' * 60}" for n in range(20))
    for source, repeats in (("slack", True), ("jira", False)):
        found = bodies(document(source, ("messages", [turns])))
        pairs = list(zip(found, found[1:], strict=False))
        assert len(pairs) > 2
        same = [a.splitlines()[-1] == b.splitlines()[0] for a, b in pairs]
        assert all(same) if repeats else not any(same)
    assert bodies(document("slack", ("messages", [turns])), overlap="none")[1].startswith("ana")


def test_a_long_email_repeats_its_sender() -> None:
    email = f"From: a@x\nDate: Monday\nSubject: Plan\n\n{LONG}\n\n{LONG}\n\n{LONG}"
    found = bodies(document("gmail", ("messages", [email])))
    assert len(found) > 1
    assert all(text.startswith("From: a@x\nDate: Monday\nSubject: Plan") for text in found)


@pytest.mark.parametrize("overlap", ["rules", "none", "everywhere"])
@pytest.mark.parametrize("source", EXAMPLES)
def test_text_without_any_break_is_still_split(source: str, overlap: Overlap) -> None:
    assert len(bodies(document(source, ("content", ["x" * 5000])), overlap=overlap)) > 10


def test_the_check_finds_broken_chunks() -> None:
    doc = document("jira", ("description", [LONG]), ("resolution", [LONG]))
    good = split(doc, 100)
    assert problems(doc, good[:1], 100) == ["text lost or repeated"]
    assert "text lost or repeated" in problems(doc, [*good, good[0]], 100)
    assert any("too long" in p for p in problems(doc, good, 20))
    chunk, fresh = good[0]
    for wrong in (
        replace(chunk, text=chunk.text.replace("word", "")),
        replace(chunk, allowed_groups=("company",)),
        replace(chunk, text="no header " + chunk.text),
    ):
        assert problems(doc, [(wrong, fresh), good[1]], 100)


def test_tokens_round_up() -> None:
    assert [tokens(""), tokens("a"), tokens("abcde")] == [0, 1, 2]


def test_written_out_line_breaks() -> None:
    assert fix_line_breaks('a\\nb\\nc\\n\\"d\\"') == 'a\nb\nc\n"d"'
    for code in ('print("\\n")', 'a\nb\nc\nd\nprint("\\n\\n\\n")'):
        assert fix_line_breaks(code) == code
