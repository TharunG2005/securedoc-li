"""
Best-effort text extraction so the AI modules have something to work with.
Falls back to empty string for formats we can't parse (e.g. images) —
classification then returns "Uncategorized" rather than erroring.
"""
import io


def extract_text(filename: str, data: bytes) -> str:
    lower = filename.lower()
    try:
        if lower.endswith(".txt"):
            return data.decode("utf-8", errors="ignore")

        if lower.endswith(".pdf"):
            from pypdf import PdfReader
            reader = PdfReader(io.BytesIO(data))
            return "\n".join((page.extract_text() or "") for page in reader.pages)

        # Unsupported binary formats (docx, images, etc.) for this prototype —
        # returning empty text is safe; classification/NER simply skip them.
        return ""
    except Exception:
        return ""
