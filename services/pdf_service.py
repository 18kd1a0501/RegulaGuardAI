import pymupdf
from datetime import datetime


def extract_pdf_text(pdf_bytes, filename):

    pages = []

    with pymupdf.open(
        stream=pdf_bytes,
        filetype="pdf"
    ) as document:

        for number, page in enumerate(
            document, start=1
        ):
            text = page.get_text().strip()

            pages.append({
                "page_number": number,
                "text": text
            })

    return {
        "filename": filename,
        "total_pages": len(pages),
        "total_words": sum(
            len(p["text"].split())
            for p in pages
        ),
        "processed_at": datetime.now().isoformat(),
        "pages": pages
    }