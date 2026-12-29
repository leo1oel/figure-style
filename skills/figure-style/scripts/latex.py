"""Sets a finished table or figure with the reader's own LaTeX, to see that it compiles and how wide it is."""

import os
import re
import shutil
import signal
import subprocess
import tempfile
from pathlib import Path


def engine() -> list[str] | None:
    for name in ("pdflatex", "xelatex"):
        if shutil.which(name):
            return [name, "-interaction=nonstopmode", "-halt-on-error"]
    return ["tectonic", "--keep-logs"] if shutil.which("tectonic") else None


def run(command: list[str], cwd: str, seconds: float) -> tuple[int, str] | None:
    """The exit code and what was said, or None when it took too long. LaTeX's own helpers end with it."""
    child = subprocess.Popen(command, cwd=cwd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace", start_new_session=True)
    try:
        said, _ = child.communicate(timeout=seconds)
        return child.returncode, said
    except subprocess.TimeoutExpired:
        os.killpg(child.pid, signal.SIGKILL)
        child.communicate()
        return None


def width_of(tex: str, column_in: float, picture: Path | None = None) -> tuple[float | None, list[str]]:
    """The table's natural width in inches, and what is wrong with it. (None, []) when no LaTeX is installed.
    The set page is left at `picture` as a PNG when a program here can make one."""
    command = engine()
    if not command:
        return None, []
    tabular = tex[tex.index(r"\begin{tabular}"):tex.index(r"\end{tabular}") + len(r"\end{tabular}")]
    document = "\n".join([r"\documentclass{article}", r"\usepackage[margin=0.6in]{geometry}", r"\usepackage{booktabs,amssymb}", r"\usepackage[T1]{fontenc}",
                          r"\newsavebox\fgsbox", r"\pagestyle{empty}", r"\begin{document}", rf"\setlength\columnwidth{{{column_in}in}}", r"\begin{lrbox}{\fgsbox}\small", tabular, r"\end{lrbox}",
                          r"\typeout{FGSWIDTH \the\wd\fgsbox}", re.sub(r"\\begin\{table\*?\}\[t\]", r"\\begin{table}[t]", tex).replace("table*", "table"), r"\end{document}"])
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "t.tex").write_text(document)
        done = run([*command, "t.tex"], tmp, 60)
        if not done:
            return None, ["LaTeX did not finish within a minute"]
        code, said = done
        log = Path(tmp) / "t.log"
        said += log.read_text(errors="replace") if log.is_file() else ""
        if picture and not code and shutil.which("pdftoppm"):
            run(["pdftoppm", "-r", "110", "-png", "-singlefile", "t.pdf", str(picture.with_suffix(""))], tmp, 30)
    wide = re.search(r"FGSWIDTH ([\d.]+)pt", said)
    if code or not wide:
        fault = next((line for line in said.splitlines() if line.startswith("!") or "error:" in line), "no reason given")
        return None, [f"LaTeX does not compile the table: {fault.strip()}"]
    lost = sorted(set(re.findall(r"Missing character: There is no (\S+)", said)))
    return round(float(wide[1]) / 72.27, 2), [f"LaTeX has no glyph for {', '.join(lost)}"] if lost else []
