#!/usr/bin/env python3
"""Generate the data-driven profile cards for the Suraim189 README.

Outputs (in OUT_DIR, default ``assets``):
  - terminal.svg   animated terminal snapshot built from live GitHub data
  - languages.svg  donut card of the most-used languages across owned public repos

Uses only the Python standard library and the GitHub GraphQL API. Requires
GITHUB_TOKEN; there is intentionally no sample-data fallback so the committed
cards can never show invented numbers.
"""
from __future__ import annotations

import json
import math
import os
import sys
import urllib.request
from html import escape

USER = os.environ.get("GH_USER", "Suraim189")
TOKEN = os.environ.get("GITHUB_TOKEN", "").strip()
OUT = os.environ.get("OUT_DIR", "assets")

# shared design tokens (kept in sync with the static artwork)
FONT = "Inter, 'Segoe UI', 'Helvetica Neue', Arial, 'Liberation Sans', sans-serif"
MONO = "'JetBrains Mono', 'Fira Code', 'SFMono-Regular', Consolas, 'Liberation Mono', monospace"
TEXT = "#E6EEFA"
MUTED = "#8DA2C0"
DIM = "#6B82A2"
FAINT = "#3C5276"
BLUE = "#6EA8FE"
BLUE_BRIGHT = "#85B6FF"
PURPLE = "#A78BFA"
PURPLE_BRIGHT = "#C4B5FD"
CARD_BG = "#0B1220"
CARD_BORDER = "#1C2E4A"

LANG_COLORS = ["#6EA8FE", "#A78BFA", "#38BDF8", "#C4B5FD", "#5B6CFF", "#8B5CF6"]

QUERY = """
query($login: String!) {
  user(login: $login) {
    repositories(ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC, first: 100) {
      totalCount
      nodes {
        stargazerCount
        languages(first: 8, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name } }
        }
      }
    }
    contributionsCollection {
      totalCommitContributions
      totalPullRequestContributions
      contributionCalendar { totalContributions }
    }
  }
}
"""


