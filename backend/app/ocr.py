"""OCR for scanned PDFs with Azure AI Document Intelligence (prebuilt "read" model).

Optional: used only when AZURE_DOCINTEL_ENDPOINT and AZURE_DOCINTEL_KEY are set and a PDF
has no text layer. Plain REST via httpx keeps the dependency list short.
"""

import base64
import time

import httpx

from .parsing import Page

API_VERSION = "2024-11-30"


class OCRError(RuntimeError):
    pass


def ocr_pdf(data: bytes, endpoint: str, key: str, timeout_s: float = 180.0) -> list[Page]:
    url = f"{endpoint.rstrip('/')}/documentintelligence/documentModels/prebuilt-read:analyze?api-version={API_VERSION}"
    headers = {"Ocp-Apim-Subscription-Key": key}
    try:
        start = httpx.post(url, headers=headers, json={"base64Source": base64.b64encode(data).decode()}, timeout=60)
        start.raise_for_status()
        operation_url = start.headers["Operation-Location"]
        deadline = time.monotonic() + timeout_s
        while time.monotonic() < deadline:
            poll = httpx.get(operation_url, headers=headers, timeout=30)
            poll.raise_for_status()
            body = poll.json()
            status = body.get("status")
            if status == "succeeded":
                pages = body["analyzeResult"].get("pages", [])
                return [
                    Page(p["pageNumber"], "\n".join(line["content"] for line in p.get("lines", [])))
                    for p in pages
                ]
            if status == "failed":
                raise OCRError(f"OCR failed: {body.get('error')}")
            time.sleep(1.5)
    except (httpx.HTTPError, KeyError) as exc:
        raise OCRError(f"OCR request failed: {exc}") from exc
    raise OCRError("OCR timed out.")
