# Style rules

A figure is there to make one thing clear, never to look like somebody else's.

## Six that come first

- **One sentence, then the form.** Every line, shape and number answers "what does this show"; take away what cannot.
  Learn the style from others, never their drawings.
- **One picture.** One main picture carries the sentence.
  An inset takes at most a sixth of the figure.
  Further evidence goes to the text or a second figure.
- **Few words.** The figure holds names and numbers; explaining is the work of the text around it, and of a caption, three lines at most, where that text is not enough.
  Care shows in how each part is drawn and placed, never in how much is written.
- **Still unless moving tells.** A part answers the pointer, moves or plays where that shows the reader what the still picture cannot, such as a value read off or the sentence happening.
  Otherwise it is drawn still.
- **Wide, and full.** A figure lies on its side, and nothing in it stands alone in an empty place; see "Shape".
- **Words name things by their names.** Text in and around the figure never says "the blue line" or "on the left": a reader may see neither.

## Form

- A blog, a paper or notes get a figure where something needs one to be explained.
  Where the source's own figure explains it better, use that figure as it is.
- Look for those places, and not only among the numbers: what a reader has to picture to follow asks for a drawing as much as a series of values does.
  The search is no quota: where one sentence already says it, there is no figure.
- A diagram draws the things and what happens to them, such as the batches, the blocks of memory or the stretch where one waits.
  Boxes and arrows are for a sentence that is only about which named step follows or feeds which.
- A figure with no insight, which only shows that some method works, goes in neither as it is nor redrawn.
- Take the form a reader gets fastest, and use the common one where it does the job.
- Amounts to compare are bars that start at zero, sorted, each with its whisker where the interval is known.
  A row of points with whiskers alone is only for values where zero means nothing.
- A change along a quantity is curves in one chart.
- Depth is drawn only when it says something a flat view cannot.

## Shape

- At least 1.2 times as wide as tall, from the sentence to the last control, and the drawing at most 3 times as wide as tall, on the web and in print.
  Several charts together are measured as one, and each of them is between 1.2 and 3 times as wide as tall as well, and a list of bars is held to 3 to 1 like any chart.
- A figure is as wide as its content needs, and no wider: one chart or a few boxes stretched across a page stand hollow.
- Things of equal standing, such as three benchmarks or four models, have one size and stand in one row, or in even rows where one row would leave them narrower than that.
  One large with small ones beside it says that the large one matters more.
- In a paper a figure fills its column and is about half as tall as wide.
  One with several parts goes across both columns: `"paper": {"columns": 2}`.
- Wide does not mean thin: a plot keeps enough height for its lines to come apart, about a third of its width.
- A box is as large as its words.
  Several boxes in a row hold about as many words each, or the short ones stand half empty.
- Close up the space: a gap is as large as it must be to keep two things apart, and a corner where nothing happens goes to the part beside it.
- Lines of text never crowd: names or numbers of separate things under each other stand 1.7 to 2 times the size of their type apart, 1.5 where a page is narrow.
  When a list gets too tall, take words off the figure around it, never the air out of the list.

## Colour

A figure stands on the colour of the page it goes into, so the two read as one surface with no white block or margin around it.

- You don't know where it goes: white, a dark page included.
  Paper and LaTeX are always white.
- You know the colour, such as a post on `#fafafa`: pass it, `--ground "#fafafa"`.
- The page names it with a CSS variable, or has a light and a dark theme: pass the variable, `--ground "var(--page)"`, with `--ink` and `--muted` for the page's text colours, and the figure follows the theme.
- An Infinitary card: `embed --card`, which takes the card's own colours.

Never set a ground of your own for looks; it is the page's colour or nothing.
Most of a figure is black, white and grey; colour goes to the few things the sentence is about.
`style.json` holds the numbers, picked in OKLCH; a figure only says the names.

- `c1` blue, `c2` red, `c3` green, `c4` yellow, `c5` black: which one.
  `c1`, which is also `accent`, is the thing the sentence is about; `c2` its rival, or a fault, a risk, a loss.
  Few figures need a third.
- `s1` … `s5`, pale grey to dark: how much, and everything that is only there to compare with or to stand on, such as other people's models.
- Red and green never tell two things apart alone: a name, a place or a shape says it too.
- Words in yellow never stand in one drawing with words in red or green: to a red-green blind reader they look alike.
  Keep one of them in ink, `tone: "key"`, beside a dot or a line of its colour.
- On a ground deeper than about `#ebebeb`, lines and dots get so dark that red and green, and deeper still other pairs, look alike.
  Name each at its end with `k.ends`, or make one of them dashed where "not there, or not yet" is what it means.
- The same thing has the same colour in every figure of a post.
- A figure or table redrawn from somebody else's keeps its numbers and takes nothing of its look: the colours are these.
  Neither the figure nor its caption says that it was redrawn or is not the original.

## Lines and arrows

- A solid line is there.
  `dashed: true` is what is not, or not yet: a level to compare with, a way back, a plan, a part left out.
  `fade` is what goes on past the figure.
  Dots are a guide for the eye: a grid, a leader, an edge that is only there to measure from.
  Grey is what stands behind the thing the sentence is about.
- A dash is short, about as long as its gap, and a line begins and ends with a whole one, so that several still show between two boxes or behind a head.
- Blocks that meet, such as the two shades of one bar, meet square and without a seam; only the free ends are round.
- Arrows of one kind look the same: one colour, solid or dashed alike.
  All arrows of a figure have one thickness and one head.
  The same goes for boxes, dots, icons and names: what is alike looks alike, and one that looks different is a different kind of thing.
