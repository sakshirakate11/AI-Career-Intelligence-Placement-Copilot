"""Load and rank real job descriptions provided through a configured local catalog."""

import csv
import json
import os
from pathlib import Path
from collections.abc import Mapping, Sequence

from services.semantic_engine import rank_texts


def load_configured_jobs(path: str | None = None) -> list[dict[str, object]]:
    source_path = path or os.getenv("JOB_DATA_PATH", "").strip()
    if not source_path:
        return []
    file_path = Path(source_path).expanduser()
    if not file_path.is_file():
        raise FileNotFoundError(f"Configured job catalog does not exist: {file_path}")

    if file_path.suffix.lower() == ".json":
        payload = json.loads(file_path.read_text(encoding="utf-8"))
        if isinstance(payload, Mapping):
            payload = payload.get("jobs")
        if not isinstance(payload, list):
            raise ValueError("JSON job catalogs must contain a list or a 'jobs' list.")
        raw_jobs = payload
    elif file_path.suffix.lower() == ".csv":
        with file_path.open("r", encoding="utf-8-sig", newline="") as job_file:
            raw_jobs = list(csv.DictReader(job_file))
    else:
        raise ValueError("Configured job catalogs must be CSV or JSON files.")

    jobs = []
    for index, item in enumerate(raw_jobs, start=1):
        if not isinstance(item, Mapping):
            raise ValueError(f"Job catalog record {index} is not an object.")
        title = item.get("title") or item.get("job_title")
        description = item.get("description") or item.get("job_description")
        if not isinstance(title, str) or not title.strip():
            raise ValueError(f"Job catalog record {index} is missing a title.")
        if not isinstance(description, str) or not description.strip():
            raise ValueError(f"Job catalog record {index} is missing a description.")
        jobs.append({
            "title": title.strip(),
            "description": description.strip(),
            "required_skills": item.get("required_skills", ""),
            "preferred_skills": item.get("preferred_skills", ""),
        })
    return jobs


def rank_jobs_for_resume(
    resume_text: str,
    jobs: Sequence[Mapping[str, object]],
) -> list[dict[str, object]]:
    candidates = [
        {
            "title": str(job["title"]),
            "text": str(job["description"]),
        }
        for job in jobs
        if isinstance(job.get("title"), str)
        and isinstance(job.get("description"), str)
    ]
    return rank_texts(resume_text, candidates)
