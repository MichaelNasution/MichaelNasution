import json
import subprocess
from datetime import date
from html import escape
from pathlib import Path

query = """
{user(login:"MichaelNasution"){contributionsCollection{
  contributionCalendar{totalContributions weeks{contributionDays{date weekday contributionLevel contributionCount}}}
  totalCommitContributions totalIssueContributions totalPullRequestContributions totalPullRequestReviewContributions
  commitContributionsByRepository(maxRepositories:100){repository{nameWithOwner isPrivate} contributions{totalCount}}
}}}
"""
data = json.loads(subprocess.check_output(["gh", "api", "graphql", "-f", "query=" + query]))
activity = data["data"]["user"]["contributionsCollection"]
calendar = activity["contributionCalendar"]
parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="850" height="530" viewBox="0 0 850 530" role="img" aria-labelledby="title">',
         '<title id="title">MichaelNasution contribution calendar and activity overview</title>',
         '<rect width="850" height="530" rx="8" fill="#0d1117"/>',
         '<g font-family="system-ui,sans-serif">']

def label(x, y, value, size=12, color="#9198a1", anchor="start"):
    parts.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" text-anchor="{anchor}">{escape(str(value))}</text>')

colors = dict(zip(["NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"],
                  ["#161b22", "#033a16", "#196c2e", "#2ea043", "#56d364"]))
def square(x, y, color, title=""):
    parts.append(f'<rect x="{x}" y="{y}" width="11" height="11" rx="2" fill="{color}"><title>{escape(title)}</title></rect>')

label(20, 31, f"{calendar['totalContributions']:,} contributions in the last year", 18, "#f0f6fc")
parts.append('<rect x="18" y="46" width="814" height="466" rx="6" fill="none" stroke="#3d444d"/>')
previous_month = None
for i, week in enumerate(calendar["weeks"]):
    x = 77 + i * 14
    for day in week["contributionDays"]:
        when = date.fromisoformat(day["date"])
        if when.month != previous_month:
            if i < len(calendar["weeks"]) - 1 and (i != 0 or when.day < 22):
                label(x, 72, when.strftime("%b"))
            previous_month = when.month
        square(x, 80 + day["weekday"] * 14, colors[day["contributionLevel"]],
               f"{when}: {day['contributionCount']} contributions")
for i, name in [(1, "Mon"), (3, "Wed"), (5, "Fri")]:
    label(42, 90 + i * 14, name)
label(667, 200, "Less")
for i, color in enumerate(colors.values()):
    square(699 + i * 14, 190, color)
label(774, 200, "More")
parts.append('<path d="M18 218H832 M425 238V492" stroke="#3d444d"/>')
label(38, 255, "Activity overview", 16, "#f0f6fc")
label(38, 302, "Commits contributed to", 14, "#f0f6fc")
repos = sorted((r for r in activity["commitContributionsByRepository"] if not r["repository"]["isPrivate"]),
               key=lambda r: -r["contributions"]["totalCount"])
for i, row in enumerate(repos[:3]):
    name = row["repository"]["nameWithOwner"]
    label(54, 331 + i * 26, name if len(name) <= 43 else name[:40] + "...", 14, "#58a6ff")
if len(repos) > 3:
    label(54, 409, f"and {len(repos)-3} other repositories")
if not repos:
    label(54, 331, "No public commit activity")
axes = [("Commit", "Commits", -1, 0), ("PullRequestReview", "Code review", 0, -1),
        ("Issue", "Issues", 1, 0), ("PullRequest", "Pull requests", 0, 1)]
counts = [activity["total" + field + "Contributions"] for field, *_ in axes]
total = sum(counts)
points = []
for (_, name, dx, dy), count in zip(axes, counts):
    share = count / total if total else 0
    x, y = 630 + dx * 93, 364 + dy * 85
    parts.append(f'<path d="M630 364L{x} {y}" stroke="#3fb950" stroke-width="2"/>')
    label(x + dx * 39, y + dy * 17, f"{share:.0%}", anchor="middle")
    label(x + dx * 39, y + dy * 17 + 16, name, anchor="middle")
    points.append((630 + dx * 93 * share, 364 + dy * 85 * share))
coords = " ".join(f"{x:.2f},{y:.2f}" for x,y in points)
parts.append(f'<polygon points="{coords}" fill="#238636" fill-opacity=".55" stroke="#56d364"/>')
for x,y in points:
    parts.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="3" fill="white" stroke="#3fb950"/>')
Path("activity.svg").write_text("\n".join(parts + ["</g></svg>"]) + "\n", encoding="utf-8")
