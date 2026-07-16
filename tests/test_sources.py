from kbforge.models import SourceReference
from kbforge.sources import extract_source_metadata, source_table


def test_extracts_source_url_from_frontmatter():
    label, url = extract_source_metadata(
        """---
source_label: Original policy
source_url: https://example.com/policy
---
# Policy
"""
    )
    assert label == "Original policy"
    assert url == "https://example.com/policy"


def test_extracts_explicit_markdown_source_link():
    label, url = extract_source_metadata(
        "# Policy\n\nSource: [Policy portal](https://example.com/source)\n"
    )
    assert (label, url) == ("Policy portal", "https://example.com/source")


def test_missing_url_is_explicit_in_source_table():
    ref = SourceReference(
        doc_id="DOC-00001",
        title="Example",
        source_filename="example.pdf",
        markdown_filename="example.md",
        source_label="source",
        source_url="",
        source_path="example.pdf",
        status="missing_url",
    )
    table = source_table(["DOC-00001"], {ref.doc_id: ref})
    assert "missing_url" in table
    assert "example.pdf" in table

