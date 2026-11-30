import datetime
import json
import os
import pathlib
import re
import urllib.request

USERNAME = os.environ.get("GITHUB_REPOSITORY_OWNER", "theRkakkad")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
README_PATH = pathlib.Path("README.md")

GRAPHQL_QUERY = """
query($login: String!) {
  user(login: $login) {
    followers {
      totalCount
    }
    contributionsCollection {
      contributionCalendar {
        totalContributions
      }
    }
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false) {
      totalCount
      nodes {
        stargazerCount
      }
    }
  }
}
"""


def fetch_github_stats(username: str, token: str) -> dict:
    """Fetch live contribution, star, repo, and follower counts via GitHub GraphQL."""
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": GRAPHQL_QUERY, "variables": {"login": username}}).encode(),
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "readme-updater",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        payload = json.loads(resp.read().decode())

    user = payload["data"]["user"]
    stars = sum(repo["stargazerCount"] for repo in user["repositories"]["nodes"])
    return {
        "contributions": user["contributionsCollection"]["contributionCalendar"]["totalContributions"],
        "followers": user["followers"]["totalCount"],
        "repos": user["repositories"]["totalCount"],
        "stars": stars,
    }


def replace_block(text: str, tag: str, content: str) -> str:
    pattern = re.compile(
        rf"(<!-- {tag}:START -->).*?(<!-- {tag}:END -->)",
        re.DOTALL,
    )
    return pattern.sub(rf"\1\n{content}\n\2", text)


def main() -> None:
    if not TOKEN:
        raise RuntimeError("GITHUB_TOKEN is required")

    stats = fetch_github_stats(USERNAME, TOKEN)
    today = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")

    contrib_badge = (
        f'<img src="https://img.shields.io/badge/CONTRIBUTIONS-{stats["contributions"]}'
        f'-0A0F1C?style=for-the-badge&labelColor=0A0F1C&color=5EE7FF&logo=github&logoColor=D9BD2A"'
        f' alt="Total Contributions: {stats["contributions"]}" />'
    )
    footer_note = (
        f'<sub>⚡ Auto-synced on <b>{today}</b> · '
        f'{stats["contributions"]} contributions · '
        f'{stats["repos"]} repos · '
        f'{stats["stars"]} stars</sub>'
    )

    readme = README_PATH.read_text(encoding="utf-8")
    readme = replace_block(readme, "CONTRIBUTIONS-BADGE", contrib_badge)
    readme = replace_block(readme, "LAST-UPDATED", footer_note)
    README_PATH.write_text(readme, encoding="utf-8")


if __name__ == "__main__":
    main()
