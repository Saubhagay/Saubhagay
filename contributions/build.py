"""Draw my GitHub contributions as a small green city.

.github/workflows/contributions.yml runs this every day. With GITHUB_TOKEN set it gets
fresh numbers from GitHub first. Without it, it redraws what is in data.json.
"""
import json
import os
import urllib.request
from collections import Counter
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).parent
DATA = HERE / "data.json"
USER = os.environ.get("GITHUB_REPOSITORY_OWNER", "Saubhagay")
WEEK, DAY = (15.6, 4.6), (-12.5, 7.4)  # one step along the weeks, one step along the days
START = (128, 92)
GREEN = {1: ("#7ee2a0", "#3fae68", "#2c8a4f"), 2: ("#4fd67d", "#2b9f56", "#1f7f42"),
         3: ("#2fc065", "#1d8a46", "#146b35"), 4: ("#17a34a", "#0f7436", "#0a5a29")}
QUIET = ("#3a4550", "#2f3943", "#29323b")
FONT = "font-family=\"'Segoe UI','Helvetica Neue',Arial,sans-serif\""


def fetch():
    query = "query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}"
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        json.dumps({"query": query, "variables": {"u": USER}}).encode(),
        {"Authorization": "Bearer " + os.environ["GITHUB_TOKEN"], "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as res:
        weeks = json.load(res)["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    return {d["date"]: d["contributionCount"] for w in weeks for d in w["contributionDays"]}


def level(n):
    return 0 if n == 0 else 1 if n == 1 else 2 if n < 4 else 3 if n < 6 else 4


def block(x, y, h, colours):
    """One day: a flat tile, or a tower h high."""
    top, front, side = colours
    s = 0.84
    ux, uy, vx, vy = WEEK[0] * s, WEEK[1] * s, DAY[0] * s, DAY[1] * s
    p = lambda a, b, up: f"{x + a * ux + b * vx:.1f} {y + a * uy + b * vy - up:.1f}"
    return (f'<path d="M{p(0, 1, h)}L{p(1, 1, h)}L{p(1, 1, 0)}L{p(0, 1, 0)}z" fill="{front}"/>'
            f'<path d="M{p(1, 0, h)}L{p(1, 1, h)}L{p(1, 1, 0)}L{p(1, 0, 0)}z" fill="{side}"/>'
            f'<path d="M{p(0, 0, h)}L{p(1, 0, h)}L{p(1, 1, h)}L{p(0, 1, h)}z" fill="{top}"/>')


def draw(days, name, big, small, lit):
    first = min(days)
    first -= timedelta((first.weekday() + 1) % 7)  # weeks start on Sunday, like GitHub
    most = max(max(days.values()), 1)
    out, labels, seen = "", "", None
    for d in sorted(days):
        week, day = divmod((d - first).days, 7)
        x, y = START[0] + week * WEEK[0] + day * DAY[0], START[1] + week * WEEK[1] + day * DAY[1]
        n = days[d]
        if n and lit(d):
            base = y + (WEEK[1] + DAY[1]) * 0.84
            out += (f'<g class="t" style="transform-origin:0 {base:.1f}px;animation-delay:{week * 0.045:.2f}s">'
                    + block(x, y, 14 + 88 * n / most, GREEN[level(n)]) + "</g>")
        else:
            out += block(x, y, 3, QUIET)
        if d.day == 1 and (seen is None or week - seen > 3):
            lx, ly = START[0] + week * WEEK[0] + 7.6 * DAY[0], START[1] + week * WEEK[1] + 7.6 * DAY[1] + 20
            labels += f'<text x="{lx:.0f}" y="{ly:.0f}" text-anchor="middle">{d:%b}</text>'
            seen = week
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 440" role="img" aria-label="{big} {small}">'
           '<style>.t{animation:grow 12s cubic-bezier(.2,1.2,.4,1) infinite both}@keyframes grow{0%{transform:scaleY(0)}7%,94%{transform:scaleY(1)}100%{transform:scaleY(0)}}'
           '@media(prefers-reduced-motion:reduce){.t{animation:none}}</style>'
           f'<rect width="1000" height="440" fill="#252c34"/>{out}'
           f'<g {FONT} fill="#aeb9c4" font-size="19">{labels}</g>'
           f'<g {FONT} text-anchor="end"><text x="964" y="92" font-size="76" font-weight="800" fill="#4fd67d">{big}</text>'
           f'<text x="964" y="130" font-size="28" fill="#fff">{small}</text></g></svg>')
    (HERE / f"{name}.svg").write_text(svg, encoding="utf-8")


def main():
    if os.environ.get("GITHUB_TOKEN"):
        DATA.write_text(json.dumps(fetch(), indent=0) + "\n")
    days = {date.fromisoformat(k): v for k, v in json.loads(DATA.read_text()).items()}
    last = max(days)
    draw(days, "city", sum(days.values()), "contributions in the last year", lambda d: True)
    months = Counter()
    for d, n in days.items():
        months[(d.year, d.month)] += n
    best = max(months, key=lambda m: (months[m], m))
    draw(days, "best-month", months[best], f"in {date(*best, 1):%B %Y}, my busiest month", lambda d: (d.year, d.month) == best)
    recent = last - timedelta(29)
    draw(days, "last-30", sum(n for d, n in days.items() if d >= recent), "in the last 30 days", lambda d: d >= recent)


if __name__ == "__main__":
    main()
