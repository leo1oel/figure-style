"""Intent: the owner on 3D figures: the reader turns them with the mouse. A turned scene is only
readable while what is nearer covers what is farther, from every angle.

Property test: random scenes of solids that touch or stand apart, with sheets and lines passing through them, drawn by
the real page at random angles. What the browser shows on top at a point is compared with what a ray from the reader
meets first; the ray is walked here in small steps and knows nothing of how the kit sorts."""

import json

import pytest
from hypothesis import HealthCheck, given, seed, settings
from hypothesis import strategies as st

import figure
from build import load, page

FIGURE = {
    "says": "s", "caption": "c", "paper": False, "marks": {"it": "a thing"},
    "turn": {"yaw": 0, "pitch": 30, "min": 0, "max": 90},
}
DRAW = """
window.THINGS = [];
function draw(k) {
  const r = k.scene("scene", { box: [[0, 4], [0, 4], [0, 3]], h: 420 }, (s) => THINGS.forEach((t, i) => {
    const id = "it:" + i, [x, y, z] = t.at || [], [a, b, c] = t.size || [], o = { fill: "s2" }, R = Math.min(a, b, c) / 2;
    if (t.kind === "box") s.box(id, t.at, t.size, o);
    else if (t.kind === "ell") s.prism(id, [[x, y], [x + a, y], [x + a, y + b / 2], [x + a / 2, y + b / 2], [x + a / 2, y + b], [x, y + b]], z, z + c, o);
    else if (t.kind === "cyl") s.cyl(id, [x + a / 2, y + b / 2, z], Math.min(a, b) / 2, c, o);
    else if (t.kind === "cone") s.cyl(id, [x + a / 2, y + b / 2, z], Math.min(a, b) / 2, c, { ...o, r2: 0 });
    else if (t.kind === "ring") s.ring(id, [x + a / 2, y + b / 2, z], Math.min(a, b) / 2, Math.min(a, b) / 4, c, o);
    else if (t.kind === "lying") s.cyl(id, [x, y + b / 2, z + c / 2], Math.min(b, c) / 2, a, { ...o, axis: "x" });
    else if (t.kind === "ball") s.ball(id, [x + a / 2, y + b / 2, z + c / 2], R, o);
    else if (t.kind === "sheet") s.face(id, t.corners, o);
    else if (t.kind === "line") s.line(id, t.ends);
  }));
  window.at = r.at;
  return r.h;
}
"""