- Most things need no picture beside their name.
  Draw the thing itself, as plainly as it can be: a call is a dot, a gate a line, a log a few strokes, and what happens to them can then be shown.
  An icon is for the one or two things that neither a word nor a drawing says as fast, never one for every step.
- Curves differ in colour and in nothing else: the same solid line, the same round dots, and the name at the end, which colour-blind readers and print keep.

- An arrow between two things that stand in a row is level, and one between two in a column is upright.
  Slant one only where the ends really stand at different places, and then by 5 degrees or more.
- Ways or routes set side by side line up: the same steps at the same places, and arrows that part from one thing mirroring each other round its middle.

## Schematics

A schematic draws the things themselves and what happens to them, such as an arm, a parcel and a belt, where the sentence is about how something goes.

- Before drawing, sort what you draw into what the source says and what you made up to show it, such as a speed, a size or the order of two steps the source leaves open.
  The caption calls the made-up part what it is, by name: "made-up times and speed".
- What the source does not say is not drawn as if it did.
  Where the reader needs to see that something goes there, let it fade out (`fade`) or leave it dashed, and give it no number.
- The real thing is drawn by its own shape, a few strokes each; a part that does nothing in the sentence is left out.
- Where the process changes over time or along a quantity, try telling it with a slider or time that runs before settling on a still picture.
  Keep whichever says it more clearly: a still picture of the steps side by side often does.
- Time runs by itself once the figure is in view and stops when a hand takes the slider; a quantity waits for a hand.
  Neither is added where the still picture is as clear.
- Where the wait is the point, play it at real speed; where it is not, compress it, and say which where a reader could take it for real time.
- The moment that stands when nothing moves, in print too, is the one where the ways differ most: set it with the slider's `"start"`.

## Intervals

- An interval is a whisker: a thin line with a tiny cap at each end, in ink on a bar, in its curve's colour on a curve.
  Every bar or point in the chart whose interval is known has one, or none has.
- Curves that are compared stay in one chart, where their heights can be read against each other.
  `k.series` draws them together and sets their whiskers side by side at each step; the caption or the text around says so where a reader could take it for a later step.
- No interval lies on another, and no curve runs through another's.
  Where two curves have the same values, their colours take turns along the line, so neither hides the other.
- A pale band is for one curve alone, with too many points for a whisker each.

## Tables

- Words start at the left, their head with them.
- Numbers stand with their decimal points under each other, in the middle under their head, all with the same number of decimals.
- A head over several columns stands in the middle of them, with a thin line as wide as they are.
- Hairlines between rows, none between columns; best in bold on the accent's pale tint, second underlined, the unit and the direction (↑ ↓) in the head.
- A cell holds its value alone, with no bar or other graphic under it: a length to compare is a chart.
  Every row's words stand in the middle of the row.

`"table"` does all of this from the plain values.

## Truth

- Numbers are measured, computed or quoted, and you know the source of each.
  The text around the figure cites it, so tell whoever writes that text; a blog, paper or notes figure writes no source under itself.
  Only a figure sent on its own, with no text around it, may name it in `credits`.
- Numbers that are schematic or estimated are called so, in the text around or in the caption.
- A missing value is "–", never 0.
  An overlap of intervals is not a difference.
- A reader who has not read the source understands it: each new word is defined once, in the text around the figure or in its caption.
- A photo, text or file appears only when it is the thing explained, and then it is the real one.

## Judged by looking

- The drawing and the sentence under it change together.
- Pointing at a place brings out something new there, a number, a line or a piece, and leaving puts it back.
- Numbers read between measured points carry ≈.
- A grey line goes with the pointer only where every x has a value; categories and stops pick out their dots without one.
- Near a measured point the line settles on it, and every x between two points can still be read.
- A dot under the pointer is as small as a curve's own, and larger only on a measured point.
- A dot under the pointer stands on a measured point or a drawn curve, never on an average that only the script knows.
- Words that pop up say something the drawing does not, and no line under it asks the reader to point.
- Labels sit on what they name: a number where its bar ends, a name where its curve ends.
  With every number of a chart written at its mark, the y axis's numbers and the grid lines go: leave `yt` out, as under "Charts" in [parts.md](parts.md).
  A legend, where one is needed, is a line of small dots with a word each.
- Under charts that share an axis, its name stands once, as one short word before the first number.
- All words are English: the sentence, the caption, the labels, and what pointing brings up.
- Cover each label with a finger: where the figure still says its sentence, the label goes.

`make` holds the rest: width against height, of the whole and of each chart, blank places, lines of text too close, too many icons, words saying a figure was redrawn, intervals and curves that lie on each other, arrows of one kind that look different, straight arrows a few degrees off level or upright, arrows from one place that nearly mirror each other but do not, dashes too few to show, blocks that meet with round corners, charts side by side that differ in size, curves sharing a chart that nothing reads under the pointer, a curve that is read but not drawn, pointing that only changes how dark things are, line widths, type sizes, palette, contrast, colours a red-green blind reader takes for one, words pressed on by other words, shapes, lines or the figure's edge at any width or slider step, wording, print size and fonts, motion that never settles, and scenes with no right order.
Its lines say what to change.
