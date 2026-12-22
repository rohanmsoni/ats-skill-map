import json
import re
from pathlib import Path
import requests

CITY_MAP = {
    "Bengaluru": ["bengaluru", "bangalore", "blr"],
    "Hyderabad": ["hyderabad", "hyd", "secunderabad"],
    "Pune": ["pune"],
    "NCR": ["delhi", "new delhi", "ncr", "gurgaon", "gurugram", "noida", "faridabad", "ghaziabad"],
    "Mumbai": ["mumbai", "navi mumbai", "thane", "bombay"],
    "Chennai": ["chennai", "madras"],
}

def normalize_india_location(raw_location: str) -> str | None:
    """Returns a normalized Indian hub name, 'Remote - India', or None if not in India."""
    if not raw_location:
        return None
    loc = raw_location.lower()

    # 1. Check specific Indian tech hubs first
    for hub, keywords in CITY_MAP.items():
        if any(re.search(rf"\b{re.escape(k)}\b", loc) for k in keywords):
            return hub

    # 2. Check for remote roles in India
    if "india" in loc and "remote" in loc:
        return "Remote - India"

    # 3. Any other India-based role (fallback)
    if "india" in loc:
        return "Remote - India" if "anywhere" in loc else "Other - India"

    return None


def tag_role_type(title: str) -> str:
    """Tags a job as 'Intern' or 'Full-time' based on its title."""
    t = (title or "").lower()
    intern_keywords = [r"\bintern\b", r"\binternship\b", r"\bco-op\b", r"\bapprentice\b", r"\btrainee\b"]
    if any(re.search(pat, t) for pat in intern_keywords):
        return "Intern"
    return "Full-time"


SOURCES = [
    ("greenhouse", "gitlab"),
    ("lever", "leverdemo"),
    ("ashby", "Ashby"),
]

jobs = []

for ats, slug in SOURCES:
    if ats == "greenhouse":
        url = f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs?content=true"
        res = requests.get(url, timeout=15).json()
        for j in res.get("jobs", []):
            raw_location = (j.get("location") or {}).get("name", "")
            hub = normalize_india_location(raw_location)
            if not hub:
                continue

            title = j.get("title", "")
            jobs.append({
                "title": title,
                "company": j.get("company_name") or slug,
                "location": hub,
                "raw_location": raw_location,
                "role_type": tag_role_type(title),
                "url": j.get("absolute_url", ""),
                "ats": ats,
            })

    elif ats == "lever":
        url = f"https://api.lever.co/v0/postings/{slug}?mode=json"
        res = requests.get(url, timeout=15).json()
        for j in res if isinstance(res, list) else []:
            cats = j.get("categories") or {}
            raw_location = cats.get("location", "")
            hub = normalize_india_location(raw_location)
            if not hub:
                continue

            title = j.get("text", "")
            jobs.append({
                "title": title,
                "company": slug,
                "location": hub,
                "raw_location": raw_location,
                "role_type": tag_role_type(title),
                "url": j.get("hostedUrl", ""),
                "ats": ats,
            })

    elif ats == "ashby":
        url = f"https://api.ashbyhq.com/posting-api/job-board/{slug}?includeCompensation=true"
        res = requests.get(url, timeout=15).json()
        for j in res.get("jobs", []):
            raw_location = j.get("location", "")
            hub = normalize_india_location(raw_location)
            if not hub:
                continue

            title = j.get("title", "")
            jobs.append({
                "title": title,
                "company": slug,
                "location": hub,
                "raw_location": raw_location,
                "role_type": tag_role_type(title),
                "url": j.get("jobUrl", ""),
                "ats": ats,
            })

Path("data").mkdir(exist_ok=True)
Path("data/jobs.json").write_text(json.dumps(jobs, indent=2), encoding="utf-8")
print(f"Saved {len(jobs)} jobs to data/jobs.json")      