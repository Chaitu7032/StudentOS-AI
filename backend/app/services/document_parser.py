from dataclasses import dataclass
from io import BytesIO
import re
from pypdf import PdfReader
from app.config import get_settings

settings = get_settings()


@dataclass
class ExtractedSection:
    text: str
    page_number: int | None = None


def clean_text(text: str) -> str:
    """Normalize whitespace and remove non-printable characters."""
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", text)
    text = re.sub(r"\r\n|\r", "\n", text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def extract_sections_from_pdf(data: bytes) -> list[ExtractedSection]:
    if b"%PDF-" not in data[:1024]:
        raise ValueError("The uploaded file is not a valid PDF.")
    try:
        reader = PdfReader(BytesIO(data))
        if len(reader.pages) > settings.max_pdf_pages:
            raise ValueError(f"PDF exceeds the {settings.max_pdf_pages}-page limit.")
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError("The PDF could not be safely parsed.") from exc
    sections: list[ExtractedSection] = []
    extracted_chars = 0
    
    for idx, page in enumerate(reader.pages, start=1):
        try:
            page_text = page.extract_text() or ""
            cleaned = clean_text(page_text)
            if cleaned:
                extracted_chars += len(cleaned)
                if extracted_chars > settings.max_document_chars:
                    raise ValueError("PDF contains too much extractable text.")
                sections.append(ExtractedSection(text=cleaned, page_number=idx))
        except ValueError:
            raise
        except Exception as exc:
            raise ValueError(
                "The PDF contains page data that could not be safely parsed."
            ) from exc
            
    if not sections:
        raise ValueError("No readable text could be extracted from this PDF. Please check if it is scanned or protected.")
    return sections


def extract_sections_from_bytes(data: bytes, file_type: str) -> list[ExtractedSection]:
    ft = file_type.lower().lstrip(".")
    if ft == "pdf":
        return extract_sections_from_pdf(data)
    if ft in ("txt", "md", "markdown", "text", "csv", "json", "py", "js", "ts"):
        if b"\x00" in data:
            raise ValueError("The uploaded text file contains binary data.")
        if len(data) > settings.max_document_chars * 4:
            raise ValueError("Text document exceeds the supported size.")
        try:
            raw_text = data.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise ValueError("Text documents must use UTF-8 encoding.") from exc
        cleaned = clean_text(raw_text)
        if not cleaned:
            raise ValueError("Document appears to be empty.")
        if len(cleaned) > settings.max_document_chars:
            raise ValueError("Text document exceeds the supported size.")
        return [ExtractedSection(text=cleaned, page_number=1)]
    raise ValueError(f"Unsupported file format: {file_type}")


def extract_text_from_bytes(data: bytes, file_type: str) -> str:
    sections = extract_sections_from_bytes(data, file_type)
    return "\n\n".join(s.text for s in sections)
