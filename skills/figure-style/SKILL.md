---
name: figure-style
description: "Draw figures, charts, 3D scenes, flow diagrams and tables in one consistent style, as an offline web page (interactive where that explains more: turn, slider, drag, tabs, play, hover), pieces to embed in a blog post, a column-width vector PDF, or LaTeX for a paper; and hand a batch over on one page where the user circles and comments on every figure. Use for any figure or table you make for the user - a paper figure, a blog figure, a results table, a diagram that explains something - even if they never name the style."
license: MIT; the fonts, icons and photos in it keep their own licences, listed in THIRD-PARTY.md
compatibility: Needs uv. The first run downloads Python packages and a headless browser; after that it works offline.
---

# figure-style

One figure is one folder: `figure.json` holds the words and the data, `figure.js` draws them.
Every word of it is English, in whatever language the post around it is, and it stands on the post's own background where that is known, else on white.
A table needs only `figure.json`.
The owner, in all of these files, is the person you draw for.
One command turns the folder into every output and checks it.

## Steps

1. **Read [rules.md](rules.md) and [parts.md](parts.md), then start.** With the example you copy in step 3 they are complete: every call and option a figure can use is there, and `make` names any other you write.
   Guess and let `make` answer; `kit/` and `scripts/` are 250,000 characters of machinery that hold no further options.
2. **Write the sentence**: what the reader should believe after looking, true to the numbers you have.
   It is the title.
   Without one, ask what the figure is for.
   For a post or a note, first find where figures go: paragraph by paragraph, list what a reader has to picture to follow it, such as how two ways differ, how something happens, who decides, who waits for whom, how parts fit together or what numbers do.
   Then choose which to draw, diagrams as much as charts, and write each one its sentence.
3. **Pick the form from the sentence** in the table below and start from its example:
   ```sh
   S="<this skill's folder>"
   uv run "$S/scripts/figure.py" new my-figure --like pinhole     # copies the example and prints its files; without --like, an empty figure
   ```
   Draw flat unless depth says something a flat view cannot: a face hidden behind another, a turn about two axes, a route through real places.
   Then it is a scene the reader turns, with its depth to scale.
   Try the front view alone first: if the sentence still stands, that is the figure.
4. **List the facts, then give each its place.** Write down about ten true, specific facts about the thing (sizes with units, part names, thresholds, where it flips, how sure the number is).
   Draw those that carry the sentence and leave the rest to the text around; see "Detail" and "Hands on" below.
   Then give the figure the width its content needs, `"width"` in figure.json: the page's full 750 is for one that fills it.
5. **Make it**, and fix every line it prints:
   ```sh
   uv run "$S/scripts/figure.py" make my-figure
   ```
   `my-figure-out/` then holds the web page, the PDF and LaTeX, and `my-figure-sheet.png`: every tab, the slider's marks, other angles, moments, the phone, paper, and a table as LaTeX sets it.
6. **Open the sheet and look** as someone who has read nothing else.
   For any other setting, such as a slider's value, ask for its picture:
   ```sh
   uv run "$S/scripts/figure.py" look my-figure "point=time value=60" "tab=b phone" "yaw=120" "narrow" "paper"
   ```
   Done when `make` prints `ok`, and you can answer yes to all five: Does the picture alone say the sentence?
   Does each label sit on what it names?
   Is every number the source's number?
   Does each setting show something the others do not?
   Would the figure lose something with any one of its words gone?
7. **Hand it over.** In your reply, say where each number, photo and quote came from, so that whoever writes the text can cite it; the figure itself does not (see "Truth" in rules.md).
   If the owner said where it goes, such as a paper, a post or a document, put it there (see "Into a post or a paper") and you are done.
   Otherwise put every figure of the batch on one page the owner can mark up, without waiting to be asked:
   ```sh
   uv run "$S/scripts/figure.py" notes fig-a fig-b fig-c --stay
   ```
   `--stay` keeps the page up after your task or session has ended, as the owner may not come to it until later.
   The notes are saved in the figures' folders, so those must last too: read "The page" in [notes.md](notes.md) before you run it in a folder that will be cleared.
   It returns at once, having opened the page if the owner is at this computer; add `--no-open` when the screen must be left alone.
   Give the owner the link it prints and say that they can circle, point and comment on any figure there, then end your turn: the page saves what they draw without you.
   If your shell wakes you when a background command ends, first start the same command with `--wait` in the background, and their Send wakes you.

