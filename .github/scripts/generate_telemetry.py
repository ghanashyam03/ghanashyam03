#!/usr/bin/env python3
"""Generate dark and light GitHub profile telemetry SVGs from live GraphQL stats."""

from __future__ import annotations

import json
import os
import urllib.request
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

USERNAME = os.environ.get("GITHUB_USER", "ghanashyam03")
QUERY = """
query($login: String!) {
  user(login: $login) {
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC) {
      totalCount
      nodes {
        name
        stargazerCount
        primaryLanguage {
          name
          color
        }
      }
    }
    contributionsCollection {
      contributionCalendar {
        totalContributions
      }
    }
    pullRequests(first: 100, states: MERGED, orderBy: {field: CREATED_AT, direction: DESC}) {
      totalCount
      nodes {
        repository {
          owner {
            login
          }
        }
      }
    }
  }
}
"""

THEMES = {
    "dark": {
        "bg": "#0d1117",
        "border": "#30363d",
        "panel": "#161b22",
        "eyebrow": "#22D3EE",
        "text": "#f0f6fc",
        "sub": "#8b949e",
        "muted": "#6e7681",
        "track": "#21262d",
    },
    "light": {
        "bg": "#ffffff",
        "border": "#d0d7de",
        "panel": "#f6f8fa",
        "eyebrow": "#0284C7",
        "text": "#1f2328",
        "sub": "#57606a",
        "muted": "#8c959f",
        "track": "#eaeef2",
    },
}

LANG_COLORS_FALLBACK = {
    "Python": "#3572A5",
    "TypeScript": "#3178c6",
    "JavaScript": "#f1e05a",
    "Kotlin": "#A97BFF",
    "HTML": "#e34c26",
}


def fetch_stats(token: str) -> dict:
    payload = json.dumps({"query": QUERY, "variables": {"login": USERNAME}}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "ghanashyam03-telemetry",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    if "errors" in data:
        raise RuntimeError(f"GraphQL error: {data['errors']}")
    return data["data"]["user"]


def build_svg(stats: dict, theme_name: str, updated_date: str) -> str:
    t = THEMES[theme_name]
    repos = stats["repositories"]["nodes"]
    repo_count = stats["repositories"]["totalCount"]
    stars = sum(r["stargazerCount"] for r in repos)
    contributions = stats["contributionsCollection"]["contributionCalendar"]["totalContributions"]

    merged_prs = stats["pullRequests"]["nodes"]
    upstream_merged = sum(
        1 for pr in merged_prs if pr["repository"]["owner"]["login"].lower() != USERNAME.lower()
    )

    lang_counts: Counter[str] = Counter()
    lang_colors: dict[str, str] = {}
    for r in repos:
        pl = r.get("primaryLanguage")
        if pl and pl.get("name"):
            name = pl["name"]
            lang_counts[name] += 1
            lang_colors[name] = pl.get("color") or LANG_COLORS_FALLBACK.get(name, "#8b949e")

    total_coded = sum(lang_counts.values()) or 1
    top_langs = lang_counts.most_common(5)

    bar_x = 34
    bar_w = 772
    bar_y = 140
    segments_svg = []
    legend_svg = []
    cursor_x = float(bar_x)
    legend_x = 34.0

    for idx, (lang, count) in enumerate(top_langs):
        pct = count / total_coded
        seg_w = (bar_x + bar_w - cursor_x) if idx == len(top_langs) - 1 else round(bar_w * pct, 2)
        color = lang_colors.get(lang, "#8b949e")
        rx = ' rx="3"' if idx == 0 or idx == len(top_langs) - 1 else ""
        segments_svg.append(
            f'<rect x="{cursor_x:.2f}" y="{bar_y}" width="{max(seg_w - 1.5, 2):.2f}" height="8"{rx} fill="{color}" />'
        )
        cursor_x += seg_w

        pct_label = round(pct * 100)
        legend_text = f"{lang} · {count} ({pct_label}%)"
        legend_svg.append(
            f'<circle cx="{legend_x + 4:.1f}" cy="168" r="4" fill="{color}" />'
            f'<text x="{legend_x + 13:.1f}" y="172" class="legend">{legend_text}</text>'
        )
        legend_x += len(legend_text) * 6.8 + 26

    metrics = [
        ("CONTRIBUTIONS (1Y)", f"{contributions:,}"),
        ("ORIGINAL REPOS", str(repo_count)),
        ("STARS EARNED", str(stars)),
        ("EXTERNAL PRs MERGED", str(upstream_merged)),
    ]

    cards_svg = []
    card_w = 181
    gap = 16
    for i, (label, val) in enumerate(metrics):
        cx = 34 + i * (card_w + gap)
        cards_svg.append(
            f'<rect x="{cx}" y="52" width="{card_w}" height="62" rx="6" fill="{t["panel"]}" stroke="{t["border"]}" stroke-width="0.8" />'
            f'<text x="{cx + 14}" y="73" class="label">{label}</text>'
            f'<text x="{cx + 14}" y="100" class="value">{val}</text>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="840" height="196" viewBox="0 0 840 196" role="img" aria-label="GitHub Telemetry Snapshot for {USERNAME}">
  <defs>
    <style>
      .bg {{ fill: {t["bg"]}; stroke: {t["border"]}; stroke-width: 1; }}
      .eyebrow {{ font: 600 10.5px ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; fill: {t["eyebrow"]}; letter-spacing: 1.5px; }}
      .stamp {{ font: 500 10.5px ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; fill: {t["muted"]}; }}
      .label {{ font: 600 10px ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; fill: {t["sub"]}; letter-spacing: 0.9px; }}
      .value {{ font: 700 21px ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; fill: {t["text"]}; }}
      .legend {{ font: 500 11px ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; fill: {t["sub"]}; }}
    </style>
  </defs>

  <rect x="0.5" y="0.5" width="839" height="195" rx="10" class="bg" />
  <text x="34" y="32" class="eyebrow">TELEMETRY // LIVE GITHUB METRICS</text>
  <text x="806" y="32" text-anchor="end" class="stamp">UPDATED {updated_date}</text>

  {''.join(cards_svg)}

  <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="8" rx="3" fill="{t["track"]}" />
  {''.join(segments_svg)}
  {''.join(legend_svg)}
</svg>
"""


def main() -> None:
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        stats = fetch_stats(token)
    else:
        fallback_path = Path(os.environ["TELEMETRY_JSON"])
        stats = json.loads(fallback_path.read_text(encoding="utf-8"))["data"]["user"]

    updated = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    out_dir = Path(__file__).resolve().parents[2] / "assets"
    out_dir.mkdir(parents=True, exist_ok=True)
    for theme in ("dark", "light"):
        (out_dir / f"telemetry-{theme}.svg").write_text(
            build_svg(stats, theme, updated), encoding="utf-8", newline="\n"
        )


if __name__ == "__main__":
    main()