# Looks at the drawing on a grid of points and along every line. Returns how many points it could judge and every one that is wrong.
LOOK = """({ things, yaw, pitch }) => {
  THINGS.splice(0, THINGS.length, ...things);
  fig.go({ turn: { ...fig.state().turn, yaw, pitch } });
  const svg = document.querySelector(".fgs svg.draw"), frame = svg.getBoundingClientRect();
  // Where the page puts three known points says which way the reader looks; right x up points at the reader.
  const O = at([0, 0, 0]), [ex, ey, ez] = [at([1, 0, 0]), at([0, 1, 0]), at([0, 0, 1])];
  const right = [ex[0] - O[0], ey[0] - O[0], ez[0] - O[0]], up = [O[1] - ex[1], O[1] - ey[1], O[1] - ez[1]], size = Math.hypot(...right);
  const R = right.map((v) => v / size), U = up.map((v) => v / size), N = [R[1] * U[2] - R[2] * U[1], R[2] * U[0] - R[0] * U[2], R[0] * U[1] - R[1] * U[0]];
  const inside = (t, [x, y, z]) => {
    const [a, b, c] = t.size, u = x - t.at[0], v = y - t.at[1], w = z - t.at[2];
    if (u < 0 || v < 0 || w < 0 || u > a || v > b || w > c) return false;
    const r = Math.min(a, b) / 2, d = Math.hypot(u - a / 2, v - b / 2);
    if (t.kind === "box") return true;
    if (t.kind === "ell") return u <= a / 2 || v <= b / 2;
    if (t.kind === "cyl") return d <= r;
    if (t.kind === "cone") return d <= r * (1 - w / c);
    if (t.kind === "ring") return d <= r && d >= r / 2;
    if (t.kind === "lying") return Math.hypot(v - b / 2, w - c / 2) <= Math.min(b, c) / 2;
    return Math.hypot(u - a / 2, v - b / 2, w - c / 2) <= Math.min(a, b, c) / 2;
  };
  const AROUND = [0, -3, 3].flatMap((a) => [0, -3, 3].map((b) => [a, b]));
  const solids = things.map((t, i) => [t, i]).filter(([t]) => t.size), sheets = things.map((t, i) => [t, i]).filter(([t]) => t.kind === "sheet");
  const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], sub = (a, b) => a.map((v, i) => v - b[i]), cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
  // Everything the reader's ray through a page point meets, nearest first: [distance toward the reader, thing].
  const ray = (px, py) => {
    const a = (px - O[0]) / size, b = (O[1] - py) / size, from = [0, 1, 2].map((i) => a * R[i] + b * U[i]), met = [];
    for (const [t, i] of solids) {
      // Where the ray runs through the block the solid was cut from. For a block that is the answer; steps alone would jump over a corner.
      const spans = [0, 1, 2].map((j) => [(t.at[j] - from[j]) / N[j], (t.at[j] + t.size[j] - from[j]) / N[j]].sort((x, y) => x - y));
      const far = Math.max(...spans.map((r) => r[0])), near = Math.min(...spans.map((r) => r[1]));
      if (near <= far) continue;
      if (t.kind === "box") { met.push([near, i]); continue; }
      for (let s = near - 1e-6; s > far; s -= 0.02) if (inside(t, from.map((v, j) => v + s * N[j]))) { met.push([s, i]); break; }
    }
    for (const [t, i] of sheets) {
      const [p, q, , r] = t.corners, e = sub(q, p), f = sub(r, p), n = cross(e, f), slope = dot(n, N);
      if (Math.abs(slope) < 1e-6 * Math.hypot(...n)) continue;
      const s = dot(n, sub(p, from)) / slope, h = sub(from.map((v, j) => v + s * N[j]), p), ee = dot(e, e), ff = dot(f, f), ef = dot(e, f), d = ee * ff - ef * ef;
      const m = (dot(h, e) * ff - dot(h, f) * ef) / d, w = (dot(h, f) * ee - dot(h, e) * ef) / d;
      if (m >= 0 && m <= 1 && w >= 0 && w <= 1) met.push([s, i]);
    }
    return met.sort((x, y) => y[0] - x[0]);
  };
  const shown = (px, py) => { const g = document.elementFromPoint(frame.x + px, frame.y + py)?.closest("[data-key]"); return g ? +g.getAttribute("data-key").split(":")[1] : null; };
  // Thinner than the spots below are apart: a sheet's side, which is all there is of one seen edge-on, and the tip of a cone.
  const thin = things.flatMap((t) => (t.kind === "sheet" ? t.corners.map((p, i) => [p, t.corners[(i + 1) % 4]]) : t.kind === "cone" ? [[0.85, 1].map((f) => [t.at[0] + t.size[0] / 2, t.at[1] + t.size[1] / 2, t.at[2] + t.size[2] * f])] : [])).map((l) => l.map((p) => at(p)));
  const beside = (x, y, [[a, b], [c, d]]) => { const l = (c - a) ** 2 + (d - b) ** 2 || 1, f = Math.min(1, Math.max(0, ((x - a) * (c - a) + (y - b) * (d - b)) / l)); return Math.hypot(x - a - f * (c - a), y - b - f * (d - b)) < 3; };
  const wrong = [];
  let judged = 0;
  for (let x = 8; x < frame.width; x += 23) for (let y = 8; y < frame.height; y += 21) {
    // A point near an outline, or where two things are as near as each other, has no one right answer.
    const spots = AROUND.map(([a, b]) => ray(x + a, y + b)), top = spots[0][0]?.[1] ?? null;
    if (spots.some((m) => (m[0]?.[1] ?? null) !== top || (m[1] && m[0][0] - m[1][0] < 0.12))) continue;
    if (thin.some((l) => beside(x, y, l))) continue;
    const seen = shown(x, y);
    // A line has its own check below.
    if (seen != null && things[seen].kind === "line") continue;
    judged++;
    if (seen !== top) wrong.push({ x, y, seen, nearest: top });
  }
  things.forEach((t, i) => {
    if (t.kind !== "line") return;
    // Seen nearly end-on, a line's near part lies over its own far part.
    const [p0, p1] = t.ends.map((p) => at(p)), deep = Math.abs(dot(sub(t.ends[1], t.ends[0]), N));
    if (Math.hypot(p1[0] - p0[0], p1[1] - p0[1]) * 0.12 < 4 * deep) return;
    for (let n = 1; n < 24; n++) {
      const p = t.ends[0].map((v, j) => v + ((t.ends[1][j] - v) * n) / 24), [x, y] = at(p), own = dot(p, N);
      const spots = AROUND.map(([a, b]) => ray(x + a, y + b)[0]?.[0] ?? -99);
      // Along the outline of something behind it, the two strokes share the same pixels.
      if (new Set(spots.map((s) => s === -99)).size > 1) continue;
      const before = spots.every((s) => own - s > 0.12), behind = spots.every((s) => s - own > 0.12);
      const seen = shown(x, y);
      if ((!before && !behind) || thin.some((l) => beside(x, y, l)) || (seen != null && seen !== i && things[seen].kind === "line")) continue;
      judged++;
      if (before !== (seen === i)) wrong.push({ line: i, n, x, y, seen, before });
    }
  });
  return { judged, wrong: wrong.slice(0, 5), faults: fig.faults() };
}"""


