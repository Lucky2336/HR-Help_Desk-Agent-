from backend.rag.chunking import chunk_markdown


def test_chunking_preserves_source_and_section():
    chunks = chunk_markdown("# HR Policy\n\n## Annual Leave\nEmployees receive annual leave.", "hr_handbook.md")
    assert chunks
    assert chunks[0]["source"] == "hr_handbook.md"
    assert chunks[0]["section"] == "Annual Leave"
    assert "annual leave" in chunks[0]["text"].lower()