def gql(query: str, variables: dict) -> dict:
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables}).encode("utf-8"),
        headers={
            "Authorization": f"bearer {TOKEN}",
            "Content-Type": "application/json",
            "User-Agent": "Suraim189-profile-cards",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        payload = json.load(resp)
    if payload.get("errors"):
        raise RuntimeError(f"GraphQL errors: {payload['errors']}")
    return payload["data"]


def load_data() -> dict:
    if not TOKEN:
        raise SystemExit("GITHUB_TOKEN is required (no sample-data fallback).")
    user = gql(QUERY, {"login": USER})["user"]
    repos = user["repositories"]
    agg: dict[str, int] = {}
    for repo in repos["nodes"]:
        for edge in repo["languages"]["edges"]:
            name = edge["node"]["name"]
            agg[name] = agg.get(name, 0) + int(edge["size"])
    languages = sorted(agg.items(), key=lambda kv: (-kv[1], kv[0]))
    collection = user["contributionsCollection"]
    return {
        "login": USER,
        "repos": int(repos["totalCount"]),
        "stars": sum(int(n["stargazerCount"]) for n in repos["nodes"]),
        "commits": int(collection["totalCommitContributions"]),
        "prs": int(collection["totalPullRequestContributions"]),
        "contributions": int(collection["contributionCalendar"]["totalContributions"]),
        "languages": languages,
    }


def esc(value) -> str:
    return escape(str(value), quote=True)


# --------------------------------------------------------------------------
# terminal.svg — terminal-style snapshot
# --------------------------------------------------------------------------
def terminal_svg(d: dict) -> str:
    pr_label = f"{d['prs']} PR" + ("" if d["prs"] == 1 else "s")
    rows = [
        ("cmd", "whoami"),
        ("out", "Suraim Ahmad · Software Engineering Undergraduate @ NTU"),
        ("cmd", "cat focus.txt"),
        ("out", "Software Development · AI Engineering · Data Structures & Algorithms"),
        ("cmd", "cat stack.txt"),
        ("out", "C++ · C# · Python · SQL · .NET · WinForms · RAG"),
        ("cmd", "profile --stats"),
        ("out", f"{d['repos']} public repos · {d['contributions']} contributions · {pr_label}"),
        ("cmd", "cat now.txt"),
        ("out", "Building CampusConnect · Exploring advanced RAG & AI agents"),
    ]

    W, H = 920, 382
    X0, Y0, LH, FS = 30, 90, 25.5, 15

    s = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-labelledby="termTitle termDesc">',
        f'<title id="termTitle">Terminal snapshot — {esc(d["login"])}</title>',
        '<desc id="termDesc">Terminal-style card: Suraim Ahmad, Software Engineering undergraduate at NTU, '
        'focused on software development, AI engineering and DSA; stack C++, C#, Python, SQL, .NET, WinForms and RAG; '
        f'{d["repos"]} public repos, {d["contributions"]} contributions; currently building CampusConnect and exploring advanced RAG and AI agents.</desc>',
        '<defs>',
        f'<clipPath id="win"><rect width="{W}" height="{H}" rx="16"/></clipPath>',
        f'<linearGradient id="termBg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#07101E"/><stop offset="1" stop-color="#0A1528"/></linearGradient>',
        '</defs>',
    ]
    yl = Y0 + len(rows) * LH
    s.append('<g clip-path="url(#win)">')
    s.append(f'<rect width="{W}" height="{H}" fill="url(#termBg)"/>')
    s.append(f'<rect width="{W}" height="40" fill="#0D1830"/>')
    s.append(f'<line x1="0" y1="40" x2="{W}" y2="40" stroke="#223A5E" stroke-width="1"/>')
    for cx, col in ((24, "#F07178"), (46, "#E0AF68"), (68, "#7FD88F")):
        s.append(f'<circle cx="{cx}" cy="20" r="5.5" fill="{col}" opacity="0.85"/>')
    s.append(f'<text x="{W / 2:.0f}" y="25" font-size="12.5" text-anchor="middle" font-family="{MONO}" fill="{DIM}">suraim@ntu: ~/profile</text>')
    for i, (kind, text) in enumerate(rows):
        y = Y0 + i * LH
        if kind == "cmd":
            body = f'<tspan fill="{PURPLE}">$ </tspan><tspan fill="{BLUE_BRIGHT}">{esc(text)}</tspan>'
        else:
            body = f'<tspan fill="{PURPLE}">→ </tspan><tspan fill="{TEXT}">{esc(text)}</tspan>'
        s.append(f'<text x="{X0}" y="{y:.1f}" font-size="{FS}" font-family="{MONO}" xml:space="preserve">{body}</text>')
    s.append(f'<text x="{X0}" y="{yl:.1f}" font-size="{FS}" font-family="{MONO}" fill="{PURPLE}">$ </text>')
    s.append(
        f'<rect x="{X0 + 18:.1f}" y="{yl - 13:.1f}" width="8.5" height="17" rx="1.5" fill="{PURPLE_BRIGHT}">'
        '<animate attributeName="opacity" values="1;0;1" dur="1.1s" repeatCount="indefinite"/></rect>'
    )
    s.append('</g>')
    s.append(f'<rect x="0.75" y="0.75" width="{W - 1.5}" height="{H - 1.5}" rx="15.5" fill="none" stroke="#223A5E" stroke-width="1.5"/>')
    s.append('</svg>')
    return "\n".join(s)


# --------------------------------------------------------------------------
# languages.svg — donut + legend card (matches github-readme-stats palette)
# --------------------------------------------------------------------------
SHORT = {"Jupyter Notebook": "Jupyter"}


