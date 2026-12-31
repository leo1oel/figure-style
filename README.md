# figure-style

A skill that lets a coding agent draw figures and tables for blog posts and papers, all in one style.
You say what the figure should show; the agent writes a small folder of words and data, and one command turns that folder into a web page, a vector PDF or LaTeX and checks it for mistakes.

<p align="center"><img src="docs/images/chart.png" width="680" alt="A chart of five curves over the temperature of CLIP, with a slider under it: the lower the temperature, the closer the right caption's probability is to 100%"></p>

<p align="center">
<img src="docs/images/scene.png" width="49%" align="top" alt="A 3D scene of a pinhole camera: a blue letter F, two rays through a hole in a box, and the F upside down on the box's back wall">
<img src="docs/images/table.png" width="49%" align="top" alt="A table of nine CLIP image encoders with their photo size, width and ImageNet accuracy, the best accuracy marked">
</p>

These are three of the [nine examples](skills/figure-style/examples) that come with the skill.
On their web pages the slider moves, the box turns with the mouse and the table sorts by any column of numbers.

## Install

You need [uv](https://docs.astral.sh/uv/getting-started/installation/).
With Node 22.20 or newer, one command installs the skill for Claude Code, Codex and OpenCode:

```sh
npx skills add leo1oel/figure-style -g -y -a claude-code codex opencode
```

Leave out the agents you do not use.
`npx skills update figure-style -g` brings it up to date later.
The [installer](https://github.com/vercel-labs/skills) sends anonymous usage data unless `DISABLE_TELEMETRY=1` is set.

Without Node, copy the folder to where the agents look:

```sh
git clone --depth 1 https://github.com/leo1oel/figure-style.git
mkdir -p ~/.claude/skills ~/.agents/skills
cp -R figure-style/skills/figure-style ~/.claude/skills/   # Claude Code
cp -R figure-style/skills/figure-style ~/.agents/skills/   # Codex and OpenCode
```

## Draw a first figure

Start a new session of your agent in any folder and paste this:

> Use figure-style to draw how the batch size changes the step time: batches of 8, 16, 32 and 64 take 0.31, 0.38, 0.55 and 0.94 seconds. It is for a blog post.

The first run downloads Python packages and a headless browser, about 550 MB on disk, which took a minute on a fast connection.
After that, making a figure takes under ten seconds, plus the time your agent thinks.

Other things to ask for:

- "Turn `results.csv` into a table for my paper, with the best number of each column in bold, and give me the LaTeX."
- "Draw the steps in `deploy.yml` as a flow diagram for our docs."
- "Show why a pinhole camera turns the image upside down, as a scene the reader can turn."

An agent picks the skill up by itself when a figure is asked for.
If yours does not, name the skill as above.

To see it work without an agent, copy an example and make it:

```sh
S=~/.claude/skills/figure-style
uv run "$S/scripts/figure.py" new my-figure --like temperature
uv run "$S/scripts/figure.py" make my-figure
```

## What you get

`my-figure/` holds the source: `figure.json` for the words and the data, `figure.js` for the drawing.
A table needs only `figure.json`.
`make` writes the rest to `my-figure-out/`:

| File | What it is for |
|---|---|
| `my-figure.html` | One page that works offline, about 400 KB, with its fonts inside |
| `my-figure.pdf` | Vector PDF as wide as a paper's column, or two columns |
| `my-figure-figure.tex` | The LaTeX around that PDF, with its caption |
| `my-figure.tex` | A table in LaTeX with `booktabs`, from the same numbers as the web page |
| `my-figure-sheet.png` | Every state of the figure on one picture: tabs, slider steps, phone and paper |

`figure.py embed fig-a fig-b -o static/figures` writes pieces to put in a blog post instead, with one shared stylesheet and script.
With `--ground "#fafafa"`, or a CSS variable of the page such as `--ground "var(--page)"`, the figures stand on the page's own colour, light or dark.

Before it says `ok`, `make` looks for words that touch or cover something at any page width and slider step, marks nobody explains, low contrast, arrows of one kind that look different, error bars and curves that hide each other, crowded lines and empty corners.
It names each fault and what to change, so the agent can fix it without you.

## Mark figures up

When the figures are ready, the agent can put them all on one page for you and send you its link.
Pick Circle, Arrow or Point, draw on a figure and write what should change:

<p align="center"><img src="docs/images/notes.png" width="440" alt="A bar chart with a purple circle round the value 25.6% and the note: make this one blue"></p>

Each note is saved together with the data it is about, here the row `xz` and its value, so the agent knows what you mean without guessing from a picture.
When you are done, press Send notes and tell the agent.
It changes the figures, and the same link then shows the new ones, with your notes still on the same data.

The page is served from your own computer.
Only that computer can open it and, if you use [Tailscale](https://tailscale.com), your own other devices.
It goes away after a day without use, or when the agent runs `figure.py notes ... --stop`.
The notes are in `notes.json` in each figure's folder.

## What it needs

- An agent that reads skills and can run commands. It has been installed and found in Claude Code, Codex and OpenCode.
- [uv](https://docs.astral.sh/uv/), which fetches Python and the two packages the scripts use.
- A network connection for the first run. After that the skill's own scripts work offline and send nothing; your agent still sends what it reads to its model.
- LaTeX only if you want tables checked by compiling them. Everything else works without it.

## Known limits

- **One look, on purpose.** Figures stand on the page's own colour, white where it is not known, in black, greys, blue, red, green and yellow, with English words. `make` reports Chinese words and colours of your own. The colours are numbers in [style.json](skills/figure-style/style.json) if you want to change them.
- **Made and tested on a Mac with Apple silicon.** The scripts have what they need for Linux, but nobody has tested them there yet. On Windows use WSL, since the page for notes does not run on Windows itself.
- **Your agent does the drawing.** The checks find what a program can see, not whether the figure makes its point, so look at it before you publish.
- **It does not check your numbers.** It draws what it is given.
- **Print holds one still picture.** A slider or a scene is printed at the values you choose.

## Feedback and changes

If a figure comes out wrong, [open an issue](https://github.com/leo1oel/figure-style/issues) with a screenshot, what you asked for and what bothers you.
The figure's folder helps most, as it lets the fault be made again; leave out data you cannot share.

Pull requests are welcome.
The style is written down in [rules.md](skills/figure-style/rules.md), and everything a figure can use in [parts.md](skills/figure-style/parts.md).
A rule a program can check belongs in [scripts/rules.py](skills/figure-style/scripts/rules.py) too, with a test that fails without it.

```sh
# the tests; once before, for the ones that run in WebKit:
uv run --with "playwright>=1.50" playwright install webkit
uv run --with pytest --with "playwright>=1.50" --with "pypdf>=5" --with hypothesis --with pyyaml --with pytest-xdist pytest -q -n 3
# the pictures above, after an example or the style has changed
uv run tools/readme_images.py
```

## Licence and credits

The skill is under the [MIT licence](LICENSE).
Its fonts ([Ioskeley Mono](https://github.com/ahatem/IoskeleyMono) and [STIX Two](https://github.com/stipub/stixfonts), SIL Open Font License), its icons ([Hugeicons](https://hugeicons.com), MIT) and the photos in its examples (CC0) keep their own; [THIRD-PARTY.md](skills/figure-style/THIRD-PARTY.md) lists them all.
The look, and the way figures answer the pointer, were learned from the figures on [wheresryan.sh](https://www.wheresryan.sh).
