"""Extract plain text from an uploaded resume (PDF or TXT)."""
import io


def extract_text(filename: str, data: bytes):
    """Returns (text, error)."""
    name = (filename or "").lower()
    try:
        if name.endswith(".pdf"):
            from pypdf import PdfReader
            reader = PdfReader(io.BytesIO(data))
            text = "\n".join((page.extract_text() or "") for page in reader.pages)
        elif name.endswith(".txt"):
            text = data.decode("utf-8", errors="ignore")
        else:
            return "", "Unsupported file type. Please upload a PDF or TXT file."
    except Exception as exc:
        return "", f"Could not read the file: {exc}"
    text = text.strip()
    if len(text) < 50:
        return "", "Very little text was found. Scanned/image PDFs are not supported; upload a text-based PDF."
    return text, None