def languages_svg(d: dict) -> str:
    W, H = 400, 195
    langs = d["languages"]
    total = sum(size for _, size in langs)
    s = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-labelledby="langTitle langDesc">',
        '<title id="langTitle">Most used languages</title>',
        '<desc id="langDesc">Share of code by language across owned public repositories.</desc>',
        f'<rect x="0.75" y="0.75" width="{W - 1.5}" height="{H - 1.5}" rx="15.5" fill="{CARD_BG}" stroke="{CARD_BORDER}" stroke-width="1.5"/>',
        f'<text x="22" y="31" font-family="{FONT}" font-size="15" font-weight="700" fill="{BLUE_BRIGHT}">Most Used Languages</text>',
    ]
    if not total:
        s.append(f'<text x="{W / 2}" y="112" font-family="{FONT}" font-size="13" text-anchor="middle" fill="{MUTED}">No language data yet</text>')
        s.append('</svg>')
        return "\n".join(s)

    # top 4 languages + Other (so the ring always totals 100%)
    if len(langs) > 4:
        top = list(langs[:4])
        other = sum(size for _, size in langs[4:])
        if other:
            top.append(("Other", other))
    else:
        top = list(langs)
    shares = [(name, size, size * 100.0 / total) for name, size in top]

    cx, cy, r, sw = 76, 112, 44, 15
    circ = 2 * math.pi * r
    s.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="#16233A" stroke-width="{sw}"/>')
    start = 0.0
    for i, (name, size, pct) in enumerate(shares):
        col = LANG_COLORS[i % len(LANG_COLORS)]
        seg = circ * size / total
        ln = max(seg - 1.8, 0.6)
        s.append(
            f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{col}" stroke-width="{sw}" '
            f'stroke-dasharray="{ln:.2f} {circ - ln:.2f}" stroke-dashoffset="{-start:.2f}" transform="rotate(-90 {cx} {cy})"/>'
        )
        start += seg
    top_name, _, top_pct = shares[0]
    s.append(f'<text x="{cx}" y="{cy + 2}" font-family="{FONT}" font-size="21" font-weight="800" text-anchor="middle" fill="{TEXT}">{top_pct:.0f}%</text>')
    s.append(f'<text x="{cx}" y="{cy + 18}" font-family="{FONT}" font-size="10.5" text-anchor="middle" fill="{MUTED}">{esc(SHORT.get(top_name, top_name))}</text>')

    # legend rows
    row_y = [64, 89.5, 115, 140.5, 166]
    for i, (name, size, pct) in enumerate(shares):
        col = LANG_COLORS[i % len(LANG_COLORS)]
        y = row_y[i]
        s.append(f'<circle cx="146" cy="{y - 4:.1f}" r="4.2" fill="{col}"/>')
        s.append(f'<text x="158" y="{y:.1f}" font-family="{FONT}" font-size="12.6" fill="#D6E2F3">{esc(name)}</text>')
        s.append(f'<text x="378" y="{y:.1f}" font-family="{MONO}" font-size="11.6" text-anchor="end" fill="{MUTED}">{pct:.1f}%</text>')
    s.append('</svg>')
    return "\n".join(s)


def main() -> None:
    try:
        data = load_data()
    except Exception as exc:  # surface errors clearly in the Actions log
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(1)
    os.makedirs(OUT, exist_ok=True)
    outputs = {"terminal.svg": terminal_svg(data), "languages.svg": languages_svg(data)}
    for name, svg in outputs.items():
        with open(os.path.join(OUT, name), "w", encoding="utf-8") as fh:
            fh.write(svg)
    print(
        "updated:", ", ".join(outputs),
        "| repos:", data["repos"],
        "| contributions:", data["contributions"],
        "| PRs:", data["prs"],
        "| languages:", ", ".join(f"{n} {s * 100 / sum(v for _, v in data['languages']):.1f}%" for n, s in data["languages"][:5]),
    )


if __name__ == "__main__":
    main()
