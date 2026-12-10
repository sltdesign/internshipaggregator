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
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def company_label(board_name: str) -> str:
    known = {"cred": "CRED", "groww": "Groww", "meesho": "Meesho", "paytm": "Paytm"}
    return known.get(board_name.lower(), board_name.replace("-", " ").replace("_", " ").title())


def infer_work_mode(location: str | None) -> str:
    place = (location or "").lower()
    if any(term in place for term in ("remote", "work from home", "work-from-home", "anywhere")):
        return "remote"
    if "hybrid" in place:
        return "hybrid"
    return "onsite"

async def fetch_greenhouse(board_token: str) -> list[dict]:
    url = f"https://boards-api.greenhouse.io/v1/boards/{board_token}/jobs"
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
            "external_id": str(job.get("id")), "title": title, "company_name": company_label(board_token),
            "description": None, "location": (job.get("location") or {}).get("name"),
            "work_mode": infer_work_mode((job.get("location") or {}).get("name")),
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
                    "company_name": company_label(site),
                    "description": None,
                    "location": location,
                    "work_mode": infer_work_mode(location),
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



async def fetch_ashby(board_name: str) -> list[dict]:
    url = f"https://api.ashbyhq.com/posting-api/job-board/{board_name}"
    async with httpx.AsyncClient(timeout=20, headers={"User-Agent": "BUDDY/0.1"}) as client:
        response = await client.get(url)
        response.raise_for_status()
        payload = response.json()

    output = []
    for job in payload.get("jobs", []):
        title = job.get("title") or ""
        employment_type = (job.get("employmentType") or "").lower()
        if "intern" not in title.lower() and employment_type != "intern":
            continue
        if job.get("isListed") is False:
            continue
        link = job.get("applyUrl") or job.get("jobUrl")
        if not link:
            continue
        location = job.get("location")
        workplace = (job.get("workplaceType") or "").lower()
        work_mode = workplace if workplace in ("remote", "hybrid", "onsite") else infer_work_mode(location)
        output.append({
            "external_id": str(job.get("id") or link),
            "title": title,
            "company_name": company_label(board_name),
            "description": None,
            "location": location,
            "work_mode": work_mode,
            "application_url": link,
            "source_url": job.get("jobUrl") or link,
            "source_name": f"Ashby:{board_name}",
            "posted_at": parse_timestamp(job.get("publishedAt")),
        })
    return output
