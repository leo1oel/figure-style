# Parts

`draw(k)` in `figure.js` draws the whole figure for the width it is given and returns the height it used, at least a third of that width.
It runs again on every change, so it only reads `k` and draws.
One unit is one pixel on screen and 0.75 pt in print, so type never shrinks: lay out from `k.W` (figure.json's `width` on the web, or 750; 343 on a phone, 312 in a paper column, 648 across two, and 592 in a post with a narrow column).
Keep parts side by side down to 592 and pile them only on a phone: the figure has to be 1.2 times as wide as tall at 592 too.
A height of 200 to 260 on the web and 110 to 150 in a paper column suits most drawings.

```js
function draw(k) {
  const ax = k.axes("plot", { x: 34, y: 24, w: k.W - 50, h: k.paper ? 100 : 200, xd: [8, 64], yd: [0, 1], xt: k.data.batch, yt: [0, 0.5, 1], xl: k.t("x"), yl: "s" });
  k.curve("time", ax, k.data.batch.map((b, i) => [b, k.data.seconds[i]]), { stroke: "c1", dots: true });
  return ax.y + ax.h + 38;
}
```

## What `k` knows

- `k.W`, `k.paper`, `k.data`, `k.value` (slider), `k.values`, `k.tab`, `k.time` (seconds of play), `k.now` (see below), `k.pointer` (`{x, y, hit, key}`, or null when nothing is pointed at, in print, while the figure is being marked up, and on a chart that reads itself, unless the pointer is on a `k.hit` or figure.json has `"point"`).
- `k.now` is `k.value`, except while a `"sweep"` plays, when it runs on between the slider's steps.
  Place what moves by `k.now`, and write numbers from `k.value`.
- `k.t(key, {name: value})` a string.
- `k.say(html)` the sentence under the figure; `<b>` sets a number in the mono.
  Put words that come from the data through `k.html(string)`, or a name such as `<s>` vanishes as a tag.
  Say more when `k.pointer` is on something, only where it adds to what is drawn; with `"point"` in figure.json, a mark you say nothing new about gives the mark's own explanation.
- `k.sayings([html, …])` all that `k.say` may come to say, so its line has room for the longest from the start and nothing below moves.
- `k.ease(name, target)` glides to the target in 0.18 s after a click on a tab or the table's head, so give it what a tab moves.
  While the reader drags, and while the figure plays, it returns the target at once.
- `k.measure(string, class)` a width; `k.lines(string, w, class)` the lines it breaks into, `k.pieces(string)` what a line may break between, `k.leading(class)` from one line to the next.
- `k.follow(fn)` for a reading you draw yourself, such as a line and its value: make the marks once, then let `fn(pointer)` move, fill and hide them (`visibility`); it runs at once and again inside each pointer event, as a chart's reading does, so nothing trails the hand. `pointer` is `k.pointer`.
- `k.hit(id, x, y, w, h)` an invisible target for `k.pointer.hit`, drawn after what it lies over.
- `k.grip(id, x, y, (px, py) => value, cursor)` a knob in the drawing that sets the slider, taken hold of within 15 of its middle; on a phone it takes the finger and the rest of the figure still scrolls.
  On a page being marked up it still drags, and a stroke from anywhere else is a mark.
  `cursor` is `"ew-resize"` unless it moves another way, such as `"ns-resize"`.
  `k.drag(id, x, y, w, h, toValue, cursor)` makes a whole area do the same, but not while marking up.
- `k.picture(name, x, y, w, h)` tells `make` that a drawing of your own is there, so it can hold the figure to one main picture; `{inset: true}`, here or on a chart, says it is a small one beside it.
- While the slider moves the page keeps the tallest height you have returned, so nothing under it jumps.

## Marks

The first argument is a data-key, `family` or `family:id`, unique in the figure.
Later marks cover earlier ones.

- `line(key, x1, y1, x2, y2, o)`, `path(key, d, o)`, `rect(key, x, y, w, h, o)`, `circle(key, x, y, r, o)`, `mark(key, shape, x, y, r, {tone})` with shape `disc ring square diamond triangle`.
- `text(key, x, y, string, o)`, y being the baseline; `wrap(key, x, y, w, string, o)` breaks lines and returns the height.
  A `\u00a0` keeps two words on one line, such as a name and its ↓.
- `prose(key, x, y, w, ["plain ", {t: "marked", id, fill, tone, bold}, …], {class})` running text with pieces marked: pointing at one gives `key:id`, and `box[id]` is where its lines are.
- `image(key, name, x, y, w, h, {pixels: [w, h], crop: [x, y, w, h]})`; `raster(key, x, y, w, h, (u, v) => [r, g, b])` for a computed picture; `sample(name, cols, rows)` the mean colours; `ramp(t)` a step of the ramp for a value from 0 to 1.
- `plot(x, y, w, h)` marks a place of your own where a blank says "nothing here", such as between two axes you drew by hand, so `make` does not call it empty; `axes` and `rows` do it themselves.
  It is then held to 1.2 times as wide as tall, like every chart; where names stand beside it, a last `{name, w, h}` gives the size with them.
- `icon(key, name, x, y, {size, tone})` a line icon with its middle at `x, y`, its lines as thick as the figure's own at any size.
  `"icons": {"db": "Database"}` in `figure.json` gives it its name; find one with `figure.py icons database user -o sheet.png` (any words; the sheet shows them drawn).
  Three in a figure at most, for what no word or drawing says as fast.
  They are [Hugeicons](https://hugeicons.com)' free set, kept in the skill; they need no network and no credit.
- `o`: `fill` and `stroke` take a tone (asking for one leaves the other off); `line` = `main` | `measure` (thinner) | `ref` (a level to compare with: thin, dashed, pale) | `dots` (a guide for the eye, such as a grid or a leader) | `sub` (faint); `opacity`, `rx`, `hit`.
  `dashed: true` breaks any line into short dashes, a whole one at each end, without making it thinner; and `fade: "start"`, `"end"` or `"both"` lets a `line` or `path` go out toward that end.
  `round: "left"`, `"right"`, `"top"`, `"bottom"` or `"none"` keeps `rx` to that side of a `rect`, for one that meets another at its square side.
  Text takes `anchor`, `tone`, `halo: true` (a patch of page colour under a label over lines, which also hides what was drawn there before; give the tone it lies on when that is not the page) and `class` = `say` (words) | `head` | `var` | `big` | `bold`; without a class it is the mono, for numbers. `of: "name"` marks texts that are pieces of one sentence, so a copy joins them; `wrap`, `prose` and `node` do this themselves.
  No word may be pressed on by another word, a shape, a line or the figure's edge: `make` looks at every width and every step of the slider.
- Tones: `ink key` (strongest) `muted` (words, frames) `faint paper` (the ground) `on-accent` (for words on the accent); the greys `s1` (palest) to `s5` (darkest); the categories `c1` blue, `c2` red, `c3` green, `c4` yellow, `c5` black, and `accent`, which is `c1`; they get darker by themselves where a thin line or a word needs it; `c1-pale`, `accent-pale` and so on for a tint.
- `data: {…}` says what a mark of your own stands for, `note: false` that it stands for nothing; the parts below do this themselves.

## Charts

- `axes(key, {x, y, w, h, xd, yd, xt, yt, xl, yl, fx, fy, say, stops, xlog, ylog, read})` returns `px(v)`, `py(v)`, `xAt(px)`, `yAt(py)`.
  It needs 24 above and 38 below, or 23 below when `xu: "step"`, a short word before the first number of the x axis, takes the place of `xl`.
  Each value of `yt` gets its number and its grid line, so without `yt` the chart has neither.
  `grid: false` keeps the numbers of `yt` and takes only the lines off; without `yt` it changes nothing, and `make` says so.
  Without `h`, a unit is as long up as along, for a plan or a path.
  A line of a few points with every number written on it has no `yt` and no `yl`, the unit going with each number; the x axis stays:

  ```js
  function draw(k) {
    const ax = k.axes("plot", { x: 56, y: 24, w: k.W - 72, h: k.paper ? 100 : 200, xd: [8, 64], yd: [0, 1.1], xt: k.data.batch, xl: k.t("x") });
    const points = k.data.batch.map((b, i) => [b, k.data.seconds[i]]);
    k.curve("time", ax, points, { stroke: "c1", dots: true });
    for (const [b, s] of points) k.text(`time:${b}`, ax.px(b) - 4, ax.py(s) - 8, `${s} s`, { anchor: "end", data: { batch: b, seconds: s } });
    return ax.y + ax.h + 38;
  }
  ```

  Under the pointer the chart reads each curve: `say(v)` writes a value where `fy` is too coarse for one, such as `"2.4%"` on an axis of whole tens.
  Measured points are those with dots, all of a curve of at most 12, and any mark you draw with `measured: [x, y]`.
  Within 5 screen pixels of one's x the line stands on it, the dot grows and the measured number is read; from 10 pixels on the line is under the pointer, evenly in between, and two points nearer than 20 pixels share the way.
  Between measured points the dot is as small as the curve's own.
  The value there has `≈` before it on a curve with measured points of its own (with dots, or of at most 12).
  A curve computed from a formula, with more points than that and no dots, reads there without `≈`, even with points marked `measured` on it.
  On a point drawn larger than a curve's own, such as with `k.circle`, the reading dot is larger than that point.
  The dots on measured points lie over the others, and a drawn point lies over the dot of a curve that only passes by it.
  Arrow keys step a fortieth of the axis and stop on a measured point on the way.
  A point you draw yourself on a curve, with `k.circle` or `k.mark`, is measured once you say so with `measured: [x, y]`, its values in the data's terms: `k.circle("low", ax.px(x), ax.py(y), 4.5, {fill: "c1", measured: [x, y]})`.
  The line settles on it as on a curve's own dot; a mark without it, such as a knob or a highlight, stays decoration to the line.
  It belongs to the curve through it, of its colour where several are; `make` names one that lies on no curve.
  `fx` writes the x under the axis.
  A grey line marks the x being read, unless the x goes only from stop to stop: `stops: [x, …]` reads these x alone, picking out each curve's dot there, as happens by itself where `fx` turns every tick into a word.
  Charts with the same `xl`, `xd` and `xlog` are read together.
  `read: false` leaves a chart still, for one that already says all there is to read; `make` refuses it where several curves share a chart with a value at every x.
  A `$formula$` from `fx`, `fy` or `say` is set as math in the reading too.
- `curve(key, ax, [[x, y], …], {name, stroke, dots, ci: [[lo, hi], …], band: true})`; `null` among the points is a gap.
  `ci` has a pair for each point and puts a whisker on it; `band: true` draws it as a pale band, for one curve with too many points for whiskers.
  `line: "ref"` makes it a level to compare with.
- `scatter(key, ax, [{id, points: [[x, y], …], stroke, name}], {r, opacity})` separate points, such as one run each; on a chart of `k.axes`.
  The pointer within 8 units of a point picks it out, with its x under the axis and its y beside the name of its `id` or word (give that `k.legend` item `room`); anywhere else nothing shows, and the arrow keys go from point to point.
  A chart with a scatter reads its points only, so it has no grey line.

  ```js
  k.legend("key", 0, 0, [{ id: "sft", text: "SFT", tone: "s3", room: "00%" }, { id: "rl", text: "RL", tone: "c1", room: "00%" }]);
  const ax = k.axes("plot", { x: 38, y: 54, w: k.W - 46, h: 220, xd: [0, 10], yd: [0, 70], xt: [0, 5, 10], yt: [0, 35, 70], say: (v) => `${Math.round(v)}%` });
  k.scatter("run", ax, [{ id: "sft", points: k.data.sft, stroke: "s3" }, { id: "rl", points: k.data.rl, stroke: "c1" }], { opacity: 0.6 });
  ```
- `series(key, ax, [{id, points: [[x, y], …], ci: [[lo, hi], …], stroke, name}], {dots})` several curves of one chart, whiskers side by side at each step in the order given.
  The one in `c1` is drawn over the others.
  Returns how far each stands from its step, `{id: units}`, for a label over a point.
- `legend(key, x, y, [{id, text, tone}], {title})` what the colours mean: small dots with a word each, over the chart.
  An item's `value` is written after its word, in the room of `room`, the widest value it may come to, so nothing moves when it appears.
  `ring: true` makes a dot a ring, `dashed: true` a piece of line, `tones: ["s3", "c1"]` a block of those colours, with `opacity: 0.35` for the paler end of a bar.
  Returns the height to leave before the chart.
  An item whose `id` or word is that of a series shows that series' value there while the chart is read, so give it `room`.
- `ends(key, x, [{id, y, text, tone, value}], {class, gap, anchor, under})` names curves at their ends, pushed apart.
  It names any other line or dot too: one whose key has the name's `id` or word as a part, such as `way:slow` and `slow`, counts as named where its colour alone is not enough.
  `value` is written in bold after the name (before it with `anchor: "end"`), or on a line of its own with `under: true`, which needs a `gap` of about 34.
  A name whose `id` or word is that of a series shows that series' value in the same place while the chart is read, so keep that room free.
  A curve with no name beside it has its value set above the chart.
- `rows(key, x, y, w, {rows: [{id, name, note, bold, value, marks}], max, min, ticks, fmt, track, beside, nameW, valueW, rowH})`: one line per thing in the order given; rows glide when the order changes.
  `beside: true` writes each value where its marks end, which leaves no work for `ticks`; without it the values stand in a column at the right, for comparing them with each other.
  Long names go above their marks by themselves; `{section: "…"}` among the rows heads a group.
  `marks` are drawn in order: `{bar, from, tone, hatch, h, opacity}`, `{dot, tone, ring}`, `{link: [a, b]}`, `{ci: [lo, hi]}`.
  A bar stands on zero, so with `min` below zero a negative one goes the other way.
  One that starts `from` where another ends joins it without a seam.
  Returns `h`, `at(v)`, `y(id)`.
- `bars(key, x, y, w, {max, min, h, groups: [{id, name, bars: [{id, name, value, bold, marks}]}]})`: bars that stand, for two or three to compare within each group; `marks` are `{bar, from, tone, opacity}` and `{ci: [lo, hi]}`, `value` is written over its bar.
  `h` is how tall the bars' room is (170 on the web, 92 in print) and `barW` a bar's width; without it the bars widen with the figure.
  A group's `of` is its longer name, for notes and pointing.
  Groups that do not fit go on in another row.
  Returns `h`, `box[id]` (`{x, y, w, h}` of a group).
- `panels(key, x, y, w, {n, h, cols, min, gap}, (box, i) => …)`: several small charts side by side, one picture.
  Returns the height.
- `split(key, x, y, w, [{id, v, label, note, fill}], {h})` a whole divided.
  `squares(key, x, y, {n, cols, size, fill: (i) => tone})`.
  `cuts(key, x, y, w, h, cols, rows)` over a photo.
  `table(key, x, y, {cols, rows})` a few numbers beside a drawing.
- `arrow(key, x1, y1, x2, y2, {stroke, dashed, bend, both, kind})`: arrows whose keys share a family, or in a scene their ids, are one kind and look the same; `kind: "…"` puts one of them with another kind.
  A dashed one needs 15 units for its dashes to show behind its head, 12 in print.
- `whisker(key, x, a, b, {across, stroke})` an interval from `a` to `b` with tiny caps, `hatch(key, x, y, w, h)`, `dim(key, x1, y1, x2, y2, "12 cm")`, `callout(key, x, y, tx, ty, string, {w})`.

## Things

For schematics; `examples/robot-sort` uses most of them.
Each is seen from the side, takes a data-key first, and takes `{scale}` (1 is a parcel 26 units wide).

- `arm(key, x, y, [tx, ty], {scale, open})` a robot arm standing on `x, y` with its hand's tips at `tx, ty`; it works out its own joints, `open` is the room between its two fingers, and `make` says when the tips are out of reach (84 units from the shoulder, which stands 17 above `y`, to the wrist, 22 above the tips).
- `gripper(key, x, y, {scale, open, from})` the hand alone, its tips at `x, y`, on a straight link from the height `from`.
- `parcel(key, x, y, {scale, tone})`, `cup(key, x, y, {scale, fill})`, `tray(key, x, y, {scale})`, each standing on `x, y`.
- `belt(key, x, y, w, {scale, moved})` a conveyor whose top is at `y`; `moved` is how far it has run.
- `view(key, x, y, w, h, {word, tone})` the frame of a camera's picture; draw inside it what the camera sees.
- `strip(key, x, y, w, [{id, from, to, fill, words, tone, dashed}], {span: [from, to], h, gap, now})` stretches along one scale of time, to scale, and returns its height.
  `words` is a word or several from long to short: the first that fits inside the stretch is written, or none.
  `now` draws a line over the strip up to that moment (leave 6 units free above it); print leaves it out.
- `code(key, x, y, lines, {typed, run, leading})` lines in the mono with their leading spaces, `y` the first baseline; returns `{w, h}`.
  `typed` from 0 to 1 is how much is written yet, the rest standing pale; `run` lights the line of that number, from 0.
- `loop(key, [x1, y1], [x2, y2], {gap, stroke, kind})` there and back between any two points: a solid arrow and a dashed one beside it.
- `trail(key, points, {tone, shape, r, opacity})` a mark at each of a row of places; `tone`, `shape` and `opacity` may be functions of the step.
- `empty(x, y, w, h)` room that is blank because that is what the figure says, such as where something was taken from, so `make` does not ask you to fill it.

## Flow

`flow(key, x, y, w, {nodes, links, groups})` lays boxes on a grid that runs right, and down on a phone or in print.
Columns take the width their words need, and an arrow finds its own way round the boxes between.
It runs down once the columns no longer fit; `gapX` and `gapY` set the space between boxes, `min` the narrowest column, and `down` forces the direction.

- `nodes: {id: {at: [column, row], title, body, fill, stroke, tone, dashed, span: [columns, rows], w, h, top, align, pad}}`; halves are allowed in `at`.
  A `body` given in pieces, as `prose` takes them, stands at the left, and a piece with an `id` answers the pointer as `key:body:id`.
  `foot` keeps that much room under the words for something you draw there.
  `stroke` is the frame's tone, `align: "start"` sets the words at the left, `pad` the room round them.
  Each box is as tall as its own words and stands in the middle of its row.
  For more than words in a box, give it `h`, the least width `w` and `top: true` (words at its top), and draw into `box[id]` afterwards.
- `links: [{from, to, label, stroke, dashed, kind, back: true, end: "stop"}]`; `back` goes round the outside, for what returns to an earlier step, passing beside any box in its way; `sides: ["right", "left"]` fixes where an arrow leaves and arrives, as long as that way crosses no other box; where it would, as sides chosen for a wide page can on a phone, the arrow finds its own way.
  Running down, the space between two boxes widens to fit the word on the arrow across it.
- `groups: [{id, title, of: [ids]}]` a frame round some nodes.
- Returns `h`, `down` (whether it ran down), `box[id]` and `link["a>b"].at(t)`, the point a share `t` along, for something that travels: `k.circle("pulse", ...f.link["a>b"].at(t), 4, {fill: "accent", note: false})`.
- `node(key, x, y, w, {title, body, h, fill})` and `link(key, a.at("right"), b.at("left"), {label, via})` are the same by hand.

## Scenes

`scene(key, {box: [[x0, x1], [y0, y1], [z0, z1]], x, y, w, h, zoom, labels}, (s) => …)` draws solids in any unit you like: x right, y away, z up.
`box` is what must stay in view while things move, with the whole `area` of a floor; without `h` the scene takes the height it needs.
What is nearer covers what is farther, from every angle.

- Solids: `s.box(id, [x, y, z], [w, d, h], o)`, `s.cyl(id, [x, y, z], r, h, {axis, r2})` (its lower end's middle; `r2: 0` is a cone), `s.ring(id, [x, y, z], r, hole, h, {axis})`, `s.ball(id, [x, y, z], r)`, `s.prism(id, [[x, y], …], z0, z1, {axis})` for any outline, an L or a gear.
- Sheets and lines: `s.face(id, points)`, `s.surface(id, (u, v) => [x, y, z], {n, tone, mesh})`, `s.line(id, points)`, `s.arrow(id, a, b, {stroke, dashed, kind})`, `s.dot(id, p, {r})`, `s.floor(z, {key, area, step})` for the ground with shadows.
- Words: `s.label(id, p, name, {note, side: "top"})` with a lead, dashed while its end is hidden; `s.dim(id, a, b, "12 cm", {off: [x, y, z], side})`.
  On a phone the names become numbers with a list.
- A scene stays as it is under the pointer unless you read `k.pointer` and draw what pointing there shows.
- `s.place({at, rx, ry, rz}, () => …)` moves or turns what is built inside.
- `o`: `fill`, `stroke`, `line`, `dashed`, `glass: true` (see-through), `flat: true` (no shading), `edge: false`, `hit`, `data`.
- Solids may touch but not pass through each other; sheets and lines may pass through anything, except a sheet through a ball.
  Build a joined shape from pieces that touch.
- Returns `h`, `at(p)` (where a point is on the page) and `hidden(p)`.
  What is drawn flat on a sheet of the scene, a curve with its names, goes on afterwards through `at`: `k.path(key, "M" + points.map(r.at).join("L"))`.

## Real tables

`"table"` in `figure.json`, alone or beside a drawing (the page then has a switch between them):

```json
"table": {
  "cols": [{"label": "Model"}, {"label": "MMLU", "unit": "%", "group": "Accuracy", "digits": 1, "best": "max"}],
  "rows": [{"section": "Open"}, ["A", 71.2], ["B", {"v": 70.8, "pm": 0.4}], ["C", null]],
  "note": "† measured on the validation split"
}
```

- Cells are numbers, strings, `{v, pm}` or `null` for a missing value.
  Where each column stands, bold, underline, digits and the arrow in the head come from the values, `best` and `digits`; a reader can sort by any number.
- When each row is one measure and the columns compete, set `"across": true` and give `"best": "max"` or `"min"` to the table or to each `section`; a column that is no rival, such as a difference, takes `"ranked": false`, and `"signed": true` writes its plus signs.
- With tabs, use `"table": {"tabs": {"id": {…}, …}}`.
  To compute cells, define `function table({data, tab, t})` in `figure.js` and return the same object.
