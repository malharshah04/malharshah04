"""Draws stats.svg from public GitHub data. Run by .github/workflows/stats.yml."""
import json, os, sys, urllib.request
from collections import Counter
from datetime import date
from html import escape

USER = os.environ.get("PROFILE_USER", "malharshah04")
SKIP = {"Jupyter Notebook", "METAFONT", "Hack", "Batchfile", "CMake", "Shell", "Less"}
QUERY = """query($u: String!, $id: ID) { user(login: $u) {
  repositories(first: 100, privacy: PUBLIC, ownerAffiliations: OWNER, isFork: false) { totalCount
    nodes { stargazerCount
      defaultBranchRef { target { ... on Commit { history(author: {id: $id}) { totalCount } } } }
      languages(first: 20) { nodes { name color } } } }
  contributionsCollection { contributionCalendar { totalContributions
    weeks { contributionDays { date contributionCount } } } } } }"""


def ask(query, **variables):
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        json.dumps({"query": query, "variables": variables}).encode(),
        {"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}"})
    answer = json.load(urllib.request.urlopen(request, timeout=30))
    if answer.get("errors"):
        sys.exit(answer["errors"])
    return answer["data"]["user"]


def fetch():
    me = ask("query($u: String!) { user(login: $u) { id } }", u=USER)["id"]
    return ask(QUERY, u=USER, id=me)


def commits(repo):
    branch = repo.get("defaultBranchRef")
    return branch["target"]["history"]["totalCount"] if branch else 0


def streaks(days):
    longest = run = 0
    for day in days:
        run = run + 1 if day["contributionCount"] else 0
        longest = max(longest, run)
    # Today still counts as part of the streak until the day is over.
    if days and not days[-1]["contributionCount"]:
        run = 0
        for day in reversed(days[:-1]):
            if not day["contributionCount"]:
                break
            run += 1
    return run, longest


def draw(user):
    repos = user["repositories"]
    calendar = user["contributionsCollection"]["contributionCalendar"]
    days = [d for w in calendar["weeks"] for d in w["contributionDays"] if d["date"] <= str(date.today())]
    current, longest = streaks(days)
    plural = lambda n: f"{n} day" + ("" if n == 1 else "s")
    used = {l["name"] for r in repos["nodes"] for l in r["languages"]["nodes"]} - SKIP
    if calendar["totalContributions"]:
        first = [("Contributions this past year", f"{calendar['totalContributions']:,}"),
                 ("Current streak", plural(current)), ("Longest streak this past year", plural(longest))]
    else:  # GitHub reports 0 when the profile hides its activity.
        first = [("Commits in public repositories", f"{sum(map(commits, repos['nodes'])):,}"),
                 ("Languages used", str(len(used)))]
    facts = first + [("Public repositories", str(repos["totalCount"])),
             ("Stars", str(sum(r["stargazerCount"] for r in repos["nodes"])))]
    count, colour = Counter(), {}
    for repo in repos["nodes"]:
        for language in repo["languages"]["nodes"]:
            if language["name"] not in SKIP:
                count[language["name"]] += 1
                colour[language["name"]] = language["color"] or "#aeb9d6"
    top = count.most_common(6)
    most = top[0][1] if top else 1
    out = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 270" role="img" aria-label="'
           + escape("; ".join(f"{a}: {b}" for a, b in facts)) + '">'
           '<rect width="900" height="270" rx="12" fill="#101a33"/>'
           '<g font-family="Segoe UI,Helvetica,Arial,sans-serif" font-size="17" fill="#f4f1e8">'
           '<text x="32" y="44" font-size="20" font-weight="700">GitHub activity</text>'
           '<text x="480" y="44" font-size="20" font-weight="700">Languages, by number of projects</text>']
    for i, (label, value) in enumerate(facts):
        y = 84 + i * 36
        out.append(f'<text x="32" y="{y}" fill="#aeb9d6">{label}</text>'
                   f'<text x="420" y="{y}" text-anchor="end" font-weight="700">{value}</text>')
    for i, (name, n) in enumerate(top):
        y = 82 + i * 31
        out.append(f'<text x="480" y="{y}">{escape(name)}</text>'
                   f'<rect x="600" y="{y - 12}" width="{220 * n / most:.0f}" height="12" rx="2" fill="{colour[name]}"/>'
                   f'<text x="868" y="{y}" text-anchor="end" font-weight="700">{n}</text>')
    return "".join(out) + "</g></svg>"


if __name__ == "__main__":
    os.makedirs("dist", exist_ok=True)
    with open("dist/stats.svg", "w", encoding="utf-8") as file:
        file.write(draw(fetch()))
