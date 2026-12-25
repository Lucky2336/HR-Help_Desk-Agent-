"""Pure markdown chunking utility used during policy ingestion."""
from __future__ import annotations

def chunk_markdown(content: str, source_name: str, max_chars: int = 1300, overlap: int = 180) -> list[dict]:
    sections: list[tuple[str, str]] = []
    heading = source_name
    buffer: list[str] = []
    for line in content.splitlines():
        if line.startswith("#"):
            if buffer:
                sections.append((heading, "\n".join(buffer).strip()))
                buffer = []
            heading = line.lstrip("# ").strip() or source_name
        else:
            buffer.append(line)
    if buffer:
        sections.append((heading, "\n".join(buffer).strip()))

    chunks: list[dict] = []
    for section, text in sections:
        paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
        current = ""
        for paragraph in paragraphs:
            candidate = f"{current}\n\n{paragraph}" if current else paragraph
            if len(candidate) <= max_chars:
                current = candidate
                continue
            if current:
                chunks.append({"text": current, "source": source_name, "section": section})
            if len(paragraph) > max_chars:
                start = 0
                while start < len(paragraph):
                    piece = paragraph[start:start + max_chars]
                    chunks.append({"text": piece, "source": source_name, "section": section})
                    start += max_chars - overlap
                current = ""
            else:
                current = paragraph
        if current:
            chunks.append({"text": current, "source": source_name, "section": section})
    return chunks

