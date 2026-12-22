import requests
import json
from pathlib import Path
import requests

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
            jobs.append({
                "ats": ats,
                "company": slug,
                "title": j.get("title", ""),
                "location": (j.get("location") or {}).get("name", "Unknown"),
                "url": j.get("absolute_url", ""),
            })
    elif ats == "lever":
        url = f"https://api.lever.co/v0/postings/{slug}?mode=json"
        res = requests.get(url, timeout=15).json()
        for j in res if isinstance(res, list) else []:
            cats = j.get("categories") or {}
            jobs.append({
                "ats": ats,
                "company": slug,
                "title": j.get("text", ""),
                "location": cats.get("location", "Unknown"),
                "url": j.get("hostedUrl", ""),
            })
    elif ats == "ashby":
        url = f"https://api.ashbyhq.com/posting-api/job-board/{slug}?includeCompensation=true"
        res = requests.get(url, timeout=15).json()
        for j in res.get("jobs", []):
            jobs.append({
                "ats": ats,
                "company": slug,
                "title": j.get("title", ""),
                "location": j.get("location", "Unknown"),
                "url": j.get("jobUrl", ""),
            })

Path("data").mkdir(exist_ok=True)
Path("data/jobs.json").write_text(json.dumps(jobs, indent=2), encoding="utf-8")
print(f"Saved {len(jobs)} jobs to data/jobs.json")