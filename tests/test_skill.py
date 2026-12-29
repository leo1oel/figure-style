"""Intent: the owner: the skill is public and easy for anyone to install. An installer that cannot read the head of SKILL.md
skips the whole skill, which is what a bare colon in its description once did."""

import re
import textwrap

import yaml
from conftest import SKILL

import figure
from build import load


def test_installers_and_agents_can_read_the_head_of_the_skill():
    """The limits are those of https://agentskills.io/specification: the folder's name, 1024 letters and 500 letters."""
    head = yaml.safe_load((SKILL / "SKILL.md").read_text().split("---\n")[1])
    assert head["name"] == SKILL.name
    assert 0 < len(head["description"]) <= 1024
    assert len(head["compatibility"]) <= 500


def block(name: str, language: str, holding: str) -> str:
    """The one code block of a skill file that holds these words, as an agent would copy it."""
    blocks = re.findall(rf"^( *)```{language}\n(.*?)^\1```", (SKILL / name).read_text(), re.M | re.S)
    [found] = [textwrap.dedent(code) for _, code in blocks if holding in code]
    return found


def test_the_documented_line_of_a_few_written_points_passes_as_it_stands(tmp_path):
    """The owner: with only the skill's words to go on, an agent drops the y axis and the grid without trial and error."""
    (tmp_path / "figure.json").write_text(block("SKILL.md", "json", '"seconds"'))
    (tmp_path / "figure.js").write_text(block("parts.md", "js", "for (const [b, s] of points)"))
    assert figure.check(load(tmp_path), "3.25in") == []
