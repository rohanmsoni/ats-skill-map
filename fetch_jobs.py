import html
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
import requests

CITY_MAP = {
    "Bengaluru": ["bengaluru", "bangalore", "blr"],
    "Hyderabad": ["hyderabad", "hyd", "secunderabad"],
    "Pune": ["pune"],
    "NCR": ["delhi", "new delhi", "ncr", "gurgaon", "gurugram", "noida", "faridabad", "ghaziabad"],
    "Mumbai": ["mumbai", "navi mumbai", "thane", "bombay"],
    "Chennai": ["chennai", "madras"],
    "Ahmedabad": ["ahmedabad", "amdavad"],
    "Gandhinagar": ["gandhinagar", "gift city"],
    "Surat": ["surat"],
    "Vadodara": ["vadodara", "baroda"],
    "Rajkot": ["rajkot"],
}

SKILLS_MAP = {
    "Python": [r"\bpython\b"],
    "JavaScript": [r"\bjavascript\b", r"\bjs\b"],
    "TypeScript": [r"\btypescript\b", r"\bts\b"],
    "React": [r"\breact(?:\.js|js)?\b"],
    "Node.js": [r"\bnode(?:\.js|js)?\b"],
    "Java": [r"\bjava\b"],
    "Go": [r"\bgolang\b", r"\bgo\b"],
    "C++": [r"\bc\+\+\b", r"\bcpp\b"],
    "SQL": [r"\bsql\b"],
    "PostgreSQL": [r"\bpostgres(?:ql)?\b"],
    "MongoDB": [r"\bmongodb\b", r"\bmongo\b"],
    "AWS": [r"\baws\b", r"\bamazon web services\b"],
    "GCP": [r"\bgcp\b", r"\bgoogle cloud\b"],
    "Azure": [r"\bazure\b"],
    "Docker": [r"\bdocker\b"],
    "Kubernetes": [r"\bkubernetes\b", r"\bk8s\b"],
    "Git": [r"\bgit\b"],
    "ML": [r"\bmachine learning\b", r"\bml\b"],
    "PyTorch": [r"\bpytorch\b"],
    "TensorFlow": [r"\btensorflow\b"],
    "LLM": [r"\bllm(?:s)?\b", r"\blarge language model(?:s)?\b"],
    "NLP": [r"\bnlp\b", r"\bnatural language processing\b"],
    "Data Analysis": [r"\bpandas\b", r"\bnumpy\b", r"\bpower bi\b", r"\btableau\b"],
    "REST API": [r"\brest(?:ful)?\s*api(?:s)?\b", r"\bgraphql\b"],
}

def strip_html(text: str) -> str:
    """Removes HTML tags and decodes HTML entities from job descriptions."""
    if not text:
        return ""
    unescaped = html.unescape(text)
    return re.sub(r"<[^>]+>", " ", unescaped)

def extract_skills(title: str, description: str) -> list[str]:
    """Returns a sorted list of matched skills from title + description."""
    combined = f"{title} {strip_html(description)}".lower()
    found = []
    for skill, patterns in SKILLS_MAP.items():
        if any(re.search(pat, combined) for pat in patterns):
            found.append(skill)
    return sorted(found)

def normalize_india_location(raw_location: str) -> str | None:
    """Returns a normalized Indian hub name, 'Remote - India', or None if not in India."""
    if not raw_location:
        return None
    loc = raw_location.lower()

    for hub, keywords in CITY_MAP.items():
        if any(re.search(rf"\b{re.escape(k)}\b", loc) for k in keywords):
            return hub

    if "india" in loc and "remote" in loc:
        return "Remote - India"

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
            description = j.get("content", "")
            jobs.append({
                "title": title,
                "company": j.get("company_name") or slug,
                "location": hub,
                "raw_location": raw_location,
                "role_type": tag_role_type(title),
                "skills": extract_skills(title, description),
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
            description = j.get("descriptionPlain", "") or j.get("description", "")
            jobs.append({
                "title": title,
                "company": slug,
                "location": hub,
                "raw_location": raw_location,
                "role_type": tag_role_type(title),
                "skills": extract_skills(title, description),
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
            description = j.get("descriptionPlain", "") or j.get("descriptionHtml", "")
            jobs.append({
                "title": title,
                "company": slug,
                "location": hub,
                "raw_location": raw_location,
                "role_type": tag_role_type(title),
                "skills": extract_skills(title, description),
                "url": j.get("jobUrl", ""),
                "ats": ats,
            })
    elif ats == "smartrecruiters":
        url = f"https://api.smartrecruiters.com/v1/companies/{slug}?includeCompensation=true"
        res = requests.get(url, timeout=15).json()
        for j in res.get("jobs", []):
            raw_location = j.get("location", "")
            hub = normalize_india_location(raw_location)
            if not hub:
                continue

            title = j.get("title", "")
            description = j.get("descriptionPlain", "") or j.get("descriptionHtml", "")
            jobs.append({
                "title": title,
                "company": slug,
                "location": hub,
                "raw_location": raw_location,
                "role_type": tag_role_type(title),
                "skills": extract_skills(title, description),
                "url": j.get("jobUrl", ""),
                "ats": ats,
            })
    elif ats == "workable":
        url = f"https://apply.workable.com/api/v1/widget/accounts/{slug}?includeCompensation=true"
        res = requests.get(url, timeout=15).json()
        for j in res.get("jobs", []):
            raw_location = j.get("location", "")
            hub = normalize_india_location(raw_location)
            if not hub:
                continue

            title = j.get("title", "")
            description = j.get("descriptionPlain", "") or j.get("descriptionHtml", "")
            jobs.append({
                "title": title,
                "company": slug,
                "location": hub,
                "raw_location": raw_location,
                "role_type": tag_role_type(title),
                "skills": extract_skills(title, description),
                "url": j.get("jobUrl", ""),
                "ats": ats,
            })

# Build skill demand summary (overall, by city, and by role type)
overall_skills = Counter()
by_city = defaultdict(Counter)
by_role_type = defaultdict(Counter)

for job in jobs:
    for skill in job["skills"]:
        overall_skills[skill] += 1
        by_city[job["location"]][skill] += 1
        by_role_type[job["role_type"]][skill] += 1

skills_summary = {
    "total_jobs": len(jobs),
    "overall": dict(overall_skills.most_common()),
    "by_city": {city: dict(cnt.most_common()) for city, cnt in by_city.items()},
    "by_role_type": {rt: dict(cnt.most_common()) for rt, cnt in by_role_type.items()},
}

Path("data").mkdir(exist_ok=True)
Path("data/jobs.json").write_text(json.dumps(jobs, indent=2), encoding="utf-8")
Path("data/skills_summary.json").write_text(json.dumps(skills_summary, indent=2), encoding="utf-8")

print(f"Saved {len(jobs)} jobs to data/jobs.json")
print(f"Top skills: {overall_skills.most_common(10)}")