"""Opt-in adapters for public ATS endpoints. Respect provider terms and rate limits."""
from datetime import datetime, timezone
import asyncio
import httpx


def parse_timestamp(value) -> datetime | None:
    if value is None:
        return None
    if isinstance(value, (int, float)):
        # Lever timestamps are Unix milliseconds.
        return datetime.fromtimestamp(value / 1000, timezone.utc)
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None


def infer_work_mode(location: str | None, description: str | None = None) -> str:
    place = (location or "").lower()
    details = (description or "").lower()
    if any(term in place for term in ("remote", "work from home", "work-from-home", "anywhere")):
        return "remote"
    if "hybrid" in place:
        return "hybrid"
    if any(term in details for term in ("fully remote role", "this role is remote", "work remotely", "remote-first role")):
        return "remote"
    if "hybrid role" in details:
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
            "posted_at": parse_timestamp(job.get("updated_at")),
        })
    return output

async def fetch_lever(site: str) -> list[dict]:
    url = f"https://api.lever.co/v0/postings/{site}"
    output = []
    seen_ids: set[str] = set()
    skip = 0
    limit = 100
    async with httpx.AsyncClient(timeout=20, headers={"User-Agent": "BUDDY/0.1"}) as client:
        while True:
            response = await client.get(url, params={"mode": "json", "skip": skip, "limit": limit})
            response.raise_for_status()
            payload = response.json()
            if not isinstance(payload, list) or not payload:
                break

            page_records = []
            for job in payload:
                external_id = str(job.get("id") or "")
                if not external_id or external_id in seen_ids:
                    continue
                seen_ids.add(external_id)
                page_records.append(job)

            if not page_records:
                break

            for job in page_records:
                title = job.get("text") or ""
                if "intern" not in title.lower():
                    continue
                link = job.get("hostedUrl")
                if not link:
                    continue
                location = (job.get("categories") or {}).get("location")
                output.append({
                    "external_id": str(job.get("id")),
                    "title": title,
                    "company_name": site.replace("-", " ").title(),
                    "description": job.get("descriptionPlain"),
                    "location": location,
                    "work_mode": infer_work_mode(location, job.get("descriptionPlain")),
                    "application_url": link,
                    "source_url": link,
                    "source_name": f"Lever:{site}",
                    "posted_at": parse_timestamp(job.get("createdAt")),
                })

            if len(payload) < limit:
                break
            skip += len(payload)
            await asyncio.sleep(1)

    return output
