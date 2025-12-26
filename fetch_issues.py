import warnings
warnings.simplefilter("ignore")
import requests
import os
import pandas as pd

OWNER = "spring-projects"
REPO = "spring-boot"
BASE_URL = "https://api.github.com"

TOKEN = os.getenv("GITHUB_TOKEN")
if not TOKEN:
    raise RuntimeError("GITHUB_TOKEN is not set")

HEADERS = {
    "Accept": "application/vnd.github+json",
    "Authorization": f"Bearer {TOKEN}"
}

# Label → 分类（优先级顺序）
CATEGORY_PRIORITY = [
    ("status: noteworthy", "Noteworthy Changes"),
    ("type: dependency-upgrade", "Dependency Upgrades"),
    ("type: enhancement", "New Features"),
    ("type: bug", "Bug Fixes"),
]

# === Milestone 过滤规则 ===
TARGET_MILESTONES = {"3.x", "3.3.x", "3.4.x", "3.5.x"}

def is_target_milestone(title: str) -> bool:
    return title in TARGET_MILESTONES

def get_milestones():
    url = f"{BASE_URL}/repos/{OWNER}/{REPO}/milestones"
    params = {"state": "all", "per_page": 100}
    res = requests.get(url, headers=HEADERS, params=params)
    res.raise_for_status()
    return res.json()

def classify(labels):
    label_names = [l["name"] for l in labels]
    for label, category in CATEGORY_PRIORITY:
        if label in label_names:
            return category
    return None

def get_issues(milestone_number, milestone_title):
    page = 1
    results = []

    while True:
        url = f"{BASE_URL}/repos/{OWNER}/{REPO}/issues"
        params = {
            "state": "all",
            "milestone": milestone_number,
            "per_page": 100,
            "page": page
        }
        res = requests.get(url, headers=HEADERS, params=params)
        res.raise_for_status()
        issues = res.json()
        if not issues:
            break

        for issue in issues:
            category = classify(issue["labels"])
            if not category:
                continue

            print(f"[{milestone_title}] {issue['title']}")

            results.append({
                "変更点概要": issue["title"],
                "分類": category,
                "取り込み版本": milestone_title,
                "変更点詳細": issue["html_url"]
            })

        page += 1

    return results

def main():
    milestones = get_milestones()
    target = [m for m in milestones if is_target_milestone(m["title"])]

    print("TARGET MILESTONES:", [m["title"] for m in target])

    all_rows = []
    index = 1

    for m in sorted(target, key=lambda x: x["title"]):
        rows = get_issues(m["number"], m["title"])
        for r in rows:
            r["项番"] = index
            index += 1
            all_rows.append(r)

    if not all_rows:
        print("⚠️ No issues found in target milestones")
        return

    df = pd.DataFrame(all_rows, columns=[
        "项番",
        "変更点概要",
        "分類",
        "取り込み版本",
        "変更点詳細"
    ])

    output = "spring-boot-3.3.x-to-3.5.x.tsv"
    df.to_csv(
        output,
        index=False,
        sep="\t",          # ← Tab 分隔
        encoding="utf-8-sig"
    )
    print(f"✅ Exported {len(df)} rows to {output}")

if __name__ == "__main__":
    main()