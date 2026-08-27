from dataclasses import dataclass, field
from pathlib import Path
from typing import Protocol

import fitz  # type: ignore[import-untyped]
from docx import Document


@dataclass(frozen=True)
class ParsedSection:
    page: int
    text: str
    metadata: dict[str, str] = field(default_factory=dict)


class DocumentParser(Protocol):
    def parse(self, path: Path) -> list[ParsedSection]: ...


class PDFParser:
    def parse(self, path: Path) -> list[ParsedSection]:
        sections: list[ParsedSection] = []
        with fitz.open(path) as document:
            for index, page in enumerate(document):
                text = page.get_text("text").strip()
                if text:
                    sections.append(ParsedSection(page=index + 1, text=text, metadata={"source": path.name}))
        return sections


class DOCXParser:
    def parse(self, path: Path) -> list[ParsedSection]:
        document = Document(path)
        blocks: list[str] = [paragraph.text.strip() for paragraph in document.paragraphs if paragraph.text.strip()]
        for table in document.tables:
            for row in table.rows:
                cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                if cells:
                    blocks.append(" | ".join(cells))
        text = "\n".join(blocks)
        return [ParsedSection(page=1, text=text, metadata={"source": path.name})] if text else []


class TextParser:
    def parse(self, path: Path) -> list[ParsedSection]:
        text = path.read_text(encoding="utf-8", errors="replace").strip()
        return [ParsedSection(page=1, text=text, metadata={"source": path.name})] if text else []


def parser_for(path: Path) -> DocumentParser:
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        return PDFParser()
    if suffix == ".docx":
        return DOCXParser()
    if suffix in {".txt", ".md"}:
        return TextParser()
    raise ValueError(f"Unsupported document type: {suffix}")
