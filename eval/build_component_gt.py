"""Build a frozen ground-truth set for evaluating component classification.

Ground truth = the repository an issue was filed in. Each repo below is about one component,
and the classifier never sees the repo name (it reads only title + body).

Split:
  dev  = newest issues (page 1)  -> may be looked at when tuning keywords
  test = older issues (page 2)   -> held out; only used to report the final score

Run once:  uv run python eval/build_component_gt.py
Writes:    eval/data/component_gt.json   (commit it, so every evaluation uses the same data)
"""
import json
import os
from datetime import date
from pathlib import Path

import httpx

REPOS = {
    "NVIDIA/open-gpu-kernel-modules": "gpu",
    "intel/compute-runtime": "gpu",
    "tianocore/edk2": "firmware",
    "intel/Intel-Linux-Processor-Microcode-Data-Files": "cpu",
}
PER_SPLIT = 30
BODY_CHARS = 2000
OUT = Path(__file__).parent / "data" / "component_gt.json"


def main() -> None:
    headers = {"Accept": "application/vnd.github+json"}
    if os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = f"Bearer {os.environ['GITHUB_TOKEN']}"

    items = []
    with httpx.Client(timeout=60, headers=headers) as client:
        for repo, component in REPOS.items():
            for split, page in (("dev", 1), ("test", 2)):
                r = client.get(f"https://api.github.com/repos/{repo}/issues",
                               params={"state": "all", "per_page": 100, "page": page,
                                       "sort": "created", "direction": "desc"})
                r.raise_for_status()
                issues = [i for i in r.json() if "pull_request" not in i][:PER_SPLIT]
                for i in issues:
                    items.append({
                        "split": split,
                        "repo": repo,
                        "number": i["number"],
                        "url": i["html_url"],
                        "title": i["title"],
                        "body": (i.get("body") or "")[:BODY_CHARS],
                        "true_component": component,
                    })
                print(f"{repo:52} {split}: {len(issues)} issues")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({
        "description": "Component ground truth: the repository each issue was filed in.",
        "created": date.today().isoformat(),
        "repos": REPOS,
        "items": items,
    }, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"\nsaved {len(items)} issues to {OUT}")


if __name__ == "__main__":
    main()
