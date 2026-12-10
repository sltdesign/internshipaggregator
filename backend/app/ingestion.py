"""Opt-in adapters for public ATS endpoints. Respect provider terms and rate limits."""
from datetime import datetime, timezone
import httpx


def infer_work_mode(location: str | None, description: str | None = None) -> str:
    text = f"{location or ''} {description or '' }".lower()
    if any(term in text for term in ("remote", "work from home", "work-from-home", "anywhere")):
        return "remote"
    if "hybrid" in text:
        return "hybrid"
    return "onsite"

async def fetch_greenhouse(board_token: str) -> list[dict]:
    url = f"https://boards-api.greenhouse.io/v1/boards/{board_token}/jobs?content=true"
    async with httpx.AsyncClient(timeout=20, headers={"User-Agent": "BUDDY/0.1"}) as client:
        response = await client.get(url)
        response.raise_for_status()
        payload = response.json()
    output = []
    for job in payload.get("jobs", []):
        title = job.get("title") or ""
        if "intern" not in title.lower():
            continue
        link = job.get("absolute_url")
        if not link:
            continue
        output.append({
            "external_id": str(job.get("id")), "title": title, "company_name": board_token,
            "description": job.get("content"), "location": (job.get("location") or {}).get("name"),
            "work_mode": infer_work_mode((job.get("location") or {}).get("name"), job.get("content")),
            "application_url": link, "source_url": link, "source_name": f"Greenhouse:{board_token}",
            "posted_at": datetime.now(timezone.utc),
        })
    return output

async def fetch_lever(site: str) -> list[dict]:
    url = f"https://api.lever.co/v0/postings/{site}?mode=json"
    async with httpx.AsyncClient(timeout=20, headers={"User-Agent": "BUDDY/0.1"}) as client:
        response = await client.get(url)
        response.raise_for_status()
        payload = response.json()
    output = []
    for job in payload if isinstance(payload, list) else []:
        title = job.get("text") or ""
        if "intern" not in title.lower():
            continue
        link = job.get("hostedUrl")
        if not link:
            continue
        output.append({
            "external_id": str(job.get("id")), "title": title, "company_name": site,
            "description": job.get("descriptionPlain"), "location": (job.get("categories") or {}).get("location"),
            "work_mode": infer_work_mode((job.get("categories") or {}).get("location"), job.get("descriptionPlain")),
            "application_url": link, "source_url": link, "source_name": f"Lever:{site}",
            "posted_at": datetime.now(timezone.utc),
        })
    return output
