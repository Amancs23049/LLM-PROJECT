import re
import io

import PyPDF2
import requests
from bs4 import BeautifulSoup


# ── Helpers ──────────────────────────────────────────────────────────────────

def clean_text(text: str) -> str:
    """Remove excessive whitespace and non-printable characters."""
    text = re.sub(r"\s+", " ", text)
    text = re.sub(r"[^\w\s.,;:!?'\"-]", "", text)
    return text.strip()


# ── Extractors ────────────────────────────────────────────────────────────────

def extract_text_from_pdf(file) -> str:
    """Extract and clean text from a PDF file object."""
    try:
        pdf_reader = PyPDF2.PdfReader(file)
        pages = []
        for page in pdf_reader.pages:
            page_text = page.extract_text() or ""
            pages.append(page_text)
        return clean_text("\n".join(pages))
    except Exception as e:
        return f"Error reading PDF: {e}"


def extract_text_from_txt(file) -> str:
    """Extract text from a plain-text file object."""
    try:
        raw = file.read()
        text = raw.decode("utf-8", errors="replace")
        return clean_text(text)
    except Exception as e:
        return f"Error reading TXT: {e}"


def extract_text_from_docx(file) -> str:
    """Extract text from a .docx file object (python-docx)."""
    try:
        from docx import Document  # python-docx

        doc = Document(io.BytesIO(file.read()))
        paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
        return clean_text("\n".join(paragraphs))
    except ImportError:
        return "Error: python-docx not installed. Run: pip install python-docx"
    except Exception as e:
        return f"Error reading DOCX: {e}"


def extract_text_from_url(url: str) -> str:
    """Scrape main body text from a web URL."""
    try:
        headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0 Safari/537.36"
            )
        }
        response = requests.get(url, headers=headers, timeout=15)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")

        # Remove noise tags
        for tag in soup(["script", "style", "nav", "footer", "header", "aside", "form"]):
            tag.decompose()

        text = soup.get_text(separator=" ", strip=True)
        return clean_text(text)
    except requests.exceptions.Timeout:
        return "Error: Request timed out. Check the URL or try again."
    except requests.exceptions.HTTPError as e:
        return f"Error: HTTP {e.response.status_code}"
    except Exception as e:
        return f"Error fetching URL: {e}"