| The sentence says | Draw | Kit | Example |
|---|---|---|---|
| how a thing is built or what happens in space, where a flat view would leave a fact out | a scene the reader turns | `k.scene` | `pinhole` |
| how something changes with a quantity | curves, named where they end | `k.axes`, `k.curve`, `k.ends`; `k.series` for several with intervals | `temperature` |
| who is ahead, by how much, how sure | a bar per thing from zero, sorted, with its whisker | `k.rows` | `compressors` |
| how two or three compare on each of several things | standing bars in groups, with a legend | `k.bars`, `k.legend` | `compressors` |
| what happens in what order, what feeds what | boxes and arrows, still | `k.flow` | `clip-flow` |
| how several ways to the same end differ | each way drawn alike, one above another or side by side, so only what differs changes | `k.rect`, `k.line`, `k.panels` | `prefetch` |
| who does or decides what over one stretch of time, and who waits | a lane each on one time axis, the work and the waiting as stretches of it | `k.rect`, `k.text` | `prefetch` |
| how something goes with real things, and why one way fails | the things themselves and what happens to them, each way alike, on one clock | `k.arm`, `k.belt`, `k.parcel`, `k.strip`, `k.code`, a slider over time | `robot-sort` |
| exact values to look up or compare | a real table | `"table"` | `clip-models` |
| what a model reads, says or does to a picture | the real text or picture, marked | `k.prose`, `k.image`, `k.cuts` | `tokens` |
| how a whole divides, before and after, who sees whom, an angle | a bar, two joined columns, a grid, the angle | `k.split`, `k.line`, `k.rect` | `six-ways` |

## Detail

Detail makes a figure worth stopping at.
It is drawn, not written: things that are true, each doing a job, all of them placed with care.

- **The real thing**: true proportions, its joints and hollow parts, the material's marks, the ground and shadow that show how it stands.
- **Measures on it**: lengths with units, the threshold line, the event that happens at that x, the interval round a value.
- **Names on it**: each part named once, in a word or three, by a lead or at the end of its curve.
  A name needs no icon beside it; for the one thing that does, `k.icon` draws any of 6,000 from the skill's own set.
What does not fit goes to the text around the figure, its caption or a second figure.

## Hands on

Before a figure answers the reader's hand, ask what pointing, dragging or a tab lets them see that the still picture does not: the value between two labelled ones, where each of five curves stands at one x, which token a piece of a photo is, the other face of a box.
Build that answer where there is one, and draw the figure still where there is none; a still figure is a finished one.
No line under the figure asks the reader to point.

- **A chart reads itself.** On every chart made with `k.axes`, the pointer brings a ringed dot onto the curves, that x under the axis and each curve's value beside its name.
  What the x can be decides the rest:
  - **A value at every x**, such as curves over temperature or tokens: a grey line stays under the pointer and the dots ride where it crosses the curves.
    Near a measured point the line settles on it and its dot grows; a step further on it is back under the pointer.
  - **Only a few places**, such as categories or `stops`: no line, as there is nothing between them to read; the dots of the nearest stop are picked out.
  - **A scatter**, each point a result of its own: draw it with `k.scatter`, and only a real point under the pointer is picked out, with its own value.
    Where there is no point nothing shows.
    Never add a curve that is not drawn, such as a running average, so that a line has something to read.
  Curves you stroke with `k.path` inside the chart are read too, and a point you draw on a curve yourself takes `measured: [x, y]` to be read as one.
  Your part is to name the curves, with `k.ends` or `k.legend` under the series' id, and to keep room for a value beside each name.
  Charts that share an x axis are read together, scatters excepted.
  A chart that already says all there is to read takes `read: false`, unless several curves share a value at every x.
- **What you write**: in a drawing of your own, read `k.pointer` and show the thing pointing is for, a number, a line or the piece itself (move a number or a line with `k.follow`, so it stays with the hand), in room kept for it, so nothing moves or covers anything when it appears.
  Making the other marks paler or darker shows nothing new, and `make` refuses it.
- **A line of words that pops up**, when a mark holds something worth asking for and too much to write beside it: which check a try failed, the arithmetic behind a value.
  Say it with `k.say` only where it adds to what is drawn.
  `"point"` in figure.json holds what that line reads while nothing is pointed at, and with it a mark the drawing says nothing about answers with its line in "marks"; leave it out otherwise, and never write a general one such as "Point at anything to see what it is".
- **A slider or a drag**, when moving it shows something one still picture cannot: a new part appears, a choice flips past a threshold, several linked things change together, a scene turns to show what was hidden.
  Reading values off a chart is the chart's own work, not a slider's.
  Put the handle where the change happens, `k.grip`, with `"handle": true` on the slider: the bar under the drawing then leaves the page, and keys and screen readers still have it.
  One thing is dragged, one thing appears or flips, the text around or a short caption says where to pull and what comes of it, and the slider's `names` say its values in words.
  Print cannot drag, so choose what it shows with the slider's `"paper"`.
- **Time** of a process is a slider over it with `"play": {"sweep": true}`: it runs once in view, a hand stops it, and play goes on from where the hand left it.
  "Schematics" in [rules.md](rules.md) says when.
- **Motion** follows the hand exactly while it holds something.
  A click, on a tab or a sort, glides to the new state in under 0.2 s; other movement is `play`, for a process that happens in time.

