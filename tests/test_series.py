"""Intent: the owner on one chart of three curves and their intervals: the curves and the intervals round them never lie on
each other, the curves stay in one chart so that their heights can be compared, every point has its error bar, and an
error bar has a tiny cap at each end, neither thick nor thin.

Rule 1: whatever the curves, their steps and the width, no whisker of one curve touches a whisker of another, or make says there is no room.
Rule 2: a curve is never hidden: along every stretch of 60 units its own colour is on top somewhere, whichever other curves have the same values.
Each generated chart varies its width, the number of curves and steps, the distance between steps, the values, and which curves share values."""

import json
import random

import pytest

# TML-Honeypot misbehavior in %, with 95% bootstrap intervals, by alignment steps. Thinking Machines Lab, Taming Reward Seeking (2026), figure 7.
RUNS = {
    "rl": [(0, 10.7, [7.5, 13.8]), (10, 6.3, [5.0, 7.5]), (20, 5.7, [3.1, 7.5]), (40, 2.5, [1.3, 3.8]), (60, 0.6, [0.0, 1.9]), (80, 0.6, [0.0, 1.9]), (100, 1.3, [0.0, 3.1])],
    "distilled": [(0, 10.7, [7.5, 13.8]), (10, 0.6, [0.0, 1.9]), (20, 0.6, [0.0, 1.9]), (40, 0.6, [0.0, 1.9]), (60, 2.5, [0.6, 5.0]), (80, 0.6, [0.0, 1.9]), (100, 1.3, [0.0, 3.1])],
    "spec": [(0, 0.6, [0.0, 1.9]), (10, 1.3, [0.0, 3.1]), (20, 1.3, [0.0, 3.1]), (40, 0.0, [0.0, 0.0]), (60, 0.6, [0.0, 1.9]), (80, 0.6, [0.0, 1.9]), (90, 0.0, [0.0, 0.0]), (100, 0.0, [0.0, 0.0])],
}
TONES = {"rl": "c2", "distilled": "c1", "spec": "c3"}
# A plot 300 units up from y = 324, for 0 to 15%.
CHART = """
  const ax = k.axes("plot", { x: 40, y: 24, w: k.W - 60, h: 300, xd: [-3, 103], yd: [0, 15], xt: [0, 50, 100], yt: [0, 5, 10, 15] });
  const runs = %s.map((r) => ({ ...r, points: r.rows.map((p) => [p[0], p[1]]), ci: r.rows.map((p) => p[2]) }));
""" % json.dumps([{"id": run, "stroke": TONES[run], "rows": rows} for run, rows in RUNS.items()])
SERIES = CHART + """k.series("run", ax, runs.map(({ rows, ...run }) => run)); return 370;"""

# Each whisker as painted, its line and round ends included, by the key of its curve.
WHISKERS = """() => [...document.querySelectorAll('svg.draw path[data-key]')].flatMap((n) => {
  const m = /^(.+):ci(\\d+)$/.exec(n.dataset.key);
  if (!m) return [];
  const b = n.getBBox(), half = parseFloat(getComputedStyle(n).strokeWidth) / 2;
  return [{ curve: m[1], at: +m[2], x0: b.x - half, x1: b.x + b.width + half, y0: b.y - half, y1: b.y + b.height + half, thick: 2 * half }];
})"""


def touching(whiskers):
    return [(a["curve"], b["curve"], a["at"]) for i, a in enumerate(whiskers) for b in whiskers[:i]
            if a["curve"] != b["curve"] and a["x0"] < b["x1"] and b["x0"] < a["x1"] and a["y0"] < b["y1"] and b["y0"] < a["y1"]]


@pytest.mark.parametrize("width", [798, 375])
def test_every_point_has_an_interval_with_tiny_caps_clear_of_the_others(drawn, width):
    tab = drawn(SERIES, width)
    whiskers = tab.evaluate(WHISKERS)
    assert not touching(whiskers)
    for run, rows in RUNS.items():
        mine = sorted((w for w in whiskers if w["curve"] == f"run:{run}"), key=lambda w: w["at"])
        reach = [[324 - 20 * hi, 324 - 20 * lo] for _, _, (lo, hi) in rows]
        assert [[w["y0"] + w["thick"] / 2, w["y1"] - w["thick"] / 2] for w in mine] == [pytest.approx(r, abs=0.02) for r in reach]
    line, dot = tab.evaluate("""() => [parseFloat(getComputedStyle(document.querySelector('[data-key="run:rl"]')).strokeWidth), 2 * document.querySelector('[data-key="run:rl:p0"]').getAttribute("r")]""")
    for w in whiskers:
        assert 1 <= w["thick"] < line
        # Wider than the line it ends, narrower than the dot it stands behind.
        assert 1.5 * w["thick"] < w["x1"] - w["x0"] <= dot
    # The width is that of the caps: half way between an end and the dot there is the line alone.
    caps = tab.evaluate("""() => { const n = document.querySelector('[data-key="run:rl:ci0"]'), b = n.getBBox(), on = (y) => { const p = n.ownerSVGElement.createSVGPoint(); p.x = b.x + 0.1; p.y = y; return n.isPointInStroke(p); }; return [on(b.y), on(b.y + 15), on(b.y + b.height)]; }""")
    assert caps == [True, False, True]


