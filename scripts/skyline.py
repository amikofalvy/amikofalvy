import datetime, json, os, re, urllib.request
from pathlib import Path

USER = "amikofalvy"
README = Path(__file__).resolve().parent.parent / "README.md"
CELL, GAP, BASE_H, MAX_H = 1.0, 0.25, 1.0, 14.0


def calendar():
    query = '{ user(login:"%s"){ contributionsCollection{ contributionCalendar{ weeks{ contributionDays{ date contributionCount } } } } } }' % USER
    req = urllib.request.Request("https://api.github.com/graphql", data=json.dumps({"query": query}).encode(),
                                 headers={"Authorization": f"bearer {os.environ['GITHUB_TOKEN']}"})
    with urllib.request.urlopen(req, timeout=30) as res:
        body = json.load(res)
    return body["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]


def num(v):
    s = f"{v:.2f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def stl(weeks):
    facets = []

    def quad(a, b, c, d, n):
        facets.extend([(n, a, b, c), (n, a, c, d)])

    def box(x0, y0, z0, x1, y1, z1, bottom=False):
        quad((x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1), (0, 0, 1))
        quad((x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1), (0, -1, 0))
        quad((x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1), (0, 1, 0))
        quad((x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (-1, 0, 0))
        quad((x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1), (1, 0, 0))
        if bottom:
            quad((x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x0, y0, z0), (0, 0, -1))

    peak = max(d["contributionCount"] for w in weeks for d in w["contributionDays"]) or 1
    pitch = CELL + GAP
    depth = 7 * pitch + GAP
    box(0, 0, 0, len(weeks) * pitch + GAP, depth, BASE_H, bottom=True)
    for wi, w in enumerate(weeks):
        for d in w["contributionDays"]:
            if not d["contributionCount"]:
                continue
            weekday = int(datetime.date.fromisoformat(d["date"]).strftime("%w"))
            x0, y0 = GAP + wi * pitch, depth - (weekday + 1) * pitch
            box(x0, y0, BASE_H, x0 + CELL, y0 + CELL, BASE_H + 0.3 + MAX_H * (d["contributionCount"] / peak) ** 0.55)

    lines = ["solid skyline"]
    for n, *vs in facets:
        lines += [f"facet normal {' '.join(map(num, n))}", "outer loop",
                  *(f"vertex {' '.join(map(num, v))}" for v in vs), "endloop", "endfacet"]
    return "\n".join(lines + ["endsolid skyline"])


block = f"<!-- skyline:start -->\n```stl\n{stl(calendar())}\n```\n<!-- skyline:end -->"
text = README.read_text()
README.write_text(re.sub(r"<!-- skyline:start -->.*?<!-- skyline:end -->", lambda _: block, text, flags=re.S))
