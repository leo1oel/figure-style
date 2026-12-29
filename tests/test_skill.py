"""Intent: the owner: the skill is public and easy for anyone to install. An installer that cannot read the head of SKILL.md
skips the whole skill, which is what a bare colon in its description once did."""

import yaml
from conftest import SKILL


def test_installers_and_agents_can_read_the_head_of_the_skill():
    """The limits are those of https://agentskills.io/specification: the folder's name, 1024 letters and 500 letters."""
    head = yaml.safe_load((SKILL / "SKILL.md").read_text().split("---\n")[1])
    assert head["name"] == SKILL.name
    assert 0 < len(head["description"]) <= 1024
    assert len(head["compatibility"]) <= 500