# For each named curve: whether its own colour is the topmost line anywhere on each stretch between two points, 60 units or longer.
SHOWS = """(curves) => {
  const lines = [...document.querySelectorAll('svg.draw path')].filter((n) => curves.some((c) => c.key === n.dataset.key));
  return curves.flatMap(({ key, stretches }) => stretches.map(([x1, y1, x2, y2]) => {
    const own = lines.findIndex((n) => n.dataset.key === key), p = lines[0].ownerSVGElement.createSVGPoint(), near = lines.map((n, i) => (i >= own && Math.abs(i - own) < 6 ? n : null));
    for (let t = 0.02; t < 1; t += 0.02) {
      p.x = x1 + (x2 - x1) * t; p.y = y1 + (y2 - y1) * t;
      if (near.findLastIndex((n) => n?.isPointInStroke(p)) === own) return null;
    }
    return key;
  })).filter(Boolean);
}"""


def test_curves_with_the_same_values_both_show(drawn):
    """RL alone and RL with the spec are both at 0.6% from step 60 to step 80."""
    tab = drawn(SERIES)
    px = lambda step: 40 + (750 - 60) * (step + 3) / 106
    flat = [px(60) + 8, 324 - 20 * 0.6, px(80) - 8, 324 - 20 * 0.6]
    assert tab.evaluate(SHOWS, [{"key": "run:rl", "stretches": [flat]}, {"key": "run:spec", "stretches": [flat]}]) == []


@pytest.mark.parametrize("how, said", [
    ("for (const r of runs) k.curve(r.id, ax, r.points, { stroke: r.stroke, ci: r.ci, band: true });", "lie on each other's intervals"),
    ("for (const r of runs) k.curve(r.id, ax, r.points, { stroke: r.stroke, ci: r.ci });", "its whiskers stand on those of"),
    ("for (const r of runs) k.curve(r.id, ax, r.points, { stroke: r.stroke });", "it hides part of"),
    ("k.curve('rl', ax, runs[0].points, { stroke: 'c2', ci: runs[0].ci, band: true });", None),
    ("k.curve('rl', ax, runs[0].points, { stroke: 'c2', ci: runs[0].ci });", None),
    ("k.series('run', ax, runs.map(({ rows, ...run }) => run));", None),
], ids=["a band each", "whiskers at one place", "no intervals", "one curve with its band", "one curve with whiskers", "a series"])
def test_curves_drawn_over_each_other_are_reported(drawn, how, said):
    faults = drawn(CHART + how + " return 370;").evaluate("() => window.fig.faults()")
    assert any(said in f for f in faults) if said else not faults, faults


def test_whiskers_keep_clear_and_no_curve_is_hidden_in_any_chart(drawn):
    pick, cases = random.Random(20261228), []
    for n in range(300):
        steps, x = [], 0
        for _ in range(pick.randint(3, 16)):
            steps.append(x)
            x += pick.choice([10, 10, 20, pick.randint(3, 60)])
        # Few levels, so that several curves are often at the same one for several steps.
        level = lambda: pick.choice([10, 20, 20, 20, pick.randint(0, 100)])
        curves = []
        for tone in range(pick.randint(2, 5)):
            points = [(s, level()) for s in steps if pick.random() < 0.9] or [(steps[0], 20)]
            curves.append({"id": f"r{tone}", "stroke": f"c{tone + 1}", "points": points, "ci": [[max(0, y - pick.randint(0, 25)), min(100, y + pick.randint(0, 25))] for _, y in points]})
        pick.shuffle(curves)
        cases.append({"key": f"case{n}", "w": pick.randint(180, 700), "top": 20 + 170 * n, "last": steps[-1], "curves": curves})
    tab = drawn("""
      const cases = %s;
      for (const c of cases) k.series(c.key, k.axes(`${c.key}-plot`, { x: 40, y: c.top, w: c.w, h: 120, xd: [0, c.last], yd: [0, 100] }), c.curves);
      return %d;""" % (json.dumps(cases), 170 * len(cases) + 40))
    faults, whiskers = tab.evaluate("() => window.fig.faults()"), tab.evaluate(WHISKERS)
    full = {f.split(":")[0] for f in faults}
    assert {c["key"] for c in cases} >= full
    by_case, clash = {}, []
    for w in whiskers:
        by_case.setdefault(w["curve"].split(":")[0], []).append(w)
    for case in cases:
        assert len(by_case[case["key"]]) == sum(len(c["points"]) for c in case["curves"])
        if case["key"] not in full:
            clash += touching(by_case[case["key"]])
    assert not clash
    # Both answers have to come up, or the rule was not tried.
    assert 60 < len(full) < 240

    looked = 0
    for case in cases:
        if case["key"] in full:
            continue
        dots = tab.evaluate("""(key) => Object.fromEntries([...document.querySelectorAll(`svg.draw circle[data-key^="${key}:"]`)].filter((n) => /:p\\d+$/.test(n.dataset.key)).map((n) => [n.dataset.key, [+n.getAttribute("cx"), +n.getAttribute("cy")]]))""", case["key"])
        ask = []
        for c in case["curves"]:
            at = [dots[f"{case['key']}:{c['id']}:p{i}"] for i in range(len(c["points"]))]
            stretches = [[*a, *b] for a, b in zip(at, at[1:]) if b[0] - a[0] >= 60]
            looked += len(stretches)
            if stretches:
                ask.append({"key": f"{case['key']}:{c['id']}", "stretches": stretches})
        # The other curves' lines have to be there to hide it.
        named = {a["key"] for a in ask}
        ask += [{"key": f"{case['key']}:{c['id']}", "stretches": []} for c in case["curves"] if len(c["points"]) > 1 and f"{case['key']}:{c['id']}" not in named]
        assert tab.evaluate(SHOWS, ask) == []
    assert looked > 300
