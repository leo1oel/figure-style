# Notes: the owner marks figures up

```sh
uv run "$S/scripts/figure.py" notes fig-a fig-b --stay    # puts them on one page that stays up, and prints its link
uv run "$S/scripts/figure.py" notes fig-a fig-b --wait    # returns when the owner presses Send, and prints the notes
uv run "$S/scripts/figure.py" notes fig-a fig-b --stop    # takes the page down and ends its link; the notes stay
```

## A round

1. **Read the notes**: what `--wait` printed, or `notes.json` in each figure's folder, which holds every change the moment it is made.
2. **Do what each `say` asks** to the data its `on` names, and `make` the figure again.
   Refer to a note by its figure and its number.
3. **Run `notes` with the same folders in the same order.**
   The link stays the same, and a page the owner left open shows the new drawing when they come back to it.
   Each note is drawn again on the same data, found by row and column, series, tick value or part name, so rows and curves may move or go.
   A note whose data is gone stays in the list, marked so, and is not drawn.
4. **Delete `notes.json` when the owner is satisfied**, and `--stop`.
   Otherwise leave that file to the page.

`--wait` prints one object for one figure and a list of them, in the order you gave, for several.
A Send that comes while nobody waits is kept for the next `--wait`, so `--wait --timeout 0` asks whether there has been one.
Without a Send in `--timeout` seconds (a day), or when the page is taken down, it exits 3.

## What a note says

```json
{"figure": "temperature", "layout": "wide", "next": 4, "notes": [
  {"n": 1, "mark": "circle", "say": "make this stretch stand out",
   "on": [{"key": "curve:0", "kind": "curve", "series": "a photo of a cat", "x": [0.0206, 0.0391], "y": [0.52, 0.79], "xl": "temperature τ", "yl": "probability"}],
   "at": [[0.21, 0.18], [0.24, 0.2]], "box": [0.2, 0.17, 0.27, 0.24], "value": 0.01},
  {"n": 3, "mark": "arrow", "say": "bold",
   "on": [{"key": "table:r1c3", "kind": "cell", "row": "t2 a photo of a tiger", "column": "τ 0.01", "value": "1.6%"}],
   "at": [[0.8, 0.9], [0.93, 0.62]], "box": [0.91, 0.6, 0.95, 0.64], "value": 0.01}
]}
```

- `say` is the owner's request.
  `on` is the data it is about; use `key` to find the mark in `figure.js`.
  `kind` is `curve`, `point`, `cell`, `header`, `tick`, `part` or `square`.
  A mark without a kind comes with its `key`, its `text` if it has one, and, for a large one such as a photo, the `region` touched as fractions of it.
  An empty `on` is a note on blank space.
- `n` is the note's number for good: a deleted number is not used again (`next` is the next one).
- `value` is where the reader was: the slider's value, the tab, or `"tab value"` for both.
  `at` and `box` are the stroke and its data's box as fractions of the figure, there to draw the note again; you do not need them.

## The page

- **Who can open it**: this computer and, where Tailscale runs, the owner's other devices on their private network, and nobody else.
  The command says which.
  Where the owner can reach neither, give them the web page `make` wrote and take their words.
- **How long it is up**: until `--stop`, or a day after its last use.
  Running `notes` again brings it back at the same link.
- **After your task or session**: `--stay` hands the page to the system's service manager (launchd on a Mac, systemd elsewhere), so it stays up when your processes are ended and your folders cleared.
  Later rounds keep it that way without the flag, and `--stop` removes the job.
  The notes are saved in the figures' folders, so make those somewhere that lasts, never in a folder that goes with the task, and say where they are when you hand over.
  Where your harness records jobs that are to outlive a task, record this one there first, with `--stop` as the way to remove it, and keep the figure folders where it tells you to.
  A Send after your task has ended is saved, but wakes nobody: whoever comes next reads it with `--wait --timeout 0`.
  A restart of the computer ends the page; `notes --stay` brings it back at the same link.
- **What the owner does there**: pointing reads a figure as usual.
  Circle, Arrow or Point draws on any figure until Escape or Look.
  A note is reworded or deleted from the figure or the list under it, and the one just deleted can be put back.
- A paper figure is marked up on its web version, and a table like any figure.

## A page of your own that shows a figure

A host page, such as a blog's draft preview, frames what `render --web --notes my-figure -o my-figure.html` writes and keeps the notes itself.
The frame sends `{type: "figure-notes", value}` on every change and takes `{type: "figure-notes-load", value}` to restore; on the page itself they are `window.figureNotes.get()` and `.load(value)`.
The pages of `make` and `embed` have no such tools.
