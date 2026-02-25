#!/usr/bin/env python3
import os
import subprocess
import sys
import argparse
import tomllib
from pathlib import Path
import httpx

CONFIG_PATH = Path.home() / ".standup.toml"
OPENROUTER_API_KEY = os.environ.get("OPENROUTER_API_KEY", "")
MODEL = "arcee-ai/trinity-large-preview:free"


def load_config():
    if not CONFIG_PATH.exists():
        print(f"no config found at {CONFIG_PATH}")
        sys.exit(1)
    with open(CONFIG_PATH, "rb") as f:
        return tomllib.load(f)


def get_commits(repo_path, since_hours):
    result = subprocess.run(
        ["git", "log", f"--since={since_hours} hours ago", "--oneline", "--no-merges"],
        cwd=Path(repo_path).expanduser(),
        capture_output=True,
        text=True
    )
    lines = result.stdout.strip()
    if not lines:
        return None
    return lines


def copy_to_clipboard(text):
    try:
        subprocess.run(["xclip", "-selection", "clipboard"], input=text.encode(), check=True)
        return "xclip"
    except FileNotFoundError:
        pass
    try:
        subprocess.run(["xsel", "--clipboard", "--input"], input=text.encode(), check=True)
        return "xsel"
    except FileNotFoundError:
        pass
    try:
        subprocess.run(["pbcopy"], input=text.encode(), check=True)
        return "pbcopy"
    except FileNotFoundError:
        pass
    return None


def summarize(commits_by_repo, since_hours):
    if not OPENROUTER_API_KEY:
        print("ERROR: set OPENROUTER_API_KEY env var")
        sys.exit(1)

    raw = ""
    for repo_name, (description, commits) in commits_by_repo.items():
        raw += f"\nrepo: {repo_name} ({description})\n{commits}\n"

    prompt = f"""You are writing a brief daily standup message for a developer.
Based on these git commits from the last {since_hours} hours, write a short standup in plain text.
Format: 2-3 sentences max. No bullet points. No emojis. Just what was done, plain and direct.
Group work naturally by project if there are multiple. Keep it short.

Commits:
{raw}

Standup:"""

    response = httpx.post(
        "https://openrouter.ai/api/v1/chat/completions",
        headers={
            "Authorization": f"Bearer {OPENROUTER_API_KEY}",
            "Content-Type": "application/json",
        },
        json={
            "model": MODEL,
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": 200,
        },
        timeout=30,
    )

    return response.json()["choices"][0]["message"]["content"].strip()


def main():
    parser = argparse.ArgumentParser(description="generate a standup from your git commits")
    parser.add_argument("--since", type=int, default=24, metavar="HOURS",
                        help="how many hours back to look (default: 24)")
    parser.add_argument("--no-copy", action="store_true",
                        help="do not copy result to clipboard")
    args = parser.parse_args()

    config = load_config()
    repos = config.get("repos", {})

    if not repos:
        print("no repos defined in ~/.standup.toml")
        sys.exit(1)

    commits_by_repo = {}
    for name, meta in repos.items():
        path = meta.get("path")
        description = meta.get("description", "")
        if not path:
            continue
        expanded = Path(path).expanduser()
        if not expanded.exists():
            print(f"warning: {path} does not exist, skipping")
            continue
        commits = get_commits(path, args.since)
        if commits:
            commits_by_repo[name] = (description, commits)

    if not commits_by_repo:
        print(f"no commits in the last {args.since} hours across configured repos")
        sys.exit(0)

    #print(f"commits found in: {', '.join(commits_by_repo.keys())}\n")

    summary = summarize(commits_by_repo, args.since)
    print(summary)

    if not args.no_copy:
        tool = copy_to_clipboard(summary)
        if tool:
            pass 
        else:
            print("\ncould not copy to clipboard (install xclip or xsel)")


if __name__ == "__main__":
    main()