@pytest.fixture(scope="module")
def scene(tmp_path_factory):
    folder = tmp_path_factory.mktemp("scene")
    (folder / "figure.json").write_text(json.dumps(FIGURE))
    (folder / "figure.js").write_text(DRAW)
    with figure.browser() as b, figure.opened(b, page(load(folder)), width=798) as (tab, faults):
        tab.add_style_tag(content=".fgs svg * { pointer-events: visiblePainted !important }")
        yield tab
        assert faults == []


corner = st.tuples(st.integers(0, 3), st.integers(0, 3), st.integers(0, 2))
solid = st.tuples(st.sampled_from(["box", "box", "ell", "cyl", "cone", "ring", "lying", "ball"]), corner, st.tuples(*[st.integers(1, 3)] * 3))
# Off the whole numbers, where the solids' own faces lie: two faces in one plane have no nearer one.
between = st.tuples(st.integers(0, 3), st.integers(0, 3), st.integers(0, 2)).map(lambda p: [v + 0.37 + i * 0.09 for i, v in enumerate(p)])
sheet = st.tuples(between, st.sampled_from([((2, 0, 0), (0, 2, 0)), ((0, 2, 0), (0, 0, 2)), ((2, 0, 0), (0, 0, 2)), ((2, 0, 1), (0, 2, 1)), ((-2, 1, 0), (0, 1, 1))]))


def fits(solids):
    """The solids that share no room with one placed before them. Touching is allowed, and common on this grid."""
    taken, out = set(), []
    for kind, at, size in solids:
        size = [min(s, m - a) for s, a, m in zip(size, at, (4, 4, 3))]
        room = {(at[0] + i, at[1] + j, at[2] + k) for i in range(size[0]) for j in range(size[1]) for k in range(size[2])}
        if not room & taken:
            taken |= room
            out.append({"kind": kind, "at": list(at), "size": size})
    return out


def flat(at, way):
    a, b = way
    p = [at, [u + v for u, v in zip(at, a)], [u + v + w for u, v, w in zip(at, a, b)], [u + w for u, w in zip(at, b)]]
    return {"kind": "sheet", "corners": p}


def judge(tab, things, yaw, pitch):
    out = tab.evaluate(LOOK, {"things": things, "yaw": yaw, "pitch": pitch})
    assert out["wrong"] == [] and out["faults"] == [], (out, things, yaw, pitch)
    return out["judged"]


