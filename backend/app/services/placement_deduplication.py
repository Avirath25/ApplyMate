import hashlib
import re
from typing import Optional
from urllib.parse import urlparse


def compute_content_hash(text: str) -> str:
    normalized = re.sub(r"\s+", " ", (text or "").strip().lower())
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def compute_opportunity_dedup_key(
    company_name: Optional[str],
    job_title: Optional[str],
    application_url: Optional[str],
) -> str:
    """
    Create a deterministic deduplication key combining normalized company, role, and URL.
    Preserves distinct job roles from the same company.
    """
    comp = re.sub(r"[^a-z0-9]+", "", (company_name or "unknown").lower())
    role = re.sub(r"[^a-z0-9]+", "", (job_title or "general").lower())
    url_part = ""
    if application_url:
        parsed = urlparse(application_url.strip().lower())
        url_part = f"{parsed.netloc}{parsed.path}".rstrip("/")
    raw = f"{comp}|{role}|{url_part}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()
