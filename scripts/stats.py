import datetime as dt
import json
import os
import pathlib
import urllib.request

USER = os.environ["GITHUB_REPOSITORY_OWNER"]
ROOT = pathlib.Path(__file__).resolve().parent.parent
SHAPES = json.loads((ROOT / "scripts/shapes.json").read_text())


def gql(query):
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        json.dumps({"query": query}).encode(),
        {"Authorization": "Bearer " + os.environ["GITHUB_TOKEN"]},
    )
    data = json.load(urllib.request.urlopen(request, timeout=30))
    if data.get("errors"):
        raise SystemExit(data["errors"])
    return data["data"]


def number(text, size, x, y):
    out, scale = [], size / 100
    for char in text:
        glyph = SHAPES["digits"][char]
        out.append(f'<path transform="translate({x:.1f} {y}) scale({scale})" d="{glyph["d"]}"/>')
        x += glyph["a"] * scale
    return '<g fill="#8B949E">' + "".join(out) + "</g>"


def label(key, x, y):
    return f'<path transform="translate({x} {y})" fill="#8B949E" d="{SHAPES["labels"][key]["d"]}"/>'


def card(name, height, title, body):
    (ROOT / "profile" / name).write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1500 {height}" role="img" aria-label="{title}">'
        f'{body}</svg>'
    )


today = dt.datetime.now(dt.timezone.utc).date()
created = int(gql(f'{{user(login:"{USER}"){{createdAt}}}}')["user"]["createdAt"][:4])
years = " ".join(
    f'y{y}:contributionsCollection(from:"{y}-01-01T00:00:00Z",to:"{y}-12-31T23:59:59Z")'
    "{contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}"
    for y in range(created, today.year + 1)
)
data = gql(f'{{user(login:"{USER}"){{{years}}}}}')
calendars = [data["user"][f"y{y}"]["contributionCalendar"] for y in range(created, today.year + 1)]
days = {d["date"]: d["contributionCount"] for c in calendars for w in c["weeks"] for d in w["contributionDays"]}
day, streak = today, 0
if not days.get(day.isoformat()):
    day -= dt.timedelta(1)
while days.get(day.isoformat()):
    streak += 1
    day -= dt.timedelta(1)
values = {
    "contributions": sum(c["totalContributions"] for c in calendars),
    "streak": streak,
}

def width(text, size):
    return sum(SHAPES["digits"][char]["a"] for char in text) * size / 100


body = ""
for i, (key, value) in enumerate(values.items()):
    text, size = f"{value:,}", 44
    x = 750 + (i - (len(values) - 1) / 2) * 500 - (width(text, size) + 14 + SHAPES["labels"][key]["a"]) / 2
    body += number(text, size, x, 48) + label(key, round(x + width(text, size) + 14, 1), 48)
card("stats.svg", 70, ", ".join(f"{v:,} {k}" for k, v in values.items()), body)
print(values)