@seed(20261228)
@settings(max_examples=400, deadline=None, database=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(solids=st.lists(solid, min_size=2, max_size=9), sheets=st.lists(sheet, max_size=1), lines=st.lists(st.tuples(between, between).filter(lambda p: p[0] != p[1]), max_size=2),
       yaw=st.integers(-180, 180), pitch=st.integers(4, 86))
def test_what_is_nearer_covers_what_is_farther_from_every_angle(scene, solids, sheets, lines, yaw, pitch):
    # A ball cannot be cut, so a sheet has no right way through one; the kit says so, as the last test here holds it to.
    solids = [("cyl" if kind == "ball" and sheets else kind, *rest) for kind, *rest in solids]
    things = fits(solids) + [flat(*s) for s in sheets] + [{"kind": "line", "ends": [list(a), list(b)]} for a, b in lines]
    judge(scene, things, yaw, pitch)


def test_three_beams_that_each_lie_over_the_next_are_drawn_right(scene):
    """No order of whole beams is right here, so the kit must cut one."""
    beams = [{"kind": "box", "at": [0, 0, 0], "size": [3, 1, 1]}, {"kind": "box", "at": [2, 1, 0], "size": [1, 2, 2]}, {"kind": "box", "at": [0, 0, 1], "size": [1, 3, 1]},
             {"kind": "box", "at": [1, 2, 1], "size": [1, 1, 2]}, {"kind": "box", "at": [1, 0, 1], "size": [2, 1, 1]}]
    assert sum(judge(scene, beams, yaw, pitch) for yaw in range(-180, 180, 30) for pitch in (10, 35, 60, 80)) > 5000


box = {"kind": "box", "at": [0, 0, 0], "size": [1, 1, 1]}


@pytest.mark.parametrize("things, yaw, pitch", [
    pytest.param([{"kind": "cyl", "at": [0, 2, 0], "size": [3, 1, 1]}, {"kind": "line", "ends": [[0.37, 2.46, 0.55], [3.37, 3.46, 0.55]]}], 114, 4, id="a line going in at the seam of two faces"),
    pytest.param([{"kind": "ring", "at": [1, 1, 0], "size": [2, 1, 1]}, {"kind": "line", "ends": [[0.37, 0.46, 0.55], [2.37, 1.46, 0.55]]}], -157, 4, id="a line ending inside a ring"),
    pytest.param([{"kind": "ring", "at": [1, 2, 0], "size": [1, 1, 1]}, flat([3.37, 1.46, 0.55], ((-2, 1, 0), (0, 1, 1)))], 0, 70, id="a sheet grazing a ring"),
    pytest.param([{"kind": "ell", "at": [0, 0, 0], "size": [1, 2, 2]}, {"kind": "cone", "at": [1, 0, 1], "size": [1, 2, 1]}, flat([0.37, 0.46, 0.55], ((2, 0, 0), (0, 2, 0)))], 91, 19, id="a cone beside a taller block"),
])
def test_a_scene_the_random_ones_found_wrong_is_right(scene, things, yaw, pitch):
    """Each was drawn in the wrong order, or reported as crossing when it only touches."""
    judge(scene, things, yaw, pitch)


@pytest.mark.parametrize("yaw", [0, 90, 180, 270])
def test_a_lying_cylinder_seen_square_on_keeps_its_corners(scene, yaw):
    """Found by the property test: a corner of the outline was missing at half a turn."""
    judge(scene, [box, {"kind": "lying", "at": [1, 0, 0], "size": [1, 1, 1]}], yaw, 4)


def test_a_sheet_through_a_ball_is_reported(scene):
    things = [{"kind": "ball", "at": [0, 0, 0], "size": [2, 2, 2]}, flat([0.4, 0.4, 1.05], ((2, 0, 0), (0, 2, 0)))]
    assert any("it:0 and it:1 pass through each other" in f for f in scene.evaluate(LOOK, {"things": things, "yaw": 0, "pitch": 30})["faults"])