The words of a drawing can be selected and copied, a sentence over several lines as one, except while the owner is marking the figure up.

## figure.json

```json
{
  "says": "Doubling the batch does not double the step time",
  "width": 560,
  "marks": {"plot": "axes", "time": "seconds per step"},
  "text": {"x": "batch size"},
  "data": {"batch": [8, 16, 32, 64], "seconds": [0.31, 0.38, 0.55, 0.94]}
}
```

- `"caption"` is optional.
  Leave it out where the post or notes around the figure already explain what it shows.
  Where they do not and the figure cannot be read on its own, write a short one; a paper's figure has its usual caption.
  Its three lines are counted in a narrow column, where they hold about 240 letters.
- A figure that goes into a blog, a paper or notes has no `"credits"`, and no caption names a source: the text cites it.
  Only a figure sent on its own, with no text around it, may say in `"credits"` where its numbers, photos or quotes come from, on a line under the caption.
- Nothing in or under a figure says that it was redrawn or is not the original: no "redrawn from", no "not from the original".
- `data` may be the path of a file, `"data": "runs.json"`, so numbers are never copied by hand.
- `"use": ["../lib/shared.js"]` puts script files, by their paths from the figure's folder, before `figure.js`, so that the figures of a batch share their drawings.
  A function declared in two of them is refused.
- `width` is the widest the figure stands on the web, in pixels, 750 without it; `k.W` follows it.
  Choose it by what the figure holds: about 520 for one small chart or a short flow, 640 for two parts side by side.
  Print takes its width from the column.
- `marks` explains every family of data-keys the drawing uses.
  `{"says": …, "data": true}` lets a mark use measured colours.
- `text` holds the strings `k.t(key, {name})` reads.
  Any string may hold `$math$`, `**bold**` and `` `code` ``.
- `"images": {"cat": "cat.jpg"}`, `"icons": {"db": "Database"}`, `"alt"`.
  `"means": ["blue"]` allows a colour or side word that is the subject itself.
- What the reader can do, each optional and combinable:
  - `"slider": {"label", "values": […] or {"from": 0, "to": 10, "step": 0.1}, "start", "marks": […], "unit", "digits": 1, "scale": "log", "names": [a word for each value], "handle": true, "paper": [two or three values]}` sets `k.value`.
    `digits` writes every value with that many decimals, so that the number beside the slider keeps its width.
    `handle` says the drawing has a `k.grip` of its own, so no second one shows under it, unless it also plays.
    In print those values stand side by side; `"paper": {"layout": "stack"}` puts them one under the other, for drawings much wider than tall; `"single"` draws once.
  - `"tabs": [{"id", "label"}]` sets `k.tab`.
    Print shows the first, or the one `"paper": {"tab": "b"}` names.
    For several tests or models, let the first tab show them all on one scale, then one tab each.
  - `"turn": {"yaw", "pitch", "min", "max"}` lets the reader turn a `k.scene`.
  - `"play": {"seconds", "rest", "loop", "sweep"}` runs `k.time` once the figure is in view; `rest` is the moment shown when still; `"sweep": true` walks the slider instead, from `start` when still to its last value once played.
    `"loop": true` goes round and round, also while the slider moves.
- A paper's column is 3.25 inches wide unless `make` and `look` are told another: `--paper 3.5in`, or `--paper 5.5in` for a page of one column.
  `"paper": {"columns": 2}` prints across both columns of a page; `"paper": false` is for a figure only for the web, `"web": false` for one only for print.

## Into a post or a paper

```sh
uv run "$S/scripts/figure.py" embed fig-a fig-b -o static/figures   # shared figure-style.css and .js, one HTML fragment per figure
uv run "$S/scripts/figure.py" embed fig-a --ground "#fafafa" -o static/figures     # on a page of that colour; make, look and check take --ground too
uv run "$S/scripts/figure.py" embed fig-a --card -o "$EVIDENCE/fig-a"              # for an Infinitary card
```

A card loads a script or a font only from a file, so `--card` writes `card.html`, the body to show, which points at the other files by their full paths.
Give `-o` a folder the card may read: the task's evidence folder or one inside its working copy.
Where no font may be loaded, such as a change card's "What changed", use `card-nofonts.html`, which is set in the reader's own fonts.

`make` writes `NAME-figure.tex` around the PDF, and `NAME.tex` for a table: booktabs, checked by compiling it when LaTeX is installed, one column or `table*` by its measured width.
Paste or `\input` it; its `\caption` already holds the sentence, and the figure's caption where it has one.

## When the owner answers

- They marked the figures up, so `--wait` ended or they say they are done: read [notes.md](notes.md).
- They comment in words: fix the figure.
  When they have said the same thing twice, add it to rules.md, and to `scripts/rules.py` if a program can see it.
